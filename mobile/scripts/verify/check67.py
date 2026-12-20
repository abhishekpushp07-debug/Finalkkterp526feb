"""Phase 67 (test-side, snapshot answers, read-only): tables & long lists.
Q-1003 / JRN-1004 alignment: on 20+ registers, in cards and in Table view, the decimal point (or, without one, the right edge) of
  every drawn figure in a column is at one x (spread ≤ 1 px), totals included.
Q-1002 Table view values: every drawn grid cell equals the website value as the app formats it (blank when not sent).
JRN-1001: Table view toggle keeps the top line (±1 line) both ways; the first column stays put while the rest slides.
REQ-1001/1002/1003/1004/1006/1009: sticky column names + pinned date group (Bank Book); the website total in the quieter style;
  lines are panel parts (no box per line); figures keep the ink colour (the website sends no column tone); empty tables say the
  website words or "Is filter me kuch nahi" with the active chips. No writes.
usage: VERIFY_SNAPSHOT=1 python3 scripts/verify/check67.py  → /tmp/check67.json
"""
import asyncio
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from anatomy65 import cell  # noqa: E402
from core import Session  # noqa: E402
from harness import SCROLLER, norm, reveal  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

BANK = {"bank": "655a7ef4-1c96-4f8e-9ea6-37d462d5d757"}
REGS = ["register.bills", "register.payments", "register.challans", "register.govt-receipts", "register.other-income", "register.site-transfers",
        "register.salary", "register.labour", "register.fee", "register.kiraya", "register.trip", "register.other-expenses", "register.roznamcha",
        "register.p2-deals", "register.fd-bg", "register.inventory-transactions", "register.salary-payments", "register.loans", "pc.register",
        "tds-register", "cash-day-book", "bank-book"]
RES, OUT = [], {"align": [], "grid": {}}

# x of the decimal point (else the right edge) of each visible figure, by table and column
XS = """(re) => { const out = {}; const rx = new RegExp(re);
  for (const e of document.querySelectorAll('[data-testid]')) { const m = rx.exec(e.dataset.testid); if (!m || !e.checkVisibility()) continue;
    const r0 = e.getBoundingClientRect(); if (r0.bottom < 150 || r0.top > innerHeight) continue;
    const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); let n, last = null, dot = null;
    while ((n = w.nextNode())) { if (!n.data.trim()) continue; last = n; const i = n.data.lastIndexOf('.'); if (i >= 0) dot = [n, i]; }
    if (!last) continue; const g = document.createRange();
    if (dot) { g.setStart(dot[0], dot[1]); g.setEnd(dot[0], dot[1] + 1); } else { g.setStart(last, 0); g.setEnd(last, last.data.length); }
    const b = g.getBoundingClientRect(); const k = m[1] + (dot ? ' dot' : ' edge');
    (out[k] = out[k] || []).push(dot ? b.left : b.right); }
  return out; }"""
CARD_RX = r"^(?:row|total)-(b-\d+)-(?:r\d+|total)-amount$"


def say(k, ok, note=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + k + (" — " + str(note)[:300] if note else ""), flush=True)


def spread(xs):
    return {k: round(max(v) - min(v), 2) for k, v in xs.items() if len(v) > 1}


async def open_report(s, rid, params=None):
    await s.nav("/all-reports", 300)
    n = len(s.got)
    q = "?p=" + json.dumps(params).replace(" ", "") if params else ""
    await s.nav(f"/report/{rid}{q}", 2800)
    got = [b for p, st, b in s.got[n:] if p.startswith(f"/reports/{rid}") and st == 200 and isinstance(b, dict) and b.get("blocks")]
    return got[-1] if got else None


async def scroll_by(s, dy):
    await s.page.evaluate(f"(d) => {{ const sc = ({SCROLLER})(); if (sc) sc.scrollTop += d; }}", dy)
    await s.page.wait_for_timeout(260)


def figure_cols(t):
    return [j for j, c in enumerate(t["columns"]) if c["kind"] in ("money2", "money", "count", "qty", "number", "pct") and j > 0]


