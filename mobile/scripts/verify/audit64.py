"""Phase 64 audit (test-side, read-only): every live-catalogue main report, every दिखाओ view and the first drill level of
each, as ST7301 Owner, 390x844, light + dark. Per screen: block types, cards (from the website answer, with/without `open`),
and what the app draws above the fold (cards, text lines and figures per card, distinct colours). Writes nothing on the
website: every non-GET is blocked by core.Session (sign-in is the app's own website sign-in).
usage: python3 scripts/verify/audit64.py [limit]   → /tmp/p64/audit.jsonl (resumable), shots in reports-check/audit64/
"""
import asyncio
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(__file__))
from core import Session  # noqa: E402
from harness import opens  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

SHARD = [int(x) for x in os.environ.get("SHARD", "0/1").split("/")]
TAG = os.environ.get("TAG", "p64")  # Phase 65: TAG=p65b (snapshot baseline) / p65 (after); pictures in reports-check/<DIR>
OUT = f"/tmp/{TAG}/audit-{SHARD[0]}.jsonl"
SHOTS = os.path.join(os.path.dirname(__file__), "..", "..", "reports-check", os.environ.get("DIR", "audit64"))
FOLD = 844 - 96  # the tab bar covers the bottom ~96 px
MEASURE = "\n".join(x for x in open(os.path.join(os.path.dirname(__file__), "audit64.js")).read().splitlines() if not x.startswith("//")).strip().rstrip(";")


def cards_of(answer):
    """The website's cards: tiles, headlines, facts and table rows, each with its testID, label and whether it has an open."""
    out, types = [], Counter()

    def walk(blocks, prefix):
        for i, b in enumerate(blocks):
            bid, t = f"{prefix}-{i}", b.get("type")
            types[t] += 1
            if t == "tiles":
                for j, it in enumerate(b.get("items") or []):
                    has = bool((it.get("open") and not it.get("lock")) or b.get("open"))
                    out.append({"tid": f"block-{bid}-tile-{j}", "kind": "tile", "label": it.get("label"), "open": has, "block": b.get("title")})
            elif t in ("headline", "facts"):
                out.append({"tid": f"block-{bid}", "kind": t, "label": b.get("label") or b.get("title") or t, "open": False, "block": None})
            elif t == "table":
                for r, row in enumerate(b.get("rows") or []):
                    o = row.get("_open") or {}
                    out.append({"tid": f"row-{bid}-r{r}", "kind": "row", "label": b.get("title") or b.get("name") or "table", "open": bool("report" in o or "entry" in o), "page_only": bool(o) and not ("report" in o or "entry" in o), "block": b.get("title")})

    walk(answer.get("blocks") or [], "b")
    for e in answer.get("entities") or []:
        types["entity"] += 1
        walk(e.get("blocks") or [], f"e-{e['key']}")
    return out, dict(types)


def done_keys():
    import glob
    return {json.loads(x)["key"] for f in glob.glob(f"/tmp/{TAG}/audit*.jsonl") for x in open(f) if x.strip()}


async def report_answer(s, rid, since, t=45.0):
    """The app's own GET /reports/<rid> answer that arrived after request index `since` (busy answers are waited out)."""
    end = asyncio.get_event_loop().time() + t
    while asyncio.get_event_loop().time() < end:
        for p, st, body in reversed(s.got[since:]):
            if p.split("?")[0] == f"/reports/{rid}" and st not in (423, 429, 503):
                return st, body
        await asyncio.sleep(0.25)
    return None, None


