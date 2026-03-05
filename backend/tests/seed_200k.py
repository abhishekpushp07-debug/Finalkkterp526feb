"""
ULTIMATE 200K SEED — Process-Driven
====================================
Creates 200K+ documents following the actual business process:
  Masters → Challans → Bills → Payments → Expenses → Receipts → Salary → Loans → FD/BG → Transfers

Every document references REAL masters. Denormalized fields included.
Run: cd /app/backend && python3 tests/seed_200k.py
"""
import pymongo, os, uuid, random, time
from datetime import datetime, timezone, timedelta

MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "test_database")
client = pymongo.MongoClient(MONGO_URL)
db = client[DB_NAME]

SEED_TAG = "ultimate_200k_v2"
NOW = datetime.now(timezone.utc).isoformat()
FY_MONTHS = [f"2025-{m:02d}" for m in range(4, 13)] + [f"2026-{m:02d}" for m in range(1, 4)]

def _id(name):
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"u200kv2.{name}"))

def random_date(month=None):
    if month:
        y, m = int(month[:4]), int(month[5:7])
        d = random.randint(1, 28)
        return f"{y}-{m:02d}-{d:02d}"
    m = random.choice(FY_MONTHS)
    return random_date(m)

def random_amount(lo=500, hi=500000):
    return round(random.uniform(lo, hi), 2)

def batch_insert(coll_name, docs, label=""):
    if not docs: return 0
    total = 0
    for i in range(0, len(docs), 5000):
        batch = docs[i:i+5000]
        try:
            r = db[coll_name].insert_many(batch, ordered=False)
            total += len(r.inserted_ids)
        except pymongo.errors.BulkWriteError as e:
            total += e.details.get("nInserted", 0)
    print(f"  [{label or coll_name}] {total:,}")
    return total


# ═══════════════════════════════════════════════════════════════
# LOAD EXISTING MASTERS
# ═══════════════════════════════════════════════════════════════

def load_masters():
    comp = db.companies.find_one({"code": "0001"}, {"_id": 0})
    assert comp, "Golden company 0001 not found"
    cid = comp["id"]

    sites = list(db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}))
    parties = list(db.parties.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1, "party_type": 1, "opening_balance": 1}))
    items = list(db.items.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1, "unit": 1, "category": 1}))
    staff = list(db.salary_staff.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1, "designation": 1, "base_salary": 1, "salary_type": 1, "site_allocations": 1}))
    bank_accounts = list(db.bank_accounts.find({"company_id": cid}, {"_id": 0, "id": 1, "bank_name": 1}))

    # Group parties by type
    suppliers = [p for p in parties if p.get("party_type") == "supplier"]
    staff_parties = [p for p in parties if p.get("party_type") == "staff"]
    lenders = [p for p in parties if p.get("party_type") == "lender"]
    # If no lenders, use first 5 suppliers as lenders
    if not lenders:
        lenders = suppliers[:5]

    print(f"  Masters loaded: {len(sites)} sites, {len(suppliers)} suppliers, {len(items)} items, {len(staff)} staff, {len(lenders)} lenders, {len(bank_accounts)} banks")
    return {
        "cid": cid, "sites": sites, "suppliers": suppliers, "items": items,
        "staff": staff, "lenders": lenders, "parties": parties,
        "bank_accounts": bank_accounts,
    }


# ═══════════════════════════════════════════════════════════════
# PHASE 1: CHALLANS (3K) — Supplier delivers material to site
# ═══════════════════════════════════════════════════════════════