async def grid_table(s, rid, bi, t):
    """Table view of table b-bi: alignment per figure column and every drawn cell against the website value."""
    tid = f"table-b-{bi}-table-view"
    loc = s.page.locator(f'[data-testid="{tid}"]:visible').first
    if not await loc.count():
        return None
    await loc.scroll_into_view_if_needed()
    await loc.click()
    await s.page.wait_for_timeout(700)
    seen, diff, mis = {}, [], {}
    for _ in range(14):
        got = await s.page.evaluate("(p) => Object.fromEntries([...document.querySelectorAll(`[data-testid^='grid-${p}-']`)].filter(e => /-(r\\d+|total)-c\\d+$/.test(e.dataset.testid)).map(e => [e.dataset.testid, e.innerText]))", f"b-{bi}")
        seen.update(got)
        xs = await s.page.evaluate(XS, rf"^grid-b-{bi}-(?:r\d+|total)-(c(?:{'|'.join(str(j) for j in figure_cols(t)) or 'x'}))$")
        for k, v in spread(xs).items():
            mis[k] = max(mis.get(k, 0), v)
        if not got or len([k for k in got if "-total-" in k]) or len(seen) >= len(t["columns"]) * (len(t["rows"]) + 1):
            break
        await scroll_by(s, 520)
    for k, v in seen.items():
        m = re.match(rf"^grid-b-{bi}-(r(\d+)|total)-c(\d+)$", k)
        if m.group(1) != "total" and int(m.group(2)) >= len(t["rows"]):
            continue  # a line of a later page (the list paged while scrolling): the card harness checks those
        row = t["total"] if m.group(1) == "total" else t["rows"][int(m.group(2))]
        c = t["columns"][int(m.group(3))]
        want = cell(row, c) if c["key"] in row else ""
        if norm(v) != norm(want):
            diff.append((k, v, want))
    await s.page.locator(f'[data-testid="{tid}"]:visible, [data-testid="report-sticky-table-view"]:visible').first.click()
    await s.page.wait_for_timeout(500)
    return {"cells": len(seen), "diff": diff[:5], "ndiff": len(diff), "mis": {k: v for k, v in mis.items() if v > 1}}


async def registers(s):
    done = 0
    for rid in REGS:
        body = await open_report(s, rid, BANK if rid == "bank-book" else None)
        if not body:
            print("skip", rid)
            continue
        xs = await s.page.evaluate(XS, CARD_RX)
        await scroll_by(s, 1400)
        for k, v in (await s.page.evaluate(XS, CARD_RX)).items():
            xs.setdefault(k + " (lower)", v)
        sp = spread(xs)
        OUT["align"].append({"report": rid, "cards": sp})
        tables = [(i, b) for i, b in enumerate(body["blocks"]) if b.get("type") == "table" and len(b.get("rows") or []) > 1]
        for bi, t in tables[:2]:
            g = await grid_table(s, rid, bi, t)
            if g is not None:
                OUT["grid"][f"{rid} b-{bi}"] = g
        if any(k.endswith("dot") or k.endswith("edge") for k in sp) or tables:
            done += 1
        bad = {k: v for k, v in sp.items() if v > 1}
        if bad:
            print("misaligned", rid, bad)
    n_mis = sum(1 for a in OUT["align"] for v in a["cards"].values() if v > 1) + sum(len(g["mis"]) for g in OUT["grid"].values())
    cols = sum(len(a["cards"]) for a in OUT["align"])
    say(f"Q-1003 alignment over {done} registers (cards {cols} figure columns, Table view {len(OUT['grid'])} tables)", done >= 20 and n_mis == 0, f"misaligned {n_mis}")
    cells = sum(g["cells"] for g in OUT["grid"].values())
    nd = sum(g["ndiff"] for g in OUT["grid"].values())
    say(f"Q-1002 Table view values: {cells} cells in {len(OUT['grid'])} tables", nd == 0 and cells > 0, [g["diff"] for g in OUT["grid"].values() if g["ndiff"]][:2])
    OUT["counts"] = {"registers": done, "card_columns": cols, "grid_tables": len(OUT["grid"]), "grid_cells": cells, "differ": nd, "misaligned": n_mis}


