"""Plan 10 Dec pocket 4: jama ki wapsi tareekh aur overdue. New EMD / Security need the date; Kiraya may leave it; a changed date keeps
history, never changes kharcha and never reopens Checking; overdue shows in the Jama Book, the Dashboard card source and the party line.
ST7301 test data: one EMD and one Kiraya jama (left as test entries; nothing deleted)."""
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
from auth import create_access_token  # noqa: E402
from server import app  # noqa: E402

DAY, DUE = "2026-11-02", "2026-11-20"
PARTY = "76c77928-249b-4ba4-a48e-7c01b85643dc"   # TEST t1i435-97396 Nagar Nigam (government, ST7301)
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"


def owner(code):
    cid = db.companies.find_one({"code": code})["id"]
    u = db.users.find_one({"company_id": cid, "is_owner": True})
    return cid, {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}


def key():
    return {"Idempotency-Key": str(uuid.uuid4())}


async def main():
    from deposit_return import today_ist
    from datetime import date
    out = {}
    cid, h = owner("ST7301")
    _, other = owner("WA2606")
    bank = db.bank_accounts.find_one({"company_id": cid, "status": "active"}, {"id": 1})["id"]
    body = {"payment_date": DAY, "payment_type": "supplier", "site_id": SITE, "party_id": PARTY, "party_type": "government", "bank_account_id": bank,
            "amount": 4000, "reference_no": f"EMD-P4-{uuid.uuid4().hex[:6]}", "remarks": "Pocket 4 EMD return-date test", "payment_purpose": "deposit", "deposit_kind": "emd"}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=60) as c:
        none = await c.post("/api/payments", json=body, headers={**h, **key()})
        early = await c.post("/api/payments", json={**body, "expected_return_date": "2026-10-01"}, headers={**h, **key()})
        ok = await c.post("/api/payments", json={**body, "expected_return_date": DUE}, headers={**h, **key()})
        rent = await c.post("/api/payments", json={**body, "deposit_kind": "rent_deposit", "amount": 500, "reference_no": f"RENT-P4-{uuid.uuid4().hex[:6]}"}, headers={**h, **key()})
        out["1 EMD needs the date; not before the jama; Kiraya may leave it"] = (none.status_code, early.status_code, ok.status_code, rent.status_code)
        pid, rid = ok.json()["payment"]["id"], rent.json()["payment"]["id"]
        days = (date.fromisoformat(today_ist()) - date.fromisoformat(DUE)).days
        od = (await c.get("/api/deposits/overdue", headers=h)).json()
        mine = next((r for r in od["rows"] if r["source_id"] == pid), None)
        rent_row = next((r for r in od["rows"] if r["source_id"] == rid), None)
        out["2 overdue: X din, Kiraya without date not overdue"] = (mine and mine["overdue_days"] == days, mine and mine["due_text"], rent_row is None)
        party = (await c.get("/api/deposits/overdue", params={"party_id": PARTY}, headers=h)).json()
        out["3 party line + card numbers"] = (any(r["source_id"] == pid for r in party["rows"]), od["count"] >= 1, od["amount"] >= 4000)
        db.payments.update_one({"company_id": cid, "id": pid}, {"$set": {"checked_status": "checked"}})   # as if the checker passed it
        exp0 = (await c.get("/api/detailed-reports/total-expense", params={"date_from": DAY, "date_to": DAY}, headers=h)).json()["summary"]["total_expense"]
        ch = await c.put(f"/api/payments/{pid}/return-date", json={"expected_return_date": "2027-03-31", "note": "Department ne naya time diya"}, headers={**h, **key()})
        exp1 = (await c.get("/api/detailed-reports/total-expense", params={"date_from": DAY, "date_to": DAY}, headers=h)).json()["summary"]["total_expense"]
        doc = db.payments.find_one({"company_id": cid, "id": pid})
        out["4 date changed: history kept, Checking not reopened, kharcha same"] = (ch.status_code, doc["checked_status"], doc["return_date_history"][-1]["from"],
                                                                                doc["return_date_history"][-1]["to"], round(exp1 - exp0, 2))
        od2 = (await c.get("/api/deposits/overdue", headers=h)).json()
        out["5 not overdue any more after the new date"] = all(r["source_id"] != pid for r in od2["rows"])
        blank = await c.put(f"/api/payments/{pid}/return-date", json={"expected_return_date": None}, headers={**h, **key()})
        stranger = await c.put(f"/api/payments/{pid}/return-date", json={"expected_return_date": "2027-04-01"}, headers={**other, **key()})
        out["6 EMD date cannot be blanked; other company refused"] = (blank.status_code, stranger.status_code)
        drill = (await c.get("/api/simple-reports/company/partb-drilldown", params={"field": "jama_outstanding", "date_from": "2026-04-01", "date_to": today_ist()}, headers=h))
        rows = drill.json().get("rows", [])
        out["7 Jama Book: overdue first, date + 'X din overdue' columns"] = (drill.status_code, drill.json()["meta"]["columns"][-2:],
                                                                         [r.get("due_state") for r in rows[:2]], next((r["due_text"] for r in rows if r["source_id"] == rid), None))
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