def seed_challans(m, count=3000):
    cid = m["cid"]
    if db.challans.count_documents({"company_id": cid, "seed_tag": SEED_TAG}) >= count * 0.9:
        print(f"  [challans] Already seeded"); return
    docs = []
    for i in range(count):
        site = random.choice(m["sites"])
        supplier = random.choice(m["suppliers"])
        num_items = random.randint(1, 6)
        line_items = []
        total = 0
        for j in range(num_items):
            item = random.choice(m["items"])
            qty = random.randint(1, 200)
            rate = round(random.uniform(10, 5000), 2)
            amt = round(qty * rate, 2)
            total += amt
            line_items.append({
                "item_id": item["id"], "item_name": item["name"],
                "unit": item.get("unit", "nos"), "quantity": qty,
                "rate": rate, "amount": amt,
            })
        docs.append({
            "id": _id(f"ch_{i}"), "company_id": cid,
            "challan_no": f"CH/{i+1:06d}", "challan_date": random_date(),
            "site_id": site["id"], "site_name": site["name"],
            "party_id": supplier["id"], "party_name": supplier["name"],
            "vehicle_no": f"DL-{random.randint(1,99):02d}-{chr(random.randint(65,90))}{chr(random.randint(65,90))}-{random.randint(1000,9999)}",
            "line_items": line_items, "total_amount": round(total, 2),
            "status": "active", "converted_to_bill": False,
            "created_at": NOW, "updated_at": NOW, "seed_tag": SEED_TAG,
        })
    batch_insert("challans", docs, "challans")


# ═══════════════════════════════════════════════════════════════
# PHASE 2: BILLS (50K) — Invoice from supplier for delivered material
# ═══════════════════════════════════════════════════════════════

def seed_bills(m, count=50000):
    cid = m["cid"]
    if db.bills.count_documents({"company_id": cid, "seed_tag": SEED_TAG}) >= count * 0.9:
        print(f"  [bills] Already seeded"); return
    docs = []
    for i in range(count):
        site = random.choice(m["sites"])
        supplier = random.choice(m["suppliers"])
        bill_type = random.choices(
            ["supplier_bill", "direct_bill", "labour_bill", "site_transfer_bill"],
            weights=[70, 15, 10, 5]
        )[0]
        num_items = random.randint(1, 5)
        line_items = []
        subtotal = 0
        for j in range(num_items):
            item = random.choice(m["items"])
            qty = random.randint(1, 500)
            rate = round(random.uniform(10, 5000), 2)
            amt = round(qty * rate, 2)
            subtotal += amt
            line_items.append({
                "item_id": item["id"], "item_name": item["name"],
                "unit": item.get("unit", "nos"), "quantity": qty,
                "rate": rate, "amount": amt,
            })
        gst_pct = random.choice([0, 5, 12, 18, 28])
        gst_amt = round(subtotal * gst_pct / 100, 2)
        grand_total = round(subtotal + gst_amt, 2)
        docs.append({
            "id": _id(f"bl_{i}"), "company_id": cid,
            "bill_no": f"BL/{i+1:06d}", "bill_date": random_date(),
            "bill_type": bill_type,
            "site_id": site["id"], "site_name": site["name"],
            "party_id": supplier["id"], "party_name": supplier["name"],
            "party_type": "supplier",
            "line_items": line_items, "subtotal": round(subtotal, 2),
            "gst_percent": gst_pct, "gst_amount": gst_amt,
            "total_amount": round(subtotal, 2), "grand_total": grand_total,
            "status": random.choices(["active", "cancelled"], weights=[95, 5])[0],
            "attachments": [], "remarks": "",
            "created_at": NOW, "updated_at": NOW, "seed_tag": SEED_TAG,
        })
    batch_insert("bills", docs, "bills")


# ═══════════════════════════════════════════════════════════════
# PHASE 3: PAYMENTS (80K) — Pay supplier against bills
# ═══════════════════════════════════════════════════════════════

