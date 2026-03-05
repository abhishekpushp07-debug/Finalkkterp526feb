"""
MongoDB Integrity Scanner — SitePe ERP
=======================================
Read-only corruption detector. Checks:
  1. Missing required fields
  2. Negative amounts (impossible in accounting)
  3. Orphan references (FK → non-existent parent)
  4. Duplicate IDs (UUID uniqueness)
  5. Data type violations (amount is str, date is int, etc.)
  6. Zero-amount financial records (suspicious)
  7. Future-dated records (data quality)
  8. Cross-collection consistency (bills.paid_amount <= grand_total)

Run: cd /app/backend && python tools/mongo_integrity_scan.py
"""
import pymongo
from datetime import datetime, timezone
from collections import defaultdict

db = pymongo.MongoClient("mongodb://localhost:27017")["test_database"]

FAIL = 0
WARN = 0
PASS_COUNT = 0
findings = []


def fail(msg, example=None):
    global FAIL
    FAIL += 1
    findings.append(("FAIL", msg, example))
    print(f"  FAIL: {msg}")
    if example:
        print(f"        example: {example}")


def warn(msg, example=None):
    global WARN
    WARN += 1
    findings.append(("WARN", msg, example))
    print(f"  WARN: {msg}")
    if example:
        print(f"        example: {example}")


def ok(msg):
    global PASS_COUNT
    PASS_COUNT += 1
    findings.append(("PASS", msg, None))
    print(f"  PASS: {msg}")


# ══════════════════════════════════════════════════════════════════════════════
# 1. MISSING REQUIRED FIELDS
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "="*70)
print("  1. MISSING REQUIRED FIELDS")
print("="*70)

required_fields = {
    "sites": ["id", "company_id", "name", "status"],
    "bills": ["id", "company_id", "bill_date", "site_id", "grand_total"],
    "payments": ["id", "company_id", "payment_date", "amount"],
    "expenses": ["id", "company_id", "expense_date", "amount"],
    "challans": ["id", "company_id", "challan_date", "site_id"],
    "govt_receipts": ["id", "company_id", "receipt_date", "gross_amount", "net_amount"],
    "parties": ["id", "company_id", "name"],
    "items": ["id", "company_id", "name"],
    "salary_payments": ["id", "company_id", "amount", "payment_date"],
    "salary_staff": ["id", "company_id", "name"],
    "loans_v2": ["id", "company_id"],
    "bank_accounts": ["id", "company_id", "bank_name"],
    "projects": ["id", "company_id", "name"],
    "other_income": ["id", "company_id", "total_amount"],
    "bg_expenses": ["id", "company_id", "amount"],
    "p2_deals": ["id", "company_id"],
    "roznamcha_wallets": ["id", "company_id"],
    "site_transfers_v2": ["id", "company_id"],
}

for col_name, fields in required_fields.items():
    if col_name not in db.list_collection_names():
        warn(f"{col_name} collection does not exist")
        continue
    for field in fields:
        count = db[col_name].count_documents({
            "$or": [{field: {"$exists": False}}, {field: None}]
        })
        if count > 0:
            sample = db[col_name].find_one(
                {"$or": [{field: {"$exists": False}}, {field: None}]},
                {"_id": 0, "id": 1, field: 1}
            )
            fail(f"{col_name} missing '{field}': {count} docs", sample)
        else:
            ok(f"{col_name}.{field} present in all {db[col_name].estimated_document_count()} docs")


# ══════════════════════════════════════════════════════════════════════════════
# 2. NEGATIVE AMOUNTS
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "="*70)
print("  2. NEGATIVE AMOUNTS")
print("="*70)

amount_checks = [
    ("bills", "grand_total"),
    ("bills", "total_amount"),
    ("bills", "subtotal"),
    ("bills", "paid_amount"),
    ("bills", "retention_amount"),
    ("payments", "amount"),
    ("expenses", "amount"),
    ("salary_payments", "amount"),
    ("govt_receipts", "gross_amount"),
    ("govt_receipts", "net_amount"),
    ("govt_receipts", "tds_deduction"),
    ("govt_receipts", "gst_deduction"),
    ("other_income", "total_amount"),
    ("bg_expenses", "amount"),
    ("bank_accounts", "balance"),
]

