"""Pocket A2: the whole Universal Report (every chapter) read in-process with one code copy, nothing saved.
Usage: cd <backend of the code to read with> && python /app/backend/tests/tools/p21_universal_snap.py OUT.json"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.getcwd())
sys.path.insert(0, "/app/backend/tests/tools")
from p21_full_compare import clean  # noqa: E402

CODES = ("ST7301", "FU1750")


async def main(path):
    import server  # noqa: F401  (same start-up imports as the app)
    from deps import raw_db
    from universal_book import book
    from universal_book.filters import BookState
    out = {}
    for code in CODES:
        c = await raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1})
        user = await raw_db.users.find_one({"company_id": c["id"], "is_owner": True}, {"_id": 0})
        data = await book.build(user, BookState(date_from="2026-04-01", date_to="2026-11-28"))
        data["meta"].pop("ref", None)
        out[code] = clean(data)
        print(code, "chapters", len(data["sections"]), "failed", data["meta"]["failed"])
    json.dump(out, open(path, "w"), sort_keys=True, default=str)


asyncio.run(main(sys.argv[1]))
