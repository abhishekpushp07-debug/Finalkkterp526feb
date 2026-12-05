"""Lean Phase 2 Checking audit (read-only): the Current Status drill-downs (every card line, every company, FY to today) list the
entries behind each number. A final Rejected entry may only appear at amount 0 and named REJECTED (reference lists); 2nd Opinion /
Unchecked entries are listed like Checked ones.
usage: checking_drills.py [CODE ...]"""
import os
import sys
import time
from collections import Counter

from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, "/app/backend/tests")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/app/backend")
from mask import show
from money_ledgers import API, owner_session

load_dotenv("/app/backend/.env")
FIELDS = ["bill_value", "non_supplier_cost", "other_cost", "pc_cost", "total_cost", "total_expense", "supplier_payment", "advance_to_supplier",
          "gross_received", "cheque_received", "retention_money", "income_from_source", "transfer_kharcha", "transfer_income", "transfer_net",
          "p2_receivables", "bg_amount", "interest_accrued"]


def main(codes):
    from rejected_rule import RULE_ON
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    status_of = {}
    for coll in RULE_ON:
        for d in db[coll].find({"checked_status": {"$in": ["rejected", "flagged"]}}, {"_id": 0, "id": 1, "checked_status": 1}):
            status_of[d["id"]] = (coll, d["checked_status"])
    problems, counts = [], Counter()
    period = {"date_from": "2026-04-01", "date_to": time.strftime("%Y-%m-%d")}
    for company in db.companies.find({"code": {"$in": codes}} if codes else {}, {"_id": 0, "id": 1, "code": 1}):
        session = owner_session(db, company)
        if session is None:
            continue
        for field in FIELDS:
            r = session.get(f"{API}/simple-reports/company/partb-drilldown", params={**period, "field": field}, timeout=180)
            if r.status_code != 200:
                counts[f"http_{r.status_code}"] += 1
                continue
            counts["drilldowns"] += 1
            for row in r.json().get("rows", []):
                counts["rows"] += 1
                ids = {v for k, v in row.items() if isinstance(v, str) and (k in ("source_id", "id", "entity_id") or k.endswith("_source_id"))}
                for sid in ids:
                    if sid in status_of:
                        coll, status = status_of[sid]
                        counts[f"listed_{status}"] += 1
                        named = str(row.get("status", "")).upper() == "REJECTED" and not row.get("amount")
                        if status == "rejected" and not named:   # shown at 0 and named Rejected = visible, counts nothing
                            problems.append(f"{company['code']} {field}: final Rejected {coll} {sid[:8]} counted ({row.get('amount')})")
                        counts["rejected_shown_at_0"] += status == "rejected" and named
    print("counts", dict(counts), "problems", len(problems))
    if problems:
        print(show(problems, 12))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
