"""Print the salary payout fixture state (both faces, slip paid / balance, cash line)."""
import asyncio, json, os
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
load_dotenv("/app/backend/.env")
FX = json.load(open("/app/test_reports/salrj/fixture.json"))
async def main():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    for key in ("F1", "F2", "F3", "F3_original", "F4"):
        s = await db.salary_payments.find_one({"id": FX[key]}, {"_id": 0})
        p = await db.payments.find_one({"id": s.get("source_payment_id")}, {"_id": 0})
        slip = await db.salary_slips.find_one({"id": s["slip_id"]}, {"_id": 0, "paid_amount": 1, "balance": 1, "net_salary": 1, "payment_status": 1})
        leg = await db.roznamcha_entries.find_one({"source_payment_id": p["id"]}, {"_id": 0, "amount": 1, "entry_type": 1, "source_rejected": 1}) if p else None
        print(key, s["pay_no"], s["amount"], s.get("checked_status"), s.get("status"), bool(s.get("reversal_id")), "| line", p and (p["payment_no"], p.get("checked_status"), p.get("status"), bool(p.get("reversal_id"))), "| slip", slip, "| leg", leg)
    w = await db.roznamcha_wallets.find_one({"id": "6a1cab7b-4948-4cc7-8121-d01a2a8f6c70"}, {"_id": 0, "current_balance": 1})
    print("wallet", w)
asyncio.run(main())