def seed_payments(m, count=80000):
    cid = m["cid"]
    if db.payments.count_documents({"company_id": cid, "seed_tag": SEED_TAG}) >= count * 0.9:
        print(f"  [payments] Already seeded"); return
    modes = ["cash", "neft", "rtgs", "upi", "cheque"]
    bank_id = m["bank_accounts"][0]["id"] if m["bank_accounts"] else None
    docs = []
    for i in range(count):
        site = random.choice(m["sites"])
        is_supplier = random.random() < 0.7
        if is_supplier:
            party = random.choice(m["suppliers"])
            ptype = "supplier"
        else:
            party = random.choice(m["parties"])
            ptype = party.get("party_type", "other")
        mode = random.choice(modes)
        is_cash = mode == "cash"
        # Exclude salary/loan dual-write in main payments
        source_module = None
        docs.append({
            "id": _id(f"pay_{i}"), "company_id": cid,
            "payment_no": f"PAY/{i+1:06d}", "payment_date": random_date(),
            "site_id": site["id"], "site_name": site["name"],
            "party_id": party["id"], "party_name": party["name"],
            "party_type": ptype,
            "amount": random_amount(500, 100000),
            "payment_type": "supplier_payment" if is_supplier else "misc_payment",
            "payment_mode": mode, "is_cash": is_cash,
            "bank_account_id": bank_id if not is_cash else None,
            "reference_no": f"REF-{i+1:06d}" if not is_cash else None,
            "source_module": source_module,
            "remarks": "", "created_at": NOW, "updated_at": NOW, "seed_tag": SEED_TAG,
        })
    batch_insert("payments", docs, "payments")


# ═══════════════════════════════════════════════════════════════
# PHASE 4: EXPENSES (30K) — Daily Kharch at sites
# ═══════════════════════════════════════════════════════════════

EXPENSE_CATEGORIES = [
    "Diesel/Fuel", "Transport", "Labour Misc", "Repair/Maintenance",
    "Safety/PPE", "Tools/Consumables", "Misc Petty Cash", "Food/Tea",
    "Electrical", "Plumbing", "Cleaning", "Security", "Medical",
    "Printing/Stationery", "Water/Supply", "Site Office",
]

def seed_expenses(m, count=30000):
    cid = m["cid"]
    if db.expenses.count_documents({"company_id": cid, "seed_tag": SEED_TAG}) >= count * 0.9:
        print(f"  [expenses] Already seeded"); return
    docs = []
    for i in range(count):
        site = random.choice(m["sites"])
        is_salary = random.random() < 0.1
        cat = "Salary" if is_salary else random.choice(EXPENSE_CATEGORIES)
        docs.append({
            "id": _id(f"exp_{i}"), "company_id": cid,
            "expense_no": f"EXP/{i+1:06d}", "expense_date": random_date(),
            "site_id": site["id"], "site_name": site["name"],
            "expense_type": "salary" if is_salary else "daily_kharch",
            "category": cat, "description": f"{cat} expense",
            "amount": random_amount(100, 50000),
            "is_cash": random.random() < 0.6,
            "remarks": "", "created_at": NOW, "updated_at": NOW, "seed_tag": SEED_TAG,
        })
    batch_insert("expenses", docs, "expenses")


# ═══════════════════════════════════════════════════════════════
# PHASE 5: GOVT RECEIPTS (5K) — Client pays us with deductions
# ═══════════════════════════════════════════════════════════════

def seed_govt_receipts(m, count=5000):
    cid = m["cid"]
    if db.govt_receipts.count_documents({"company_id": cid, "seed_tag": SEED_TAG}) >= count * 0.9:
        print(f"  [receipts] Already seeded"); return
    docs = []
    for i in range(count):
        site = random.choice(m["sites"])
        gross = random_amount(50000, 2000000)
        tds_pct = random.choice([0, 1, 2, 2, 2])
        gst_pct = random.choice([0, 5, 12, 18])
        ret_pct = random.choice([0, 0, 5, 10])
        oth_pct = random.choice([0, 0, 0, 1, 2])
        tds = round(gross * tds_pct / 100, 2)
        gst = round(gross * gst_pct / 100, 2)
        ret = round(gross * ret_pct / 100, 2)
        oth = round(gross * oth_pct / 100, 2)
        net = round(gross - tds - gst - ret - oth, 2)
        docs.append({
            "id": _id(f"rcpt_{i}"), "company_id": cid,
            "receipt_no": f"GR/{i+1:06d}", "receipt_date": random_date(),
            "site_id": site["id"], "site_name": site["name"],
            "gross_amount": gross, "tds_deduction": tds,
            "gst_deduction": gst, "retention_deduction": ret,
            "other_deduction": oth, "net_amount": net,
            "ra_bill_no": f"RA/{i+1:04d}", "remarks": "",
            "created_at": NOW, "updated_at": NOW, "seed_tag": SEED_TAG,
        })
    batch_insert("govt_receipts", docs, "govt_receipts")


