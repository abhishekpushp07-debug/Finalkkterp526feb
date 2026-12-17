"""Phase 25 F-25-3 (snapshot, no sign-in): the Home Checking strip while /checking?limit=1 is slow (6 s): Site Supervisor none; Owner / Checker the strip, then the count.
usage: VERIFY_SNAPSHOT=1 python3 scripts/verify/strip25.py
"""
import asyncio, os, re, sys
sys.path.insert(0, "/app/mobile/scripts/verify")
from core import Session, snap, CORS
from playwright.async_api import async_playwright
async def run(role):
    async with async_playwright() as pw:
        s = await Session(role).start(pw)
        async def slow(route):
            await asyncio.sleep(6)
            got = snap(role, "/checking?limit=1")
            await route.fulfill(status=got[0], headers=CORS, json=got[1])
        await s.page.route(re.compile(r".*/owner-app/v1/checking\?limit=1$"), slow)
        await s.enter()
        early = await s.page.get_by_test_id("checking-strip").count()
        await s.page.wait_for_timeout(7000)
        late = await s.page.get_by_test_id("checking-strip").count()
        total = await s.page.get_by_test_id("checking-total").all_inner_texts()
        print(role, "while loading:", early, "after answer:", late, total, flush=True)
        await s.stop()
async def main():
    for r in ("super", "owner", "checker"):
        await run(r)
asyncio.run(main())