async def top_line(s, prefix):
    """The first line (row or grid line) whose top is below the sticky head."""
    return await s.page.evaluate("""(p) => { const h = document.querySelector('[data-testid="report-sticky-head"]'); const y0 = h ? h.getBoundingClientRect().bottom : 150;
      const r = [...document.querySelectorAll('[data-testid]')].filter(e => new RegExp('^(row|grid)-' + p + '-r\\\\d+$').test(e.dataset.testid) && e.checkVisibility())
        .map(e => [e.dataset.testid, e.getBoundingClientRect().top]).filter(x => x[1] >= y0 - 2).sort((a, b) => a[1] - b[1])[0]; return r ? r : null; }""", prefix)


async def toggle_place(s):
    body = await open_report(s, "register.salary")
    bi = next(i for i, b in enumerate(body["blocks"]) if b.get("type") == "table" and len(b["rows"]) > 50)
    for _ in range(40):
        if await s.page.locator(f'[data-testid="row-b-{bi}-r40"]:visible').count():
            break
        await scroll_by(s, 500)
    await s.page.locator(f'[data-testid="row-b-{bi}-r40"]').first.evaluate("e => e.scrollIntoView({block: 'center'})")
    await s.page.wait_for_timeout(700)
    a = await top_line(s, f"b-{bi}")
    await s.tap("report-sticky-table-view")
    await s.page.wait_for_timeout(900)
    b = await top_line(s, f"b-{bi}")
    sticky_cols = await s.page.locator('[data-testid="report-sticky-columns-c1"]').count()
    num = lambda x: int(re.search(r"r(\d+)$", x[0]).group(1)) if x else -99  # noqa: E731
    say("JRN-1001 Table view keeps the top line", b and b[0].startswith("grid-") and abs(num(a) - num(b)) <= 1, f"{a} → {b}")
    say("REQ-1001 sticky head shows the Table view column names", sticky_cols > 0)
    row = s.page.locator(f'[data-testid="grid-b-{bi}-r{num(b)}"]').first
    c0, c1 = s.page.locator(f'[data-testid="grid-b-{bi}-r{num(b)}-c0"]').first, s.page.locator(f'[data-testid="grid-b-{bi}-r{num(b)}-c1"]').first
    x0, x1 = (await c0.bounding_box())["x"], (await c1.bounding_box())["x"]
    rb = await row.bounding_box()
    await s.page.mouse.move(rb["x"] + rb["width"] - 30, rb["y"] + rb["height"] / 2)
    await s.page.mouse.down()
    await s.page.mouse.move(rb["x"] + 60, rb["y"] + rb["height"] / 2 + 2, steps=10)
    await s.page.mouse.up()
    await s.page.wait_for_timeout(500)
    y0, y1 = (await c0.bounding_box())["x"], (await c1.bounding_box())["x"]
    hx = await s.page.locator('[data-testid="report-sticky-columns-c1"]').first.bounding_box()
    say("REQ-1005 frozen first column; the rest (and the sticky head) slide together", abs(y0 - x0) < 0.5 and y1 < x1 - 50 and abs(hx["x"] - y1) < 1.5, f"c0 {x0:.0f}→{y0:.0f} c1 {x1:.0f}→{y1:.0f} head c1 {hx['x']:.0f}")
    still = s.page.url
    say("a sideways drag is not a tap", s.page.url == still and not await s.page.locator('[data-testid="facts-sheet"]').count())
    c = await top_line(s, f"b-{bi}")
    await s.tap("report-sticky-table-view")
    await s.page.wait_for_timeout(900)
    d = await top_line(s, f"b-{bi}")
    say("JRN-1001 back to cards keeps the top line", d and d[0].startswith("row-") and abs(num(c) - num(d)) <= 1, f"{c} → {d}")


