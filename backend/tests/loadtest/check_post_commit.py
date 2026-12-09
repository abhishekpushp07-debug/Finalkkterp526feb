"""Review fix R-BUG-071: a save that is committed but whose clean-up afterwards fails must still answer success,
and the same key pressed again must replay it (one entry, never two). In-process, LOADTEST company only."""
import asyncio
import json
import os
import sys
import uuid

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

db = fixture.mongo()
import httpx  # noqa: E402
import cache  # noqa: E402
from server import app  # noqa: E402


async def main():
    c = json.loads(open("/app/test_reports/loadtest/manifest.json").read())["companies"][1]
    head = {"Authorization": "Bearer " + fixture.tokens({"companies": [c]})[c["id"]][0], "Idempotency-Key": str(uuid.uuid4())}
    label = f"LOADTEST postcommit {uuid.uuid4().hex[:6]}"
    body = {**c["kharch"], "expense_date": "2026-12-11", "amount": 1.0, "paid_to": "LT chai", "remarks": label}
    real = cache.report_cache.invalidate_company

    async def broken(cid):
        raise RuntimeError("injected clean-up failure after commit")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, raise_app_exceptions=False), base_url="http://lt") as client:
        cache.report_cache.invalidate_company = broken
        try:
            first = await client.post("/api/expenses", json=body, headers=head)
        finally:
            cache.report_cache.invalidate_company = real
        again = await client.post("/api/expenses", json=body, headers=head)
    rows = db.expenses.count_documents({"company_id": c["id"], "remarks": label})
    lock = db.business_locks.find_one({"_id": c["id"]})
    print("first answer", first.status_code, "| same key again", again.status_code, again.headers.get("x-business-command-state"),
          "| same entry", first.status_code == 200 and first.json()["expense"]["id"] == again.json()["expense"]["id"],
          "| entries in DB", rows, "| lock left", bool(lock))


asyncio.run(main())
