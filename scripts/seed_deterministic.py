"""
INTENTION: Deterministic seed for world-best ERP testing.
HARD RULES:
  - ALL IDs are fixed strings (SEED_ prefix). NO uuid4, NO faker, NO random.
  - ALL timestamps are fixed ISO strings. NO datetime.now().
  - Idempotent: safe to run N times (upserts by id).
  - Multi-tenant: every doc has company_id.
  - Covers: companies, users, projects, sites, parties, items, bills,
    challans, payments, expenses, party_types, bill_types, payment_types,
    units, vehicles, equipment, bank_accounts, rate_contracts.
"""
import os
import sys
from pymongo import MongoClient

MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "test_database")

client = MongoClient(MONGO_URL)
db = client[DB_NAME]

# ── Fixed timestamps ──
TS1 = "2026-01-01T09:00:00.000Z"
TS2 = "2026-01-15T10:30:00.000Z"
TS3 = "2026-02-01T11:00:00.000Z"

CID = "SEED_CO_001"
CEO_ID = "SEED_USER_CEO"
ADMIN_ID = "SEED_USER_ADMIN"

def upsert(collection, doc):
    db[collection].update_one({"id": doc["id"]}, {"$set": doc}, upsert=True)

def seed():
    print("[seed] Starting deterministic seed...")

    # ── Company ──
    upsert("companies", {
        "id": CID, "company_code": "9999", "name": "Seed Test Construction Pvt Ltd",
        "gst_no": "07AAACS1234A1Z5", "pan": "AAACS1234A",
        "address": "Seed HQ, Delhi", "phone": "9999000001",
        "status": "active", "created_at": TS1, "updated_at": TS1,
    })

    # ── Users ──
    for u in [
        {"id": CEO_ID, "name": "Seed CEO", "phone": "9999000001", "role": "ceo",
         "company_id": CID, "company_code": "9999", "is_active": True},
        {"id": ADMIN_ID, "name": "Seed Admin", "phone": "9999000002", "role": "admin",
         "company_id": CID, "company_code": "9999", "is_active": True},
    ]:
        u.update({"created_at": TS1, "updated_at": TS1})
        upsert("users", u)

    # ── Party Types ──
    for i, pt in enumerate([
        {"id": "SEED_PT_SUP", "code": "supplier", "label": "Supplier", "is_system": True},
        {"id": "SEED_PT_SUB", "code": "subcontractor", "label": "Subcontractor", "is_system": True},
        {"id": "SEED_PT_LAB", "code": "labour_contractor", "label": "Labour Contractor", "is_system": True},
        {"id": "SEED_PT_STF", "code": "staff", "label": "Staff", "is_system": True},
        {"id": "SEED_PT_LND", "code": "lender", "label": "Lender", "is_system": True},
        {"id": "SEED_PT_GOV", "code": "government", "label": "Government", "is_system": True},
    ]):
        pt.update({"company_id": CID, "is_active": True, "sort_order": i + 1,
                    "created_at": TS1, "updated_at": TS1})
        upsert("party_types", pt)

    # ── Bill Types ──
    for bt in [
        {"id": "SEED_BT_SUP", "code": "supplier_bill", "name": "Supplier Bill",
         "applicable_party_types": ["supplier"]},
        {"id": "SEED_BT_SUB", "code": "subcontractor_bill", "name": "Subcontractor Bill",
         "applicable_party_types": ["subcontractor"]},
    ]:
        bt.update({"company_id": CID, "is_active": True, "is_system": True,
                    "created_at": TS1, "updated_at": TS1})
        upsert("bill_types", bt)

    # ── Payment Types ──
    for pmt in [
        {"id": "SEED_PMT_SUP", "code": "supplier_payment", "name": "Supplier Payment",
         "applicable_party_types": ["supplier"]},
        {"id": "SEED_PMT_LAB", "code": "labour_payment", "name": "Labour Payment",
         "applicable_party_types": ["labour_contractor"]},
    ]:
        pmt.update({"company_id": CID, "is_active": True, "is_system": True,
                     "created_at": TS1, "updated_at": TS1})
        upsert("payment_types", pmt)

    # ── Projects ──
    upsert("projects", {
        "id": "SEED_PROJ_001", "company_id": CID, "name": "Seed Highway Project",
        "client_name": "NHAI", "estimated_value": 50000000, "status": "active",
        "start_date": "2026-01-01", "expected_end_date": "2027-12-31",
        "created_at": TS1, "updated_at": TS1,
    })

    # ── Sites ──
    for s in [
        {"id": "SEED_SITE_001", "name": "Seed Site Alpha", "project_id": "SEED_PROJ_001",
         "location": "KM 10-20, NH48", "status": "active", "is_office": False},
        {"id": "SEED_SITE_002", "name": "Seed Site Beta", "project_id": "SEED_PROJ_001",
         "location": "KM 20-30, NH48", "status": "active", "is_office": False},
        {"id": "SEED_SITE_OFFICE", "name": "Seed Head Office", "project_id": "SEED_PROJ_001",
         "location": "Delhi HQ", "status": "active", "is_office": True},
    ]:
        s.update({"company_id": CID, "created_at": TS1, "updated_at": TS1})
        upsert("sites", s)

    # ── Parties ──
    parties = [
        {"id": "SEED_PARTY_SUP1", "name": "Seed Cement Co", "party_type": "supplier",
         "phone": "9999100001", "gstin": "07AAACS0001A1Z1", "opening_balance": 0,
         "opening_balance_type": "credit"},
        {"id": "SEED_PARTY_SUP2", "name": "Seed Steel Traders", "party_type": "supplier",
         "phone": "9999100002", "gstin": "07AAACS0002A1Z2", "opening_balance": 15000,
         "opening_balance_type": "credit"},
        {"id": "SEED_PARTY_SUB1", "name": "Seed Earthworks Sub", "party_type": "subcontractor",
         "phone": "9999100003", "opening_balance": 0, "opening_balance_type": "credit"},
        {"id": "SEED_PARTY_LAB1", "name": "Seed Labour Gang A", "party_type": "labour_contractor",
         "phone": "9999100004", "opening_balance": 0, "opening_balance_type": "credit"},
        {"id": "SEED_PARTY_STF1", "name": "Seed Staff Ram", "party_type": "staff",
         "phone": "9999100005", "opening_balance": 0, "opening_balance_type": "credit"},
        {"id": "SEED_PARTY_GOV1", "name": "Seed Govt PWD", "party_type": "government",
         "phone": "9999100006", "opening_balance": 0, "opening_balance_type": "credit"},
    ]
    for p in parties:
        p.update({"company_id": CID, "status": "active", "name_lower": p["name"].lower(),
                   "created_at": TS1, "updated_at": TS1})
        upsert("parties", p)

    # ── Units ──
    for u in [
        {"id": "SEED_UNIT_KG", "name": "Kilogram", "symbol": "Kg", "unit_type": "weight",
         "conversion_factor": 1, "base_unit_id": ""},
        {"id": "SEED_UNIT_MT", "name": "Metric Ton", "symbol": "MT", "unit_type": "weight",
         "conversion_factor": 1000, "base_unit_id": "SEED_UNIT_KG"},
        {"id": "SEED_UNIT_NOS", "name": "Numbers", "symbol": "Nos", "unit_type": "count",
         "conversion_factor": 1, "base_unit_id": ""},
    ]:
        u.update({"company_id": CID, "status": "active", "created_at": TS1, "updated_at": TS1})
        upsert("units", u)

    # ── Items ──
    items = [
        {"id": "SEED_ITEM_CEM", "name": "OPC Cement 53 Grade", "item_code": "CEM-001",
         "category": "Cement", "unit": "MT", "hsn_code": "2523"},
        {"id": "SEED_ITEM_STL", "name": "TMT Steel 12mm", "item_code": "STL-001",
         "category": "Steel", "unit": "MT", "hsn_code": "7214"},
        {"id": "SEED_ITEM_SND", "name": "River Sand", "item_code": "SND-001",
         "category": "Aggregates", "unit": "MT", "hsn_code": "2505"},
    ]
    for it in items:
        it.update({"company_id": CID, "status": "active", "name_lower": it["name"].lower(),
                    "created_at": TS1, "updated_at": TS1})
        upsert("items", it)

    # ── Vehicles ──
    upsert("vehicles", {
        "id": "SEED_VEH_001", "company_id": CID, "vehicle_no": "HR55AB1234",
        "vehicle_type": "truck", "owner_type": "hired", "status": "active",
        "created_at": TS1, "updated_at": TS1,
    })

    # ── Equipment ──
    upsert("equipment", {
        "id": "SEED_EQP_001", "company_id": CID, "name": "Seed JCB 3DX",
        "equipment_type": "excavator", "owner_type": "hired", "status": "active",
        "created_at": TS1, "updated_at": TS1,
    })

    # ── Bank Accounts ──
    upsert("bank_accounts", {
        "id": "SEED_BANK_001", "company_id": CID, "bank_name": "Seed SBI",
        "account_no": "99990000111222", "ifsc": "SBIN0001234",
        "account_type": "current", "is_active": True,
        "created_at": TS1, "updated_at": TS1,
    })

    # ── Challans (material received at site) ──
    upsert("challans", {
        "id": "SEED_CH_001", "company_id": CID, "challan_no": "SCH-0001",
        "site_id": "SEED_SITE_001", "party_id": "SEED_PARTY_SUP1",
        "party_type": "supplier", "challan_date": "2026-01-10",
        "line_items": [
            {"item_name": "OPC Cement 53 Grade", "item_id": "SEED_ITEM_CEM",
             "quantity": 100, "rate": 350, "amount": 35000, "unit": "MT"},
        ],
        "subtotal": 35000, "discount_amount": 0, "transport_charge": 2000,
        "labour_charge": 0, "other_charge": 0, "grand_total": 37000,
        "status": "active", "checked_status": "checked",
        "created_by": CEO_ID, "created_at": TS2, "updated_at": TS2,
    })
    upsert("challans", {
        "id": "SEED_CH_002", "company_id": CID, "challan_no": "SCH-0002",
        "site_id": "SEED_SITE_001", "party_id": "SEED_PARTY_SUP2",
        "party_type": "supplier", "challan_date": "2026-01-12",
        "line_items": [
            {"item_name": "TMT Steel 12mm", "item_id": "SEED_ITEM_STL",
             "quantity": 50, "rate": 55000, "amount": 2750000, "unit": "MT"},
        ],
        "subtotal": 2750000, "discount_amount": 0, "transport_charge": 5000,
        "labour_charge": 0, "other_charge": 0, "grand_total": 2755000,
        "status": "active", "checked_status": "checked",
        "created_by": CEO_ID, "created_at": TS2, "updated_at": TS2,
    })

    # ── Bills ──
    upsert("bills", {
        "id": "SEED_BILL_001", "company_id": CID, "bill_no": "SBILL-0001",
        "site_id": "SEED_SITE_001", "party_id": "SEED_PARTY_SUP1",
        "party_type": "supplier", "bill_type": "supplier_bill",
        "bill_date": "2026-01-15",
        "line_items": [
            {"item_name": "OPC Cement 53 Grade", "item_id": "SEED_ITEM_CEM",
             "quantity": 100, "rate": 350, "amount": 35000, "unit": "MT"},
        ],
        "subtotal": 35000, "discount_amount": 0, "gst_amount": 6300,
        "tds_amount": 700, "retention_amount": 0,
        "grand_total": 40600, "total_amount": 40600,
        "status": "active", "checked_status": "checked",
        "created_by": CEO_ID, "created_at": TS2, "updated_at": TS2,
    })
    upsert("bills", {
        "id": "SEED_BILL_002", "company_id": CID, "bill_no": "SBILL-0002",
        "site_id": "SEED_SITE_001", "party_id": "SEED_PARTY_SUP2",
        "party_type": "supplier", "bill_type": "supplier_bill",
        "bill_date": "2026-01-20",
        "line_items": [
            {"item_name": "TMT Steel 12mm", "item_id": "SEED_ITEM_STL",
             "quantity": 50, "rate": 55000, "amount": 2750000, "unit": "MT"},
        ],
        "subtotal": 2750000, "discount_amount": 50000, "gst_amount": 486000,
        "tds_amount": 27000, "retention_amount": 0,
        "grand_total": 3159000, "total_amount": 3159000,
        "status": "active", "checked_status": "pending",
        "created_by": CEO_ID, "created_at": TS2, "updated_at": TS2,
    })

    # ── Payments ──
    upsert("payments", {
        "id": "SEED_PAY_001", "company_id": CID, "payment_no": "SPAY-0001",
        "site_id": "SEED_SITE_001", "party_id": "SEED_PARTY_SUP1",
        "party_type": "supplier", "payment_type": "supplier_payment",
        "payment_date": "2026-01-25", "amount": 20000,
        "payment_mode": "bank_transfer", "bank_account_id": "SEED_BANK_001",
        "bill_references": [{"bill_id": "SEED_BILL_001", "amount": 20000}],
        "status": "active", "checked_status": "checked",
        "created_by": CEO_ID, "created_at": TS3, "updated_at": TS3,
    })

    # ── Expenses ──
    upsert("expenses", {
        "id": "SEED_EXP_001", "company_id": CID, "expense_no": "SEXP-0001",
        "site_id": "SEED_SITE_001", "category": "Fuel",
        "expense_date": "2026-01-20", "amount": 5000,
        "payment_mode": "cash", "description": "Diesel for JCB",
        "status": "active", "checked_status": "checked",
        "created_by": CEO_ID, "created_at": TS2, "updated_at": TS2,
    })

    # ── Rate Contracts ──
    upsert("rate_contracts", {
        "id": "SEED_RC_001", "company_id": CID,
        "supplier_party_id": "SEED_PARTY_SUP1", "item_id": "SEED_ITEM_CEM",
        "rate": 350, "unit": "MT", "min_qty": 10, "max_qty": 500,
        "valid_from": "2026-01-01", "valid_to": "2026-12-31",
        "status": "active", "created_at": TS1, "updated_at": TS1,
    })

    print(f"[seed] Deterministic seed complete. Company: {CID}")
    return 0

if __name__ == "__main__":
    sys.exit(seed())
