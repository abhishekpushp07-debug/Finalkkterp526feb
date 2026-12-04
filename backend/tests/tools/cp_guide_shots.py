"""The 3 pictures of docs/sitepe-client-portal-guide/ (home, a report, phone), taken on Preview with the test client
"TEST CP Alpha Infra Pvt Ltd" (FU1750). Rotates that test client's key (the old one keeps working 24 hours). Never run against Live.
Run from /app/backend: python tests/tools/cp_guide_shots.py"""
import asyncio
import sys
from pathlib import Path

import requests
from playwright.async_api import async_playwright

APP = Path(__file__).resolve().parents[3]
BASE = next(x.split("=", 1)[1].strip() for x in (APP / "frontend/.env").read_text().splitlines() if x.startswith("REACT_APP_BACKEND_URL="))
OUT = APP / "docs/sitepe-client-portal-guide/screens"
ALPHA = "83ad063d-f503-4e9b-b814-64fb25f80647"
CP = f"{BASE}/api/client-portal"


def open_link():
    s = requests.Session()
    got = s.post(f"{BASE}/api/auth/login", json={"company_code": "FU1750", "phone": "9017532522", "pin": "4643"}).json()
    s.headers["Authorization"] = f"Bearer {got['token']}"
    key = s.post(f"{CP}/admin/clients/{ALPHA}/keys/rotate").json()["key"]
    return requests.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": key}, json={"staff_name": "Ravi Kumar"}).json()["url"]


async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": 1440, "height": 900})
        await page.goto(open_link())
        await page.wait_for_selector('[data-testid^="cp-report-"]', timeout=40000)
        await page.wait_for_timeout(1500)
        await page.screenshot(path=str(OUT / "1-home.png"), full_page=True)
        await page.click('[data-testid="cp-report-current-status"]')
        await page.wait_for_selector('[data-testid="cp-home"]', timeout=40000)
        await page.wait_for_timeout(2500)
        await page.screenshot(path=str(OUT / "2-report.png"), full_page=True)
        phone = await browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        await phone.goto(open_link())
        await phone.wait_for_selector('[data-testid^="cp-report-"]', timeout=40000)
        await phone.wait_for_timeout(1500)
        await phone.screenshot(path=str(OUT / "3-phone.png"))
        await browser.close()
    print("saved 3 pictures in", OUT)


if __name__ == "__main__":
    if "preview" not in BASE:
        sys.exit("Preview only")
    asyncio.run(main())
