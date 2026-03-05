"""
ULTIMATE 200K SEED — Site Pe ERP
=================================
Generates 200,000+ documents across all collections for the golden company.
Uses bulk inserts for speed. Deterministic UUIDs for idempotency.
Run: python3 /app/backend/tests/seed_200k.py
"""
import pymongo
import os
import uuid
import random
import time
from datetime import datetime, timezone, timedelta

MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "test_database")
client = pymongo.MongoClient(MONGO_URL)
db = client[DB_NAME]

SEED_TAG = "ultimate_200k"
NOW = datetime.now(timezone.utc).isoformat()

# ─── Deterministic IDs ───
def _id(name):
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"ultimate200k.{name}"))

# ─── Golden company (already exists from golden_v1 seed) ───
COMPANY_ID = None  # Will be resolved at runtime
COMPANY_CODE = "0001"
FY_START = "2025-04-01"
FY_END = "2026-03-31"

# ─── Realistic data pools ───
EXPENSE_CATEGORIES = [
    "Diesel/Fuel", "Transport", "Labour Misc", "Repair/Maintenance",
    "Site Office", "Water/Supply", "Electrical Petty", "Plumbing Petty",
    "Safety/PPE", "Tools/Consumables", "Misc Petty Cash", "Food/Tea",
    "Printing/Stationery", "Medical", "Security", "Cleaning"
]
ITEM_CATEGORIES = [
    "Cement", "Steel", "Sand", "Bricks", "Electrical", "Plumbing",
    "Paint", "Aggregates", "Hardware", "Safety", "Masonry", "Formwork",
    "Waterproofing", "Carpentry", "Glass", "Adhesives"
]
PAYMENT_MODES = ["cash", "neft", "rtgs", "upi", "cheque", "dd"]
BILL_TYPES = ["supplier_bill", "direct_bill", "labour_bill"]
DEDUCTION_TYPES = ["tds", "gst", "retention", "other"]

def random_date(start="2025-04-01", end="2026-03-31"):
    s = datetime.strptime(start, "%Y-%m-%d")
    e = datetime.strptime(end, "%Y-%m-%d")
    delta = (e - s).days
    d = s + timedelta(days=random.randint(0, delta))
    return d.strftime("%Y-%m-%d")

def random_amount(lo=500, hi=500000):
    return round(random.uniform(lo, hi), 2)

def batch_insert(collection_name, docs, label=""):
    if not docs:
        return 0
    BATCH = 5000
    total = 0
    for i in range(0, len(docs), BATCH):
        batch = docs[i:i+BATCH]
        try:
            result = db[collection_name].insert_many(batch, ordered=False)
            total += len(result.inserted_ids)
        except pymongo.errors.BulkWriteError as e:
            total += e.details.get("nInserted", 0)
    print(f"  [{label or collection_name}] Inserted {total}")
    return total

def resolve_company():
    global COMPANY_ID
    comp = db.companies.find_one({"code": COMPANY_CODE}, {"_id": 0, "id": 1})
    if not comp:
        raise RuntimeError(f"Golden company {COMPANY_CODE} not found. Run golden seed first.")
    COMPANY_ID = comp["id"]
    print(f"Company: {COMPANY_ID} (code={COMPANY_CODE})")

def get_sites():
    sites = list(db.sites.find({"company_id": COMPANY_ID}, {"_id": 0, "id": 1, "name": 1}))
    return [s["id"] for s in sites]

def get_parties(party_type=None):
    q = {"company_id": COMPANY_ID}
    if party_type:
        q["party_type"] = party_type
    return [p["id"] for p in db.parties.find(q, {"_id": 0, "id": 1}).limit(200)]

def get_items():
    return [i["id"] for i in db.items.find({"company_id": COMPANY_ID}, {"_id": 0, "id": 1}).limit(100)]

def get_staff():
    return [s["id"] for s in db.salary_staff.find({"company_id": COMPANY_ID}, {"_id": 0, "id": 1})]

# ═══════════════════════════════════════════════════════════════
# SEED PHASES
# ═══════════════════════════════════════════════════════════════

