"""R-9 UI sample: as Checker and Site Supervisor, every report Home and All Reports offer is in that person's catalog."""
import asyncio, json, re, sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from core import Session
from harness import index
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as pw:
        for role in ("checker", "super"):
            s = await Session(role).start(pw)
            await s.enter()
            st, cat, _ = s.api("/catalog")
            have = set(index(cat))
            ids = set()
            for path in ("/home", "/all-reports"):
                await s.nav(path, 3000)
                for _ in range(12):
                    got = await s.page.evaluate("() => [...document.querySelectorAll('[data-testid]')].map(e => e.dataset.testid)")
                    ids |= {g for g in got if g.startswith(("grid-", "all-reports-line-"))}
                    await s.page.mouse.wheel(0, 700)
                    await s.page.wait_for_timeout(400)
                await s.page.screenshot(path=f"/app/mobile/reports-check/rights-{role}-{path.strip('/')}.png")
            rids = {re.sub(r"^(grid-|all-reports-line-(more-[^-]+-)?)", "", g) for g in ids} - {"all-reports"}
            out = sorted(r for r in rids if r not in have)
            print(role, "offered", len(rids), "outside catalog", out[:10], flush=True)
            await s.sign_out()
            await s.stop()

asyncio.run(main())
