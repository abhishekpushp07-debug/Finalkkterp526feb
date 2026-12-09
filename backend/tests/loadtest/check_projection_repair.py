"""Plan 9 Dec pocket 2 (R-BUG-156 + R-BUG-071), ST7301 only, in-process.
A save commits, its after-commit step AND the repair then fail: the save still answers success, the save is marked
projections=failed and the lock stays; the next read repairs it (dashboard buckets fail closed) before the lock goes;
the same save pressed again replays (one entry). The test entry is deleted at the end through the app's own delete."""
import asyncio
import os
import sys
import uuid

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

db = fixture.mongo()
import httpx  # noqa: E402
import owner_alerts  # noqa: E402
from auth import create_access_token  # noqa: E402
from business_commands import projections  # noqa: E402
from server import app  # noqa: E402


async def main():
    cid = db.companies.find_one({"code": "ST7301"})["id"]
    owner = db.users.find_one({"company_id": cid, "is_owner": True})
    site = db.sites.find_one({"company_id": cid, "status": {"$ne": "inactive"}}, {"id": 1})
    token = create_access_token({"user_id": owner["id"], "company_id": cid, "pv": owner.get("pin_version", 0)})
    head = {"Authorization": f"Bearer {token}", "Idempotency-Key": str(uuid.uuid4())}
    label = f"POCKET2 repair {uuid.uuid4().hex[:6]}"
    body = {"site_id": site["id"], "income_source": "Service Income", "received_from": "Pocket 2 test", "income_date": "2026-12-09",
            "payment_mode": "cash", "cash_amount": 1.0, "bank_amount": 0, "bank_account_id": None, "reference_no": "", "remarks": label, "refund_fy": None}
    real_alert, real_repair = owner_alerts.record_checked_changes, projections.repair

    async def broken(*a, **k):
        raise RuntimeError("injected failure")
    out = {}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, raise_app_exceptions=False), base_url="http://t", timeout=60) as c:
        owner_alerts.record_checked_changes, projections.repair = broken, broken
        try:
            first = await c.post("/api/other-income/entries", json=body, headers=head)
        finally:
            owner_alerts.record_checked_changes, projections.repair = real_alert, real_repair
        cmd = db.business_commands.find_one({"company_id": cid, "result.entry.remarks": label}) or db.business_commands.find_one(
            {"company_id": cid}, sort=[("finished_at", -1)])
        lock = db.business_locks.find_one({"_id": cid})
        out["1 save answers success"] = first.status_code
        out["2 marked failed, lock kept"] = (cmd.get("projections"), bool(lock and lock.get("command_id") == cmd["_id"]))
        read = await c.get("/api/dashboard/stats", headers={"Authorization": head["Authorization"]})
        cmd = db.business_commands.find_one({"_id": cmd["_id"]})
        keys = cmd.get("projection_keys") or []
        rebuilt = db.daily_summary.count_documents({"_id": {"$in": keys}, "needs_rebuild": True}) if keys else "no buckets"
        out["3 next read repairs then frees"] = (read.status_code, cmd.get("projections"), bool(db.business_locks.find_one({"_id": cid})), rebuilt)
        again = await c.post("/api/other-income/entries", json=body, headers=head)
        rows = db.other_income.count_documents({"company_id": cid, "remarks": label})
        same = first.status_code == 200 and again.status_code == 200 and first.json().get("entry", {}).get("id") == again.json().get("entry", {}).get("id")
        out["4 same save again = replay, one entry"] = (again.status_code, again.headers.get("x-business-command-state"), same, rows)
        entry_id = first.json().get("entry", {}).get("id")
        gone = await c.delete(f"/api/other-income/entries/{entry_id}", headers={"Authorization": head["Authorization"], "Idempotency-Key": str(uuid.uuid4())})
        out["5 test entry deleted (app delete)"] = (gone.status_code, db.other_income.count_documents({"company_id": cid, "remarks": label, "is_deleted": {"$ne": True}}))
    for k, v in out.items():
        print(k, v)


asyncio.run(main())
