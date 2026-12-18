"""Phase 61 probe (test-side, read-only): why the document-aging file buttons time out in the harness."""
import asyncio, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from core import Session  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402
from harness import to_foot  # noqa: E402


async def main():
    async with async_playwright() as pw:
        s = Session("owner")
        await s.start(pw)
        await s.enter()
        ev = []
        s.page.on("response", lambda r: ev.append((r.request.method, r.url.split("/v1")[-1][:120], r.status)) if "/jobs" in r.url else None)
        s.page.on("download", lambda d: ev.append(("DOWNLOAD", d.suggested_filename, 0)))
        await s.nav("/report/full.operations.document-aging", 2500)
        await s.page.wait_for_timeout(4000)
        print("foot", await to_foot(s, "report-file-excel"))
        await s.page.locator('[data-testid="report-file-excel"]:visible').first.click(force=True, timeout=5000)
        await s.page.wait_for_timeout(25000)
        await s.page.screenshot(path="/tmp/p61/probe-da.png")
        for e in ev:
            print(e)
        await s.stop()

asyncio.run(main())
