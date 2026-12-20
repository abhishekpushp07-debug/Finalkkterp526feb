"""Lean Phase 2 money audit, number by number (read-only): each party ledger row that comes from a bill or a payment carries
that entry's own amount, and every bill / payment that counts (not Rejected, not cancelled) is in its party's ledger exactly once.
  bill row      : the bill's own 'bill' row = its grand_total (withholding / tax remittance rows are separate lines)
  payment rows  : all ledger rows of the payment add up to its amount (cash + TDS rows, split salary rows, reversals)
  missing/extra : counting entries not in the ledger / ledger rows whose entry does not count
usage: money_sources.py [CODE ...]   Prints counts + at most 15 problem lines (masked)."""
import os
import sys
from collections import Counter, defaultdict

from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, "/app/backend/tests")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mask import show
from money_ledgers import API, owner_session

load_dotenv("/app/backend/.env")
LIVE = {"status": {"$nin": ["cancelled", "deleted", "CANCELLED"]}, "checked_status": {"$ne": "rejected"}}


def sources(db, cid):   # salary lines of a final Rejected slip count nowhere (salary_rejects.py), like the slip itself
    bills, pays, gone = defaultdict(dict), defaultdict(dict), {s["id"] for s in db.salary_slips.find({"company_id": cid, "checked_status": "rejected"}, {"id": 1})}
    for b in db.bills.find({"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}, **LIVE},
                           {"_id": 0, "id": 1, "party_id": 1, "grand_total": 1, "bill_no": 1}):
        bills[b.get("party_id")][b["id"]] = b
    for p in db.payments.find({"company_id": cid, "source_salary_slip_id": {"$nin": list(gone)}, **LIVE}, {"_id": 0, "id": 1, "party_id": 1, "amount": 1, "payment_no": 1, "source_loan_payment_id": 1, "source_module": 1}):
        pays[p.get("party_id")][p["id"]] = p
    return bills, pays


def audit(db, company, problems, counts):
    session = owner_session(db, company)
    if session is None:
        return
    bills, pays = sources(db, company["id"])
    for party in db.parties.find({"company_id": company["id"]}, {"_id": 0, "id": 1, "party_type": 1}):
        data = session.get(f"{API}/ledgers/{party['id']}", params={"page_size": 10000}, timeout=120).json()
        tag = f"{company['code']} {party.get('party_type')} {party['id'][:8]}"
        rows_by = defaultdict(list)
        for r in data.get("entries", []):
            rows_by[(r.get("entity_type"), r.get("entity_id"))].append(r)
        counts["parties"] += 1
        for kind, docs, amount_key, number_key in (("bill", bills.get(party["id"], {}), "grand_total", "bill_no"),
                                                   ("payment", pays.get(party["id"], {}), "amount", "payment_no")):
            for eid, doc in docs.items():
                rows = rows_by.get((kind, eid), [])   # one entry may show as one row (bill / payment / advance / payment_reversal ...)
                counts[f"{kind}s"] += 1
                if not rows:
                    if kind == "payment" and doc.get("source_loan_payment_id"):
                        counts["loan_payment_rows_elsewhere"] += 1   # shown as the loan's own row
                        continue
                    problems.append(f"{tag}: counting {kind} {doc.get(number_key)} not in ledger"); counts["missing"] += 1
                    continue
                if kind == "bill":   # the bill row itself; withholding / tax remittance rows of the bill are their own lines
                    shown = sum((r.get("debit") or 0) + (r.get("credit") or 0) for r in rows if r.get("type") == "bill")
                else:                # cash + TDS rows, split salary rows, reversals: together they are the payment
                    shown = abs(sum((r.get("debit") or 0) - (r.get("credit") or 0) for r in rows))
                if abs(shown - abs(doc.get(amount_key) or 0)) > 0.011:
                    problems.append(f"{tag}: {kind} {doc.get(number_key)} row {shown} != entry {doc.get(amount_key)} rows {[r.get('type') for r in rows]}"); counts["amount"] += 1
            for etype, eid in rows_by:
                if etype == kind and eid not in docs:
                    problems.append(f"{tag}: ledger {kind} row for an entry that does not count ({eid[:8]})"); counts["extra"] += 1


def main(codes):
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    problems, counts = [], Counter()
    for company in db.companies.find({"code": {"$in": codes}} if codes else {}, {"_id": 0, "id": 1, "code": 1}):
        audit(db, company, problems, counts)
    print("counts", dict(counts))
    groups = Counter()
    for line in problems:   # "CODE type id: what ..." -> (party type, what, entry prefix)
        head, what = line.split(": ", 1)
        words = what.split(" ")
        prefix = next((w[:3] for w in words if w[:3].isalpha() and w[3:5].isdigit()), "-")
        groups[(head.split(" ")[1], " ".join(words[:2]) if words[0] == "counting" else words[0] + " " + words[-1].split("(")[0][:12], prefix)] += 1
    print("problems", len(problems), "groups", groups.most_common(12))
    if problems:
        print(show(problems, 15))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
