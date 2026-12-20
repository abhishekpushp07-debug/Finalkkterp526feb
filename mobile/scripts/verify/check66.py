"""Phase 66 Q-981 / Q-983 / JRN-984 / JRN-986 (test-side, read-only): every navigation from a report traces to an `open`
in the website answer, carried exactly (D-31), and Back returns to the same card with the scroll kept.
For each main report (in catalogue order) up to 3 cards that drill (anatomy65 mirror of route.ts) are tapped, until
DRILLS (default 100) drills. Per drill: the first request the app makes after the tap must be the open's own report with
exactly its params (only the paging keys offset/limit may be added), or the open's entry path. Then the header back-button,
and the same card must be on screen within ± one row (80 px) (scrollTop is recorded). Also up to 2 cards per report
WITHOUT a drill are tapped: they must open the facts sheet and make no report / entry request (no invented link).
usage: [VERIFY_SNAPSHOT=1] python3 scripts/verify/check66.py → /tmp/p66/drills.json
"""
import asyncio
import json
import os
import sys
from urllib.parse import parse_qsl, urlsplit

sys.path.insert(0, os.path.dirname(__file__))
from anatomy65 import cards  # noqa: E402
from core import Session  # noqa: E402
from harness import SCROLLER, reveal  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

DRILLS = int(os.environ.get("DRILLS", "100"))
PAGING = {"offset", "limit"}
TOP = f"() => {{ const e = ({SCROLLER})(); return e ? e.scrollTop : 0; }}"


def traced(open_, path):
    """Does this request path come from this open (report + exact params, or the entry path)?"""
    if "report" in open_:
        u = urlsplit(path)
        got = {k: v for k, v in parse_qsl(u.query, keep_blank_values=True) if k not in PAGING}
        want = {k: (str(v).lower() if isinstance(v, bool) else str(v)) for k, v in (open_.get("params") or {}).items()}
        return u.path == f"/reports/{open_['report']}" and got == want, {"want": want, "got": got, "path": u.path}
    want = open_.get("path") if str(open_.get("path", "")).startswith("/entries/") else f"/entries/{(open_.get('checking') or open_.get('entry'))['module']}/{(open_.get('checking') or open_.get('entry'))['id']}"
    return path.split("?")[0] == want, {"want": want, "got": path}


async def answer_of(s, rid, since, t=40.0):
    end = asyncio.get_event_loop().time() + t
    while asyncio.get_event_loop().time() < end:
        for p, st, body in reversed(s.got[since:]):
            if p.split("?")[0] == f"/reports/{rid}" and st not in (423, 429, 503):
                return st, body
        await asyncio.sleep(0.25)
    return None, None


def first_nav(s, since):
    return next((p for _, p in s.sent[since:] if p.startswith(("/reports/", "/entries/"))), None)


async def place(s, tid):
    box = await s.page.locator(f'[data-testid="{tid}"]:visible').first.bounding_box()
    return (round(box["y"]) if box else None), await s.page.evaluate(TOP)


async def drill(s, c):
    if not await reveal(s, c["tid"], 120):
        return {"tid": c["tid"], "skip": "never drawn"}
    el = s.page.locator(f'[data-testid="{c["tid"]}"]:visible').first
    await el.evaluate("e => e.scrollIntoView({block: 'center'})")
    await s.page.wait_for_timeout(500)
    y0, top0 = await place(s, c["tid"])
    since = len(s.sent)
    await el.click()
    await s.page.wait_for_timeout(1800)
    path = first_nav(s, since)
    ok, why = traced(c["open"], path) if path else (False, {"got": None})
    await s.page.locator('[data-testid="back-button"]:visible').last.click()
    await s.page.wait_for_timeout(1500)
    y1, top1 = await place(s, c["tid"])
    back = y1 is not None and abs(y1 - y0) <= 80  # Q-983: the same card on screen ± one row (scrollTop kept for the record)
    return {"tid": c["tid"], "traced": ok, "why": why, "back": back, "y": [y0, y1], "top": [top0, top1]}


async def plain(s, c):
    if not await reveal(s, c["tid"], 60):
        return None
    since = len(s.sent)
    await s.page.locator(f'[data-testid="{c["tid"]}"]:visible').first.click()
    await s.page.wait_for_timeout(900)
    sheet = await s.page.locator('[data-testid="facts-sheet"]').count() > 0
    await s.page.keyboard.press("Escape")
    await s.page.wait_for_timeout(500)
    return {"tid": c["tid"], "sheet": sheet, "invented": first_nav(s, since)}


async def report(s, rid, listed, out):
    since = len(s.got)
    await s.nav("/all-reports", 300)
    await s.nav(f"/report/{rid}", 500)
    st, body = await answer_of(s, rid, since)
    if st != 200:
        return
    await s.page.wait_for_timeout(1000)
    cs = [c for c in cards(body, listed) if not c.get("whole")]
    for c in [c for c in cs if c["drills"] and not c.get("tab")][: int(os.environ.get("PER", "3"))]:  # a tab tile replaces the screen (no Back to it)
        if len(out["drills"]) < DRILLS:
            out["drills"].append({"report": rid, **await drill(s, c)})
    for c in [c for c in cs if not c["drills"]][:2]:
        r = await plain(s, c)
        if r:
            out["plain"].append({"report": rid, **r})


async def main():
    os.makedirs("/tmp/p66", exist_ok=True)
    out = {"drills": [], "plain": []}
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        await s.enter()
        _, cat, _ = s.api("/catalog")
        listed = {r["id"] for g in cat["groups"] for r in g["reports"]}
        for r in [r for g in cat["groups"] for r in g["reports"] if not r.get("level_of")]:
            if len(out["drills"]) >= DRILLS:
                break
            try:
                await report(s, r["id"], listed, out)
            except Exception as e:  # noqa: BLE001
                out.setdefault("errors", []).append([r["id"], str(e)[:160]])
            print("DONE", r["id"], len(out["drills"]), flush=True)
        out["writes"] = [x for x in s.sent if x[0] not in ("GET", "OPTIONS")]
        await s.stop()
    json.dump(out, open("/tmp/p66/drills.json", "w"), ensure_ascii=False, indent=1)
    d = [x for x in out["drills"] if "skip" not in x]
    print(f"drills {len(d)} traced {sum(x['traced'] for x in d)} back {sum(x['back'] for x in d)} · plain {len(out['plain'])} "
          f"sheet {sum(x['sheet'] for x in out['plain'])} invented {sum(1 for x in out['plain'] if x['invented'])} · errors {len(out.get('errors', []))}")


asyncio.run(main())
