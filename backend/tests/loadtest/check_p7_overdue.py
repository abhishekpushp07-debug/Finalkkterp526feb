"""Pocket 7: CA-link overdue jama. Read only (ST7301). A link shared for 1-10 Nov: the 55 jama given 2 Nov, due 20 Nov, is overdue TODAY and shows,
with overdue days counted to today; amounts only to the shared end (a refund after the end never shows)."""
import asyncio
import os
import sys

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import maker_peek  # noqa: E402

db = maker_peek.sync


async def main():
    from deposit_return import overdue, today_ist
    from jama_book import jama_rows
    c = db.companies.find_one({"code": "ST7301"})["id"]
    owner = db.users.find_one({"company_id": c, "is_owner": True}, {"_id": 0})
    link = {**owner, "ca_lens": {"date_from": "2026-11-01", "date_to": "2026-11-10"}}
    o = await overdue(link)
    due20 = [r for r in o["rows"] if r["expected_return_date"] == "2026-11-20"]
    sites = db.sites.distinct("id", {"company_id": c})
    six = [r for r in await jama_rows(c, sites, "2026-12-06", today_ist()) if r["date"] == "2026-12-06" and r["given"] == 100]
    return {"1 link 1-10 Nov: due 20 Nov counted as overdue today": (len(due20), due20[0]["overdue_days"] if due20 else None, o["as_of"], o["amounts_upto"]),
            "2 every row given inside the shared period": all("2026-11-01" <= r["date"] <= "2026-11-10" for r in o["rows"]),
            "3 amounts to 6 Dec: 7 Dec refunds not seen": [(r["amount"], r["returned"]) for r in six][:2]}


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
