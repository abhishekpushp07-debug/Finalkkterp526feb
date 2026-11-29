"""Diagnostic (read-only): the Universal Report's "Data checks" for the test companies, read in-process. Nothing is saved."""
import asyncio
import os
import sys

sys.path.insert(0, os.getcwd())


async def main(codes):
    import server  # noqa: F401
    from deps import raw_db
    from universal_book import book
    from universal_book.filters import BookState
    for code in codes:
        c = await raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1})
        user = await raw_db.users.find_one({"company_id": c["id"], "is_owner": True}, {"_id": 0})
        data = await book.build(user, BookState(date_from="2026-04-01", date_to="2026-11-29"))
        checks = next(s for s in data["sections"] if s["key"] == "checks")
        print(code, "chapters", len(data["sections"]), "failed", data["meta"]["failed"], "checks", checks["checks"])
        for block in checks["blocks"]:
            for row in block.get("rows") or []:
                if "result" in row and row["result"] != "Ties":
                    print("   NOT TIED:", row["check"], row["book"], row["source"], row.get("note"))
        fam = [r for s in data["sections"] for blk in s["blocks"] for r in (blk.get("rows") or []) if isinstance(r, dict) and r.get("kind") == "Salary TDS (to deposit)"]
        print("   family rows:", fam)

asyncio.run(main(sys.argv[1:] or ["ST7301", "FU1750"]))
