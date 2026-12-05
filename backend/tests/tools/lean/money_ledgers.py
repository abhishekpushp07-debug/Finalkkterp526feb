"""Lean Phase 2 money audit (read-only): every party of every company, its ledger against itself and against the dues reports.
Inside the ledger:  opening + debits - credits = closing; summary debits / credits = the rows; each row's running balance;
                    due - advance = closing; ledger complete (no cut-off).
Against reports:    Dues & Advance Book, Site parties (concurrent-parties), Total party dues, Party aggregate: balance = - closing.
All as of one date (the Dues Book's own as_of). Prints counts + at most 15 problem lines. usage: money_ledgers.py [CODE ...]"""
import os
import sys
from collections import Counter

from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, "/app/backend/tests")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import login_session
from mask import show

load_dotenv("/app/backend/.env")
API = "http://localhost:8001/api"
CENT = 0.011


def owner_session(db, company):
    owner = db.users.find_one({"company_id": company["id"], "is_owner": True}, {"_id": 0, "phone": 1})
    return login_session(company["code"], owner["phone"]) if owner and owner.get("phone") else None


def ledger_checks(code, party, data, problems, counts):
    s, rows = data["summary"], data["entries"]
    name = f"{code} {party.get('party_type')} {party['id'][:8]}"
    debit, credit = sum(r.get("debit") or 0 for r in rows), sum(r.get("credit") or 0 for r in rows)
    if not data.get("entries_complete", True) or data.get("has_more"):
        problems.append(f"{name}: ledger not complete"); counts["incomplete"] += 1
    if abs(s["opening_balance"] + s["total_debit"] - s["total_credit"] - s["closing_balance"]) > CENT:
        problems.append(f"{name}: opening+debit-credit != closing"); counts["closing_math"] += 1
    if abs(debit - s["total_debit"]) > CENT or abs(credit - s["total_credit"]) > CENT:
        problems.append(f"{name}: rows {debit:.2f}/{credit:.2f} != summary {s['total_debit']}/{s['total_credit']}"); counts["summary_rows"] += 1
    running = s["opening_balance"]
    for r in rows:
        running += (r.get("debit") or 0) - (r.get("credit") or 0)
        if "balance" in r and abs(r["balance"] - running) > CENT:
            problems.append(f"{name}: running balance breaks at {r.get('ref_no')}"); counts["running"] += 1
            break
    if abs((s.get("due_amount") or 0) - (s.get("advance_amount") or 0) - s["closing_balance"]) > CENT:
        problems.append(f"{name}: due-advance != closing"); counts["due_advance"] += 1


def audit(db, company, problems, counts):
    session = owner_session(db, company)
    if session is None:
        counts["no_owner"] += 1
        return
    book = session.get(f"{API}/dues-advance-book", params={"show": "all"}, timeout=180).json()
    as_of = book["as_of"]
    dues = {p["id"]: p for t in book.get("types", []) for p in t.get("parties", [])}
    cp = session.get(f"{API}/simple-reports/company/concurrent-parties",
                     params={"date_from": "2000-01-01", "date_to": as_of, "site_ids": "all"}, timeout=180)
    if cp.status_code != 200:
        problems.append(f"{company['code']}: Site parties HTTP {cp.status_code}")
    cps = {p["party_id"]: p for p in cp.json().get("parties", [])} if cp.status_code == 200 else {}
    reports = {}   # name -> {party_id: balance as "- closing"}
    for name, url, params, pick in (
            ("Total party dues", "/simple-reports/company/total-party-dues", {"date_to": as_of}, lambda i: i["subtotal"]["status"]),
            ("Party aggregate", "/simple-reports/company/party-individual-aggregate", {"date_from": "2000-01-01", "date_to": as_of},
             lambda i: i["subtotal"]["balance"])):
        r = session.get(API + url, params=params, timeout=180)
        if r.status_code != 200:
            problems.append(f"{company['code']}: {name} HTTP {r.status_code}")
        else:
            reports[name] = {i["party_id"]: pick(i) for t in r.json().get("party_types", []) for i in t.get("individuals", [])}
    for party in db.parties.find({"company_id": company["id"]}, {"_id": 0, "id": 1, "party_type": 1}):
        r = session.get(f"{API}/ledgers/{party['id']}", params={"to_date": as_of, "page_size": 10000}, timeout=120)
        if r.status_code != 200:
            problems.append(f"{company['code']} {party['id'][:8]}: ledger HTTP {r.status_code}")
            continue
        data = r.json()
        counts["ledgers"] += 1
        ledger_checks(company["code"], party, data, problems, counts)
        closing = data["summary"]["closing_balance"]
        tag = f"{company['code']} {party.get('party_type')} {party['id'][:8]}"
        if party["id"] in dues:
            counts["vs_dues_book"] += 1
            if abs(dues[party["id"]]["balance"] + closing) >= 0.005:
                problems.append(f"{tag}: Dues Book {dues[party['id']]['balance']} vs -closing {-closing}"); counts["dues_book"] += 1
        for name, balances in reports.items():
            if party["id"] in balances:
                counts[f"vs_{name}"] += 1
                if abs(balances[party["id"]] + closing) >= 0.005:
                    problems.append(f"{tag}: {name} {balances[party['id']]} vs -closing {-closing}"); counts[name] += 1
        if party["id"] in cps:
            counts["vs_site_parties"] += 1
            if abs(cps[party["id"]]["balance"] + closing) >= 0.005:
                problems.append(f"{tag}: Site parties {cps[party['id']]['balance']} vs -closing {-closing}"); counts["site_parties"] += 1


def main(codes):
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    query = {"code": {"$in": codes}} if codes else {}
    problems, counts = [], Counter()
    for company in db.companies.find(query, {"_id": 0, "id": 1, "code": 1}):
        audit(db, company, problems, counts)
    print("counts", dict(counts))
    print("problems", len(problems))
    if problems:
        print(show(problems, 15))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
