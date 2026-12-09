"""Plan 10 Dec UI smoke (Preview, read only): Dashboard overdue card -> Jama Book drill on the same sites; party overdue list; console errors."""
import asyncio, os, sys
sys.path.insert(0, "/app/backend"); sys.path.insert(0, "/app/backend/tests/loadtest"); os.chdir("/app/backend")
from dotenv import load_dotenv; load_dotenv("/app/backend/.env")
import fixture
from auth import create_access_token
from playwright.async_api import async_playwright
ORIGIN = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
db = fixture.mongo()

async def main():
    c = db.companies.find_one({"code": "ST7301"}); u = db.users.find_one({"company_id": c["id"], "is_owner": True})
    tok = create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})
    errors = []
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/chromium")
        page = await b.new_page(viewport={"width": 1440, "height": 900})
        page.on("console", lambda m: m.type == "error" and errors.append(m.text[:160]))
        page.on("pageerror", lambda e: errors.append("PAGEERROR " + str(e)[:160]))
        await page.goto(ORIGIN + "/login"); await page.evaluate("t => localStorage.setItem('token', t)", tok)
        await page.goto(ORIGIN + "/dashboard", wait_until="networkidle")
        card = page.get_by_test_id("home-jama-overdue-card")
        print("card", await card.count(), (await page.get_by_test_id("home-jama-overdue-text").inner_text())[:120] if await card.count() else "")
        await page.screenshot(path="/app/test_reports/shots/p10_dashboard.png")
        if await card.count():
            await card.click(); await page.wait_for_timeout(3500)
            print("url", page.url.split("/")[-1][:80])
            await page.screenshot(path="/app/test_reports/shots/p10_jama_drill.png")
        await b.close()
    print("errors", errors[:6])
asyncio.run(main())
