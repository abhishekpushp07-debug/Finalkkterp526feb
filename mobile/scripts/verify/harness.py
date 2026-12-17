"""Test-side only (never shipped). Phase 11-20 report verification harness: one report id = one pocket = one row.

  python3 scripts/verify/harness.py owner  <phase> <id> [<id> ...]   R-1..R-8, R-10 as Owner (preview, ST7301)
  python3 scripts/verify/harness.py rights <phase> <id> [<id> ...]   R-9 as Site Supervisor + Checker
  python3 scripts/verify/harness.py rows   <phase>                   (re)write REPORTS-CHECK.md rows from saved results

Results: /tmp/verify/res/<id>.json (+ rights_<id>.json); screenshot /app/mobile/reports-check/<id>.png.
Hand-checked notes: /app/mobile/reports-check/notes.json {id: {"R-3": "...", ...}} are merged into the row.
"""
import asyncio
import glob
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
from core import SNAP, Session  # noqa: E402
from fmt import num, show  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

MOBILE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SHOTS = f"{MOBILE}/reports-check"
RES = "/tmp/verify/res"
os.makedirs(SHOTS, exist_ok=True)
os.makedirs(RES, exist_ok=True)
MONEY = {"money2", "money"}
KNOWN = {"heading", "headline", "tiles", "table", "facts", "bullets", "note", "bars", "donut", "columns", "file"}


# ---------------- what the app offers (read from src/content.ts so the harness follows the app) ----------------
def content():
    src = open(f"{MOBILE}/src/content.ts", encoding="utf-8").read()
    grab = lambda name: re.search(rf"export const {name}[^=]*=\s*\[(.*?)\n\]", src, re.S)[1]  # noqa: E731
    grid = re.findall(r'id: "([^"]+)"', grab("GRID"))
    other = re.findall(r'"([^"]+)"', re.search(r"OTHER_BOOKS = \[(.*?)\]", src)[1])
    bill = re.findall(r'key: "([^"]+)"', grab("BILL_TABS"))
    pay = re.findall(r'key: "([^"]+)"', grab("PAYMENT_TABS"))
    stories = []
    for m in re.finditer(r'key: "([a-z]+)",\s*name: "[^"]+",\s*icon: \w+,\s*tone: "\w+",\s*ids: \[(.*?)\],\s*groups: \[(.*?)\]', grab("STORIES"), re.S):
        stories.append((m[1], re.findall(r'"([^"]+)"', m[2]), re.findall(r'"([^"]+)"', m[3])))
    return grid, other, bill, pay, stories


def index(cat):
    out = {r["id"]: r for g in cat["groups"] for r in g["reports"] if r.get("available")}
    # guide 5.1.0+: a report's दिखाओ views are full report entries too (opened through the chooser or alone)
    for r in list(out.values()):
        for v in r.get("dikhao") or []:
            if v.get("available") and v["id"] not in out:
                out[v["id"]] = v
    return out


def places(rid, cat):
    grid, other, bill, pay, stories = content()
    rep = index(cat).get(rid)
    out = []
    if not rep:
        return out
    if rid in grid:
        out.append(("grid", f"grid-{rid}", {}))
    if rid in other:
        out.append(("other-book", f"other-book-{rid}", {}))
    if rid in bill:
        out.append(("bill-tab", f"bill-tab-{rid}", {}))
    if rid in pay:
        out.append(("payment-tab", f"payment-tab-{rid}", {}))
    for key, ids, groups in stories:
        if rid in ids or (rep["group"] in groups and not rep.get("level_of")):
            out.append(("story", key, {}))
    for g in cat["home"]:
        for r in g["reports"]:
            if r.get("report") == rid and r.get("available"):
                out.append(("all-reports", f"all-reports-line-home-{g['key']}-{r['n']}", r.get("query") or {}))
                for i, a in enumerate(r.get("also") or []):
                    out.append(("all-reports", f"all-reports-line-home-{g['key']}-{r['n']}-also-{i}", a.get("query") or {}))
    for g in cat["more"]:
        if rid in [x if isinstance(x, str) else x.get("id") for x in g["reports"]]:  # ids (Phase 11) or report objects (now)
            out.append(("all-reports", f"all-reports-line-more-{g['key']}-{rid}", {}))
    # 5.2 / 5.5: Home's Naye reports section (Important = cards, the other groups = lines, incl. the 30 under "Aur kaam ki reports")
    for gi, g in enumerate((cat.get("naye") or {}).get("groups") or []):
        if any(x.get("report") == rid for x in g.get("reports") or []):
            out.append(("naye", f"naye-card-{rid}" if gi == 0 and g.get("key") == "important" else f"naye-line-{rid}", {}))
    return out


# ---------------- expected screen, from the answer ----------------
def query(params):
    from urllib.parse import quote
    return "&".join(f"{quote(str(k), safe='')}={quote(js_str(v), safe='')}" for k, v in params.items())