def seed_extra_sites(count=18):
    """Add more sites to reach 20 total"""
    existing = db.sites.count_documents({"company_id": COMPANY_ID})
    needed = max(0, count - existing + 2)
    if needed == 0:
        print(f"  [sites] Already have {existing} sites, skipping")
        return
    docs = []
    proj = db.projects.find_one({"company_id": COMPANY_ID}, {"_id": 0, "id": 1})
    project_id = proj["id"] if proj else _id("default_project")
    for i in range(needed):
        docs.append({
            "id": _id(f"site_200k_{i}"),
            "company_id": COMPANY_ID,
            "project_id": project_id,
            "name": f"SITE_200K_{i+1:03d}",
            "code": f"S{i+1:03d}",
            "status": "active",
            "is_office": False,
            "address": f"Test Location {i+1}",
            "created_at": NOW,
            "updated_at": NOW,
            "seed_tag": SEED_TAG,
        })
    batch_insert("sites", docs, "extra_sites")

def seed_extra_parties(count=4500):
    """Add parties to reach 5000+ total"""
    existing = db.parties.count_documents({"company_id": COMPANY_ID})
    needed = max(0, count - existing)
    if needed == 0:
        print(f"  [parties] Already have {existing} parties, skipping")
        return
    types = ["supplier"] * 60 + ["staff"] * 15 + ["subcontractor"] * 15 + ["lender"] * 5 + ["other"] * 5
    docs = []
    for i in range(needed):
        pt = random.choice(types)
        docs.append({
            "id": _id(f"party_200k_{i}"),
            "company_id": COMPANY_ID,
            "party_type": pt,
            "name": f"Party_{pt[:3].upper()}_{i+1:04d}",
            "code": f"P{i+1:05d}",
            "phone": f"90{i:08d}",
            "status": "active",
            "opening_balance": random.choice([0, 0, 0, random.randint(1000, 50000)]),
            "opening_balance_type": random.choice(["dr", "cr"]),
            "created_at": NOW,
            "updated_at": NOW,
            "seed_tag": SEED_TAG,
        })
    batch_insert("parties", docs, "extra_parties")

def seed_extra_items(count=3000):
    """Add items to reach 5000+ total"""
    existing = db.items.count_documents({"company_id": COMPANY_ID})
    needed = max(0, count - existing)
    if needed == 0:
        print(f"  [items] Already have {existing} items, skipping")
        return
    docs = []
    for i in range(needed):
        cat = random.choice(ITEM_CATEGORIES)
        docs.append({
            "id": _id(f"item_200k_{i}"),
            "company_id": COMPANY_ID,
            "name": f"Item_{cat[:3]}_{i+1:04d}",
            "code": f"ITM{i+1:05d}",
            "unit": random.choice(["kg", "bag", "nos", "mtr", "cum", "sqm", "ltr"]),
            "category": cat,
            "hsn_code": str(random.randint(1000, 9999)),
            "status": "active",
            "created_at": NOW,
            "updated_at": NOW,
            "seed_tag": SEED_TAG,
        })
    batch_insert("items", docs, "extra_items")