# ═══════════════════════════════════════════════════════════════
# PHASE 6: SALARY (staff → slips → payments)
# ═══════════════════════════════════════════════════════════════

def seed_salary(m, extra_staff=45):
    cid = m["cid"]
    existing_staff = list(db.salary_staff.find({"company_id": cid}, {"_id": 0}))
    # Add more staff if needed
    if len(existing_staff) < 50:
        new_staff = []
        desigs = ["Supervisor", "Mason", "Helper", "Electrician", "Plumber", "Driver", "Guard", "Accountant"]
        for i in range(extra_staff):
            site = random.choice(m["sites"])
            name = f"Staff_{i+100:03d}"
            new_staff.append({
                "id": _id(f"staff_{i}"), "company_id": cid,
                "name": name, "phone": f"80{i:08d}",
                "designation": random.choice(desigs),
                "salary_type": random.choice(["monthly", "daily"]),
                "base_salary": random.choice([12000, 15000, 18000, 20000, 22000, 25000, 30000]),
                "status": "active",
                "pf_enabled": random.random() < 0.5,
                "esi_enabled": random.random() < 0.3,
                "site_allocations": [{"site_id": site["id"], "site_name": site["name"], "allocation_pct": 100}],
                "created_at": NOW, "updated_at": NOW, "seed_tag": SEED_TAG,
            })
        batch_insert("salary_staff", new_staff, "extra_staff")
        existing_staff.extend(new_staff)

    # Salary slips — one per staff per month
    if db.salary_slips.count_documents({"company_id": cid, "seed_tag": SEED_TAG}) < 200:
        slip_docs = []
        for month in FY_MONTHS:
            for staff in existing_staff:
                base = staff.get("base_salary", 15000)
                days_worked = random.randint(22, 30)
                gross = round(base * days_worked / 30, 2)
                pf = round(gross * 0.12, 2) if staff.get("pf_enabled") else 0
                esi = round(gross * 0.0075, 2) if staff.get("esi_enabled") else 0
                total_ded = round(pf + esi, 2)
                net = round(gross - total_ded, 2)
                alloc = staff.get("site_allocations", [{}])
                site_id = alloc[0].get("site_id", m["sites"][0]["id"]) if alloc else m["sites"][0]["id"]
                site_name = alloc[0].get("site_name", m["sites"][0]["name"]) if alloc else m["sites"][0]["name"]
                slip_docs.append({
                    "id": _id(f"slip_{staff['id']}_{month}"), "company_id": cid,
                    "staff_id": staff["id"], "staff_name": staff["name"],
                    "designation": staff.get("designation", "Staff"),
                    "month": month, "base_salary": base,
                    "days_worked": days_worked, "total_days": 30,
                    "gross_salary": gross, "pf_deduction": pf, "esi_deduction": esi,
                    "total_deductions": total_ded, "net_salary": net,
                    "site_id": site_id, "site_name": site_name,
                    "status": random.choice(["generated", "paid", "paid", "paid"]),
                    "created_at": NOW, "updated_at": NOW, "seed_tag": SEED_TAG,
                })
        batch_insert("salary_slips", slip_docs, "salary_slips")

    # Salary payments
    if db.salary_payments.count_documents({"company_id": cid, "seed_tag": SEED_TAG}) < 100:
        sp_docs = []
        for month in FY_MONTHS:
            for staff in existing_staff:
                if random.random() < 0.8:  # 80% get paid
                    sp_docs.append({
                        "id": _id(f"salpay_{staff['id']}_{month}"), "company_id": cid,
                        "staff_id": staff["id"], "staff_name": staff["name"],
                        "amount": round(staff.get("base_salary", 15000) * random.uniform(0.85, 1.0), 2),
                        "payment_date": random_date(month),
                        "payment_mode": random.choice(["cash", "neft", "upi"]),
                        "month": month, "remarks": f"Salary {month}",
                        "created_at": NOW, "updated_at": NOW, "seed_tag": SEED_TAG,
                    })
        batch_insert("salary_payments", sp_docs, "salary_payments")