async def bank_book(s):
    body = await open_report(s, "bank-book", BANK)
    bi = next(i for i, b in enumerate(body["blocks"]) if b.get("type") == "table" and b.get("title", "").startswith("Bank book"))
    t = body["blocks"][bi]
    await scroll_by(s, 1600)
    await s.page.wait_for_timeout(500)
    group = await s.page.locator('[data-testid="report-sticky-group"]:visible').first.inner_text() if await s.page.locator('[data-testid="report-sticky-group"]:visible').count() else None
    cols = await s.page.locator('[data-testid="report-sticky-columns"]:visible').first.inner_text() if await s.page.locator('[data-testid="report-sticky-columns"]:visible').count() else ""
    lines = await s.page.locator('[data-testid="report-sticky-lines"]:visible').first.inner_text() if await s.page.locator('[data-testid="report-sticky-lines"]:visible').count() else ""
    dates = {cell(r, next(c for c in t["columns"] if c["kind"] == "date")) for r in t["rows"]}
    say("JRN-1000 sticky: column names + pinned date group + N of M lines", group in dates and "Bank" in cols and "Money in" in cols and lines == f"{len(t['rows'])} of {t['page']['total']:,} lines".replace(",", ","), f"group {group} · cols {cols!r} · {lines}")
    look = await s.page.evaluate(f"""() => {{ const q = (id) => document.querySelector(`[data-testid="${{id}}"]`); const cs = (e) => e && getComputedStyle(e);
      const mid = q('row-b-{bi}-r5'), amt = q('row-b-{bi}-r5-amount');
      return {{ radius: cs(mid).borderTopLeftRadius + ' ' + cs(mid).borderBottomLeftRadius, bottom: cs(mid).borderBottomWidth, top: cs(mid).borderTopWidth, tc: cs(mid).borderTopColor, ink: cs(amt).color,
        title: cs(mid.querySelector('div')).color }}; }}""")
    say("REQ-1004 a line is a panel part: no box, a hairline above", look["radius"] == "0px 0px" and look["bottom"] == "0px" and float(look["top"][:-2]) <= 1, look)
    say("REQ-1006 figures keep the ink colour (no column tone from the website)", look["ink"] == "rgb(15, 39, 51)", look["ink"])
    # the Bank Book total sits after 2,270 lines; a short register's total is looked at instead
    body = await open_report(s, "register.loans")
    tb = next(i for i, b in enumerate(body["blocks"]) if b.get("type") == "table" and b.get("total") and b.get("rows") and not (b.get("page") or {}).get("more"))
    await reveal(s, f"total-b-{tb}-total")
    el = s.page.locator(f'[data-testid="total-b-{tb}-total"]:visible').first
    st = await el.evaluate("e => { const c = getComputedStyle(e); const t = e.querySelector('[data-testid$=\"-title\"]'); return {top: c.borderTopColor, title: getComputedStyle(t).color, size: getComputedStyle(t).fontSize}; }")
    say("REQ-1003 website total in the quieter total style (stronger hairline, muted small title)", st["top"] != look["tc"] and st["size"] == "12.5px" and st["title"] != "rgb(15, 39, 51)", st)


async def empty(s):
    await open_report(s, "register.daily-kharch")
    t = s.page.locator('[data-testid$="-empty-text"]:visible').first
    words = await t.inner_text() if await t.count() else None
    chips = await s.page.locator('[data-testid*="-empty-chip-"]:visible').all_inner_texts()
    say("REQ-1009 empty without website words: app line + active chips", words == "Is filter me kuch nahi" and "Sites: Sab" in chips and "Checking: Sab" in chips, f"{words} {chips}")
    await open_report(s, "pc.summary")
    t = s.page.locator('[data-testid$="-empty-text"]:visible').first
    words = await t.inner_text() if await t.count() else None
    say("REQ-1009 empty with website words", words == "Koi entry nahi.", words)


async def main():
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        await s.enter()
        for step in (registers, toggle_place, bank_book, empty):
            try:
                await step(s)
            except Exception as e:  # one step's failure is reported, the others still run
                say(step.__name__, False, repr(e)[:300])
        say("no writes", not [x for x in s.sent if x[0] not in ("GET", "OPTIONS")] and not s.blocked, s.blocked)
        await s.stop()
    OUT["pass"], OUT["of"] = sum(RES), len(RES)
    json.dump(OUT, open("/tmp/check67.json", "w"), indent=1)
    print(f"{sum(RES)} pass / {len(RES)}")


asyncio.run(main())