def seed_bills(count=50000):
    """Generate 50K bills"""
    existing = db.bills.count_documents({"company_id": COMPANY_ID, "seed_tag": SEED_TAG})
    if existing >= count * 0.9:
        print(f"  [bills] Already have {existing} seeded bills, skipping")
        return
    sites = get_sites()
    suppliers = get_parties("supplier")
    items = get_items()
    if not sites or not suppliers:
        print("  [bills] No sites or suppliers found, skipping")
        return
    docs = []
    for i in range(count):
        site_id = random.choice(sites)
        party_id = random.choice(suppliers)
        bill_type = random.choice(BILL_TYPES + ["site_transfer_bill"] * 5)
        subtotal = random_amount(1000, 200000)
        gst_pct = random.choice([0, 5, 12, 18, 28])
        gst_amt = round(subtotal * gst_pct / 100, 2)
        grand_total = round(subtotal + gst_amt, 2)
        num_items = random.randint(1, 5)
        line_items = []
        for j in range(num_items):
            item_id = random.choice(items) if items else _id(f"item_fallback_{j}")
            qty = random.randint(1, 500)
            rate = round(random.uniform(10, 5000), 2)
            line_items.append({
                "item_id": item_id,
                "name": f"Item_{j+1}",
                "unit": random.choice(["kg", "bag", "nos", "mtr"]),
                "quantity": qty,
                "rate": rate,
                "amount": round(qty * rate, 2),
            })
        docs.append({
            "id": _id(f"bill_200k_{i}"),
            "company_id": COMPANY_ID,
            "bill_no": f"BL/{i+1:06d}",
            "bill_date": random_date(),
            "bill_type": bill_type,
            "site_id": site_id,
            "party_id": party_id,
            "party_type": "supplier",
            "line_items": line_items,
            "subtotal": subtotal,
            "gst_percent": gst_pct,
            "gst_amount": gst_amt,
            "total_amount": subtotal,
            "grand_total": grand_total,
            "status": random.choice(["active", "active", "active", "cancelled"]),
            "attachments": [],
            "remarks": f"Test bill {i+1}",
            "created_at": NOW,
            "updated_at": NOW,
            "seed_tag": SEED_TAG,
        })
    batch_insert("bills", docs, "bills")

def seed_payments(count=80000):
    """Generate 80K payments"""
    existing = db.payments.count_documents({"company_id": COMPANY_ID, "seed_tag": SEED_TAG})
    if existing >= count * 0.9:
        print(f"  [payments] Already have {existing} seeded payments, skipping")
        return
    sites = get_sites()
    suppliers = get_parties("supplier")
    all_parties = get_parties()
    docs = []
    for i in range(count):
        is_supplier = random.random() < 0.7
        party_id = random.choice(suppliers) if is_supplier and suppliers else random.choice(all_parties) if all_parties else _id(f"party_fallback")
        source_module = random.choice([None, None, None, None, "salary", "loan"])
        docs.append({
            "id": _id(f"pay_200k_{i}"),
            "company_id": COMPANY_ID,
            "payment_no": f"PAY/{i+1:06d}",
            "payment_date": random_date(),
            "site_id": random.choice(sites) if sites else _id("site_fallback"),
            "party_id": party_id,
            "party_type": "supplier" if is_supplier else random.choice(["staff", "subcontractor", "lender", "other"]),
            "amount": random_amount(500, 100000),
            "payment_type": random.choice(["supplier_payment", "advance", "refund", "misc"]),
            "payment_mode": random.choice(PAYMENT_MODES),
            "is_cash": random.random() < 0.3,
            "reference_no": f"REF-{i+1:06d}" if random.random() > 0.3 else None,
            "source_module": source_module,
            "remarks": f"Test payment {i+1}",
            "created_at": NOW,
            "updated_at": NOW,
            "seed_tag": SEED_TAG,
        })
    batch_insert("payments", docs, "payments")

def seed_expenses(count=30000):
    """Generate 30K expenses (DK + salary type)"""
    existing = db.expenses.count_documents({"company_id": COMPANY_ID, "seed_tag": SEED_TAG})
    if existing >= count * 0.9:
        print(f"  [expenses] Already have {existing} seeded expenses, skipping")
        return
    sites = get_sites()
    docs = []
    for i in range(count):
        is_salary = random.random() < 0.15
        docs.append({
            "id": _id(f"exp_200k_{i}"),
            "company_id": COMPANY_ID,
            "expense_no": f"EXP/{i+1:06d}",
            "expense_date": random_date(),
            "site_id": random.choice(sites) if sites else _id("site_fallback"),
            "expense_type": "salary" if is_salary else "daily_kharch",
            "category": "Salary" if is_salary else random.choice(EXPENSE_CATEGORIES),
            "description": f"Test expense {i+1}",
            "amount": random_amount(100, 50000),
            "is_cash": random.random() < 0.6,
            "remarks": f"Seed expense {i+1}",
            "created_at": NOW,
            "updated_at": NOW,
            "seed_tag": SEED_TAG,
        })
    batch_insert("expenses", docs, "expenses")