for col, field in amount_checks:
    if col not in db.list_collection_names():
        continue
    count = db[col].count_documents({field: {"$lt": 0}})
    if count > 0:
        sample = db[col].find_one({field: {"$lt": 0}}, {"_id": 0, "id": 1, field: 1})
        fail(f"{col}.{field} has {count} negative values", sample)
    else:
        ok(f"{col}.{field} no negatives")


# ══════════════════════════════════════════════════════════════════════════════
# 3. ORPHAN REFERENCES (FK integrity)
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "="*70)
print("  3. ORPHAN REFERENCES")
print("="*70)

# Build lookup sets for fast checking
all_site_ids = set(db.sites.distinct("id"))
all_party_ids = set(db.parties.distinct("id"))
all_project_ids = set(db.projects.distinct("id"))
all_item_ids = set(db.items.distinct("id"))
all_company_ids = set(db.companies.distinct("id"))

orphan_checks = [
    ("bills", "site_id", all_site_ids, "sites"),
    ("bills", "party_id", all_party_ids, "parties"),
    ("bills", "project_id", all_project_ids, "projects"),
    ("payments", "site_id", all_site_ids, "sites"),
    ("payments", "party_id", all_party_ids, "parties"),
    ("expenses", "site_id", all_site_ids, "sites"),
    ("challans", "site_id", all_site_ids, "sites"),
    ("govt_receipts", "site_id", all_site_ids, "sites"),
    ("salary_staff", "company_id", all_company_ids, "companies"),
    ("sites", "company_id", all_company_ids, "companies"),
    ("sites", "project_id", all_project_ids, "projects"),
]

for col, field, valid_ids, ref_col in orphan_checks:
    if col not in db.list_collection_names():
        continue
    # Sample 1000 random docs to check
    pipeline = [
        {"$match": {field: {"$exists": True, "$ne": None}}},
        {"$sample": {"size": 1000}},
        {"$project": {"_id": 0, "id": 1, field: 1}}
    ]
    orphans = []
    for doc in db[col].aggregate(pipeline):
        val = doc.get(field)
        if val and val not in valid_ids:
            orphans.append(doc)

    if orphans:
        fail(f"{col}.{field} → {ref_col}: {len(orphans)} orphans in 1000 sample", orphans[0])
    else:
        ok(f"{col}.{field} → {ref_col}: no orphans (1000 sample)")


# ══════════════════════════════════════════════════════════════════════════════
# 4. DUPLICATE IDs
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "="*70)
print("  4. DUPLICATE IDs")
print("="*70)

dup_collections = ["sites", "bills", "payments", "expenses", "challans",
                   "govt_receipts", "parties", "items", "salary_payments",
                   "salary_staff", "bank_accounts", "projects", "loans_v2",
                   "other_income", "bg_expenses", "p2_deals"]

for col in dup_collections:
    if col not in db.list_collection_names():
        continue
    dups = list(db[col].aggregate([
        {"$group": {"_id": "$id", "count": {"$sum": 1}}},
        {"$match": {"count": {"$gt": 1}}},
        {"$limit": 3}
    ]))
    if dups:
        fail(f"{col} has duplicate IDs", {d["_id"]: d["count"] for d in dups})
    else:
        ok(f"{col} no duplicate IDs")


# ══════════════════════════════════════════════════════════════════════════════
# 5. DATA TYPE VIOLATIONS
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "="*70)
print("  5. DATA TYPE VIOLATIONS")
print("="*70)

# Amounts should be numbers, not strings
type_checks = [
    ("bills", "grand_total", "number"),
    ("payments", "amount", "number"),
    ("expenses", "amount", "number"),
    ("govt_receipts", "gross_amount", "number"),
]

