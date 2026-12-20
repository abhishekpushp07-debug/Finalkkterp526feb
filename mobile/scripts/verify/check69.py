"""Phase 69 journeys (test-side, snapshot answers, read-only).
JRN-1040 chips: one line under the header; tap = that filter's panel; × = cleared (read again without it) where allowed;
  no × on a chip the person did not set. JRN-1041 Company Insights: "Hisse" row; a tap brings that heading under the title
  bar; website order unchanged. JRN-1044 scroll down → compact header (period hidden, bar 12 px lower), pin still there;
  scroll up → restored. No writes.
usage: VERIFY_SNAPSHOT=1 python3 scripts/verify/check69.py
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from core import Session  # noqa: E402
from harness import SCROLLER  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

RES = []
SHOTS = os.path.join(os.path.dirname(__file__), "..", "..", "reports-check", "audit69")


def say(k, ok, note=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + k + (" — " + str(note)[:260] if note else ""), flush=True)


async def chips(s):
    await s.nav("/all-reports", 300)
    await s.nav('/report/register.daily-kharch?p={"checked":"unchecked"}', 3000)
    one_line = await s.page.evaluate("""() => { const ys = [...document.querySelectorAll('[data-testid^="report-filter-"]')].filter(e => e.checkVisibility() && e.dataset.testid !== 'report-filters').map(e => Math.round(e.getBoundingClientRect().top)); return [...new Set(ys)]; }""")
    xs = await s.page.evaluate("""() => [...document.querySelectorAll('[data-testid^="report-chip-clear-"]')].map(e => e.dataset.testid)""")
    say("JRN-1040 chips in one line; × only on the filter the person set", len(one_line) == 1 and xs == ["report-chip-clear-checked"], f"rows {one_line} · × {xs}")
    await s.page.screenshot(path=f"{SHOTS}/chips.png")
    await s.tap("report-filter-sites")
    await s.page.wait_for_timeout(600)
    panel = await s.page.locator('[data-testid="filter-apply"]:visible').count()
    say("JRN-1040 tap a chip = its filter panel", panel == 1)
    await s.page.keyboard.press("Escape")
    await s.page.wait_for_timeout(500)
    n = len(s.got)
    await s.tap("report-chip-clear-checked")
    await s.page.wait_for_timeout(2500)
    asked = [p for p, st, _ in s.got[n:] if p.startswith("/reports/register.daily-kharch")]
    text = await s.page.locator('[data-testid="report-filter-checked"]').first.inner_text()
    say("JRN-1040 × clears it: read again without it, the website's default shows", asked and "checked=" not in asked[-1] and text == "Checking: Sab", f"{asked[-1:]} · {text}")


async def hisse(s):
    await s.nav("/all-reports", 300)
    await s.nav("/report/company-insights", 3500)
    chips = await s.page.evaluate("""() => [...document.querySelectorAll('[data-testid^="report-hisse-"]')].map(e => [e.dataset.testid, e.innerText])""")
    last = chips[1][0].replace("report-hisse-", "")
    await s.tap(f"report-hisse-{last}")
    await s.page.wait_for_timeout(1200)
    y = await s.page.evaluate(f"""() => {{ const e = [...document.querySelectorAll('[data-testid="block-b-{last}"]')].find(e => e.checkVisibility()); return e ? Math.round(e.getBoundingClientRect().top) : null; }}""")
    await s.page.screenshot(path=f"{SHOTS}/hisse-jump.png")
    say(f"JRN-1041 Hisse: {len(chips)} sections; the 2nd one lands under the title bar", len(chips) >= 3 and y is not None and 40 <= y <= 260, f"{chips[:3]} · y {y}")


async def shrink(s):
    await s.nav("/all-reports", 300)
    await s.nav("/report/register.payments", 3500)
    sub = s.page.locator('[data-testid="report-sub"]').first
    pin = s.page.locator('[data-testid="report-pin"]').first
    o0 = float(await sub.evaluate("e => getComputedStyle(e.closest('div').parentElement).opacity"))
    await s.page.mouse.move(180, 500)
    for _ in range(6):
        await s.page.mouse.wheel(0, 300)
        await s.page.wait_for_timeout(120)
    await s.page.wait_for_timeout(500)
    o1 = await sub.evaluate("e => e.getBoundingClientRect().height")
    pin_ok = await pin.is_visible()
    await s.page.screenshot(path=f"{SHOTS}/compact-header.png")
    await s.page.mouse.wheel(0, -200)
    await s.page.wait_for_timeout(600)
    o2 = await sub.evaluate("e => e.getBoundingClientRect().height")
    say("JRN-1044 down → compact header (period folded), pin kept; up → restored", o0 > 0 and o1 < 2 and pin_ok and o2 > 10, f"period height {o1:.0f} → {o2:.0f}")
    await s.page.evaluate(f"() => {{ const e = ({SCROLLER})(); if (e) e.scrollTop = 0; }}")


async def main():
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        await s.page.set_viewport_size({"width": 360, "height": 740})
        await s.enter()
        for step in (chips, hisse, shrink):
            try:
                await step(s)
            except Exception as e:  # noqa: BLE001
                say(step.__name__, False, repr(e)[:240])
        say("no writes", not [x for x in s.sent if x[0] not in ("GET", "OPTIONS")] and not s.blocked)
        await s.stop()
    print(f"{sum(RES)} pass / {len(RES)}")


asyncio.run(main())