def seed_govt_receipts(count=5000):
    """Generate 5K govt receipts with deductions"""
    existing = db.govt_receipts.count_documents({"company_id": COMPANY_ID, "seed_tag": SEED_TAG})
    if existing >= count * 0.9:
        print(f"  [govt_receipts] Already have {existing}, skipping")
        return
    sites = get_sites()
    docs = []
    for i in range(count):
        gross = random_amount(50000, 2000000)
        tds_pct = random.choice([0, 1, 2, 2, 2])
        gst_pct = random.choice([0, 5, 12, 18])
        ret_pct = random.choice([0, 0, 5, 10])
        other_pct = random.choice([0, 0, 0, 1, 2])
        tds = round(gross * tds_pct / 100, 2)
        gst = round(gross * gst_pct / 100, 2)
        ret = round(gross * ret_pct / 100, 2)
        other = round(gross * other_pct / 100, 2)
        net = round(gross - tds - gst - ret - other, 2)
        docs.append({
            "id": _id(f"rcpt_200k_{i}"),
            "company_id": COMPANY_ID,
            "receipt_no": f"GR/{i+1:06d}",
            "receipt_date": random_date(),
            "site_id": random.choice(sites) if sites else _id("site_fallback"),
            "gross_amount": gross,
            "tds_deduction": tds,
            "gst_deduction": gst,
            "retention_deduction": ret,
            "other_deduction": other,
            "net_amount": net,
            "ra_bill_no": f"RA/{i+1:04d}",
            "remarks": f"Govt receipt {i+1}",
            "created_at": NOW,
            "updated_at": NOW,
            "seed_tag": SEED_TAG,
        })
    batch_insert("govt_receipts", docs, "govt_receipts")

def seed_challans(count=3000):
    """Generate 3K challans with line items"""
    existing = db.challans.count_documents({"company_id": COMPANY_ID, "seed_tag": SEED_TAG})
    if existing >= count * 0.9:
        print(f"  [challans] Already have {existing}, skipping")
        return
    sites = get_sites()
    suppliers = get_parties("supplier")
    items = get_items()
    docs = []
    for i in range(count):
        num_items = random.randint(1, 8)
        total = 0
        line_items = []
        for j in range(num_items):
            qty = random.randint(1, 200)
            rate = round(random.uniform(10, 5000), 2)
            amt = round(qty * rate, 2)
            total += amt
            line_items.append({
                "item_id": random.choice(items) if items else _id(f"item_{j}"),
                "name": f"Item_{j+1}",
                "unit": random.choice(["kg", "bag", "nos", "mtr"]),
                "quantity": qty,
                "rate": rate,
                "amount": amt,
            })
        docs.append({
            "id": _id(f"ch_200k_{i}"),
            "company_id": COMPANY_ID,
            "challan_no": f"CH/{i+1:06d}",
            "challan_date": random_date(),
            "site_id": random.choice(sites) if sites else _id("site_fallback"),
            "party_id": random.choice(suppliers) if suppliers else _id("party_fallback"),
            "vehicle_no": f"DL-{random.randint(1,99):02d}-{chr(random.randint(65,90))}{chr(random.randint(65,90))}-{random.randint(1000,9999)}",
            "line_items": line_items,
            "total_amount": round(total, 2),
            "status": "active",
            "converted_to_bill": random.random() < 0.3,
            "remarks": f"Test challan {i+1}",
            "created_at": NOW,
            "updated_at": NOW,
            "seed_tag": SEED_TAG,
        })
    batch_insert("challans", docs, "challans")

