"""Phase 3 salary payout fixture (ST7301, TEST data): final Reject (Step Checker, then Step Checker Two) of
F1 SPAY00058 (bank, via its salary face), F2 SPAY00055 (bank, via its payments face), F3 SPAY00104 (reversal of SPAY00103, salary face)
and F4 a fresh TEST cash payout of 100 from TEST P9 Office Cash (salary face). Writes /app/test_reports/salrj/fixture.json. Run once."""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import BASE_URL, login_session  # noqa: E402
from rj_fixture import decide  # noqa: E402

OUT = "/app/test_reports/salrj/fixture.json"
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
if os.path.exists(OUT):
    sys.exit(f"{OUT} exists: fixture already made")
os.makedirs(os.path.dirname(OUT), exist_ok=True)


def by_no(pay_no):
    import asyncio
    from dotenv import load_dotenv
    from motor.motor_asyncio import AsyncIOMotorClient
    load_dotenv("/app/backend/.env")

    async def find():
        db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
        co = await db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1})
        return await db.salary_payments.find_one({"company_id": co["id"], "pay_no": pay_no}, {"_id": 0, "id": 1, "source_payment_id": 1})
    return asyncio.run(find())


owner = login_session("ST7301", "9111107301")
r = owner.post(f"{BASE_URL}/api/salary-v2/payments", json={"slip_id": "b51d1ef4-0add-47f9-b113-41ec9b29dc05", "amount": 100, "payment_date": TODAY,
                                                            "payment_mode": "cash", "pay_from_wallet_id": "6a1cab7b-4948-4cc7-8121-d01a2a8f6c70",
                                                            "remarks": "TEST salrj cash payout"}, timeout=110)
assert r.status_code == 200, r.text
f1, f2, f3 = by_no("SPAY00058/2026-27"), by_no("SPAY00055/2026-27"), by_no("SPAY00104/2026-27")
fx = {"date": TODAY, "F1": f1["id"], "F2": f2["id"], "F2_line": f2["source_payment_id"], "F3": f3["id"], "F3_original": by_no("SPAY00103/2026-27")["id"],
      "F4": r.json()["payment"]["id"], "F4_line": r.json()["payment"]["source_payment_id"]}
json.dump(fx, open(OUT, "w"), indent=1)
picks = [("salary_payments", fx["F1"]), ("payments", fx["F2_line"]), ("salary_payments", fx["F3"]), ("salary_payments", fx["F4"])]
first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
decide(first, picks, "first reject")
decide(second, picks, "second opinion, final")
print(json.dumps(fx, indent=1))
