"""Owner-confirmed clean-up (2026-11-19): items, units, item categories, bills, challans, stock,
parties, their payments/ledger, roznamcha and expense entries. Nothing else is touched.

Loans, FD/BG, P2, govt receipts, salary and staff advances stay, and so does every party they refer to.

    python tools/reset_business_data.py --company FU1750            # dry run
    python tools/reset_business_data.py --company FU1750 --apply    # deletes (mongodump first)
"""
import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

REMOVE = [
    "items", "units", "item_categories", "item_supplier_mappings", "item_unit_mappings",
    "challans", "bills", "bill_retention_events", "bill_withholding_remittances",
    "inventory_stock", "stock_transactions", "stock_counts", "stock_transfers",
    "site_transfers", "site_transfers_v2", "site_transfer_bills", "transfer_accounting",
    "roznamcha_expenses", "roznamcha_transfers", "daily_summary",
]
ATTACHED_MODULES = ["bills", "challans", "expenses", "roznamcha_expenses", "stock_transactions"]
EMPTIED_SERIES = ["challan", "bill", "grn", "consumption", "return_in", "site_transfer", "transfer_out", "transfer_in",
                  "opening_stock", "adjustment_minus", "adjustment_plus", "stock_count"]
PARTY_REFS = [("salary_staff", "masters_party_id"), ("loans_v2", "lender_party_id"), ("p2_deals", "counterparty_party_id"),
              ("p2_expenses", "party_id"), ("govt_receipts", "party_id"), ("staff_advances", "staff_party_id"),
              ("staff_advance_settlements", "staff_party_id"), ("opening_balances", "staff_party_id"),
              ("fd_master", "party_id"), ("bg_master", "party_id"), ("bg_master", "beneficiary_party_id"),
              ("roznamcha_wallets", "owner_id")]
BILL_OPENINGS = ["supplier_retention", "supplier_tax", "stock"]
OWN_SOURCE_PAYMENTS = ["staff_advance", "staff_salary", "loan_repayment"]


def reset(db, company, apply):
    scope = {"company_id": company["id"]}
    existing = set(db.list_collection_names())
    report = {}

    def remove(name, query, label=None):
        if name not in existing:
            return
        count = db[name].count_documents(query)
        if count:
            report[label or name] = count
            if apply:
                db[name].delete_many(query)

    kept = set()
    for name, field in PARTY_REFS:
        if name in existing:
            kept.update(p for p in db[name].distinct(field, scope) if p)
    kept = [p for p in db.parties.distinct("id", {**scope, "id": {"$in": list(kept)}})]
    report["parties kept (used by loans/salary/P2/wallets)"] = len(kept)

    # A payment goes with its party; loan, salary and advance payments belong to modules that stay.
    paid = {**scope, "source_loan_id": None, "source_salary_slip_id": None,
            "payment_type": {"$nin": OWN_SOURCE_PAYMENTS}, "party_id": {"$nin": kept}}
    going_payments = db.payments.distinct("id", paid)
    # Salary mirrors in expenses belong to the salary module; every other expense entry goes.
    spent = {**scope, "salary_payment_id": None, "salary_slip_id": None}
    going_expenses = db.expenses.distinct("id", spent)
    # Cash entries of a P2 receipt or of a payment/expense that stays are kept; the rest of the roznamcha goes.
    cash = {**scope, "$nor": [
        {"source_module": "p2"},
        {"source_module": "payments", "source_payment_id": {"$nin": going_payments}},
        {"source_module": "expenses", "source_expense_id": {"$nin": going_expenses}}]}

    remove("payments", paid)
    remove("expenses", spent)
    remove("roznamcha_entries", cash)
    remove("opening_balances", {**scope, "$or": [{"kind": {"$in": BILL_OPENINGS}}, {"kind": "party", "entity_id": {"$nin": kept}}]})
    remove("parties", {**scope, "id": {"$nin": kept}})
    for name in REMOVE:
        remove(name, scope)
    attached = {**scope, "$or": [{"module": {"$in": ATTACHED_MODULES}}, {"module": "payments", "entity_id": {"$in": going_payments}}]}
    for name in ("verification_audit", "uploaded_files", "upload_sessions"):
        remove(name, attached)
    series = list(EMPTIED_SERIES)
    series += ["expense"] if not db.expenses.count_documents({**scope, "id": {"$nin": going_expenses}}) else []
    remove("number_series", {**scope, "series_type": {"$in": series}})
    if apply:  # same formula as wallet_sources.balance_of
        for wallet in db.roznamcha_wallets.find(scope, {"_id": 0, "id": 1, "opening_balance": 1}):
            net = sum(e["amount"] if e["entry_type"] == "CREDIT" else -e["amount"]
                      for e in db.roznamcha_entries.find({**scope, "wallet_id": wallet["id"]}, {"_id": 0, "amount": 1, "entry_type": 1}))
            db.roznamcha_wallets.update_one({**scope, "id": wallet["id"]},
                                            {"$set": {"current_balance": round((wallet.get("opening_balance") or 0) + net, 2)}})
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--company", required=True, action="append", help="company code; repeat for several")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    from pymongo.uri_parser import parse_uri
    hosts = sorted({node[0] for node in parse_uri(os.environ["MONGO_URL"])["nodelist"]})
    host = ", ".join(hosts)
    if args.apply and any(h not in ("localhost", "127.0.0.1") for h in hosts):
        sys.exit(f"Refusing to delete on {host}: this clean-up was confirmed for the preview database only")
    client = MongoClient(os.environ["MONGO_URL"])
    client.admin.command("ping")
    db = client[os.environ["DB_NAME"]]
    for code in args.company:
        company = db.companies.find_one({"code": code}, {"_id": 0, "id": 1, "name": 1, "code": 1})
        if not company:
            sys.exit(f"No company with code {code}")
        report = reset(db, company, args.apply)
        print(f"{'REMOVED' if args.apply else 'WOULD REMOVE'} for {company['code']} ({company['name']}) on {host}:")
        for name, count in report.items():
            print(f"  {name:52s} {count}")


if __name__ == "__main__":
    main()