def seed_salary_data(staff_count=50, slip_count=600, payment_count=500):
    """Generate salary staff, slips, payments"""
    sites = get_sites()
    # Staff
    existing_staff = db.salary_staff.count_documents({"company_id": COMPANY_ID, "seed_tag": SEED_TAG})
    if existing_staff < staff_count:
        staff_docs = []
        for i in range(staff_count - existing_staff):
            staff_docs.append({
                "id": _id(f"staff_200k_{i}"),
                "company_id": COMPANY_ID,
                "name": f"Staff_{i+1:03d}",
                "phone": f"91{i:08d}",
                "designation": random.choice(["Supervisor", "Mason", "Helper", "Accountant", "Electrician", "Plumber", "Driver", "Guard"]),
                "salary_type": random.choice(["monthly", "daily"]),
                "base_salary": random.choice([12000, 15000, 18000, 20000, 22000, 25000, 30000]),
                "status": "active",
                "pf_enabled": random.random() < 0.5,
                "esi_enabled": random.random() < 0.3,
                "site_allocations": [{"site_id": random.choice(sites), "allocation_pct": 100}] if sites else [],
                "created_at": NOW,
                "updated_at": NOW,
                "seed_tag": SEED_TAG,
            })
        batch_insert("salary_staff", staff_docs, "salary_staff")

    # Slips
    staff_ids = [s["id"] for s in db.salary_staff.find({"company_id": COMPANY_ID}, {"_id": 0, "id": 1})]
    existing_slips = db.salary_slips.count_documents({"company_id": COMPANY_ID, "seed_tag": SEED_TAG})
    if existing_slips < slip_count and staff_ids:
        slip_docs = []
        months = ["2025-04", "2025-05", "2025-06", "2025-07", "2025-08", "2025-09",
                   "2025-10", "2025-11", "2025-12", "2026-01", "2026-02", "2026-03"]
        for i in range(slip_count - existing_slips):
            base = random.choice([12000, 15000, 18000, 20000, 25000])
            slip_docs.append({
                "id": _id(f"slip_200k_{i}"),
                "company_id": COMPANY_ID,
                "staff_id": random.choice(staff_ids),
                "month": random.choice(months),
                "base_salary": base,
                "days_worked": random.randint(20, 30),
                "total_days": 30,
                "gross_salary": base,
                "deductions": round(base * random.uniform(0, 0.15), 2),
                "net_salary": round(base * random.uniform(0.85, 1.0), 2),
                "status": random.choice(["generated", "paid", "partial"]),
                "created_at": NOW,
                "updated_at": NOW,
                "seed_tag": SEED_TAG,
            })
        batch_insert("salary_slips", slip_docs, "salary_slips")

    # Salary Payments
    existing_sp = db.salary_payments.count_documents({"company_id": COMPANY_ID, "seed_tag": SEED_TAG})
    if existing_sp < payment_count and staff_ids:
        sp_docs = []
        for i in range(payment_count - existing_sp):
            sp_docs.append({
                "id": _id(f"salpay_200k_{i}"),
                "company_id": COMPANY_ID,
                "staff_id": random.choice(staff_ids),
                "amount": random_amount(5000, 30000),
                "payment_date": random_date(),
                "payment_mode": random.choice(PAYMENT_MODES),
                "remarks": f"Salary payment {i+1}",
                "created_at": NOW,
                "updated_at": NOW,
                "seed_tag": SEED_TAG,
            })
        batch_insert("salary_payments", sp_docs, "salary_payments")

