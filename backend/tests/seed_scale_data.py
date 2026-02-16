"""
Scale Data Seeder — Construction ERP Load Testing
Seeds 50 sites, 500 suppliers, 500 individuals, ~500K transaction rows.
Run: python tests/seed_scale_data.py
"""
import random
import uuid
import string
from datetime import datetime, timezone, timedelta
from pymongo import MongoClient, InsertOne
from collections import defaultdict

MONGO_URL = "mongodb://localhost:27017"
DB_NAME = "test_database"
COMPANY_CODE = "1234"

# Scale targets
NUM_NEW_SITES = 43  # 7 existing + 43 = 50
NUM_SUPPLIERS = 500
NUM_STAFF = 200
NUM_LABOUR = 150
NUM_SUBCONTRACTORS = 100
NUM_OTHER_PARTIES = 50  # transporters, lenders, etc.
NUM_ITEMS = 430  # 70 existing + 430 = 500
NUM_BILLS = 50000
NUM_CHALLANS = 40000
NUM_PAYMENTS = 60000
NUM_EXPENSES = 30000
NUM_GOVT_RECEIPTS = 10000
NUM_SALARY_ENTRIES = 5000
NUM_ROZNAMCHA_ENTRIES = 20000
NUM_P2_DEALS = 2000
NUM_FD = 500
NUM_BG = 800
NUM_BG_CHARGES = 5000
NUM_STOCK_TXN = 50000
NUM_AUDIT_LOGS = 100000

client = MongoClient(MONGO_URL)
db = client[DB_NAME]

# Get company
company = db.companies.find_one({"code": COMPANY_CODE}, {"_id": 0})
COMPANY_ID = company["id"]
print(f"Company: {company['name']} ({COMPANY_ID})")

# Get existing data
existing_sites = list(db.sites.find({"company_id": COMPANY_ID}, {"_id": 0, "id": 1, "name": 1, "project_id": 1}))
existing_projects = list(db.projects.find({"company_id": COMPANY_ID}, {"_id": 0, "id": 1, "name": 1}))
existing_items = list(db.items.find({"company_id": COMPANY_ID}, {"_id": 0, "id": 1, "name": 1}))
existing_banks = list(db.bank_accounts.find({"company_id": COMPANY_ID}, {"_id": 0, "id": 1}))
existing_parties = list(db.parties.find({"company_id": COMPANY_ID}, {"_id": 0, "id": 1, "name": 1, "party_type": 1}))

print(f"Existing: {len(existing_sites)} sites, {len(existing_parties)} parties, {len(existing_items)} items")

now = datetime.now(timezone.utc).isoformat()
all_site_ids = [s["id"] for s in existing_sites]
all_project_ids = [p["id"] for p in existing_projects]
all_item_ids = [i["id"] for i in existing_items]
all_bank_ids = [b["id"] for b in existing_banks]
all_party_ids = [p["id"] for p in existing_parties]
supplier_ids = [p["id"] for p in existing_parties if p.get("party_type") == "supplier"]
staff_ids = [p["id"] for p in existing_parties if p.get("party_type") == "staff"]

def rand_date(start_year=2024, end_year=2026):
    start = datetime(start_year, 1, 1)
    end = datetime(end_year, 12, 31)
    delta = (end - start).days
    d = start + timedelta(days=random.randint(0, delta))
    return d.strftime("%Y-%m-%d")

def rand_id():
    return str(uuid.uuid4())

def rand_name(prefix, n):
    return f"{prefix}-{n:04d}-{''.join(random.choices(string.ascii_uppercase, k=3))}"

def bulk_insert(collection, docs, label):
    if not docs:
        return
    BATCH = 5000
    total = 0
    for i in range(0, len(docs), BATCH):
        batch = docs[i:i+BATCH]
        db[collection].insert_many(batch, ordered=False)
        total += len(batch)
    print(f"  Inserted {total} into {collection} [{label}]")

# ═══ STEP 1: Sites ═══
print("\n═══ SEEDING SITES ═══")
new_sites = []
for i in range(NUM_NEW_SITES):
    pid = random.choice(all_project_ids)
    site = {
        "id": rand_id(), "company_id": COMPANY_ID,
        "project_id": pid,
        "name": f"Site-{i+10:03d} {random.choice(['Highway','Bridge','Metro','Airport','Dam','Tunnel','Building'])}",
        "code": f"S{i+10:03d}",
        "address": f"Location {i+10}",
        "is_office": False, "status": "active",
        "created_by": "system", "created_at": now, "updated_at": now,
    }
    new_sites.append(site)
    all_site_ids.append(site["id"])