async def capture(s, key, kind, rid, base, st, body):
    """Measure what is drawn, then take the light and the dark picture of the same screen."""
    await s.page.wait_for_timeout(1500)
    cards, types = cards_of(body or {}) if st == 200 else ([], {})
    seen = await s.page.evaluate(MEASURE, {"tids": [c["tid"] for c in cards], "fold": FOLD})
    name = key.replace("/", "_").replace(":", "__")
    for theme in ("light", "dark"):
        await s.page.emulate_media(color_scheme=theme)
        await s.page.wait_for_timeout(500)
        await s.page.screenshot(path=f"{SHOTS}/{theme}/{name}.jpg", quality=60, type="jpeg")
    await s.page.emulate_media(color_scheme="light")
    row = {"key": key, "kind": kind, "report": rid, "base": base, "status": st, "types": types, "cards": cards, "seen": seen,
           "shot": name, "name": ((body or {}).get("report") or {}).get("name")}
    with open(OUT, "a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return body


async def first_drill(s, rid, body):
    """Tap the first card the website gave an open (report or entry) and capture where it lands."""
    o = [x for x in opens(body or {})]
    if not o:
        return
    target, _, tid, _ = o[0]
    since = len(s.got)
    try:
        el = s.page.locator(f'[data-testid="{tid}"]:visible').first
        await el.scroll_into_view_if_needed(timeout=8000)
        await el.click(timeout=8000)
    except Exception as e:  # noqa: BLE001
        with open(OUT, "a") as f:
            f.write(json.dumps({"key": f"drill:{rid}", "kind": "drill", "report": target, "base": rid, "status": None, "error": f"tap {tid}: {str(e)[:120]}"}) + "\n")
        return
    if target == "entry":
        await s.page.wait_for_timeout(3000)
        return await capture(s, f"drill:{rid}", "drill-entry", "entry", rid, None, None)
    st, b = await report_answer(s, target, since)
    await capture(s, f"drill:{rid}", "drill", target, rid, st, b)


async def one(s, kind, rid, base, done):
    if f"{kind}:{rid}" not in done:
        since = len(s.got)
        if kind == "main":
            await s.nav("/all-reports", 300)
            await s.nav(f"/report/{rid}", 500)
        else:
            await s.nav("/all-reports", 300)
            await s.nav(f"/report/{base}", 500)
            await report_answer(s, base, since)
            await s.page.wait_for_timeout(800)
            since = len(s.got)
            await s.tap(f"dikhao-chip-{rid}", 15000)
        st, body = await report_answer(s, rid, since)
        body = await capture(s, f"{kind}:{rid}", kind, rid, base, st, body)
    else:
        body = None
    if f"drill:{rid}" not in done and kind == "main":
        if body is None:
            _, body, _ = s.api(f"/reports/{rid}")
            await s.nav("/all-reports", 300)
            await s.nav(f"/report/{rid}", 2500)
        await first_drill(s, rid, body)


def fill(s, cat, rid):
    """Phase 64: a report that needs a choice first is opened with the first item of each required list (the app's own
    `?p=` open), so its cards can be audited; the plain first screen is the filter prompt (kept in the first row)."""
    reps = {x["id"]: x for g in cat["groups"] for r in g["reports"] for x in [r, *(r.get("dikhao") or [])]}
    rep, params = reps[rid], {}
    for f in rep.get("filters") or []:
        if f.get("list") and (f.get("required") or f["key"] == (rep.get("either") or [None])[-1]):
            _, lst, _ = s.api(f"/lists/{f['list']}?search=&limit=50")
            items = (lst or {}).get("items") or []
            if items:
                params[f["key"]] = items[0]["id"]
    return params


async def refill(s, cat, todo):
    from urllib.parse import quote
    for kind, rid, base in todo:
        params = fill(s, cat, rid)
        since = len(s.got)
        await s.nav("/all-reports", 300)
        await s.nav(f"/report/{rid}?p={quote(json.dumps(params))}", 500)
        st, body = await report_answer(s, rid, since)
        body = await capture(s, f"{kind}:{rid}", kind, rid, base, st, body)
        if kind == "main" and st == 200:
            await first_drill(s, rid, body)
        print("FILLED", kind, rid, params, st, flush=True)


def plan(cat):
    main = [r for g in cat["groups"] for r in g["reports"] if not r.get("level_of") and r.get("available", True)]
    views = [(v["id"], r["id"]) for r in main for v in (r.get("dikhao") or []) if v["id"] != r["id"]]
    return [("main", r["id"], None) for r in main] + [("view", v, b) for v, b in views]


async def main():
    os.makedirs(f"/tmp/{TAG}", exist_ok=True)
    for t in ("light", "dark"):
        os.makedirs(f"{SHOTS}/{t}", exist_ok=True)
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 10**6
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        await s.enter()
        _, cat, _ = s.api("/catalog")
        json.dump(cat, open(f"/tmp/{TAG}/catalog.json", "w"), ensure_ascii=False)
        todo, done = [t for i, t in enumerate(plan(cat)) if i % SHARD[1] == SHARD[0]], done_keys()
        if os.environ.get("FILL"):
            await refill(s, cat, [t for t in plan(cat) if f"{t[0]}:{t[1]}" in os.environ["FILL"].split(",")])
            todo = []
        print("PLAN", len(todo), "done", len(done), flush=True)
        for kind, rid, base in todo[:limit]:
            try:
                await one(s, kind, rid, base, done)
            except Exception as e:  # noqa: BLE001
                print("ERR", kind, rid, str(e)[:200], flush=True)
            print("OK", kind, rid, flush=True)
        print("WRITES", [x for x in s.sent if x[0] not in ("GET", "OPTIONS")], "BLOCKED", s.blocked, flush=True)
        await s.stop()


asyncio.run(main())
