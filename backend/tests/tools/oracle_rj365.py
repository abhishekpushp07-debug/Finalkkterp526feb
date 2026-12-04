import asyncio, os
from dotenv import dotenv_values
from motor.motor_asyncio import AsyncIOMotorClient
env = dotenv_values("/app/backend/.env")
db = AsyncIOMotorClient(env["MONGO_URL"])[env["DB_NAME"]]

async def main():
    comp = await db.bills.find_one({"id": "fe844379-8541-4810-9ace-2bed919002ae"}, {"_id": 0, "company_id": 1}); comp = {"id": comp["company_id"]}
    cid = comp["id"]
    for pid in ("effa4e18-685c-44e6-97c0-aaf7b0ea38a3", "75781069-e88d-4795-a3ab-a9d3648a7933", "46913034-8e9a-4483-8d58-4c8873aebd6a"):
        bills = await db.bills.find({"company_id": cid, "party_id": pid}, {"_id": 0, "bill_no": 1, "grand_total": 1, "status": 1, "checked_status": 1, "bill_type": 1, "document_type": 1}).to_list(1000)
        cnt = [b for b in bills if b.get("status") != "cancelled" and b.get("checked_status") != "rejected" and b.get("bill_type") != "site_transfer_bill" and b.get("document_type") != "site_to_site"]
        print(pid[:8], "all", len(bills), "counting", len(cnt), "sum counting", round(sum(b.get("grand_total") or 0 for b in cnt), 2),
              "rejected", [(b["bill_no"], b.get("grand_total")) for b in bills if b.get("checked_status") == "rejected"])
    from collections import Counter
    c = Counter([b.get("checked_status") async for b in db.bills.find({"company_id": cid}, {"checked_status": 1})])
    print("status counts", c)
    # other modules: any rejected payments/challans/expenses (should still count = unchanged)
    for col in ("payments", "challans", "expenses"):
        print(col, "rejected:", await db[col].count_documents({"company_id": cid, "checked_status": "rejected"}))
asyncio.run(main())