bson_type_map = {"number": [1, 16, 18, 19], "string": [2], "date": [9]}

for col, field, expected_type in type_checks:
    if col not in db.list_collection_names():
        continue
    # Find docs where field is NOT the expected type
    wrong_type = db[col].count_documents({
        field: {"$exists": True, "$not": {"$type": bson_type_map[expected_type]}}
    })
    if wrong_type > 0:
        sample = db[col].find_one(
            {field: {"$exists": True, "$not": {"$type": bson_type_map[expected_type]}}},
            {"_id": 0, "id": 1, field: 1}
        )
        fail(f"{col}.{field} has {wrong_type} non-{expected_type} values", sample)
    else:
        ok(f"{col}.{field} all {expected_type}")


# ══════════════════════════════════════════════════════════════════════════════
# 6. ZERO-AMOUNT FINANCIAL RECORDS
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "="*70)
print("  6. ZERO-AMOUNT RECORDS (suspicious)")
print("="*70)

zero_checks = [
    ("bills", "grand_total"),
    ("payments", "amount"),
    ("govt_receipts", "gross_amount"),
]

for col, field in zero_checks:
    count = db[col].count_documents({field: 0})
    total = db[col].estimated_document_count()
    if count > 0:
        pct = round(count / total * 100, 2) if total > 0 else 0
        warn(f"{col}.{field} has {count} zero values ({pct}% of {total})")
    else:
        ok(f"{col}.{field} no zero values")


# ══════════════════════════════════════════════════════════════════════════════
# 7. FUTURE-DATED RECORDS
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "="*70)
print("  7. FUTURE-DATED RECORDS")
print("="*70)

today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
future_tomorrow = (datetime.now(timezone.utc)).strftime("%Y-%m-%d")

future_checks = [
    ("bills", "bill_date"),
    ("payments", "payment_date"),
    ("expenses", "expense_date"),
    ("govt_receipts", "receipt_date"),
    ("challans", "challan_date"),
]

for col, field in future_checks:
    count = db[col].count_documents({field: {"$gt": today}})
    if count > 0:
        sample = db[col].find_one({field: {"$gt": today}}, {"_id": 0, "id": 1, field: 1})
        warn(f"{col}.{field} has {count} future-dated records (>{today})", sample)
    else:
        ok(f"{col}.{field} no future dates")


# ══════════════════════════════════════════════════════════════════════════════
# 8. CROSS-COLLECTION CONSISTENCY
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "="*70)
print("  8. CROSS-COLLECTION CONSISTENCY")
print("="*70)

# 8a. bills.paid_amount should not exceed bills.grand_total
overpaid = db.bills.count_documents({
    "paid_amount": {"$exists": True},
    "$expr": {"$gt": ["$paid_amount", "$grand_total"]}
})
if overpaid > 0:
    sample = db.bills.find_one(
        {"paid_amount": {"$exists": True}, "$expr": {"$gt": ["$paid_amount", "$grand_total"]}},
        {"_id": 0, "id": 1, "paid_amount": 1, "grand_total": 1}
    )
    fail(f"bills: {overpaid} bills where paid_amount > grand_total", sample)
else:
    ok("bills: paid_amount <= grand_total for all bills")

# 8b. govt_receipts: net_amount should not exceed gross_amount
over_receipts = db.govt_receipts.count_documents({
    "$expr": {"$gt": ["$net_amount", "$gross_amount"]}
})
if over_receipts > 0:
    sample = db.govt_receipts.find_one(
        {"$expr": {"$gt": ["$net_amount", "$gross_amount"]}},
        {"_id": 0, "id": 1, "net_amount": 1, "gross_amount": 1}
    )
    fail(f"govt_receipts: {over_receipts} receipts where net > gross", sample)
else:
    ok("govt_receipts: net_amount <= gross_amount for all")