def seed_loans(count=100):
    """Generate loans + schedule + payments"""
    lenders = get_parties("lender")
    if not lenders:
        lenders = [_id("default_lender")]
    # Loans
    existing = db.loans_v2.count_documents({"company_id": COMPANY_ID, "seed_tag": SEED_TAG})
    if existing >= count:
        print(f"  [loans] Already have {existing}, skipping")
        return
    loan_docs = []
    schedule_docs = []
    lp_docs = []
    for i in range(count):
        loan_id = _id(f"loan_200k_{i}")
        principal = random.choice([100000, 200000, 500000, 1000000, 2000000])
        rate = random.choice([8, 9, 10, 11, 12])
        tenure = random.choice([12, 24, 36, 48, 60])
        loan_docs.append({
            "id": loan_id,
            "company_id": COMPANY_ID,
            "lender_id": random.choice(lenders),
            "loan_type": random.choice(["term", "od", "cc"]),
            "principal_amount": principal,
            "interest_rate": rate,
            "tenure_months": tenure,
            "disbursement_date": random_date("2025-04-01", "2025-12-31"),
            "status": "active",
            "remarks": f"Loan {i+1}",
            "created_at": NOW,
            "updated_at": NOW,
            "seed_tag": SEED_TAG,
        })
        # Generate schedule
        for m in range(min(tenure, 12)):
            interest_due = round(principal * rate / 100 / 12, 2)
            emi = round(principal / tenure + interest_due, 2)
            schedule_docs.append({
                "id": _id(f"sched_200k_{i}_{m}"),
                "loan_id": loan_id,
                "company_id": COMPANY_ID,
                "period_start_date": f"2025-{(4+m)%12+1:02d}-01",
                "period_end_date": f"2025-{(4+m)%12+1:02d}-28",
                "emi_amount": emi,
                "principal_due": round(principal / tenure, 2),
                "interest_due_final": interest_due,
                "status": "pending",
                "seed_tag": SEED_TAG,
            })
        # Generate some payments
        for p in range(random.randint(1, 4)):
            lp_docs.append({
                "id": _id(f"lpay_200k_{i}_{p}"),
                "loan_id": loan_id,
                "company_id": COMPANY_ID,
                "amount": round(principal / tenure + principal * rate / 100 / 12, 2),
                "payment_date": random_date(),
                "payment_mode": random.choice(PAYMENT_MODES),
                "seed_tag": SEED_TAG,
            })

    batch_insert("loans_v2", loan_docs, "loans_v2")
    batch_insert("loan_schedule_v2", schedule_docs, "loan_schedule")
    batch_insert("loan_payments_v2", lp_docs, "loan_payments")

def seed_fd_bg(fd_count=500, bg_count=500):
    """Generate FD and BG entries"""
    sites = get_sites()
    # FDs
    existing_fd = db.fd_entries.count_documents({"company_id": COMPANY_ID, "seed_tag": SEED_TAG})
    if existing_fd < fd_count:
        fd_docs = []
        for i in range(fd_count):
            principal = random.choice([100000, 200000, 500000, 1000000])
            fd_docs.append({
                "id": _id(f"fd_200k_{i}"),
                "company_id": COMPANY_ID,
                "fd_number": f"FD/{i+1:04d}",
                "bank_name": random.choice(["SBI", "PNB", "HDFC", "ICICI", "BOB"]),
                "principal_amount": principal,
                "interest_rate": random.choice([6.5, 7.0, 7.25, 7.5, 8.0]),
                "start_date": random_date("2025-04-01", "2025-10-01"),
                "maturity_date": random_date("2026-04-01", "2028-03-31"),
                "status": random.choice(["active", "active", "matured"]),
                "remarks": f"FD {i+1}",
                "created_at": NOW,
                "seed_tag": SEED_TAG,
            })
        batch_insert("fd_entries", fd_docs, "fd_entries")

    # BGs
    existing_bg = db.bg_entries.count_documents({"company_id": COMPANY_ID, "seed_tag": SEED_TAG})
    if existing_bg < bg_count:
        bg_docs = []
        bg_exp_docs = []
        for i in range(bg_count):
            bg_id = _id(f"bg_200k_{i}")
            amount = random.choice([50000, 100000, 200000, 500000])
            bg_docs.append({
                "id": bg_id,
                "company_id": COMPANY_ID,
                "bg_number": f"BG/{i+1:04d}",
                "bank_name": random.choice(["SBI", "PNB", "HDFC", "ICICI"]),
                "amount": amount,
                "site_id": random.choice(sites) if sites else _id("site_fallback"),
                "issue_date": random_date("2025-04-01", "2025-12-01"),
                "expiry_date": random_date("2026-04-01", "2027-03-31"),
                "status": random.choice(["active", "active", "released", "invoked"]),
                "created_at": NOW,
                "seed_tag": SEED_TAG,
            })
            # BG charges
            bg_exp_docs.append({
                "id": _id(f"bgexp_200k_{i}"),
                "company_id": COMPANY_ID,
                "bg_id": bg_id,
                "site_id": random.choice(sites) if sites else _id("site_fallback"),
                "amount": round(amount * random.uniform(0.005, 0.02), 2),
                "expense_date": random_date(),
                "description": f"BG commission {i+1}",
                "seed_tag": SEED_TAG,
            })
        batch_insert("bg_entries", bg_docs, "bg_entries")
        batch_insert("bg_expenses", bg_exp_docs, "bg_expenses")

