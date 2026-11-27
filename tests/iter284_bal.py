# Read-only helper: WA2606 wallet balances + counts (iteration 284)
import asyncio, os, sys
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
load_dotenv('/app/backend/.env')

async def main():
    db = AsyncIOMotorClient(os.environ['MONGO_URL'])[os.environ['DB_NAME']]
    co = await db.companies.find_one({"code": "WA2606"}, {"_id": 0, "id": 1})
    cid = co["id"]
    async for w in db.roznamcha_wallets.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}):
        rows = await db.roznamcha_entries.aggregate([{"$match": {"company_id": cid, "wallet_id": w["id"]}},
            {"$group": {"_id": None, "n": {"$sum": {"$cond": [{"$eq": ["$entry_type", "CREDIT"]}, "$amount", {"$multiply": ["$amount", -1]}]}}}}]).to_list(1)
        print(w["name"], w["id"], round(rows[0]["n"], 2) if rows else 0)
    print("advances", await db.staff_advances.count_documents({"company_id": cid}))
    print("advances TEST284", await db.staff_advances.count_documents({"company_id": cid, "remarks": {"$regex": "TEST284"}}))
    async for l in db.loans_v2.find({"company_id": cid, "status": "active"}, {"_id": 0, "id": 1, "loan_no": 1, "lender_name": 1, "loan_number": 1}).limit(20):
        print("loan", l)
    if len(sys.argv) > 1:
        async for e in db.roznamcha_entries.find({"company_id": cid, "narration": {"$regex": sys.argv[1]}}, {"_id": 0, "wallet_id": 1, "amount": 1, "entry_type": 1, "narration": 1}).sort("created_at", -1).limit(5):
            print("entry", e)

asyncio.run(main())
