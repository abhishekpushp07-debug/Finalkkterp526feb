"""Phase 65 Q-960 / Q-961 / JRN-961 / JRN-966 / JRN-967 (test-side, read-only): on every main report and दिखाओ view:
1. values: every card as the new anatomy draws it (title · hero · second line, tile label · value) equals the website
   answer as the app formats it (anatomy65.py mirrors src/report/anatomy.ts), the hero in its own testID exactly;
2. nothing lost: every field of every card is on the card or in its facts sheet. The sheet is opened for real on samples
   (per table: the first row, and the first row that drills (long press); per tiles block: the first tile), and its items
   must equal the website's fields, labels and order; the sheet closes with Back (Escape) and the report keeps its scroll.
usage: [VERIFY_SNAPSHOT=1] SHARD=k/N python3 scripts/verify/check65.py  → /tmp/p65c/check-<k>.jsonl
"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from anatomy65 import cards  # noqa: E402
from core import Session  # noqa: E402
from harness import HARVEST, SCROLLER, norm, reveal  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

SHARD = [int(x) for x in os.environ.get("SHARD", "0/1").split("/")]
OUT = f"/tmp/p65c/check-{os.environ.get('OUTK', SHARD[0])}.jsonl"
SHEET = """() => [...document.querySelectorAll('[data-testid^="facts-sheet-item-"]')].filter(e => /^facts-sheet-item-\\d+$/.test(e.dataset.testid))
  .map(e => [(e.querySelector('[data-testid$="-label"]') || {}).innerText || '', (e.querySelector('[data-testid$="-value"]') || {}).innerText || ''])"""


async def answer_of(s, rid, since, t=40.0):
    end = asyncio.get_event_loop().time() + t
    while asyncio.get_event_loop().time() < end:
        for p, st, body in reversed(s.got[since:]):
            if p.split("?")[0] == f"/reports/{rid}" and st not in (423, 429, 503):
                return st, body
        await asyncio.sleep(0.25)
    return None, None


def values(cs, got):
    """Card strings in order + exact hero / value testIDs; cards the list never drew are counted, not guessed."""
    bad, n, drawn = [], 0, 0
    for c in cs:
        if c["tid"] not in got:
            continue
        drawn += 1
        text, pos = norm(got[c["tid"]]), 0
        for x in c["show"]:
            n += 1
            at = text.find(norm(x), pos)
            if at < 0:
                bad.append({"tid": c["tid"], "want": x, "text": text[:160]})
            else:
                pos = at + len(norm(x))
        for t, v in c["exact"].items():
            n += 1
            if norm(got.get(t)) != norm(v):
                bad.append({"tid": t, "want": v, "got": got.get(t)})
    return n, bad, drawn


def samples(cs):
    """Per table: its first row that opens the sheet on tap and its first row that drills; per tiles block: its first tile."""
    pick = {}
    for c in cs:
        if c.get("whole") or c.get("paged_total"):  # a paged table's total moves down as the next page arrives
            continue
        group = c["tid"].rsplit("-r", 1)[0] if c["kind"] == "row" else c["tid"].rsplit("-tile-", 1)[0]
        pick.setdefault((group, c["drills"] if c["kind"] == "row" else None), c)
    return list(pick.values())[:8]


async def sheet_of(s, c):
    """Open the card's facts sheet (tap, or long press on a card that drills), read it, close it with Back."""
    if not await reveal(s, c["tid"], 200):
        raise RuntimeError("never drawn")
    el = s.page.locator(f'[data-testid="{c["tid"]}"]:visible').first
    await el.evaluate("e => e.scrollIntoView({block: 'center'})")  # not under the floating tab bar
    await s.page.wait_for_timeout(400)
    before = await s.page.evaluate(f"() => {{ const e = ({SCROLLER})(); return e ? e.scrollTop : 0; }}")
    if c["drills"]:
        box = await el.bounding_box()
        await s.page.mouse.move(box["x"] + 20, box["y"] + box["height"] / 2)
        await s.page.mouse.down()
        await s.page.wait_for_timeout(800)
        await s.page.mouse.up()
    else:
        await el.click()
    await s.page.locator('[data-testid="facts-sheet"]').first.wait_for(timeout=6000)
    await s.page.wait_for_timeout(500)
    if await s.page.locator('[data-testid="facts-sheet-technical"]').count():  # Phase 66: ids sit under a closed section
        await s.page.locator('[data-testid="facts-sheet-technical"]').first.click()
        await s.page.wait_for_timeout(300)
    items = await s.page.evaluate(SHEET)
    await s.page.keyboard.press("Escape")
    await s.page.locator('[data-testid="facts-sheet"]').first.wait_for(state="detached", timeout=6000)
    after = await s.page.evaluate(f"() => {{ const e = ({SCROLLER})(); return e ? e.scrollTop : 0; }}")
    return items, abs(after - before) <= 2 or (before, after, s.page.url)


