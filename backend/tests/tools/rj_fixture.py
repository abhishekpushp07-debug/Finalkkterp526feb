"""Phase 2 fixture: final Reject (two checkers: Step Checker, then Step Checker Two) of chosen ST7301 entries, made by Step1 Owner.
Usage: python tests/tools/rj_fixture.py MODULE:ENTRY_NO_OR_ID ...   e.g. bills:BILL00227/2026-27
Other company: RJ_COMPANY=WA2606 RJ_FIRST=9111102607 RJ_SECOND=9111102608 python tests/tools/rj_fixture.py expenses:EXP00003/2026-27"""
import os
import sys
import time
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

CODE, FIRST, SECOND = (os.environ.get(k, d) for k, d in (("RJ_COMPANY", "ST7301"), ("RJ_FIRST", "9111107303"), ("RJ_SECOND", "9111107304")))
NUMBER = {"bills": "bill_no", "challans": "challan_no", "payments": "payment_no", "expenses": "expense_no", "p2_receipts": "receipt_no",
          "p2_deals": "deal_no", "other_income": "income_no", "govt_receipts": "receipt_no"}


def entry_id(s, module, ref):
    import asyncio
    from dotenv import load_dotenv
    from motor.motor_asyncio import AsyncIOMotorClient
    load_dotenv("/app/backend/.env")

    async def find():
        db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
        co = await db.companies.find_one({"code": CODE}, {"_id": 0, "id": 1})
        doc = await db[module].find_one({"company_id": co["id"], "$or": [{"id": ref}, {NUMBER.get(module, "entry_no"): ref}]}, {"_id": 0, "id": 1})
        return doc["id"]
    return asyncio.run(find())


def decide(person, picks, words):
    sid = str(uuid.uuid4())
    for module, eid in picks:
        r = person.post(f"{BASE_URL}/api/checking/{module}/{eid}/open", json={"page_session_id": sid})
        assert r.status_code == 200, r.text
    time.sleep(31)
    for module, eid in picks:
        r = person.post(f"{BASE_URL}/api/checking/{module}/{eid}/verify",
                        json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": f"TEST RJ phase2 fixture: {words}"})
        print(module, eid, r.status_code, r.json().get("checked_status"), r.json().get("message") or r.json().get("detail"))


if __name__ == "__main__":
    first, second = login_session(CODE, FIRST), login_session(CODE, SECOND)
    picks = [(arg.split(":", 1)[0], entry_id(first, *arg.split(":", 1))) for arg in sys.argv[1:]]
    decide(first, picks, "first reject")
    decide(second, picks, "second opinion, final")