# ═══════════════════════════════════════════════════════════════
# PHASE 7: LOANS (100 loans + schedule + payments)
# ═══════════════════════════════════════════════════════════════

def seed_loans(m, count=100):
    cid = m["cid"]
    if db.loans_v2.count_documents({"company_id": cid, "seed_tag": SEED_TAG}) >= count * 0.9:
        print(f"  [loans] Already seeded"); return
    loan_docs, sched_docs, pay_docs = [], [], []
    for i in range(count):
        lender = random.choice(m["lenders"])
        loan_id = _id(f"loan_{i}")
        principal = random.choice([100000, 200000, 500000, 1000000, 2000000])
        rate = random.choice([8, 9, 10, 11, 12])
        tenure = random.choice([12, 24, 36, 48])
        disb_month = random.choice(FY_MONTHS[:6])
        loan_docs.append({
            "id": loan_id, "company_id": cid,
            "lender_id": lender["id"], "lender_name": lender["name"],
            "loan_type": random.choice(["term_loan", "overdraft", "cc"]),
            "principal_amount": principal, "interest_rate": rate,
            "tenure_months": tenure,
            "start_date": random_date(disb_month),
            "disbursement_date": random_date(disb_month),
            "interest_frequency": "MONTHLY",
            "day_count_convention": "ACTUAL/365",
            "status": "active", "remarks": f"Loan from {lender['name']}",
            "created_at": NOW, "updated_at": NOW, "seed_tag": SEED_TAG,
        })
        # Schedule entries
        for j in range(min(tenure, 12)):
            idx = FY_MONTHS.index(disb_month) if disb_month in FY_MONTHS else 0
            sched_month = FY_MONTHS[min(idx + j, len(FY_MONTHS) - 1)]
            interest = round(principal * rate / 100 / 12, 2)
            emi = round(principal / tenure + interest, 2)
            sched_docs.append({
                "id": _id(f"sched_{i}_{j}"), "loan_id": loan_id, "company_id": cid,
                "period_start_date": f"{sched_month}-01",
                "period_end_date": f"{sched_month}-28",
                "emi_amount": emi, "principal_due": round(principal / tenure, 2),
                "interest_due_final": interest,
                "status": "paid" if j < 4 else "pending",
                "seed_tag": SEED_TAG,
            })
        # Some payments
        for j in range(random.randint(1, 4)):
            pay_docs.append({
                "id": _id(f"lpay_{i}_{j}"), "loan_id": loan_id, "company_id": cid,
                "amount": round(principal / tenure + principal * rate / 100 / 12, 2),
                "payment_date": random_date(),
                "payment_mode": random.choice(["neft", "rtgs", "cheque"]),
                "seed_tag": SEED_TAG,
            })
    batch_insert("loans_v2", loan_docs, "loans")
    batch_insert("loan_schedule_v2", sched_docs, "loan_schedule")
    batch_insert("loan_payments_v2", pay_docs, "loan_payments")


# ═══════════════════════════════════════════════════════════════
# PHASE 8: FD/BG (500 each)
# ═══════════════════════════════════════════════════════════════

