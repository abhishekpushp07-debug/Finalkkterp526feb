"""Diagnostic (read-only): why the CA Master Book's Bank Book check is / is not shown for a company and period."""
import asyncio
import sys

sys.path.insert(0, "/app/backend")
from deps import raw_db  # noqa: E402
from ca_book.reports import Desk, PAID  # noqa: E402
from audit_book import BANK  # noqa: E402
from supplier_settlement import money  # noqa: E402


async def main(code, start, end):
    company = await raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1})
    owner = await raw_db.users.find_one({"company_id": company["id"], "is_owner": True}, {"_id": 0})
    owner["is_super_admin"] = True
    owner.setdefault("permission_keys", [])
    d = await Desk(owner, start, end).load()
    banked = lambda keys: money(sum(r["amount"] for key in keys for r in d.rows[key] if r["mode"] == BANK))  # noqa: E731
    print(code, start, end, "tie", d.bank_tie, "check", d.check)
    print("  banked paid", banked(PAID), "banked received", banked(("govt", "received")))
    for key in PAID:
        print("   ", key, money(sum(r["amount"] for r in d.rows[key] if r["mode"] == BANK)), len(d.rows[key]))
    lines = (await d.book.bank())["lines"]
    for coll, docs in lines.items():
        print("    bank source", coll, len(docs))

asyncio.run(main(*sys.argv[1:4]))
