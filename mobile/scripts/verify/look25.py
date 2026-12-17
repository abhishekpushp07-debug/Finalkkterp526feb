"""Phase 25 F-25-1 shot (snapshot answers, no sign-in): Salary Register's second table stops with the website line.
usage: VERIFY_SNAPSHOT=1 python3 scripts/verify/look25.py  → look/p25/{light,dark}/salary-register-stuck.png
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from core import SNAP, Session  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "look", "p25")
assert SNAP, "snapshot only"


async def main():
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        await s.enter()
        for mode in ("light", "dark"):
            os.makedirs(f"{OUT}/{mode}", exist_ok=True)
            await s.page.emulate_media(color_scheme=mode)
            await s.nav("/home", 1200)
            await s.nav("/report/register.salary", 6000)
            line = None
            for _ in range(120):
                loc = s.page.locator('[data-testid$="-more-error"]:visible')
                if await loc.count():
                    await loc.first.scroll_into_view_if_needed()
                    line = (await loc.first.inner_text()).strip()
                    break
                more = s.page.locator('[data-testid$="-show-more"]:visible')
                if await more.count():
                    await more.first.click(force=True)
                    await s.page.wait_for_timeout(1500)
                await s.page.mouse.move(195, 500)
                await s.page.mouse.wheel(0, 2500)
                await s.page.wait_for_timeout(300)
            await s.page.wait_for_timeout(800)
            await s.page.screenshot(path=f"{OUT}/{mode}/salary-register-stuck.png")
            print(mode, "line:", line, "asks offset=100:", sum(1 for x in s.sent if x[1] == "/reports/register.salary?offset=100"), flush=True)
        await s.stop()


asyncio.run(main())