def seed_fd_bg(m, fd_count=500, bg_count=500):
    cid = m["cid"]
    banks = ["SBI", "PNB", "HDFC", "ICICI", "BOB", "Axis", "Kotak"]
    # FDs
    if db.fd_entries.count_documents({"company_id": cid, "seed_tag": SEED_TAG}) < fd_count:
        fd_docs = []
        for i in range(fd_count):
            principal = random.choice([100000, 200000, 500000, 1000000])
            fd_docs.append({
                "id": _id(f"fd_{i}"), "company_id": cid,
                "fd_number": f"FD/{i+1:04d}",
                "bank_name": random.choice(banks),
                "principal_amount": principal,
                "interest_rate": random.choice([6.5, 7.0, 7.25, 7.5, 8.0]),
                "start_date": random_date(random.choice(FY_MONTHS[:6])),
                "maturity_date": random_date(random.choice(FY_MONTHS[6:])),
                "status": random.choice(["active", "active", "matured"]),
                "created_at": NOW, "seed_tag": SEED_TAG,
            })
        batch_insert("fd_entries", fd_docs, "fd_entries")

    # BGs
    if db.bg_entries.count_documents({"company_id": cid, "seed_tag": SEED_TAG}) < bg_count:
        bg_docs, bg_exp_docs = [], []
        for i in range(bg_count):
            bg_id = _id(f"bg_{i}")
            site = random.choice(m["sites"])
            amount = random.choice([50000, 100000, 200000, 500000])
            bg_docs.append({
                "id": bg_id, "company_id": cid,
                "bg_number": f"BG/{i+1:04d}",
                "bank_name": random.choice(banks),
                "amount": amount,
                "site_id": site["id"], "site_name": site["name"],
                "issue_date": random_date(random.choice(FY_MONTHS[:6])),
                "expiry_date": random_date(random.choice(FY_MONTHS[6:])),
                "status": random.choice(["active", "active", "released", "invoked"]),
                "created_at": NOW, "seed_tag": SEED_TAG,
            })
            bg_exp_docs.append({
                "id": _id(f"bgexp_{i}"), "company_id": cid,
                "bg_id": bg_id, "site_id": site["id"],
                "amount": round(amount * random.uniform(0.005, 0.02), 2),
                "expense_date": random_date(), "description": f"BG commission",
                "seed_tag": SEED_TAG,
            })
        batch_insert("bg_entries", bg_docs, "bg_entries")
        batch_insert("bg_expenses", bg_exp_docs, "bg_expenses")


# ═══════════════════════════════════════════════════════════════
# PHASE 9: OTHER MODULES
# ═══════════════════════════════════════════════════════════════