def seed_other_income(count=2000):
    """Generate other income entries"""
    existing = db.other_income.count_documents({"company_id": COMPANY_ID, "seed_tag": SEED_TAG})
    if existing >= count:
        print(f"  [other_income] Already have {existing}, skipping")
        return
    sites = get_sites()
    docs = []
    for i in range(count):
        docs.append({
            "id": _id(f"oi_200k_{i}"),
            "company_id": COMPANY_ID,
            "income_date": random_date(),
            "site_id": random.choice(sites) if sites else _id("site_fallback"),
            "source": random.choice(["FD Interest", "Scrap Sale", "Machinery Rent", "Misc", "Insurance Claim"]),
            "description": f"Other income {i+1}",
            "total_amount": random_amount(1000, 100000),
            "created_at": NOW,
            "seed_tag": SEED_TAG,
        })
    batch_insert("other_income", docs, "other_income")

def seed_p2_deals(count=200):
    """Generate P2 deals"""
    existing = db.p2_deals.count_documents({"company_id": COMPANY_ID, "seed_tag": SEED_TAG})
    if existing >= count:
        return
    sites = get_sites()
    docs = []
    for i in range(count):
        deal_amount = random_amount(100000, 5000000)
        docs.append({
            "id": _id(f"p2_200k_{i}"),
            "company_id": COMPANY_ID,
            "deal_date": random_date(),
            "site_id": random.choice(sites) if sites else _id("site_fallback"),
            "deal_amount": deal_amount,
            "commission_amount": round(deal_amount * random.uniform(0.01, 0.05), 2),
            "status": random.choice(["active", "completed"]),
            "remarks": f"P2 deal {i+1}",
            "created_at": NOW,
            "seed_tag": SEED_TAG,
        })
    batch_insert("p2_deals", docs, "p2_deals")

def seed_roznamcha(count=3000):
    """Generate roznamcha/wallet expenses"""
    existing = db.roznamcha_expenses.count_documents({"company_id": COMPANY_ID, "seed_tag": SEED_TAG})
    if existing >= count:
        return
    sites = get_sites()
    docs = []
    for i in range(count):
        docs.append({
            "id": _id(f"roz_200k_{i}"),
            "company_id": COMPANY_ID,
            "entry_date": random_date(),
            "expense_date": random_date(),
            "site_id": random.choice(sites) if sites else _id("site_fallback"),
            "amount": random_amount(100, 20000),
            "category": random.choice(EXPENSE_CATEGORIES),
            "description": f"Roznamcha entry {i+1}",
            "status": "approved",
            "created_at": NOW,
            "seed_tag": SEED_TAG,
        })
    batch_insert("roznamcha_expenses", docs, "roznamcha_expenses")

def seed_site_transfers(count=2000):
    """Generate site transfer records"""
    existing = db.site_transfers_v2.count_documents({"company_id": COMPANY_ID, "seed_tag": SEED_TAG})
    if existing >= count:
        return
    sites = get_sites()
    items = get_items()
    if len(sites) < 2:
        print("  [site_transfers] Need at least 2 sites, skipping")
        return
    docs = []
    for i in range(count):
        src, dst = random.sample(sites, 2)
        docs.append({
            "id": _id(f"xfer_200k_{i}"),
            "company_id": COMPANY_ID,
            "transfer_no": f"ST/{i+1:05d}",
            "transfer_date": random_date(),
            "source_site_id": src,
            "destination_site_id": dst,
            "items": [{
                "item_id": random.choice(items) if items else _id(f"item_{j}"),
                "quantity": random.randint(1, 100),
                "rate": round(random.uniform(10, 5000), 2),
            } for j in range(random.randint(1, 5))],
            "total_amount": random_amount(5000, 200000),
            "status": random.choice(["completed", "completed", "pending"]),
            "remarks": f"Transfer {i+1}",
            "created_at": NOW,
            "seed_tag": SEED_TAG,
        })
    batch_insert("site_transfers_v2", docs, "site_transfers")