# 8c. bills.discount_amount should not exceed bills.subtotal
over_disc = db.bills.count_documents({
    "discount_amount": {"$exists": True, "$gt": 0},
    "$expr": {"$gt": ["$discount_amount", "$subtotal"]}
})
if over_disc > 0:
    sample = db.bills.find_one(
        {"discount_amount": {"$exists": True, "$gt": 0}, "$expr": {"$gt": ["$discount_amount", "$subtotal"]}},
        {"_id": 0, "id": 1, "discount_amount": 1, "subtotal": 1}
    )
    fail(f"bills: {over_disc} bills where discount > subtotal", sample)
else:
    ok("bills: discount_amount <= subtotal for all")

# 8d. Check sites referenced in bills actually exist
total_sites_in_bills = set(db.bills.distinct("site_id"))
missing_sites = total_sites_in_bills - all_site_ids - {None, ""}
if missing_sites:
    fail(f"bills reference {len(missing_sites)} non-existent site_ids", list(missing_sites)[:3])
else:
    ok("bills: all site_ids reference existing sites")

# 8e. salary_payments total should equal sum of salary expenses
sal_pay_total = list(db.salary_payments.aggregate([
    {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
]))
sal_exp_total = list(db.expenses.aggregate([
    {"$match": {"expense_type": "salary"}},
    {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
]))
sp = round(sal_pay_total[0]["total"], 2) if sal_pay_total else 0
se = round(sal_exp_total[0]["total"], 2) if sal_exp_total else 0
if abs(sp - se) < 1.0:
    ok(f"salary_payments total ({sp}) ≈ salary expenses total ({se})")
elif sp > 0 and se > 0:
    diff_pct = abs(sp - se) / sp * 100
    if diff_pct > 5:
        fail(f"salary mismatch: payments={sp} vs expenses={se} (diff={diff_pct:.1f}%)")
    else:
        warn(f"salary slight mismatch: payments={sp} vs expenses={se} (diff={diff_pct:.1f}%)")
else:
    warn(f"salary comparison: payments={sp}, expenses={se}")

# 8f. Bank account balances should be non-negative (generally)
neg_bank = db.bank_accounts.count_documents({"balance": {"$lt": 0}})
if neg_bank > 0:
    sample = db.bank_accounts.find_one({"balance": {"$lt": 0}}, {"_id": 0, "id": 1, "bank_name": 1, "balance": 1})
    warn(f"bank_accounts: {neg_bank} accounts with negative balance", sample)
else:
    ok("bank_accounts: all balances non-negative")


# ══════════════════════════════════════════════════════════════════════════════
# 9. COLLECTION SIZE SANITY
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "="*70)
print("  9. COLLECTION SIZES")
print("="*70)

for col in sorted(db.list_collection_names()):
    if col.startswith("system"):
        continue
    count = db[col].estimated_document_count()
    print(f"  {col}: {count:,}")


# ══════════════════════════════════════════════════════════════════════════════
# FINAL SUMMARY
# ══════════════════════════════════════════════════════════════════════════════
print("\n" + "="*70)
print(f"  FINAL SUMMARY")
print(f"  PASS: {PASS_COUNT}  |  FAIL: {FAIL}  |  WARN: {WARN}")
print(f"  Total checks: {PASS_COUNT + FAIL + WARN}")
print("="*70)

if FAIL > 0:
    print("\n  FAILURES:")
    for sev, msg, ex in findings:
        if sev == "FAIL":
            print(f"    ✗ {msg}")

if WARN > 0:
    print("\n  WARNINGS:")
    for sev, msg, ex in findings:
        if sev == "WARN":
            print(f"    ⚠ {msg}")

# Save report
import json
report = {
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "summary": {"pass": PASS_COUNT, "fail": FAIL, "warn": WARN},
    "findings": [{"severity": s, "message": m, "example": str(e) if e else None} for s, m, e in findings]
}
with open("/app/test_reports/mongo_integrity_scan.json", "w") as f:
    json.dump(report, f, indent=2, default=str)
print(f"\n  Report saved: /app/test_reports/mongo_integrity_scan.json")
