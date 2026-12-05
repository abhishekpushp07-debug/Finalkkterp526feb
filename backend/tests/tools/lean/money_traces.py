"""Lean Phase 2 money audit (read-only): Site trace for every company (grand total) and every site — each card line equals its own
listed entries, and every bridge (Total expense excl suppl, Total Expense, Status) adds up. usage: money_traces.py [CODE ...]"""
import os
import sys
from collections import Counter

from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, "/app/backend/tests")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mask import show
from money_ledgers import API, owner_session

load_dotenv("/app/backend/.env")


def main(codes):
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    problems, counts = [], Counter()
    for company in db.companies.find({"code": {"$in": codes}} if codes else {}, {"_id": 0, "id": 1, "code": 1}):
        session = owner_session(db, company)
        if session is None:
            continue
        sites = [(None, "All sites")] + [(s["id"], s["name"]) for s in db.sites.find({"company_id": company["id"]}, {"_id": 0, "id": 1, "name": 1})]
        for site_id, name in sites:
            r = session.get(f"{API}/simple-reports/company/site-trace", params={"site_id": site_id} if site_id else {}, timeout=180)
            if r.status_code != 200:
                counts[f"http_{r.status_code}"] += 1
                if r.status_code != 404:
                    problems.append(f"{company['code']} {name}: trace HTTP {r.status_code}")
                continue
            d = r.json()
            counts["traces"] += 1
            for line in d["lines"]:
                counts["lines"] += 1
                if line["difference"] not in (None, 0):
                    problems.append(f"{company['code']} {name[:18]} line {line['field']} differs {line['difference']}")
            for b in d["bridges"]:
                counts["bridges"] += 1
                if not b["matches"]:
                    problems.append(f"{company['code']} {name[:18]} bridge '{b['label'][:30]}' differs {b['difference']}")
    print("counts", dict(counts), "problems", len(problems))
    if problems:
        print(show(problems, 15))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
