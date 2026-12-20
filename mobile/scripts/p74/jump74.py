"""Phase 74 Q-1142 (test-side, snapshot answers, read-only): on load-more, the top visible line stays in place.
For 6 long lists: scroll down until the app asks the next page (offset=…). Right before that request leaves, the page notes
the first line on screen (below the title bar and the pinned table name) and its y; after the page is drawn, the same line's y is read again.
usage: VERIFY_SNAPSHOT=1 python3 scripts/p74/jump74.py  → /tmp/p74/jump.json
"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "verify"))
from core import Session  # noqa: E402
from harness import SCROLLER, reveal  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

LISTS = [("salary.staff-ledger-summary", None), ("register.payments", None), ("register.bills", None), ("stock-ledger", None),
         ("salary.payment-status", None), ("bank-book", {"bank": "655a7ef4-1c96-4f8e-9ea6-37d462d5d757"})]
WATCH = """() => { window.__jump = []; if (window.__first) return; const real = window.fetch;
  const edge = () => { const k = document.querySelector('[data-testid="report-sticky-head"]');  // below the title bar (76 px, measured at 360 × 740) and the pinned table name
      return Math.max(76, k && k.checkVisibility() ? k.getBoundingClientRect().bottom : 0) + 1; };
  const first = () => { if (window.__above) return above(); const mid = (edge() + innerHeight) / 2; for (let y = mid; y < innerHeight - 40; y += 12) {  // the line being read (keepPlace.ts: the middle)
      const hit = document.elementFromPoint(innerWidth / 2, y)?.closest('[data-testid^="row-b-"],[data-testid^="grid-b-"],[data-testid^="total-b-"]');
      if (hit && /-r\\d+$|-total$/.test(hit.dataset.testid) && hit.getBoundingClientRect().top >= mid) return [hit.dataset.testid, hit.getBoundingClientRect().top]; } return null; };
  const above = () => { for (let y = window.__above - 6; y > edge(); y -= 12) {  // a tapped "Show more": the line right above it
      const hit = document.elementFromPoint(innerWidth / 2, y)?.closest('[data-testid^="row-b-"],[data-testid^="grid-b-"],[data-testid^="total-b-"]');
      if (hit && /-r\\d+$|-total$/.test(hit.dataset.testid)) return [hit.dataset.testid, hit.getBoundingClientRect().top]; } return null; };
  window.__first = first;
  window.fetch = (u, o) => { if (String(u).includes('offset=')) window.__jump.push({ url: String(u).split('/v1')[1], at: first() }); return real(u, o); }; }"""


async def one(s, rid, params):
    await s.nav("/all-reports", 300)
    q = "?p=" + json.dumps(params).replace(" ", "") if params else ""
    await s.nav(f"/report/{rid}{q}", 3000)
    await s.page.evaluate(WATCH)
    loads = []
    for _ in range(3):  # three load-mores per list
        loads.append(await load_more(s))
        if loads[-1] is None:
            break
    done = [x for x in loads if x]
    moved = max([x["moved"] for x in done], default=None) if done and all(x["moved"] is not None for x in done) else None
    return {"report": rid, "loads": done, "moved": moved}


async def load_more(s):
    n = await s.page.evaluate("() => window.__jump.length")
    for _ in range(400):
        await s.page.evaluate(f"() => {{ const sc = ({SCROLLER})(); if (sc) sc.scrollTop += 240; }}")
        await s.page.wait_for_timeout(220)
        if await s.page.evaluate("() => window.__jump.length") > n:
            break
    got = await s.page.evaluate("(n) => window.__jump[n] || null", n)
    if not got and not await tap_more(s):
        return None
    got = got or await s.page.evaluate("(n) => window.__jump[n] || null", n)
    await s.page.evaluate("() => (window.__above = 0)")
    if not got or not got["at"]:
        return None
    if os.environ.get("SHOT"):
        await s.page.screenshot(path=f"/tmp/p74/jump-{n}-a.png")
    await s.page.wait_for_timeout(1800)
    if os.environ.get("SHOT"):
        await s.page.screenshot(path=f"/tmp/p74/jump-{n}-b.png")
    tid, y0 = got["at"]
    y1 = await s.page.evaluate("(t) => { const e = document.querySelector(`[data-testid='${t}']`); return e ? e.getBoundingClientRect().top : null; }", tid)
    return {"url": got["url"], "line": tid, "before": round(y0, 1), "after": y1, "moved": None if y1 is None else round(abs(y1 - y0), 1)}


async def tap_more(s):
    """No line loaded by itself (the paged table sits above the place being read): scroll to its "Show more" and tap it."""
    body = next((b for p, st, b in reversed(s.got) if st == 200 and isinstance(b, dict) and b.get("blocks")), None)
    at = next((i for i, b in enumerate(body["blocks"]) if b.get("type") == "table" and (b.get("page") or {}).get("more")), None) if body else None
    tid = f"table-b-{at}-foot-show-more"
    if at is None or not await reveal(s, tid):
        return False
    await s.page.locator(f'[data-testid="{tid}"]:visible').first.evaluate("e => e.scrollIntoView({block: 'center'})")
    await s.page.wait_for_timeout(600)
    await s.page.locator(f'[data-testid="{tid}"]:visible').first.evaluate("e => (window.__above = e.getBoundingClientRect().top)")
    await s.page.locator(f'[data-testid="{tid}"]:visible').first.click()
    await s.page.wait_for_timeout(300)
    return True


async def main():
    os.makedirs("/tmp/p74", exist_ok=True)
    out = []
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        await s.enter()
        for rid, params in [x for x in LISTS if not os.environ.get("ONLY") or x[0] == os.environ["ONLY"]]:
            try:
                r = await one(s, rid, params)
            except Exception as e:  # one list's failure is reported, the others still run
                r = {"report": rid, "error": repr(e)[:200], "moved": None}
            out.append(r)
            print(("PASS " if r["moved"] is not None and r["moved"] <= 4 else "FAIL ") + json.dumps(r), flush=True)
        writes = [x for x in s.sent if x[0] not in ("GET", "OPTIONS")]
        await s.stop()
    json.dump({"lists": out, "writes": writes}, open("/tmp/p74/jump.json", "w"), indent=1)
    ok = sum(1 for r in out if r["moved"] is not None and r["moved"] <= 4)
    print(f"{ok} pass / {len(out)} · max moved {max([r['moved'] or 0 for r in out])} px · writes {writes}")


asyncio.run(main())