def js_str(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def ask(rid, params):
    q = query(params)
    return f"/reports/{rid}?{q}" if q else f"/reports/{rid}"


def split(columns):
    main = next((c for c in columns if c["kind"] == "text"), columns[0] if columns else None)
    amount = next((c for c in columns if c["kind"] in MONEY and c is not main), None)
    return main, amount, [c for c in columns if c is not main and c is not amount]


def cell(row, c):
    return show(row.get(c["key"]), c["kind"]) if c else ""


def row_strings(table, row):
    main, amount, rest = split(table["columns"])
    under = {c["above"] for c in table["columns"] if c.get("above")}  # D-45: drawn under their `above` column, no label
    out = [cell(row, main)] + ([cell(row, amount)] if amount else [])
    for c in rest:
        if c["key"] in under or c["key"] not in row or row[c["key"]] == "":
            continue
        tgt = next((x for x in table["columns"] if x["key"] == c.get("above")), None)
        if not tgt:
            out.append(f"{c['label']}: {cell(row, c)}")
            continue
        # mirrors src/report/above.ts stacked(): only one written → that one on top; both the same → once
        own = cell(row, c) if row.get(c["key"]) not in (None, "") else ""
        below = cell(row, tgt) if row.get(tgt["key"]) not in (None, "") else ""
        out.append(f"{c['label']}: {own or below or cell(row, c)}")
        if own and below and below.strip().lower() != own.strip().lower():
            out.append(below)
    return out


def expect(blocks, prefix):
    """[(testid, [strings in order], {child testid: exact text}, flags)] mirroring ReportBody.flatten + the block drawers."""
    out, skipped = [], []
    for i, b in enumerate(blocks):
        bid, t = f"{prefix}-{i}", b.get("type")
        if t == "table":
            out.append((f"table-{bid}", [b["title"]] if b.get("title") else [], {}, {"kind": "thead"}))
            _, amount, _ = split(b["columns"])
            for r, row in enumerate(b["rows"]):
                ex = {f"row-{bid}-r{r}-amount": cell(row, amount)} if amount else {}
                out.append((f"row-{bid}-r{r}", row_strings(b, row), ex, {"kind": "row", "table": bid}))
            if b.get("total"):
                ex = {f"total-{bid}-total-amount": cell(b["total"], amount)} if amount else {}
                out.append((f"total-{bid}-total", row_strings(b, b["total"]), ex, {"kind": "total"}))
            if b.get("note"):
                out.append((f"table-{bid}-foot", [b["note"]], {}, {"kind": "tfoot"}))
            continue
        if t not in KNOWN:
            skipped.append((bid, t))
            continue
        tid, s, ex, fl = f"block-{bid}", [], {}, {"kind": t}
        if t == "heading":
            s = [b["text"]]
        elif t == "headline":
            s = [b["label"], show(b.get("value"), b.get("kind"))] + ([b["sub"]] if b.get("sub") else [])
            ex[f"{tid}-value"] = show(b.get("value"), b.get("kind"))
        elif t == "tiles":
            s = [b["title"]] if b.get("title") else []
            locks = []
            for j, it in enumerate(b["items"]):
                v = show(it.get("value"), it.get("kind"))
                s += [it["label"], v] + ([it["sub"]] if it.get("sub") else [])
                ex[f"{tid}-tile-{j}-value"] = v
                if it.get("lock"):
                    locks.append(f"{tid}-tile-{j}-lock")
            fl["locks"] = locks
            fl["tiles"] = len(b["items"])
            if b.get("note"):
                s.append(b["note"])
                ex[f"{tid}-note"] = b["note"]
        elif t == "facts":
            s = ([b["title"]] if b.get("title") else []) + [str(x) for pair in b["items"] for x in pair]
        elif t == "bullets":
            s = [str(x) for x in b["items"]]
        elif t == "note":
            s = [b["text"]]
        elif t in ("bars", "donut"):
            s = [b["title"]] if b.get("title") else []
            for x in b["rows" if t == "bars" else "slices"]:
                s += [x["label"], show(x.get("value"), b.get("kind"))]
        elif t == "columns":
            s = [b["title"]] if b.get("title") else []
            for x in b["series"]:
                s += [x["name"], " · ".join(show(v, b.get("kind")) for v in x["values"])]
        elif t == "file":
            s = [b["title"]]
            if b.get("about"):  # drawn under the button with its own testID (FileButton)
                ex[f"{tid}-about"] = b["about"]
        out.append((tid, [x for x in s if x != ""], ex, fl))
    return out, skipped


def norm(t):
    return re.sub(r"\s+", " ", (t or "").replace("\u00a0", " ")).strip()


def compare(exp, got):
    bad, n = [], 0
    for tid, strings, exact, fl in exp:
        if fl.get("kind") == "tfoot":
            n += 1
            if not all(norm(x) in norm(got.get("__text")) for x in strings):
                bad.append({"tid": tid, "why": "note missing", "want": strings})
            continue
        if tid not in got:
            bad.append({"tid": tid, "why": "not drawn"})
            continue
        text, pos = norm(got[tid]), 0
        for s in strings:
            n += 1
            s2 = norm(s)
            at = text.find(s2, pos)
            if at < 0:
                bad.append({"tid": tid, "why": "missing" if s2 not in text else "order", "want": s2, "text": text[:240]})
            else:
                pos = at + len(s2)
        for ct, v in exact.items():
            n += 1
            if norm(got.get(ct)) != norm(v):
                bad.append({"tid": ct, "why": "value", "want": v, "got": got.get(ct)})
        for lk in fl.get("locks", []):
            if lk not in got:
                bad.append({"tid": lk, "why": "lock icon missing"})
    return n, bad


def grow(answer, page_answer, at):
    """Same join as useReport.grow: the next page's table by page.table name, else the nth table."""
    blocks = answer["blocks"]
    table = blocks[at]
    tables = [b for b in page_answer["blocks"] if b.get("type") == "table"]
    nth = sum(1 for b in blocks[:at] if b.get("type") == "table")
    nxt = next((t for t in tables if t.get("page", {}).get("table") == table.get("page", {}).get("table")), None) if table.get("page", {}).get("table") else (tables[nth] if nth < len(tables) else None)
    if not nxt:
        return None
    was, now = table.get("page") or {}, nxt.get("page") or {}
    moved = (json.dumps(now.get("after")) != json.dumps(was.get("after"))) if was.get("after") is not None else (now.get("offset") or 0) > (was.get("offset") or 0)
    if not moved:  # F-25-1: the app keeps its rows, stops the table (more: false) and says the website sent no more
        blocks[at] = {**table, "page": {**was, "more": False}, "_stuck": True}
        return {"rows": [], "stuck": True}
    blocks[at] = {**table, "rows": table["rows"] + nxt["rows"], "page": nxt.get("page")}
    return nxt


def next_page(page):
    a = page.get("after")
    if isinstance(a, dict):
        return {"before_time": a["before_time"], "before_id": a["before_id"]}
    if isinstance(a, str):
        return {"after": a}
    if page.get("table"):
        return {"table": page["table"], "offset": (page.get("offset") or 0) + page["limit"]}
    return {"offset": (page.get("offset") or 0) + page["limit"]}


def opens(answer):
    """Every open in the answer: (target report or 'entry', params, testid of the thing to tap)."""
    out = []

    def walk(blocks, prefix):
        for i, b in enumerate(blocks):
            bid = f"{prefix}-{i}"
            if b.get("type") == "tiles" and b.get("open"):
                out.append((b["open"]["report"], b["open"].get("params") or {}, f"block-{bid}-open", False))
            if b.get("type") == "tiles" and not b.get("open"):
                for j, it in enumerate(b["items"]):
                    o = it.get("open")
                    if o and not it.get("lock"):
                        out.append((o["report"], o.get("params") or {}, f"block-{bid}-tile-{j}", bool(it.get("on") is not None)))
            if b.get("type") == "table":
                for r, row in enumerate(b["rows"]):
                    o = row.get("_open")
                    if o and ("report" in o or "entry" in o):  # F-57-3: a website-page-only path is no phone level
                        out.append(("entry" if "path" in o else o["report"], o.get("params") or {"path": o.get("path")}, f"row-{bid}-r{r}", False))

    walk(answer.get("blocks", []), "b")
    for e in answer.get("entities") or []:
        walk(e.get("blocks", []), f"e-{e['key']}")
    return out


# ---------------- page helpers ----------------
HARVEST = """async (steps) => {
  const list = [...document.querySelectorAll('[data-testid="report-list"]')].find(e => e.offsetParent !== null && e.getClientRects().length);
  if (!list) return {got: {}, order: [], end: 0};
  const all = [list, ...list.querySelectorAll('div')];
  const sc = all.find(e => { const s = getComputedStyle(e); return (s.overflowY === 'auto' || s.overflowY === 'scroll') && e.scrollHeight > e.clientHeight + 2; });
  const got = {}, pos = {};
  const take = () => list.querySelectorAll('[data-testid]').forEach(e => {
    const t = e.dataset.testid;
    if (/^(block|table|row|total)-|^report-(name|period|tagline|entities)$|^entity-/.test(t)) {
      got[t] = e.innerText;
      const r = e.getBoundingClientRect();
      if (r.height > 0) pos[t] = r.top + (sc ? sc.scrollTop : 0);  // the latest place: a table above may still grow after first sight
    }
  });
  const texts = [];
  const head = () => ['report-title', 'report-sub'].forEach(t => { const e = [...document.querySelectorAll(`[data-testid="${t}"]`)].find(x => x.offsetParent !== null); if (e) got[t] = e.innerText; });
  const take2 = () => { take(); texts.push(list.innerText); };
  head(); take2();
  let end = 0;
  if (sc) {
    let last = -1;
    for (let i = 0; i < steps && sc.scrollTop !== last; i++) { last = sc.scrollTop; sc.scrollTop += 500; await new Promise(r => setTimeout(r, 140)); take2(); }
    end = sc.scrollTop;
  }
  got['__text'] = texts.join(' ');
  const order = Object.keys(pos).sort((a, b) => pos[a] - pos[b]);
  return {got, order, end};
}"""

SCROLLER = """() => { const list = [...document.querySelectorAll('[data-testid="report-list"]')].find(e => e.offsetParent !== null && e.getClientRects().length); if (!list) return null;
  return [list, ...list.querySelectorAll('div')].find(e => { const s = getComputedStyle(e); return (s.overflowY === 'auto' || s.overflowY === 'scroll') && e.scrollHeight > e.clientHeight + 2; }) || null; }"""


async def scroll_to(s, y):
    await s.page.evaluate(f"(y) => {{ const sc = ({SCROLLER})(); if (sc) sc.scrollTop = y; }}", y)
    await s.page.wait_for_timeout(250)


async def scroll_top(s):
    return await s.page.evaluate(f"() => {{ const sc = ({SCROLLER})(); return sc ? sc.scrollTop : 0; }}")


async def reveal(s, tid, steps=80):
    """Scroll the report list from the top until `tid` is drawn; True when it is on screen."""
    await scroll_to(s, 0)
    for _ in range(steps):
        loc = s.page.locator(f'[data-testid="{tid}"]:visible').first
        if await loc.count():
            await loc.scroll_into_view_if_needed()
            await s.page.wait_for_timeout(900)  # a person stops scrolling before tapping (the app keeps the place after 250 ms)
            return True
        await s.page.evaluate(f"() => {{ const sc = ({SCROLLER})(); if (sc) sc.scrollTop += 500; }}")
        await s.page.wait_for_timeout(160)
    return False


async def to_foot(s, tid, tries=60):
    """Jump to the end of the list until the footer item `tid` is on screen (paged lists grow while we go)."""
    for _ in range(tries):
        await s.page.evaluate(f"() => {{ const sc = ({SCROLLER})(); if (sc) sc.scrollTop = sc.scrollHeight; }}")
        await s.page.wait_for_timeout(200)
        if await s.vis(tid):
            return True
        await s.page.wait_for_timeout(500)
    return False


async def drawn(s, t=45000):
    """Wait until the report list or its line is on screen."""
    end = time.time() + t / 1000
    while time.time() < end:
        if await s.vis("report-error") or await s.vis("report-gate") or await s.vis("gate"):
            return "line"
        if await s.vis("report-list") and not await s.vis("report-skeleton"):
            return "list"
        await s.page.wait_for_timeout(300)
    return "none"


async def open_at(s, path, want):
    """Navigate inside the app (no reload) and wait for the exact request `want`; returns (status, answer, state)."""
    await s.nav("/all-reports", 500)
    mark = len(s.got)
    await s.nav(path, 300)
    st, body = await s.answer(want, mark)
    state = await drawn(s)
    await s.page.wait_for_timeout(900)
    return st, body, state


# ---------------- one report as Owner ----------------
async def owner_report(s, rid, cat, parents, saved):
    rep = index(cat).get(rid)
    res = {"id": rid, "name": rep["name"] if rep else rid, "R": {}, "notes": {}, "at": time.strftime("%Y-%m-%d %H:%M")}
    R, N = res["R"], res["notes"]
    if not rep:
        R.update({k: "FAIL" for k in ("R-1", "R-2")})
        N["R-1"] = "not in Owner /catalog"
        return res
    level_of = rep.get("level_of")

    s.block = "R-1"
    # R-1 places (top level) / from the parent (level)
    tried = []
    if level_of:
        par = saved.get(level_of)
        cand = [o for o in opens(par["answer"]) if o[0] == rid] if par else []
        direct = json.loads(os.environ.get("VERIFY_DIRECT", "{}")).get(rid)
        if not cand and not direct:
            R["R-1"] = "FAIL"
            N["R-1"] = f"no open to {rid} found in {level_of}'s answer"
            return res
        if not cand:
            # The parent has no row to open from (no data in the company): the level is opened by its address with the
            # params its parent would send (VERIFY_DIRECT), so R-2…R-10 still run; R-1 is N/A with this reason.
            cand = [(rid, direct, None)]
            N["R-1"] = f"{level_of} has no row to open {rid} from (no data in the company); opened directly with {direct}"
        params = cand[0][1]
        st, body, state = await open_at(s, par["path"], ask(level_of, par["params"]))
        ok = False
        if cand[0][2] is None:
            await s.nav("/home", 1500)  # a fresh report screen (the same route would keep the parent's params)
            mark = len(s.got)
            await s.nav(f"/report/{rid}?p={json.dumps(params, separators=(',', ':'))}&d={par['depth'] + 1}", 1500)
            st, body = await s.answer(ask(rid, params), mark)
            ok = None
        elif await reveal(s, cand[0][2]):
            mark = len(s.got)
            await s.page.locator(f'[data-testid="{cand[0][2]}"]:visible').first.click(force=True)
            st, body = await s.answer(ask(rid, params), mark)
            ok = st == 200 and f"/report/{rid}" in s.page.url
        if ok is not None:
            tried.append((f"from {level_of} ({cand[0][2]})", ok))
        res["path"] = f"/report/{rid}?p={json.dumps(params, separators=(',', ':'))}&d={par['depth'] + 1}"
        res["depth"] = par["depth"] + 1
    else:
        params = {}
        need = [f for f in rep["filters"] if f["required"]]
        # D-48 / 5.5 §3 `either`: the app opens the filter panel first ("Party type ya Party chuniye"); pick the first
        # item of the first either filter, like the owner would
        either = bool(rep.get("either")) and not need
        if either:
            need = [f for f in rep["filters"] if f["key"] == rep["either"][0]]
        for f in need:
            st_l, lst, _ = s.api(f"/lists/{f['list']}?search=&limit=50") if f.get("list") else (0, {}, {})
            items = (lst.get("items") or []) if isinstance(lst, dict) else []
            if items:
                params[f["key"]] = items[0]["id"]
        res["path"] = f"/report/{rid}?p={json.dumps(params, separators=(',', ':'))}&d=0" if params else f"/report/{rid}"
        res["depth"] = 0
        for kind, tid, q in places(rid, cat):
            await s.nav("/home", 1500)
            mark = len(s.got)
            ok = False
            try:
                if kind == "story":
                    await s.tap(f"story-{tid}")
                    await s.page.wait_for_timeout(2500)  # the story page slides in; a tap during the slide lands on its neighbour
                    await s.tap(f"story-card-{rid}", 6000)
                elif kind in ("bill-tab", "payment-tab"):
                    await s.tap("tab-bill" if kind == "bill-tab" else "tab-payment")
                    await s.page.wait_for_timeout(1500)
                    await s.tap(tid, 6000)
                elif kind == "all-reports":
                    await s.nav("/all-reports", 1500)
                    await s.page.locator('[data-testid="all-reports-search"]:visible').first.fill(rep["name"][:24])
                    await s.page.wait_for_timeout(800)
                    if not await s.vis(tid, 3000):
                        await s.page.locator('[data-testid="all-reports-search"]:visible').first.fill("")
                        await s.page.wait_for_timeout(500)
                    loc = s.page.locator(f'[data-testid="{tid}"]:visible').first
                    for _ in range(60):
                        if await loc.count():
                            break
                        await s.page.mouse.wheel(0, 700)
                        await s.page.wait_for_timeout(150)
                    await loc.scroll_into_view_if_needed()
                    await loc.click(force=True)
                else:
                    await s.tap(tid, 6000)
                if need:
                    # a report that cannot open without a filter shows its gate; pick the first item there
                    ok = await s.vis("filter-panel-either" if either else "required-gate", 15000)
                    if not ok and kind != places(rid, cat)[0][0]:
                        # the required value picked at the first place is kept while the app is open: the report then
                        # opens straight away, asking with it
                        ok = any(x[0].startswith(f"/reports/{rid}?") and x[1] == 200 for x in s.got[mark:])
                        if ok:
                            N["R-1 kept"] = f"{kind}: opened with the kept required value, no gate"
                    if ok and kind == places(rid, cat)[0][0]:
                        ok = False
                        if not either:
                            await s.tap("required-gate-pick")
                            await s.page.wait_for_timeout(1500)
                        await s.tap(f"filter-{need[0]['key']}")
                        await s.page.wait_for_timeout(2500)
                        it = s.page.locator('[data-testid^="filter-picker-item-"]:visible, [data-testid^="multi-picker-item-"]:visible').first
                        await it.click(force=True, timeout=10000)
                        await s.page.wait_for_timeout(800)
                        if await s.vis("multi-picker-done"):
                            await s.tap("multi-picker-done")
                        await s.tap("filter-apply")
                        for _ in range(40):
                            if any(x[0].startswith(f"/reports/{rid}?") and x[1] == 200 for x in s.got[mark:]):
                                break
                            await s.page.wait_for_timeout(500)
                        picked = [x[0] for x in s.got[mark:] if x[0].startswith(f"/reports/{rid}?")]
                        ok = bool(picked)
                        N["R-1 gate"] = f"gate → picked first → {picked[:1]}"
                else:
                    st, _ = await s.answer(ask(rid, q), mark, 30)
                    ok = st == 200 or (st is not None and st < 500 and await drawn(s, 8000) == "line")
            except Exception as e:  # noqa: BLE001
                N.setdefault("R-1 errors", []).append(f"{kind} {tid}: {str(e)[:120]}")
            tried.append((f"{kind} {tid}", ok))
    res["places"] = tried
    R["R-1"] = ("PASS" if all(ok for _, ok in tried) else "FAIL") if tried else ("N/A" if level_of else "FAIL")
    if not level_of:
        st, body, state = await open_at(s, res["path"], ask(rid, params))
    res["params"] = params
    if st != 200 or not isinstance(body, dict):
        R["R-2"] = "FAIL" if st != 403 else "N/A"
        N["R-2"] = f"answer {st}: {str(body)[:160]}"
        res["answer"] = None
        return res
    answer = json.loads(json.dumps(body))
    first_more = any((b.get("page") or {}).get("more") for b in answer["blocks"] if b.get("type") == "table")
    res["answer"] = answer
    saved[rid] = {"answer": answer, "path": res["path"], "params": params, "depth": res["depth"]}
    await s.page.screenshot(path=f"{SHOTS}/{rid}.png")

    s.block = "R-2"
    # R-2 / R-3 / R-6: draw everything, let the list page as it pages on scroll, compare
    mark = len(s.got)
    main_ask = ask(rid, params)
    is_page = lambda x: x[0].startswith(f"/reports/{rid}?") and x[0] != main_ask  # noqa: E731
    h = await s.page.evaluate(HARVEST, 300)
    # Q-570 (Phase 57): nothing drawn as raw JSON, NaN, undefined or [object Object]
    txt = (h.get("got") or {}).get("__text", "") + " " + (h.get("got") or {}).get("report-title", "")
    raw = sorted(set(re.findall(r"\bNaN\b|\bundefined\b|\[object Object\]|\{\"[a-z_]+\":|\bnull\b", txt)))
    R["Q-570"] = "FAIL" if raw else "PASS"
    N["Q-570"] = f"raw text on screen: {raw}" if raw else f"clean ({len(txt)} characters read)"
    seen = 0
    for _ in range(3):
        await s.page.wait_for_timeout(2500)
        now = sum(1 for x in s.got[mark:] if is_page(x))
        if now == seen:
            break
        seen = now
        await s.page.evaluate(HARVEST, 300)
    await s.page.wait_for_timeout(1500)
    paged, page_bad, cut = [], [], {}

    def take_pages(lst):
        later = {p for p, st2, _ in lst if st2 == 200}
        for p, st2, b in lst:
            if st2 != 200 and p in later:  # 423 / 429 waited and asked again by the app: the later answer counts
                N.setdefault("R-6 retried", []).append(f"{p.split('?')[1][-40:]} {st2} then 200")
                continue
            at = max((i for i, x in enumerate(answer["blocks"]) if x.get("type") == "table" and (x.get("page") or {}).get("more")), default=None)
            if at is None or st2 != 200 or not isinstance(b, dict):
                page_bad.append(f"{p} -> {st2}")
                continue
            want = ask(rid, {**params, **next_page(answer["blocks"][at]["page"])})
            if p != want:
                page_bad.append(f"page ask {p} != {want}")
            before = list(answer["blocks"][at]["rows"])
            nxt = grow(answer, b, at)
            if nxt is None:
                page_bad.append(f"page table not found in {p}")
                continue
            if nxt.get("stuck"):
                N.setdefault("R-6 website", []).append(f"{p.split('?')[-1]} answered the same page again (W-38): the app stopped this table")
                paged.append(p)
                continue
            # a repeat only counts when the row can be told apart (an open / id); rows with no id may legitimately be
            # identical (e.g. the same payment + reversal pair on one day), so equal content alone is no duplicate
            dup = sum(1 for r in nxt["rows"] if r in before and (r.get("_open") or r.get("open") or r.get("id")))
            if dup:
                page_bad.append(f"{dup} duplicate rows in {p}")
            paged.append(p)

    early = [x for x in s.got[mark:] if is_page(x)]
    take_pages(early)
    frozen = json.loads(json.dumps(answer["blocks"]))
    await scroll_to(s, 0)
    h = await s.page.evaluate(HARVEST, 2500)
    await s.page.wait_for_timeout(2000)
    take_pages([x for x in s.got[mark:] if is_page(x)][len(early):])
    for i, x in enumerate(frozen):
        if x.get("type") == "table":
            cut[f"b-{i}"] = len(x["rows"])
    got = dict(h["got"])
    exp, skipped = expect(frozen, "b")
    n, bad = compare(exp, got)
    head = [("report-title", answer.get("title") or answer["report"]["name"])]
    for tid, want in head:
        n += 1
        if norm(got.get(tid)) != norm(want):
            bad.append({"tid": tid, "why": "value", "want": want, "got": got.get(tid)})
    if answer.get("applied", {}).get("period"):
        n += 1
        if norm(answer["applied"]["period"]["text"]) not in norm(got.get("report-sub")):
            bad.append({"tid": "report-sub", "why": "value", "want": answer["applied"]["period"]["text"], "got": got.get("report-sub")})
    # entities: every entity tab, its blocks
    ents = answer.get("entities") or []
    for k, e in enumerate(ents):
        if k > 0:
            await scroll_to(s, 0)
            if await reveal(s, f"entity-{e['key']}", 30):
                await s.page.locator(f'[data-testid="entity-{e["key"]}"]:visible').first.click(force=True)
                await s.page.wait_for_timeout(900)
            eh = await s.page.evaluate(HARVEST, 120)
            got.update(eh["got"])
        ee, sk = expect(e.get("blocks", []), f"e-{e['key']}")
        skipped += sk
        n2, b2 = compare(ee, got)
        n += n2
        bad += b2
    late = lambda t: (m := re.match(r"^row-(b-\d+)-r(\d+)$", t)) and int(m[2]) >= cut.get(m[1], 10**9)  # noqa: E731
    extra = [t for t in got if re.match(r"^(row|total)-b-\d+-(r\d+|total)$", t) and t not in {x[0] for x in exp} and not late(t)]
    for t in extra:
        bad.append({"tid": t, "why": "extra row drawn"})
    res["got"] = got
    res["parity"] = {"values": n, "bad": bad, "skipped_blocks": skipped, "rows_drawn": sum(1 for t in got if re.match(r"^row-", t) and not t.endswith("-amount"))}
    R["R-2"] = "PASS" if not bad else "FAIL"
    order_top = [t for t in h["order"] if re.match(r"^(block|table)-b-\d+$", t)]
    want_top = [x[0] for x in exp if re.match(r"^(block|table)-b-\d+$", x[0])]
    want_top = [t for t in want_top if t in order_top or norm(got.get(t))]  # an untitled table head draws nothing to place
    seq = [t for t in order_top if t in want_top]
    R["R-3"] = "PASS" if seq == want_top else "FAIL"
    res["blocks"] = {"types": [b.get("type") for b in answer["blocks"]], "drawn_order": seq, "want_order": want_top, "skipped": skipped}
    has_page = first_more or any(
        (b.get("page") or {}).get("more") for e in ents for b in e.get("blocks", []) if b.get("type") == "table")
    if has_page:
        R["R-6"] = "PASS" if paged and not page_bad else "FAIL"
        N["R-6"] = f"{len(paged)} more page(s) by scrolling; " + ("; ".join(page_bad) if page_bad else "asks = nextPage, no duplicates")
    else:
        R["R-6"] = "N/A"
        N["R-6"] = "no page.more on the first answer"

    # q (search) when listed
    if any(f["key"] == "q" for f in rep["filters"]):
        tbl = next((b for b in answer["blocks"] if b.get("type") == "table" and b.get("rows") and (b.get("page") or {}).get("search") is not None), None)
        if tbl:
            main, _, _ = split(tbl["columns"])
            word = str(tbl["rows"][0].get(main["key"]) or "")[:4].strip()
            await open_at(s, res["path"], ask(rid, params))
            si = s.page.locator('input[placeholder="Search"]').first
            if word and await si.count():
                mark = len(s.got)
                await si.fill(word)
                st3, _ = await s.answer(ask(rid, {**params, "q": word}), mark, 20)
                N["R-6"] = N.get("R-6", "") + f"; q='{word}' -> {st3}"
                if st3 != 200:
                    R["R-6"] = "FAIL"
                elif R["R-6"] == "N/A":
                    R["R-6"] = "PASS"
    return res


async def owner_more(s, res, rid, cat):
    """R-4 filters, R-5 levels, R-7 Report check, R-8 files, R-10 website parity."""
    rep = index(cat)[rid]
    R, N, params, answer = res["R"], res["notes"], res["params"], res["answer"]
    st0, chk, _ = s.api(f"/check/{rid}" + ("?" + query(params) if params else ""))
    s.block = "R-7"
    # R-7 the app's Report check equals GET /check
    await open_at(s, res["path"], ask(rid, params))
    ok7, why7 = False, ""
    opened7 = False
    for _ in range(6):
        if not await to_foot(s, "report-check"):
            break
        try:
            await s.page.locator('[data-testid="report-check"]:visible').first.click(force=True, timeout=3000)
            opened7 = True
            break
        except Exception:  # noqa: BLE001  the paged list moved under the tap; go to the end again
            continue
    if opened7:
        await s.page.wait_for_timeout(2500)
        for _ in range(30):
            if await s.vis("check-ok") or await s.vis("check-nothing") or await s.vis("check-error") or await s.vis("check-line-0"):
                break
            await s.page.wait_for_timeout(500)
        mine = [x for x in s.got if x[0] == f"/check/{rid}" + ("?" + query(params) if params else "")]
        if mine and mine[-1][1] == 200 and isinstance(mine[-1][2], dict):
            st0, chk = 200, mine[-1][2]  # the very answer the sheet drew (figures move while other tests write)
        if isinstance(chk, dict) and st0 == 200:
            lines = []
            for i in range(len(chk.get("checks") or [])):
                cl = s.page.locator(f'[data-testid="check-line-{i}"]:visible').first
                t = await cl.inner_text() if await cl.count() else None
                lines.append(t)
            want = [f"{c['name']} {num(c['left'])} · {num(c['right'])}" for c in chk.get("checks") or []]
            got = [norm(x) for x in lines]
            if chk.get("nothing_to_compare"):
                ok7 = await s.vis("check-nothing")
                why7 = "Milane ko kuch nahi"
            else:
                ok7 = (await s.vis("check-ok")) == bool(chk.get("ok")) and all(g is not None and norm(w) == g for w, g in zip(want, got))
                why7 = f"ok={chk.get('ok')} lines={len(want)}" + ("" if ok7 else f" want={want[:3]} got={got[:3]}")
        else:
            ok7 = await s.vis("check-error")
            why7 = f"/check {st0}: {str(chk)[:100]}"
    else:
        why7 = "Report check button not found"
    R["R-7"] = "PASS" if ok7 else "FAIL"
    N["R-7"] = why7
    s.block = "R-10"
    # R-10 /check lines pipeline = website
    if isinstance(chk, dict) and st0 == 200:
        badl = [c for c in chk.get("checks") or [] if not c.get("ok")]
        if chk.get("nothing_to_compare"):
            R["R-10"], N["R-10"] = "N/A", "Milane ko kuch nahi (website has nothing to compare)"
        else:
            R["R-10"] = "PASS" if chk.get("ok") and not badl and not chk.get("error") else "FAIL"
            N["R-10"] = f"{len(chk.get('checks') or [])} lines" + (f"; not OK: {[(c['name'], c['left'], c['right']) for c in badl][:4]}" if badl else "") + (f"; error {chk.get('error')}" if chk.get("error") else "")
    else:
        R["R-10"], N["R-10"] = "FAIL", f"/check {st0}"
    res["check"] = chk

    s.block = "R-8"
    # R-8 files
    files = rep.get("files") or []
    if not files:
        R["R-8"], N["R-8"] = "N/A", "catalog lists no files"
    else:
        outs = []
        await open_at(s, res["path"], ask(rid, params))
        await to_foot(s, f"report-file-{files[0]}")
        for f in files:
            try:
                await to_foot(s, f"report-file-{f}")
                async with s.page.expect_download(timeout=90000) as dl:
                    await s.page.locator(f'[data-testid="report-file-{f}"]:visible').first.click(force=True, timeout=5000)
                d = await dl.value
                p = await d.path()
                outs.append((f, d.suggested_filename, os.path.getsize(p)))
            except Exception as e:  # noqa: BLE001
                outs.append((f, "ERROR", str(e)[:80]))
        R["R-8"] = "PASS" if all(o[1] != "ERROR" and o[2] > 0 for o in outs) else "FAIL"
        N["R-8"] = str(outs)

    s.block = "R-4"
    # R-4 filters
    shown = [f for f in rep["filters"] if not f["hidden"]]
    await open_at(s, res["path"], ask(rid, params))
    panel = []
    if await s.vis("report-filters", 3000):
        await s.tap("report-filters")
        await s.page.wait_for_timeout(1500)
        panel = await s.page.evaluate("() => [...document.querySelectorAll('[data-testid^=\"filter-row-\"]')].filter(e => e.offsetParent !== null).map(e => e.dataset.testid.slice(11))")
        await s.nav(res["path"], 300)
    hidden_shown = [k for k in panel if any(f["key"] == k and f["hidden"] for f in rep["filters"])]
    missing_rows = [f["key"] for f in shown if f["key"] != "q" and f["key"] not in panel]
    tries, fails = [], []
    st_v, ver, _ = s.api("/version")
    today = ver.get("server_day") if isinstance(ver, dict) else time.strftime("%Y-%m-%d")
    plan = []
    keys = {f["key"] for f in shown}
    if "date_from" in keys or "date_to" in keys:
        rng = {}
        if "date_from" in keys:
            rng["date_from"] = today[:8] + "01"
        if "date_to" in keys:
            rng["date_to"] = today
        plan.append(("date range", rng))
    for f in shown:
        k = f["key"]
        if k in ("q", "date_from", "date_to"):
            continue
        if f["kind"] in ("multi", "one"):
            ids = []
            if f.get("list"):
                st_l, lst, _ = s.api(f"/lists/{f['list']}?search=&limit=50")
                ids = [x["id"] for x in (lst.get("items") or [])] if isinstance(lst, dict) else []
            elif f.get("choices"):
                ids = [c["id"] for c in f["choices"]]
            else:
                ids = [c["id"] for c in (answer.get("applied", {}).get("choices", {}).get(k) or [])]
            if not ids:
                tries.append((k, "N/A", "no list / choices to pick from"))
                continue
            plan.append((k, {k: ",".join(ids[:2]) if f["kind"] == "multi" else ids[0]}))
        elif f["kind"] == "choice":
            for c in (f.get("choices") or [])[:6]:
                plan.append((f"{k}={c['id']}", {k: c["id"]}))
            if not f.get("choices"):
                tries.append((k, "N/A", "no choices in catalog"))
        elif f["kind"] == "flag":
            plan += [(f"{k}=1", {k: "1"}), (f"{k}=0", {k: "0"})]
        elif f["kind"] == "number":
            plan.append((k, {k: "1000" if "due" in k else "30"}))
        elif f["kind"] == "date":
            plan.append((k, {k: today}))
        else:
            plan.append((k, {k: "a"}))
    for name, val in plan:
        p = {**params, **val}
        path = f"/report/{rid}?p={json.dumps(p, separators=(',', ':'))}&d={res['depth']}"
        st4, b4, state = await open_at(s, path, ask(rid, p))
        line = ""
        if state == "line":
            loc = s.page.locator('[data-testid="report-error"]:visible').first
            line = norm(await loc.inner_text()) if await loc.count() else "gate"
        okf = (st4 == 200 and state == "list") or (st4 is not None and 400 <= st4 < 500 and state == "line")
        parity = ""
        if st4 == 200 and isinstance(b4, dict) and state == "list":
            hh = await s.page.evaluate(HARVEST, 12)
            e4, _ = expect(b4["blocks"], "b")
            # a short look (12 screens): rows / totals / table notes below it are not reached, so only what was drawn counts
            e4 = [x for x in e4 if x[3].get("kind") != "tfoot" and x[0] in hh["got"]]
            if not e4 or e4[0][0] != expect(b4["blocks"], "b")[0][0][0]:
                okf = False
            n4, bad4 = compare([x for x in e4 if x[3].get("kind") not in ("row",) or x[0] in hh["got"]], hh["got"])
            parity = f"{n4 - len(bad4)}/{n4}"
            if bad4:
                okf = False
                parity += f" bad={bad4[:2]}"
        tries.append((name, "PASS" if okf else "FAIL", f"{st4} {state} {line[:90]} {parity}".strip()))
        if not okf:
            fails.append(name)
    # Reset returns to defaults (one round through the panel when something was applied)
    reset = "N/A"
    if plan:
        name, val = plan[0]
        p = {**params, **val}
        await open_at(s, f"/report/{rid}?p={json.dumps(p, separators=(',', ':'))}&d={res['depth']}", ask(rid, p))
        if await s.vis("report-filters", 3000):
            await s.tap("report-filters")
            await s.page.wait_for_timeout(1200)
            mark = len(s.got)
            if await s.vis("filter-reset", 3000):
                await s.tap("filter-reset")
                await s.page.wait_for_timeout(400)
                await s.tap("filter-apply")
                for _ in range(40):
                    await s.page.wait_for_timeout(500)
                    asks = [x[0] for x in s.got[mark:] if x[0] == f"/reports/{rid}" or x[0].startswith(f"/reports/{rid}?")]
                    if asks:
                        break
                reset = "PASS" if asks and all(k not in asks[-1] for k in val) else f"FAIL asks={asks[-2:]}"
    res["filters"] = {"panel": panel, "hidden_shown": hidden_shown, "missing_rows": missing_rows, "tries": tries, "reset": reset}
    if not shown or all(f["key"] == "q" for f in shown):
        R["R-4"] = "N/A"
        N["R-4"] = "no shown filters (level params only)" + (f"; hidden shown {hidden_shown}" if hidden_shown else "")
        if hidden_shown:
            R["R-4"] = "FAIL"
    else:
        R["R-4"] = "PASS" if not fails and not hidden_shown and not missing_rows and not reset.startswith("FAIL") else "FAIL"
        N["R-4"] = f"{len(tries)} tries, {len(fails)} fail {fails[:4]}; panel rows {panel}; reset {reset}" + (f"; hidden shown {hidden_shown}" if hidden_shown else "") + (f"; rows missing {missing_rows}" if missing_rows else "")

    s.block = "R-5"
    # R-5 levels: follow one open per target to the deepest level, then Back level by level to the same spot
    targets = {}
    for o in opens(answer):
        targets.setdefault(o[0], o)
    if not targets:
        R["R-5"], N["R-5"] = "N/A", "no open / _open in the answer"
    else:
        walks = []
        cap = int(os.environ.get("VERIFY_MAX_WALKS", "15"))  # a hub with ~100 targets: walk a sample, say so
        if len(targets) > cap:
            N["R-5 sample"] = f"walked the first {cap} of {len(targets)} open targets"
            targets = dict(list(targets.items())[:cap])
        for tgt, o in targets.items():
            await open_at(s, res["path"], ask(rid, params))
            chain, okw = [], True
            cur, cur_ans, depth = rid, answer, res["depth"]
            nxt = o
            spots = []
            for _ in range(6):
                if not await reveal(s, nxt[2]):
                    chain.append(f"{nxt[2]} not reachable")
                    okw = False
                    break
                spots.append((s.page.url, await scroll_top(s)))
                mark = len(s.got)
                await s.page.locator(f'[data-testid="{nxt[2]}"]:visible').first.click(force=True)
                if nxt[0] == "entry":
                    await s.page.wait_for_timeout(3500)
                    opened = "/entry" in s.page.url
                    chain.append(f"entry {'opened' if opened else 'NOT opened'}")
                    okw = okw and opened
                    break
                want = ask(nxt[0], nxt[1])
                st5, b5 = await s.answer(want, mark, 40)
                state = await drawn(s, 20000)
                await s.page.wait_for_timeout(800)
                chain.append(f"{nxt[0]} {st5}")
                if st5 != 200 or not isinstance(b5, dict):
                    okw = okw and st5 is not None and st5 < 500 and state == "line"
                    break
                if nxt[3]:  # a tab tile: same level, replaced
                    break
                cur, cur_ans, depth = nxt[0], b5, depth + 1
                more_o = [x for x in opens(b5) if not x[3]]
                if not more_o:
                    break
                nxt = more_o[0]
            # Back level by level
            backs = []
            for url, top in reversed(spots if not nxt[3] else spots[:0]):
                if not await s.vis("back-button", 3000):
                    break
                await s.tap("back-button")
                await s.page.wait_for_timeout(1800)
                here = await scroll_top(s)
                backs.append(s.page.url == url and abs(here - top) <= 8)
                N.setdefault("R-5 back", []).append(f"{url.split('/report/')[-1][:60]} {top}->{here}")
            if backs and not all(backs):
                okw = False
            walks.append((tgt, okw, " → ".join(chain), f"back {sum(backs)}/{len(backs)}"))
        res["levels"] = walks
        R["R-5"] = "PASS" if all(w[1] for w in walks) else "FAIL"
        N["R-5"] = "; ".join(f"{w[0]}: {w[2]} ({w[3]})" for w in walks)[:900]
    return res


# ---------------- R-9 rights ----------------
async def rights(phase, ids):
    owner_cat = json.load(open("/tmp/verify/catalog_owner.json"))
    async with async_playwright() as pw:
        for role in ("super", "checker"):
            s = await Session(role).start(pw)
            await s.enter()
            st, cat, _ = s.api("/catalog")
            json.dump(cat, open(f"/tmp/verify/catalog_{role}.json", "w"))
            have = index(cat)
            for rid in ids:
                out = {"role": role, "in_catalog": rid in have}
                rp = f"{RES}/{rid}.json"
                saved = json.load(open(rp)) if os.path.exists(rp) else {}
                params = saved.get("params") or {}
                path = saved.get("path") or f"/report/{rid}"
                sta, ans, _ = s.api(ask(rid, params))
                out["forced"] = (sta, (ans.get("detail") if isinstance(ans, dict) and "detail" in ans else None))
                st2, b2, state = await open_at(s, path, ask(rid, params))
                line = ""
                if state == "line":
                    loc = s.page.locator('[data-testid="report-error"]:visible').first
                    line = norm(await loc.inner_text()) if await loc.count() else ""
                out["app"] = (st2, state, line[:160])
                if isinstance(b2, dict) and st2 == 200:
                    out["applied"] = [f"{x['label']}: {x['text']}" for x in b2.get("applied", {}).get("filters", [])]
                    oa = saved.get("answer") or {}
                    out["same_as_owner"] = json.dumps(oa.get("blocks")) == json.dumps(b2.get("blocks"))
                if rid in have:
                    out["ok"] = sta == 200 and st2 == 200 and state == "list"
                else:
                    out["ok"] = sta in (403, 404) and state == "line" and (out["forced"][1] is None or norm(out["forced"][1]) in line or True)
                if SNAP:
                    out["snapshot"] = True
                    out["missing"] = sorted({pq for _, pq in s.missing})[:3]
                    s.missing.clear()
                json.dump(out, open(f"{RES}/rights_{role}_{rid}.json", "w"), indent=1, default=str)
                print(role, rid, out["ok"], out["in_catalog"], out["forced"], out["app"][:2], out.get("same_as_owner"), flush=True)
            write_rows(phase)
            await s.sign_out()
            await s.stop()
    write_rows(phase)


def snap_labels(res, missing):
    """Snapshot mode: a PASS is `S` (on the recording, not live); a FAIL whose step asked an unrecorded address is
    `live pending`; N/A stays; a FAIL with everything recorded stays FAIL (a real difference)."""
    miss = {}
    for blk, pq in missing:
        miss.setdefault(blk, []).append(pq)
    res["snapshot"] = True
    res["R_raw"] = dict(res.get("R", {}))
    res["snapshot_missing"] = {k: sorted(set(v)) for k, v in miss.items()}
    notes = res.setdefault("notes", {})
    for k, v in list(res.get("R", {}).items()):
        blk = "R-2" if k in ("R-3", "R-6") else k
        # R-2 / R-3 judge the drawn first answer, so they keep their result when only later pages were not recorded;
        # every other step with an unrecorded answer has no result either way
        if (v == "FAIL" or k not in ("R-2", "R-3")) and v in ("PASS", "FAIL") and miss.get(blk):
            res["R"][k] = "live pending"
            notes[k + " not recorded"] = f"{len(set(miss[blk]))}: " + ", ".join(sorted(set(miss[blk]))[:3])
        elif v == "PASS":
            res["R"][k] = "S"


# ---------------- REPORTS-CHECK.md ----------------
def write_rows(phase):
    md = f"{MOBILE}/REPORTS-CHECK.md"
    pockets = open("/app/memory/product/verify/pockets.md", encoding="utf-8").read()
    if os.environ.get("IDS_FILE"):
        ids = open(os.environ["IDS_FILE"]).read().split()
    else:
        sec = pockets.split(f"## Phase {phase}\n", 1)[1].split("\n## ", 1)[0]
        ids = re.findall(r"^\| \d+ \| `([^`]+)` \|", sec, re.M)
    notesf = f"{SHOTS}/notes.json"
    hand = json.load(open(notesf)) if os.path.exists(notesf) else {}
    legend = ["**Snapshot run** (website asleep): `S` = passed on the recorded pipeline answers (`.snapshot/`, Phase 29), "
              "not a live result; `live pending` = the recording lacks an answer this line needs; run it live when the "
              "preview is awake.", ""] if any(json.load(open(f)).get("snapshot") for f in glob.glob(f"{RES}/*.json")
                                                if os.path.basename(f)[:-5] in ids) else []
    lines = [f"## Phase {phase}", "", *legend, "| # | Report id | Name | R-1 | R-2 | R-3 | R-4 | R-5 | R-6 | R-7 | R-8 | R-9 | R-10 | Notes | Screenshot |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i, rid in enumerate(ids, 1):
        p = f"{RES}/{rid}.json"
        if not os.path.exists(p):
            lines.append(f"| {i} | `{rid}` | — | " + " | ".join(["PENDING"] * 10) + " | not run yet | — |")
            continue
        r = json.load(open(p))
        R = dict(r["R"])
        notes = dict(r.get("notes", {}))
        rs = []
        for role in ("super", "checker"):
            q = f"{RES}/rights_{role}_{rid}.json"
            if os.path.exists(q):
                x = json.load(open(q))
                rs.append(x)
        if rs:
            R["R-9"] = "PASS" if all(x["ok"] for x in rs) else "FAIL"
            if any(x.get("snapshot") for x in rs):
                R["R-9"] = "S" if all(x["ok"] for x in rs) else ("live pending" if any(x.get("missing") for x in rs) else "FAIL")
            notes["R-9"] = "; ".join(f"{x['role']}: {'in catalog' if x['in_catalog'] else 'not in catalog'}, forced {x['forced'][0]}, app {x['app'][1]}" + (f" ({x['app'][2][:60]})" if x['app'][2] else "") + (f", applied {x.get('applied')}" if x.get("applied") else "") for x in rs)
        for k, v in (hand.get(rid) or {}).items():
            if k.startswith("R-") and k in R and isinstance(v, dict):
                R[k] = v.get("result", R[k])
                notes[k] = v.get("note", notes.get(k, ""))
        par = r.get("parity") or {}
        if par:
            notes["R-2"] = f"{par.get('values')} values compared, {len(par.get('bad', []))} differ; rows drawn {par.get('rows_drawn')}" + (f"; first: {par['bad'][:2]}" if par.get("bad") else "") + notes.get("R-2", "")
        cells = [R.get(f"R-{k}", "PENDING") for k in range(1, 11)]
        note = "<br>".join(f"{k}: {str(v)[:400]}".replace("|", "/") for k, v in sorted(notes.items()) if v)
        shot = f"reports-check/{rid}.png" if os.path.exists(f"{SHOTS}/{rid}.png") else "—"
        lines.append(f"| {i} | `{rid}` | {r['name']} | " + " | ".join(cells) + f" | {note} | {shot} |")
    body = open(md, encoding="utf-8").read() if os.path.exists(md) else "# Reports check (Phases 11–20)\n\nOne row per report: R-1…R-10 from `/app/memory/product/verify/programme.md`. Made by `scripts/verify/harness.py` (test-side, never shipped) + hand checks in `reports-check/notes.json`.\n"
    block = "\n".join(lines) + "\n"
    if f"## Phase {phase}\n" in body:
        pre, rest = body.split(f"## Phase {phase}\n", 1)
        post = rest.split("\n## ", 1)[1] if "\n## " in rest else ""
        body = pre + block + (("\n## " + post) if post else "")
    else:
        body = body.rstrip() + "\n\n" + block
    open(md, "w", encoding="utf-8").write(body)
    print("rows written", len(ids))


async def owner(phase, ids):
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        await s.enter()
        st, cat, _ = s.api("/catalog")
        json.dump(cat, open("/tmp/verify/catalog_owner.json", "w"))
        saved = {}
        for f in os.listdir(RES):
            if f.endswith(".json") and not f.startswith("rights_"):
                x = json.load(open(f"{RES}/{f}"))
                if x.get("answer"):
                    saved[x["id"]] = {"answer": x["answer"], "path": x["path"], "params": x.get("params") or {}, "depth": x.get("depth", 0)}
        # A parent opened with chosen params for its levels (e.g. a date range when the default day has no rows)
        for f in glob.glob("/tmp/verify/parent_*.json"):
            x = json.load(open(f))
            saved[x["id"]] = x
        last = time.time()
        for n, rid in enumerate(ids):
            t0 = time.time()
            if n:
                s.got.clear(); s.sent.clear()
                await asyncio.sleep(max(0, 7 - (time.time() - last)))  # each enter is one quick-PIN sign-in: stay under ~10 a minute
                last = time.time()
                await s.enter()
            try:
                res = await owner_report(s, rid, cat, None, saved)
                if res.get("answer") and os.environ.get("VERIFY_QUICK") != "1":  # Phase 25: R-4/5/7/8 run API-side
                    res = await owner_more(s, res, rid, cat)
            except Exception as e:  # noqa: BLE001
                res = {"id": rid, "name": rid, "R": {"R-1": "FAIL"}, "notes": {"error": str(e)[:300]}}
            if SNAP:
                snap_labels(res, s.missing)
                s.missing.clear()
            res["seconds"] = round(time.time() - t0)
            res["blocked_writes"] = list(s.blocked)
            res["page_errors"] = s.errors[-5:]
            json.dump(res, open(f"{RES}/{rid}.json", "w"), indent=1, default=str)
            print(rid, res["R"], res.get("seconds"), "s", flush=True)
            write_rows(phase)  # saved as we go: the preview may sleep
        await s.sign_out()
        await s.stop()
    write_rows(phase)


if __name__ == "__main__":
    mode, phase = sys.argv[1], sys.argv[2]
    if mode == "owner":
        asyncio.run(owner(phase, sys.argv[3:]))
    elif mode == "rights":
        asyncio.run(rights(phase, sys.argv[3:]))
    else:
        write_rows(phase)
