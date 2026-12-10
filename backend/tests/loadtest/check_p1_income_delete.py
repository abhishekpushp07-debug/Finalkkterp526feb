"""Pocket 1 (plan 10 Dec, round 3): Other Income seen in Checking even once is never deleted (ST7301 only; nothing is deleted here).
1 a fresh, never-seen entry: the list says it may be deleted (not deleted here);
2 rejected now -> 409 with the plain message, list hides Delete;
3 flagged, then edited (back to unchecked) -> still 409 (marker);
4 an older entry whose review is only in the verification history -> 409;
5 an older entry whose review is only in the audit history (edited before the marker existed) -> 409."""
import asyncio
import os
import sys
import uuid

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import maker_peek  # noqa: E402

db = maker_peek.sync
import httpx  # noqa: E402
from auth import create_access_token  # noqa: E402
from server import app  # noqa: E402

MSG = "Checking mein dekhi ja chuki entry delete nahi hoti, Edit se sahi kijiye"


async def main():
    out = {}
    cid = db.companies.find_one({"code": "ST7301"})["id"]
    u = db.users.find_one({"company_id": cid, "is_owner": True})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=120) as cl:
        async def make(note):
            r = await cl.post("/api/other-income/entries", headers=h, json={
                "income_date": "2026-12-10", "income_source": "Other", "received_from": f"P1 test {note}", "payment_mode": "cash",
                "cash_amount": 11, "bank_amount": 0, "site_id": "", "remarks": "pocket 1 test"})
            assert r.status_code == 200, r.text[:200]
            return db.other_income.find_one({"company_id": cid, "received_from": f"P1 test {note}"}, sort=[("created_at", -1)])["id"]

        async def listed(eid):
            rows = (await cl.get("/api/other-income/entries", headers=h, params={"received_from": "P1 test", "limit": 200, "auto_sync_fd": False})).json()["entries"]
            return next(e for e in rows if e["id"] == eid)["can_delete"]

        async def refused(eid):
            r = await cl.delete(f"/api/other-income/entries/{eid}", headers=h)
            return r.status_code, r.json().get("detail") == MSG, db.other_income.count_documents({"id": eid})

        fresh = await make(f"fresh-{uuid.uuid4().hex[:6]}")
        out["1 fresh entry may be deleted"] = await listed(fresh)

        rej = await make(f"rejected-{uuid.uuid4().hex[:6]}")
        db.other_income.update_one({"id": rej}, {"$set": {"checked_status": "rejected"}})
        out["2 rejected: 409 + message + kept / list hides Delete"] = (await refused(rej), await listed(rej))

        fl = await make(f"flagged-{uuid.uuid4().hex[:6]}")
        db.other_income.update_one({"id": fl}, {"$set": {"checked_status": "flagged"}})
        e = db.other_income.find_one({"id": fl}, {"_id": 0})
        r = await cl.put(f"/api/other-income/entries/{fl}", headers=h, json={**{k: e[k] for k in ("income_date", "income_source", "received_from", "payment_mode", "cash_amount", "bank_amount", "site_id")}, "remarks": "edited"})
        out["3 flagged then edited: unchecked + marker, still 409"] = (r.status_code, db.other_income.find_one({"id": fl})["checked_status"], await refused(fl))

        old1 = await make(f"history1-{uuid.uuid4().hex[:6]}")
        db.verification_audit.insert_one({"id": str(uuid.uuid4()), "company_id": cid, "module": "other_income", "entity_id": old1, "action": "flag",
                                          "result": "success", "operator_id": u["id"], "created_at": "2026-12-01T10:00:00+00:00", "note": "pocket 1 test"})
        out["4 review only in verification history -> 409"] = (await refused(old1), await listed(old1))

        old2 = await make(f"history2-{uuid.uuid4().hex[:6]}")
        db.audit_logs.insert_one({"id": str(uuid.uuid4()), "company_id": cid, "entity_type": "other_income", "entity_id": old2, "action": "update",
                                  "before_data": {"checked_status": "checked"}, "after_data": {"checked_status": "unchecked"},
                                  "created_at": "2026-12-01T10:00:00+00:00", "note": "pocket 1 test"})
        out["5 review only in audit history -> 409"] = (await refused(old2), await listed(old2))
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
