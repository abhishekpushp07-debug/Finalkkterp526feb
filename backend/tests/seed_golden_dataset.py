"""
Stage 6 — Golden Dataset Seeder
Creates 500+ parties, 2000+ items, 2000+ ledger entries for regression & parity testing.
"""
import asyncio
import uuid
import random
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
import os

MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "test_database")

COMPANY_ID = "a1a09abb-d201-4014-923f-8fc901d209c7"
SITE_IDS = ["43d5fc82-fb94-4875-82f9-84c48405d02a", "76b27932-2d40-48c4-90bd-56813d566a79"]
PARTY_TYPES = ["supplier", "staff", "subcontractor", "lender"]
CATEGORIES = ["Cement", "Steel", "Aggregates", "Masonry", "Concrete", "Formwork", "Plumbing", "Electrical", "Paint", "Hardware", "Safety", "Other"]
UNITS = ["nos", "kg", "cum", "sqm", "sqft", "mtr", "bag", "ltr", "ton"]


async def seed():
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]

    now = datetime.now(timezone.utc)

    # ═══ Seed 500+ Parties ═══
    print("Seeding 500+ parties...")
    party_names = []
    for pt in PARTY_TYPES:
        for i in range(130):  # 130 x 4 = 520 parties
            name = f"{pt.capitalize()} {i+1:03d}"
            party_names.append(name)

    existing = await db.parties.count_documents({"company_id": COMPANY_ID})
    if existing < 500:
        parties = []
        for idx, pt in enumerate(PARTY_TYPES):
            for i in range(130):
                pid = str(uuid.uuid4())
                name = f"{pt.capitalize()} {i+1:03d}"
                parties.append({
                    "id": pid,
                    "company_id": COMPANY_ID,
                    "party_type": pt,
                    "name": name,
                    "name_lower": name.lower(),
                    "code": f"{pt[:3].upper()}{i+1:03d}",
                    "phone": f"9{random.randint(100000000, 999999999)}",
                    "email": f"{pt}{i+1}@test.com",
                    "address": f"Address {i+1}, City",
                    "gstin": f"07AAA{random.randint(1000,9999)}A1Z{random.randint(1,9)}",
                    "pan": f"ABCDE{random.randint(1000,9999)}F",
                    "bank_name": random.choice(["SBI", "HDFC", "ICICI", "PNB"]),
                    "bank_account_no": str(random.randint(10**10, 10**15)),
                    "bank_ifsc": f"SBIN0{random.randint(10000,99999)}",
                    "opening_balance": random.randint(0, 50000),
                    "opening_balance_type": random.choice(["cr", "dr"]),
                    "assigned_site_id": random.choice(SITE_IDS) if pt == "staff" else None,
                    "status": "active",
                    "created_by": "seed",
                    "created_at": (now - timedelta(days=random.randint(1, 365))).isoformat(),
                    "updated_at": now.isoformat(),
                    "updated_by": "seed",
                })
        await db.parties.insert_many(parties)
        print(f"  Inserted {len(parties)} parties")
    else:
        print(f"  Already have {existing} parties, skipping")

    # ═══ Seed 2000+ Items ═══
    print("Seeding 2000+ items...")
    existing_items = await db.items.count_documents({"company_id": COMPANY_ID})
    if existing_items < 2000:
        items = []
        for i in range(2100):
            cat = random.choice(CATEGORIES)
            unit = random.choice(UNITS)
            name = f"{cat} Item {i+1:04d}"
            items.append({
                "id": str(uuid.uuid4()),
                "company_id": COMPANY_ID,
                "name": name,
                "name_lower": name.lower(),
                "code": f"ITM{i+1:04d}",
                "unit": unit,
                "hsn_code": str(random.randint(1000, 9999)),
                "category": cat,
                "description": f"Test item {i+1}",
                "created_by": "seed",
                "created_at": (now - timedelta(days=random.randint(1, 365))).isoformat(),
                "updated_at": now.isoformat(),
            })
        await db.items.insert_many(items)
        print(f"  Inserted {len(items)} items")
    else:
        print(f"  Already have {existing_items} items, skipping")

    # ═══ Seed 2000+ Ledger entries (bills + payments for parties) ═══
    print("Seeding 2000+ bills and payments for ledger...")
    existing_bills = await db.bills.count_documents({"company_id": COMPANY_ID})
    existing_payments = await db.payments.count_documents({"company_id": COMPANY_ID})

    # Get party IDs for creating bills/payments
    party_docs = await db.parties.find({"company_id": COMPANY_ID, "party_type": "supplier"}, {"id": 1, "name": 1, "_id": 0}).to_list(200)
    party_ids = [p["id"] for p in party_docs]
    party_names_map = {p["id"]: p["name"] for p in party_docs}

    if existing_bills < 1500:
        bills = []
        for i in range(1500):
            pid = random.choice(party_ids)
            site_id = random.choice(SITE_IDS)
            bill_date = now - timedelta(days=random.randint(1, 365))
            amount = random.randint(1000, 500000)
            bills.append({
                "id": str(uuid.uuid4()),
                "company_id": COMPANY_ID,
                "site_id": site_id,
                "party_id": pid,
                "party_name": party_names_map.get(pid, "Unknown"),
                "bill_number": f"BILL/{i+1:04d}",
                "bill_date": bill_date.strftime("%Y-%m-%d"),
                "amount": amount,
                "gst_amount": round(amount * 0.18, 2),
                "total_amount": round(amount * 1.18, 2),
                "status": random.choice(["pending", "approved", "checked"]),
                "remark": f"Test bill {i+1}" if random.random() > 0.5 else "",
                "items": [],
                "created_by": "seed",
                "created_at": bill_date.isoformat(),
                "updated_at": now.isoformat(),
            })
        await db.bills.insert_many(bills)
        print(f"  Inserted {len(bills)} bills")
    else:
        print(f"  Already have {existing_bills} bills, skipping")

    if existing_payments < 600:
        payments = []
        for i in range(600):
            pid = random.choice(party_ids)
            site_id = random.choice(SITE_IDS)
            pay_date = now - timedelta(days=random.randint(1, 365))
            amount = random.randint(500, 200000)
            payments.append({
                "id": str(uuid.uuid4()),
                "company_id": COMPANY_ID,
                "site_id": site_id,
                "party_id": pid,
                "party_name": party_names_map.get(pid, "Unknown"),
                "payment_number": f"PAY/{i+1:04d}",
                "payment_date": pay_date.strftime("%Y-%m-%d"),
                "amount": amount,
                "payment_mode": random.choice(["cash", "bank", "upi"]),
                "reference_number": f"REF{random.randint(10000,99999)}",
                "status": random.choice(["pending", "approved", "checked"]),
                "remark": f"Test payment {i+1}" if random.random() > 0.5 else "",
                "created_by": "seed",
                "created_at": pay_date.isoformat(),
                "updated_at": now.isoformat(),
            })
        await db.payments.insert_many(payments)
        print(f"  Inserted {len(payments)} payments")
    else:
        print(f"  Already have {existing_payments} payments, skipping")

    # Print summary
    counts = {
        "parties": await db.parties.count_documents({"company_id": COMPANY_ID}),
        "items": await db.items.count_documents({"company_id": COMPANY_ID}),
        "bills": await db.bills.count_documents({"company_id": COMPANY_ID}),
        "payments": await db.payments.count_documents({"company_id": COMPANY_ID}),
    }
    print(f"\n=== GOLDEN DATASET SUMMARY ===")
    for k, v in counts.items():
        print(f"  {k}: {v}")
    print("Done!")

    client.close()


if __name__ == "__main__":
    asyncio.run(seed())
