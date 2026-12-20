"""Phase 66 Q-980 / JRN-980 (test-side, snapshot answers): ms from press to visible feedback on 20 cards (tiles and rows of
3 reports). In the page, a capture-phase pointerdown listener stamps the press; requestAnimationFrame then watches the
pressed card until its transform is no longer the identity (the 0.98 scale) or its glow layer becomes visible; the gap is
the feedback time. The press is released on a card without a drill, so only the facts sheet opens; it is closed again.
usage: VERIFY_SNAPSHOT=1 python3 scripts/verify/tap66.py → prints ms (median, worst)
"""
import asyncio
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(__file__))
from core import Session  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

WATCH = """(tid) => new Promise((done) => {
  const el = [...document.querySelectorAll(`[data-testid="${tid}"]`)].find((e) => e.getClientRects().length);
  let t0 = null;
  const lit = () => { const t = getComputedStyle(el).transform; if (t && t !== 'none' && t !== 'matrix(1, 0, 0, 1, 0, 0)') return true;
    return [...el.querySelectorAll('div')].some((d) => d.style.opacity && parseFloat(getComputedStyle(d).opacity) > 0.05 && getComputedStyle(d).pointerEvents === 'none'); };
  el.addEventListener('pointerdown', () => { t0 = performance.now(); const f = () => lit() ? done(Math.round(performance.now() - t0)) : (performance.now() - t0 > 1000 ? done(9999) : requestAnimationFrame(f)); requestAnimationFrame(f); }, { capture: true, once: true });
  window.__armed = true;
})"""


async def tap(s, tid):
    el = s.page.locator(f'[data-testid="{tid}"]:visible').first
    await el.evaluate("e => e.scrollIntoView({block: 'center'})")
    await s.page.wait_for_timeout(300)
    box = await el.bounding_box()
    waiting = asyncio.ensure_future(s.page.evaluate(WATCH, tid))
    await s.page.wait_for_timeout(100)
    await s.page.mouse.move(box["x"] + 24, box["y"] + box["height"] / 2)
    await s.page.mouse.down()
    ms = await waiting
    await s.page.mouse.up()
    await s.page.wait_for_timeout(700)
    if await s.page.locator('[data-testid="facts-sheet"]').count():
        await s.page.keyboard.press("Escape")
        await s.page.wait_for_timeout(500)
    return ms


async def main():
    out = []
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        await s.enter()
        for rid, tids in (("current-status", [f"block-b-0-tile-{j}" for j in range(4)] + [f"block-b-1-tile-{j}" for j in range(3)]),
                          ("full.projects.site-performance", [f"row-b-2-r{j}" for j in range(7)]),
                          ("register.other-income", [f"block-b-0-tile-{j}" for j in range(6)])):
            await s.nav("/all-reports", 300)
            await s.nav(f"/report/{rid}", 3500)
            for tid in tids:
                if await s.page.locator(f'[data-testid="{tid}"]:visible').count():
                    out.append((tid, await tap(s, tid)))
        await s.stop()
    ms = [m for _, m in out]
    print("taps", len(ms), "median", statistics.median(ms), "worst", max(ms), out)


asyncio.run(main())