def seed_inventory(count=10000):
    """Generate inventory transactions"""
    sites = get_sites()
    items = get_items()
    if not sites or not items:
        print("  [inventory] No sites or items, skipping")
        return
    # Stock entries
    existing = db.inventory_stock.count_documents({"company_id": COMPANY_ID, "seed_tag": SEED_TAG})
    if existing < count:
        docs = []
        for i in range(count):
            docs.append({
                "id": _id(f"inv_200k_{i}"),
                "company_id": COMPANY_ID,
                "site_id": random.choice(sites),
                "item_id": random.choice(items),
                "transaction_type": random.choice(["grn", "consumption", "transfer_in", "transfer_out", "adjustment"]),
                "quantity": random.randint(1, 500) * (1 if random.random() > 0.3 else -1),
                "rate": round(random.uniform(10, 5000), 2),
                "date": random_date(),
                "reference_no": f"INV/{i+1:06d}",
                "created_at": NOW,
                "seed_tag": SEED_TAG,
            })
        batch_insert("inventory_stock", docs, "inventory_stock")

def seed_audit_logs(count=5000):
    """Generate audit log entries"""
    existing = db.audit_logs.count_documents({"company_id": COMPANY_ID, "seed_tag": SEED_TAG})
    if existing >= count:
        return
    docs = []
    modules = ["bills", "payments", "expenses", "challans", "salary", "loans", "receipts", "transfers"]
    actions = ["create", "update", "delete", "approve", "reject", "export"]
    for i in range(count):
        docs.append({
            "id": _id(f"audit_200k_{i}"),
            "company_id": COMPANY_ID,
            "user_id": _id("golden_owner"),
            "user_name": "Golden Admin",
            "action": random.choice(actions),
            "module": random.choice(modules),
            "entity_id": _id(f"entity_{i}"),
            "details": {"test": True, "idx": i},
            "timestamp": NOW,
            "seed_tag": SEED_TAG,
        })
    batch_insert("audit_logs", docs, "audit_logs")

# ═══════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════

def main():
    start = time.time()
    print("=" * 60)
    print("ULTIMATE 200K SEED — Site Pe ERP")
    print("=" * 60)

    resolve_company()
    sites = get_sites()
    print(f"Starting sites: {len(sites)}")

    print("\n─── Phase 1: Masters ───")
    seed_extra_sites(18)
    seed_extra_parties(4500)
    seed_extra_items(3000)

    print("\n─── Phase 2: Transactions ───")
    seed_bills(50000)
    seed_payments(80000)
    seed_expenses(30000)
    seed_challans(3000)
    seed_govt_receipts(5000)

    print("\n─── Phase 3: Salary ───")
    seed_salary_data(50, 600, 500)

    print("\n─── Phase 4: Finance ───")
    seed_loans(100)
    seed_fd_bg(500, 500)
    seed_other_income(2000)
    seed_p2_deals(200)
    seed_roznamcha(3000)

    print("\n─── Phase 5: Operations ───")
    seed_site_transfers(2000)
    seed_inventory(10000)
    seed_audit_logs(5000)

    elapsed = time.time() - start

    # Final counts
    print("\n" + "=" * 60)
    print("FINAL COUNTS:")
    total = 0
    for coll in sorted(db.list_collection_names()):
        cnt = db[coll].count_documents({})
        if cnt > 0:
            print(f"  {coll}: {cnt:,}")
            total += cnt
    print(f"\n  TOTAL DOCUMENTS: {total:,}")
    print(f"  Time: {elapsed:.1f}s")
    print("=" * 60)

if __name__ == "__main__":
    main()
