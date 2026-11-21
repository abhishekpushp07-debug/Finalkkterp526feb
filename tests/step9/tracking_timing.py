"""Step 9 proof: the daily employee report counts the real active time per section.

One limited employee stays active on each given screen for known wall-clock seconds;
the owner's daily report must grow by the same seconds (plan: within 1 minute per section).
Run: python /app/tests/step9/tracking_timing.py /challans:120:Challans /bills:60:Bills /settings/parties:60:Masters
"""
import asyncio
import sys
import time
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

COMPANY, OWNER, EMPLOYEE = "NI0901", "9111100901", "9111100902"
CHROME = "/usr/local/bin/browser-use-chromium"


def sections(owner):
    today = datetime.now(timezone(timedelta(hours=5, minutes=30))).date().isoformat()
    body = owner.get(f"{BASE_URL}/api/employee-tracking/daily", params={"day": today}, timeout=60).json()
    row = next((e for e in body["employees"] if e["name"].startswith("S9 Data Entry")), None)
    if not row:
        return {"total": 0}
    return {"total": row["seconds"], **{s["section"]: s["seconds"] for s in row["sections"]}}


async def stay_active(page, seconds):
    started = time.monotonic()
    step = 0
    while time.monotonic() - started < seconds:
        step += 1
        await page.mouse.move(300 + (step * 37) % 600, 200 + (step * 53) % 400)
        await asyncio.sleep(min(10, max(0.2, seconds - (time.monotonic() - started))))
    await page.mouse.move(500, 300)
    return time.monotonic() - started


async def main(stages):
    owner = login_session(COMPANY, OWNER)
    before = sections(owner)
    print("BEFORE", before, flush=True)
    beats, spent = [], {}
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, executable_path=CHROME, args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": 1920, "height": 800})
        page.on("response", lambda r: beats.append((r.status, r.request.post_data)) if "employee-tracking/heartbeat" in r.url else None)
        await page.goto(BASE_URL + "/login", wait_until="networkidle")
        await page.fill('[data-testid="login-company-code"]', COMPANY)
        await page.fill('[data-testid="login-phone"]', EMPLOYEE)
        await page.click('[data-testid="login-submit"]')
        await page.wait_for_timeout(4000)
        for index, (path, seconds, section) in enumerate(stages):
            if index == 0:
                await page.goto(BASE_URL + path, wait_until="networkidle")
            else:
                await page.click(f'a[href="{path}"]')
                await page.wait_for_url("**" + path)
            print("ON", page.url, flush=True)
            spent[section] = await stay_active(page, seconds)
        await page.goto("about:blank")
        await page.wait_for_timeout(4000)
        await browser.close()
    after = sections(owner)
    print("AFTER", after, flush=True)
    print("HEARTBEATS", beats, flush=True)
    ok = True
    for section, seconds in spent.items():
        counted = after.get(section, 0) - before.get(section, 0)
        within = abs(counted - seconds) <= 60
        ok = ok and within
        print(f"{section}: spent {seconds:.0f}s, report grew {counted:.0f}s, difference {counted - seconds:+.0f}s -> {'WITHIN 1 MIN' if within else 'OUTSIDE 1 MIN'}", flush=True)
    parts = sum(v for k, v in after.items() if k != "total")
    print(f"Total grew {after['total'] - before['total']:.0f}s for {sum(spent.values()):.0f}s spent; total {after['total']} vs sum of sections {parts}", flush=True)
    print("RESULT", "PASS" if ok and abs(after["total"] - parts) <= 1 else "FAIL", flush=True)


asyncio.run(main([(a.split(":")[0], int(a.split(":")[1]), a.split(":")[2]) for a in sys.argv[1:]]))