bulk_insert("sites", new_sites, "new sites")
print(f"  Total sites: {len(all_site_ids)}")

# ═══ STEP 2: Parties (suppliers + staff + labour + subcontractors + others) ═══
print("\n═══ SEEDING PARTIES ═══")
new_parties = []

party_configs = [
    ("supplier", NUM_SUPPLIERS, "Supplier"),
    ("staff", NUM_STAFF, "Staff"),
    ("labour_contractor", NUM_LABOUR, "Labour"),
    ("sub_contractor", NUM_SUBCONTRACTORS, "SubCon"),
    ("transporter", NUM_OTHER_PARTIES // 2, "Transport"),
    ("other", NUM_OTHER_PARTIES // 2, "Other"),
]

for ptype, count, prefix in party_configs:
    for i in range(count):
        party = {
            "id": rand_id(), "company_id": COMPANY_ID,
            "party_type": ptype,
            "name": rand_name(prefix, i),
            "code": f"{prefix[:3].upper()}{i:04d}",
            "phone": f"9{random.randint(100000000, 999999999)}",
            "status": "active",
            "opening_balance": round(random.uniform(0, 50000), 2),
            "opening_balance_type": random.choice(["cr", "dr"]),
            "assigned_site_id": random.choice(all_site_ids) if ptype == "staff" and random.random() < 0.3 else None,
            "created_by": "system", "created_at": now, "updated_at": now,
        }
        new_parties.append(party)
        all_party_ids.append(party["id"])
        if ptype == "supplier":
            supplier_ids.append(party["id"])
        elif ptype == "staff":
            staff_ids.append(party["id"])

bulk_insert("parties", new_parties, f"{len(new_parties)} parties")
print(f"  Total parties: {len(all_party_ids)}")
print(f"  Suppliers: {len(supplier_ids)}, Staff: {len(staff_ids)}")

# ═══ STEP 3: Items ═══
print("\n═══ SEEDING ITEMS ═══")
new_items = []
categories = ["Cement", "Steel", "Sand", "Aggregate", "Brick", "Pipe", "Electrical", "Paint", "Wood", "Chemical", "Plumbing", "Tile", "Glass", "Hardware", "Safety"]
units = ["kg", "MT", "bag", "piece", "sqft", "meter", "liter", "cubic_meter", "bundle", "nos"]
for i in range(NUM_ITEMS - len(existing_items)):
    item = {
        "id": rand_id(), "company_id": COMPANY_ID,
        "name": f"{random.choice(categories)}-{random.choice(['Premium','Standard','Grade-A','Grade-B','Industrial','Commercial'])}-{i:04d}",
        "code": f"ITM{i+100:05d}",
        "unit": random.choice(units),
        "hsn_code": f"{random.randint(2500, 9999)}",
        "category": random.choice(categories),
        "status": "active",
        "created_by": "system", "created_at": now, "updated_at": now,
    }
    new_items.append(item)
    all_item_ids.append(item["id"])
bulk_insert("items", new_items, "items")
print(f"  Total items: {len(all_item_ids)}")

# ═══ STEP 4: Bills (50K) ═══
print("\n═══ SEEDING BILLS ═══")
new_bills = []
for i in range(NUM_BILLS):
    site_id = random.choice(all_site_ids)
    party_id = random.choice(supplier_ids)
    amt = round(random.uniform(5000, 500000), 2)
    gst = round(amt * 0.18, 2)
    new_bills.append({
        "id": rand_id(), "company_id": COMPANY_ID,
        "bill_no": f"BILL-S{i+100:06d}",
        "bill_date": rand_date(),
        "site_id": site_id,
        "project_id": random.choice(all_project_ids),
        "party_id": party_id, "party_type": "supplier",
        "total_amount": amt,
        "gst_amount": gst,
        "grand_total": round(amt + gst, 2),
        "items": [{"item_id": random.choice(all_item_ids), "quantity": random.randint(1, 100), "rate": round(random.uniform(10, 5000), 2)}],
        "checked_status": random.choice(["checked", "unchecked"]),
        "created_by": "system", "created_at": now, "updated_at": now,
    })
bulk_insert("bills", new_bills, "bills")

# ═══ STEP 5: Challans (40K) ═══
print("\n═══ SEEDING CHALLANS ═══")
new_challans = []
for i in range(NUM_CHALLANS):
    site_id = random.choice(all_site_ids)
    party_id = random.choice(supplier_ids)
    amt = round(random.uniform(2000, 200000), 2)
    new_challans.append({
        "id": rand_id(), "company_id": COMPANY_ID,
        "challan_no": f"CH-S{i+100:06d}",
        "challan_date": rand_date(),
        "site_id": site_id,
        "project_id": random.choice(all_project_ids),
        "party_id": party_id, "party_type": "supplier",
        "total_amount": amt,
        "grand_total": amt,
        "status": random.choice(["pending", "approved", "converted"]),
        "checked_status": random.choice(["checked", "unchecked"]),
        "created_by": "system", "created_at": now, "updated_at": now,
    })
bulk_insert("challans", new_challans, "challans")

# ═══ STEP 6: Payments (60K) ═══
print("\n═══ SEEDING PAYMENTS ═══")
new_payments = []
payment_types = ["supplier_payment", "staff_salary", "labour_payment", "subcontractor_payment", "miscellaneous", "advance", "rent_payment"]
for i in range(NUM_PAYMENTS):
    ptype = random.choice(payment_types)
    pid = random.choice(supplier_ids) if ptype == "supplier_payment" else random.choice(all_party_ids)
    new_payments.append({
        "id": rand_id(), "company_id": COMPANY_ID,
        "payment_no": f"PAY-S{i+100:06d}",
        "payment_date": rand_date(),
        "payment_type": ptype,
        "site_id": random.choice(all_site_ids),
        "project_id": random.choice(all_project_ids),
        "party_id": pid,
        "party_type": random.choice(["supplier", "staff", "labour_contractor", "sub_contractor"]),
        "amount": round(random.uniform(1000, 200000), 2),
        "bank_account_id": random.choice(all_bank_ids) if all_bank_ids else None,
        "is_cash": random.random() < 0.2,
        "checked_status": random.choice(["checked", "unchecked"]),
        "created_by": "system", "created_at": now, "updated_at": now,
    })
bulk_insert("payments", new_payments, "payments")

# ═══ STEP 7: Expenses (30K) ═══
print("\n═══ SEEDING EXPENSES ═══")
expense_cats = ["fuel", "travel", "food", "petty_cash", "office_supplies", "vehicle_maintenance", "site_material", "labour_charges", "equipment_hire", "miscellaneous"]
new_expenses = []
for i in range(NUM_EXPENSES):
    new_expenses.append({
        "id": rand_id(), "company_id": COMPANY_ID,
        "expense_no": f"EXP-S{i+100:06d}",
        "expense_date": rand_date(),
        "site_id": random.choice(all_site_ids),
        "project_id": random.choice(all_project_ids),
        "category": random.choice(expense_cats),
        "amount": round(random.uniform(100, 15000), 2),
        "description": f"Daily expense {i}",
        "checked_status": random.choice(["checked", "unchecked"]),
        "created_by": "system", "created_at": now, "updated_at": now,
    })
bulk_insert("expenses", new_expenses, "expenses")

# ═══ STEP 8: Govt Receipts (10K) ═══
print("\n═══ SEEDING GOVT RECEIPTS ═══")
new_receipts = []
for i in range(NUM_GOVT_RECEIPTS):
    gross = round(random.uniform(50000, 2000000), 2)
    deductions = round(gross * random.uniform(0.02, 0.15), 2)
    new_receipts.append({
        "id": rand_id(), "company_id": COMPANY_ID,
        "receipt_no": f"GR-S{i+100:06d}",
        "receipt_date": rand_date(),
        "site_id": random.choice(all_site_ids),
        "project_id": random.choice(all_project_ids),
        "gross_amount": gross,
        "deductions": deductions,
        "net_amount": round(gross - deductions, 2),
        "checked_status": random.choice(["checked", "unchecked"]),
        "created_by": "system", "created_at": now, "updated_at": now,
    })
bulk_insert("govt_receipts", new_receipts, "govt_receipts")

# ═══ STEP 9: Salary Entries (5K) ═══
print("\n═══ SEEDING SALARY ENTRIES ═══")
new_salaries = []
months = [f"2024-{m:02d}" for m in range(1, 13)] + [f"2025-{m:02d}" for m in range(1, 13)] + [f"2026-{m:02d}" for m in range(1, 3)]
used_combos = set()
for i in range(NUM_SALARY_ENTRIES):
    sid = random.choice(staff_ids)
    month = random.choice(months)
    combo = (sid, month)
    if combo in used_combos:
        continue
    used_combos.add(combo)
    site_id = random.choice(all_site_ids)
    new_salaries.append({
        "id": rand_id(), "company_id": COMPANY_ID,
        "salary_no": f"SAL-S{i+100:06d}",
        "staff_party_id": sid,
        "staff_name": f"Staff-{i}",
        "salary_month": month,
        "amount": round(random.uniform(15000, 80000), 2),
        "site_id": site_id, "site_name": f"Site",
        "site_resolution": random.choice(["staff_assigned", "office_default"]),
        "payment_date": rand_date(),
        "payment_mode": random.choice(["bank", "cash", "upi"]),
        "checked_status": "unchecked",
        "created_by": "system", "created_at": now, "updated_at": now,
    })
bulk_insert("salary_entries", new_salaries, "salary entries")

# ═══ STEP 10: Roznamcha entries (20K) ═══
print("\n═══ SEEDING ROZNAMCHA ENTRIES ═══")
new_rz = []
for i in range(NUM_ROZNAMCHA_ENTRIES):
    new_rz.append({
        "id": rand_id(), "company_id": COMPANY_ID,
        "wallet_id": random.choice([w["id"] for w in db.roznamcha_wallets.find({"company_id": COMPANY_ID}, {"_id": 0, "id": 1}).limit(50)] or [rand_id()]),
        "entry_type": random.choice(["credit", "debit"]),
        "amount": round(random.uniform(100, 50000), 2),
        "entry_date": rand_date(),
        "category": random.choice(["transfer", "expense", "receipt", "adjustment"]),
        "description": f"Roznamcha entry {i}",
        "created_by": "system", "created_at": now, "updated_at": now,
    })
bulk_insert("roznamcha_entries", new_rz, "roznamcha entries")

# ═══ STEP 11: P2 Deals (2K) ═══
print("\n═══ SEEDING P2 DEALS ═══")
new_p2 = []
for i in range(NUM_P2_DEALS):
    bill_amt = round(random.uniform(100000, 5000000), 2)
    comm = round(bill_amt * random.uniform(0.01, 0.05), 2)
    received = round(comm * random.uniform(0, 1), 2)
    new_p2.append({
        "id": rand_id(), "company_id": COMPANY_ID,
        "deal_no": f"P2-S{i+100:05d}",
        "deal_date": rand_date(),
        "counterparty_party_id": random.choice(all_party_ids),
        "counterparty_name": f"P2-Party-{i}",
        "bill_amount": bill_amt,
        "commission_amount": comm,
        "net_receivable_amount": round(bill_amt - comm, 2),
        "received_total": received,
        "pending_amount": round(comm - received, 2),
        "status": random.choice(["OPEN", "PARTIAL", "CLOSED", "CANCELLED"]),
        "created_by": "system", "created_at": now, "updated_at": now,
    })
bulk_insert("p2_deals", new_p2, "p2 deals")

# ═══ STEP 12: FD + BG + BG Charges ═══
print("\n═══ SEEDING FD/BG ═══")
new_fds = []
fd_ids = []
for i in range(NUM_FD):
    fid = rand_id()
    fd_ids.append(fid)
    new_fds.append({
        "id": fid, "company_id": COMPANY_ID,
        "site_id": random.choice(all_site_ids),
        "site_name": f"Site",
        "bank_account_id": random.choice(all_bank_ids) if all_bank_ids else rand_id(),
        "bank_name": f"Bank-{i%10}",
        "fd_number": f"FD-S{i+100:05d}",
        "principal_amount": round(random.uniform(100000, 5000000), 2),
        "start_date": rand_date(2024, 2025),
        "maturity_date": rand_date(2026, 2028),
        "interest_rate": round(random.uniform(5, 9), 2),
        "status": random.choice(["ACTIVE", "ACTIVE", "ACTIVE", "MATURED", "BROKEN"]),
        "created_by": "system", "created_at": now, "updated_at": now,
    })
bulk_insert("fd_master", new_fds, "FDs")

new_bgs = []
bg_ids = []
for i in range(NUM_BG):
    bgid = rand_id()
    bg_ids.append(bgid)
    site_id = random.choice(all_site_ids)
    new_bgs.append({
        "id": bgid, "company_id": COMPANY_ID,
        "site_id": site_id, "site_name": f"Site",
        "bg_number": f"BG-S{i+100:05d}",
        "bank_account_id": random.choice(all_bank_ids) if all_bank_ids else rand_id(),
        "bank_name": f"Bank-{i%10}",
        "bg_amount": round(random.uniform(50000, 2000000), 2),
        "issue_date": rand_date(2024, 2025),
        "expiry_date": rand_date(2026, 2028),
        "linked_fd_id": random.choice(fd_ids) if random.random() < 0.3 else None,
        "total_charges": 0,
        "status": random.choice(["ACTIVE", "ACTIVE", "CLOSED"]),
        "created_by": "system", "created_at": now, "updated_at": now,
    })
bulk_insert("bg_master", new_bgs, "BGs")

new_bg_charges = []
for i in range(NUM_BG_CHARGES):
    bgid = random.choice(bg_ids)
    bg_doc = None
    for b in new_bgs:
        if b["id"] == bgid:
            bg_doc = b
            break
    amt = round(random.uniform(500, 20000), 2)
    gst = round(amt * 0.18, 2)
    new_bg_charges.append({
        "id": rand_id(), "company_id": COMPANY_ID,
        "bg_id": bgid,
        "bg_number": bg_doc["bg_number"] if bg_doc else f"BG-UNK",
        "site_id": bg_doc["site_id"] if bg_doc else random.choice(all_site_ids),
        "site_name": "Site",
        "charge_date": rand_date(),
        "charge_type": random.choice(["COMMISSION", "STAMP", "SWIFT", "PROCESSING", "GST", "OTHER"]),
        "amount": amt, "gst_amount": gst,
        "total_amount": round(amt + gst, 2),
        "payment_reference": f"REF-{i}" if random.random() < 0.6 else None,
        "checked_status": "unchecked",
        "created_by": "system", "created_at": now, "updated_at": now,
    })
bulk_insert("bg_charges", new_bg_charges, "BG charges")

# ═══ STEP 13: Stock Transactions (50K) ═══
print("\n═══ SEEDING STOCK TRANSACTIONS ═══")
new_stock_txn = []
txn_types = ["grn", "consumption", "transfer_out", "transfer_in", "adjustment"]
for i in range(NUM_STOCK_TXN):
    new_stock_txn.append({
        "id": rand_id(), "company_id": COMPANY_ID,
        "transaction_type": random.choice(txn_types),
        "item_id": random.choice(all_item_ids),
        "site_id": random.choice(all_site_ids),
        "quantity": round(random.uniform(1, 500), 2),
        "rate": round(random.uniform(10, 5000), 2),
        "value": round(random.uniform(100, 100000), 2),
        "transaction_date": rand_date(),
        "reference_no": f"TXN-S{i:06d}",
        "created_by": "system", "created_at": now, "updated_at": now,
    })
bulk_insert("stock_transactions", new_stock_txn, "stock txns")

# ═══ STEP 14: Audit Logs (100K) ═══
print("\n═══ SEEDING AUDIT LOGS ═══")
new_logs = []
modules = ["bill", "challan", "payment", "expense", "receipt", "salary", "party", "item", "site", "fd", "bg", "p2", "roznamcha"]
actions = ["create", "update", "approve", "check", "delete"]
for i in range(NUM_AUDIT_LOGS):
    new_logs.append({
        "id": rand_id(), "company_id": COMPANY_ID,
        "module": random.choice(modules),
        "entity_id": rand_id(),
        "action": random.choice(actions),
        "user_id": "system",
        "user_name": "System Seeder",
        "created_at": rand_date() + "T12:00:00+00:00",
    })
bulk_insert("audit_logs", new_logs, "audit logs")

# ═══ FINAL TALLY ═══
print("\n═══ FINAL DATA COUNTS ═══")
total = 0
for col in sorted(db.list_collection_names()):
    count = db[col].count_documents({})
    total += count
    if count > 100:
        print(f"  {col:35} {count:8,}")
print(f"  {'TOTAL':35} {total:8,}")
print(f"\nScale seeding complete!")