def seed_other_modules(m):
    cid = m["cid"]

    # P2 Deals (200)
    if db.p2_deals.count_documents({"company_id": cid, "seed_tag": SEED_TAG}) < 200:
        docs = []
        for i in range(200):
            site = random.choice(m["sites"])
            deal_amt = random_amount(100000, 5000000)
            docs.append({
                "id": _id(f"p2_{i}"), "company_id": cid,
                "deal_date": random_date(), "site_id": site["id"], "site_name": site["name"],
                "deal_amount": deal_amt,
                "commission_amount": round(deal_amt * random.uniform(0.01, 0.05), 2),
                "status": random.choice(["active", "completed"]),
                "created_at": NOW, "seed_tag": SEED_TAG,
            })
        batch_insert("p2_deals", docs, "p2_deals")

    # Roznamcha / Wallet expenses (3000)
    if db.roznamcha_expenses.count_documents({"company_id": cid, "seed_tag": SEED_TAG}) < 3000:
        docs = []
        for i in range(3000):
            site = random.choice(m["sites"])
            docs.append({
                "id": _id(f"roz_{i}"), "company_id": cid,
                "entry_date": random_date(), "expense_date": random_date(),
                "site_id": site["id"], "site_name": site["name"],
                "amount": random_amount(100, 20000),
                "category": random.choice(EXPENSE_CATEGORIES),
                "description": "Roznamcha entry", "status": "approved",
                "created_at": NOW, "seed_tag": SEED_TAG,
            })
        batch_insert("roznamcha_expenses", docs, "roznamcha")

    # Other Income (2000)
    if db.other_income.count_documents({"company_id": cid, "seed_tag": SEED_TAG}) < 2000:
        docs = []
        sources = ["FD Interest", "Scrap Sale", "Machinery Rent", "Misc", "Insurance Claim"]
        for i in range(2000):
            site = random.choice(m["sites"])
            docs.append({
                "id": _id(f"oi_{i}"), "company_id": cid,
                "income_date": random_date(),
                "site_id": site["id"], "site_name": site["name"],
                "source": random.choice(sources),
                "description": "Other income entry",
                "total_amount": random_amount(1000, 100000),
                "created_at": NOW, "seed_tag": SEED_TAG,
            })
        batch_insert("other_income", docs, "other_income")

    # Site Transfers (2000)
    if db.site_transfers_v2.count_documents({"company_id": cid, "seed_tag": SEED_TAG}) < 2000 and len(m["sites"]) >= 2:
        docs = []
        for i in range(2000):
            src, dst = random.sample(m["sites"], 2)
            num_items = random.randint(1, 4)
            line_items = []
            total = 0
            for j in range(num_items):
                item = random.choice(m["items"])
                qty = random.randint(1, 100)
                rate = round(random.uniform(10, 5000), 2)
                amt = round(qty * rate, 2)
                total += amt
                line_items.append({
                    "item_id": item["id"], "item_name": item["name"],
                    "unit": item.get("unit", "nos"), "quantity": qty,
                    "rate": rate, "base_rate": rate, "final_rate": rate,
                    "amount": amt, "adjustment_type": "none", "adjustment_pct": 0,
                })
            docs.append({
                "id": _id(f"xfer_{i}"), "company_id": cid,
                "transfer_no": f"ST/{i+1:05d}", "transfer_date": random_date(),
                "source_site_id": src["id"], "source_site_name": src["name"],
                "destination_site_id": dst["id"], "destination_site_name": dst["name"],
                "line_items": line_items, "total_amount": round(total, 2),
                "status": random.choice(["completed", "completed", "dispatched", "pending"]),
                "vehicle_no": None, "remarks": "",
                "created_at": NOW, "updated_at": NOW, "seed_tag": SEED_TAG,
            })
        batch_insert("site_transfers_v2", docs, "site_transfers")

    # Inventory Stock (10000)
    if db.inventory_stock.count_documents({"company_id": cid, "seed_tag": SEED_TAG}) < 10000:
        docs = []
        for i in range(10000):
            site = random.choice(m["sites"])
            item = random.choice(m["items"])
            txn_type = random.choice(["grn", "consumption", "transfer_in", "transfer_out", "adjustment"])
            sign = 1 if txn_type in ("grn", "transfer_in", "adjustment") else -1
            docs.append({
                "id": _id(f"inv_{i}"), "company_id": cid,
                "site_id": site["id"], "site_name": site["name"],
                "item_id": item["id"], "item_name": item["name"],
                "unit": item.get("unit", "nos"),
                "transaction_type": txn_type,
                "quantity": random.randint(1, 500) * sign,
                "rate": round(random.uniform(10, 5000), 2),
                "date": random_date(), "reference_no": f"INV/{i+1:06d}",
                "created_at": NOW, "seed_tag": SEED_TAG,
            })
        batch_insert("inventory_stock", docs, "inventory_stock")


# ═══════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════

def main():
    start = time.time()
    print("=" * 60)
    print("ULTIMATE 200K SEED v2 — Process-Driven")
    print("=" * 60)

    m = load_masters()

    print("\n─── Phase 1: Challans (supplier delivers material) ───")
    seed_challans(m, 3000)

    print("\n─── Phase 2: Bills (supplier invoices) ───")
    seed_bills(m, 50000)

    print("\n─── Phase 3: Payments (pay suppliers) ───")
    seed_payments(m, 80000)

    print("\n─── Phase 4: Expenses (daily kharch) ───")
    seed_expenses(m, 30000)

    print("\n─── Phase 5: Govt Receipts (client pays us) ───")
    seed_govt_receipts(m, 5000)

    print("\n─── Phase 6: Salary (staff → slips → payments) ───")
    seed_salary(m, extra_staff=45)

    print("\n─── Phase 7: Loans ───")
    seed_loans(m, 100)

    print("\n─── Phase 8: FD/BG ───")
    seed_fd_bg(m, 500, 500)

    print("\n─── Phase 9: Other modules ───")
    seed_other_modules(m)

    elapsed = time.time() - start
    print("\n" + "=" * 60)
    print("FINAL COUNTS:")
    total = 0
    for coll in sorted(db.list_collection_names()):
        cnt = db[coll].count_documents({})
        if cnt > 0:
            print(f"  {coll}: {cnt:,}")
            total += cnt
    print(f"\n  TOTAL: {total:,} documents")
    print(f"  Time: {elapsed:.1f}s")
    print("=" * 60)

if __name__ == "__main__":
    main()
