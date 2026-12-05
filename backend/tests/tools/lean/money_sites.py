"""Lean Phase 2 money audit (read-only): Current Status site table, two figures worked out by hand from the stored entries.
  total_bill_value : sum of bill grand_total, bill_type not 'site_transfer_bill', not cancelled, not final Rejected, dated in period
  gross_received   : sum of govt receipt gross_amount, not final Rejected, dated in period
Every company, every site, FY 2026-27 to today. usage: money_sites.py [CODE ...]"""
import os
import sys
import time
from collections import Counter, defaultdict

from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, "/app/backend/tests")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mask import show
from money_ledgers import API, owner_session

load_dotenv("/app/backend/.env")
START, END = "2026-04-01", time.strftime("%Y-%m-%d")


def by_hand(db, cid):
    out = defaultdict(lambda: defaultdict(float))
    for b in db.bills.find({"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}, "status": {"$nin": ["cancelled", "deleted"]},
                            "checked_status": {"$ne": "rejected"}, "bill_date": {"$gte": START, "$lte": END}},
                           {"_id": 0, "site_id": 1, "grand_total": 1}):
        out[b.get("site_id")]["total_bill_value"] += b.get("grand_total") or 0
    for r in db.govt_receipts.find({"company_id": cid, "checked_status": {"$ne": "rejected"}, "receipt_date": {"$gte": START, "$lte": END}},
                                   {"_id": 0, "site_id": 1, "gross_amount": 1}):
        out[r.get("site_id")]["gross_received"] += r.get("gross_amount") or 0
    return out


def main(codes):
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    problems, counts = [], Counter()
    for company in db.companies.find({"code": {"$in": codes}} if codes else {}, {"_id": 0, "id": 1, "code": 1}):
        session = owner_session(db, company)
        if session is None:
            continue
        table = session.get(f"{API}/dashboard/company-report/current_status_v1", params={"from_date": START, "to_date": END}, timeout=180).json()
        hand = by_hand(db, company["id"])
        for row in table.get("site_table", []):
            for field in ("total_bill_value", "gross_received"):
                counts["figures"] += 1
                want = round(hand[row["site_id"]][field], 2)
                if abs((row.get(field) or 0) - want) > 0.011:
                    problems.append(f"{company['code']} {row.get('site_name')} {field}: report {row.get(field)} vs by hand {want}")
    print("counts", dict(counts), "problems", len(problems))
    if problems:
        print(show(problems, 15))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