async def reach(s, cs):
    """Sheets that differ from the website's fields; their whole table / block counts as unreachable."""
    out = {"opened": 0, "bad": [], "kept": 0, "unreachable": 0}
    for c in samples(cs):
        try:
            items, kept = await sheet_of(s, c)
        except Exception as e:  # noqa: BLE001
            out["bad"].append({"tid": c["tid"], "why": "sheet " + str(e)[:80]})
            continue
        want = [[a, b] for a, b in c["facts"]]
        out["opened"] += 1
        out["kept"] += kept is True
        if kept is not True:
            out.setdefault("moved", []).append([c["tid"], c["drills"], kept])
        if [[norm(a), norm(b)] for a, b in items] != [[norm(a), norm(b)] for a, b in want]:
            group = c["tid"].rsplit("-r", 1)[0] if c["kind"] == "row" else c["tid"].rsplit("-tile-", 1)[0]
            out["unreachable"] += sum(len(x["facts"]) for x in cs if x["tid"].startswith(group))
            out["bad"].append({"tid": c["tid"], "want": want[:6], "got": items[:6]})
    return out


async def one(s, kind, rid, base, listed):
    since = len(s.got)
    await s.nav("/all-reports", 300)
    await s.nav(f"/report/{base or rid}", 500)
    if kind == "view":
        await answer_of(s, base, since)
        await s.page.wait_for_timeout(800)
        since = len(s.got)
        await s.tap(f"dikhao-chip-{rid}", 15000)
    st, body = await answer_of(s, rid, since)
    if st != 200:
        return {"key": f"{kind}:{rid}", "status": st}
    await s.page.wait_for_timeout(1200)
    cs = cards(body, listed)
    h = await s.page.evaluate(HARVEST, 80)
    n, bad, drawn = values(cs, h["got"])
    await s.page.evaluate(f"() => {{ const e = ({SCROLLER})(); if (e) e.scrollTop = 0; }}")
    await s.page.wait_for_timeout(400)
    r = await reach(s, cs)
    fields = sum(len(c["facts"]) for c in cs)
    return {"key": f"{kind}:{rid}", "status": st, "cards": len(cs), "drawn": drawn, "checked": n, "differ": bad, "fields": fields, **r,
            "guess": sorted({(c.get("table") or "", c.get("hero_col") or "") for c in cs if c["kind"] == "row"})}


async def main():
    os.makedirs("/tmp/p65c", exist_ok=True)
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        await s.enter()
        _, cat, _ = s.api("/catalog")
        mains = [r for g in cat["groups"] for r in g["reports"] if not r.get("level_of") and r.get("available", True)]
        listed = {r["id"] for g in cat["groups"] for r in g["reports"]}
        todo = [("main", r["id"], None) for r in mains] + [("view", v["id"], r["id"]) for r in mains for v in (r.get("dikhao") or []) if v["id"] != r["id"]]
        for i, (kind, rid, base) in enumerate(todo):
            if i % SHARD[1] != SHARD[0] or (os.environ.get("ONLY") and f"{kind}:{rid}" not in os.environ["ONLY"].split(",")):
                continue
            try:
                row = await one(s, kind, rid, base, listed)
            except Exception as e:  # noqa: BLE001
                row = {"key": f"{kind}:{rid}", "error": str(e)[:200]}
            with open(OUT, "a") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print("DONE", row["key"], len(row.get("differ") or []), row.get("unreachable"), flush=True)
        print("WRITES", [x for x in s.sent if x[0] not in ("GET", "OPTIONS")], "BLOCKED", s.blocked, flush=True)
        await s.stop()


asyncio.run(main())
