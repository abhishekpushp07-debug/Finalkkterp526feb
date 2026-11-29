import asyncio, json
from deps import raw_db as db
async def main():
    for code in ["ST7301","WA2606","FU1750","NI0901","JO2026"]:
        c = await db.companies.find_one({"code": code}, {"_id":0,"id":1})
        cid = c["id"]
        n = await db.salary_slips.count_documents({"company_id": cid})
        t = await db.salary_slips.count_documents({"company_id": cid, "deductions.code": "salary_tds"})
        print(code, cid, "slips", n, "with salary_tds", t)
    s = await db.salary_slips.find_one({"deductions.code": "salary_tds"}, {"_id":0})
    print(json.dumps(s, default=str, indent=1)[:3500])
    print([n for n in await db.list_collection_names() if "salary" in n or "staff" in n or "withhold" in n or "tds" in n])
asyncio.run(main())
