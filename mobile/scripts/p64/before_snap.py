"""Phase 64 (test-side): the app's own picture of a report drawn from the recorded snapshot answer (VERIFY_SNAPSHOT=1, nothing
reaches the website), so the before/after mock uses one and the same website answer when the preview is asleep.
usage: python3 scripts/p64/before_snap.py <report-id> ...  → reports-check/audit64/mocks/<id>.before.jpg
"""
import asyncio
import os
import sys

os.environ["VERIFY_SNAPSHOT"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "verify"))
from core import Session  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "reports-check", "audit64", "mocks")


async def main():
    os.makedirs(OUT, exist_ok=True)
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        await s.enter()
        for rid in sys.argv[1:]:
            await s.nav("/all-reports", 300)
            await s.nav(f"/report/{rid}", 4500)
            await s.page.screenshot(path=f"{OUT}/{rid}.before.jpg", quality=80, type="jpeg")
            print("BEFORE", rid, flush=True)
        print("WRITES", [x for x in s.sent if x[0] not in ("GET", "OPTIONS")])
        await s.stop()


asyncio.run(main())
