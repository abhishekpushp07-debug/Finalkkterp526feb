"""Plan 10 Dec: the Dashboard after a save, in a real browser (Preview). Lists every API call the Dashboard makes with its server time
(Server-Timing), first after a fresh save and then on a repeat open. One small test entry is saved in the chosen company (ST7301 / WA2606)."""
import asyncio
import json
import os
import sys
import time
import uuid

import requests

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests/loadtest")
os.chdir("/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
import fixture  # noqa: E402
from auth import create_access_token  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

ORIGIN = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
CODE = sys.argv[1] if len(sys.argv) > 1 else "ST7301"
PAUSE = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
db = fixture.mongo()


def timing(headers):
    for part in (headers.get("server-timing") or "").split(","):
        if part.strip().startswith("total;dur="):
            return float(part.split("dur=")[1])
    return None


async def visit(page, calls):
    calls.clear()
    t0 = time.perf_counter()
    await page.goto(ORIGIN + "/dashboard", wait_until="networkidle")
    return round((time.perf_counter() - t0) * 1000)


async def main():
    c = db.companies.find_one({"code": CODE})
    u = db.users.find_one({"company_id": c["id"], "is_owner": True})
    token = create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})
    h = {"Authorization": f"Bearer {token}"}
    pay = db.payments.find_one({"company_id": c["id"], "payment_type": "supplier", "party_type": "supplier", "is_deleted": {"$ne": True}, "site_id": {"$ne": None}}, sort=[("created_at", -1)])
    bank = db.bank_accounts.find_one({"company_id": c["id"], "status": "active"}, {"id": 1})["id"]
    calls = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path="/usr/bin/chromium")
        page = await browser.new_page(viewport={"width": 1440, "height": 900})

        async def seen(resp):
            if "/api/" in resp.url:
                calls.append((resp.url.split("/api/")[1].split("?")[0], resp.status, timing(await resp.all_headers())))
        page.on("response", lambda r: asyncio.ensure_future(seen(r)))
        await page.goto(ORIGIN + "/login")
        await page.evaluate("t => localStorage.setItem('token', t)", token)
        await visit(page, calls)   # the person has the Dashboard open lately
        await asyncio.sleep(1)
        body = {"payment_date": "2026-12-06", "payment_type": "supplier", "site_id": pay["site_id"], "party_id": pay["party_id"], "party_type": "supplier",
                "bank_account_id": bank, "amount": 61, "reference_no": f"SPD-B-{uuid.uuid4().hex[:6]}", "remarks": "Dashboard after save test"}
        r = requests.post(f"{ORIGIN}/api/payments", json=body, headers={**h, "Idempotency-Key": str(uuid.uuid4())}, timeout=60)
        await asyncio.sleep(PAUSE)
        after = await visit(page, calls)
        await asyncio.sleep(0.5)
        first = sorted(calls, key=lambda x: -(x[2] or 0))
        again = await visit(page, calls)
        await asyncio.sleep(0.5)
        repeat = sorted(calls, key=lambda x: -(x[2] or 0))
        await browser.close()
    print(json.dumps({"company": CODE, "save": [r.status_code, timing(r.headers)], "page_ms_after_save": after, "after_save_calls": first[:12],
                      "page_ms_repeat": again, "repeat_calls": repeat[:8],
                      "non_200": [x for x in first + repeat if x[1] != 200]}))


if __name__ == "__main__":
    asyncio.run(main())
