"""
Seed Center — Golden Dataset Wizard v1
Deterministic, idempotent, chronological seeding for Stage-6 regression testing.

Endpoints:
  POST /api/seed/golden-v1/run       — Create the golden dataset
  POST /api/seed/golden-v1/rollback  — Delete all seeded data by seed_run_id
  GET  /api/seed/golden-v1/report    — View seed report (counts + IDs)

Security:
  - Admin-only (is_admin or is_owner required)
  - Feature flag: seed_center=ENABLED
  - Audit log for every run/rollback
"""

from fastapi import APIRouter, HTTPException, Depends
from datetime import datetime, timezone, timedelta
from deps import db, get_current_user
from feature_flags import flag_enabled
from golden_dataset_v1 import (
    SEED_VERSION, SEED_RUN_ID, _det_id,
    SITES, ITEMS, PARTIES, SUPPLIER_ITEM_MAPPINGS,
    CHALLANS, CONVERT_CHALLANS, DIRECT_BILLS, PAYMENTS,
    OTHER_EXPENSES, EXPECTED_OTHER_EXPENSES_TOTAL_A1, EXPECTED_OTHER_EXPENSES_TOTAL_A2,
    EXPENSE_UPDATE_TARGET_ID, EXPENSE_UPDATE_NEW_AMOUNT, EXPENSE_UPDATE_NEW_REMARKS,
    EXPECTED_OTHER_EXPENSES_TOTAL_A2_UPDATED, EXPECTED_OTHER_EXPENSES_TOTAL_UPDATED,
    BULK_PARTY_COUNT, BULK_ITEM_COUNT, BASE_DATE,
    SALARY_STAFF, SALARY_MONTHS,
)
import time, logging

router = APIRouter(prefix="/api/seed", tags=["Seed Center"])
logger = logging.getLogger("seed")

# ── GOLDEN COMPANY CONSTANTS ─────────────────────────────────────────────
GOLDEN_COMPANY_ID = _det_id("company_golden_a")
GOLDEN_COMPANY_CODE = "0001"
GOLDEN_COMPANY_NAME = "GOLDEN_A"
GOLDEN_OWNER_ID = _det_id("owner_golden_a")
GOLDEN_OWNER_PHONE = "9000000001"
GOLDEN_OWNER_NAME = "Golden Admin"
GOLDEN_PROJECT_ID = _det_id("project_golden_a")
GOLDEN_DESIG_ID = _det_id("desig_golden_admin")
NOW_ISO = lambda: datetime.now(timezone.utc).isoformat()


def _base_fields():
    return {
        "seed_run_id": SEED_RUN_ID,
        "seed_version": SEED_VERSION,
    }


async def _require_admin_seed(user: dict = Depends(get_current_user)):
    """Security gate: admin-only + seed_center flag."""
    from test_tools import require_test_tools
    require_test_tools()
    if not flag_enabled("seed_center"):
        raise HTTPException(status_code=403, detail="seed_center feature flag is DISABLED")
    if not (user.get("is_admin") or user.get("is_owner")):
        raise HTTPException(status_code=403, detail="Admin access required for Seed Center")
    return user


async def _audit_seed(user: dict, action: str, details: dict):
    """Write audit log entry for seed operations."""
    await db.audit_logs.insert_one({
        "id": _det_id(f"audit_{action}_{NOW_ISO()}"),
        "company_id": user.get("company_id", "system"),
        "user_id": user.get("id", "system"),
        "user_name": user.get("name", "system"),
        "action": f"seed_{action}",
        "module": "seed_center",
        "seed_version": SEED_VERSION,
        "seed_run_id": SEED_RUN_ID,
        "details": details,
        "timestamp": NOW_ISO(),
        **_base_fields(),
    })


async def _upsert(collection_name: str, doc_id: str, doc: dict):
    coll = db[collection_name]
    await coll.update_one({"id": doc_id}, {"$set": doc}, upsert=True)


# ═════════════════════════════════════════════════════════════════════════
# PHASE A: Company + Project + Sites
# ═════════════════════════════════════════════════════════════════════════
async def seed_phase_a():
    report = {"company": None, "project": None, "sites": [], "user": None, "designation": None}
    company = {
        "id": GOLDEN_COMPANY_ID, "name": GOLDEN_COMPANY_NAME, "code": GOLDEN_COMPANY_CODE,
        "phone": GOLDEN_OWNER_PHONE,
        "created_at": NOW_ISO(), "updated_at": NOW_ISO(), **_base_fields(),
    }
    await _upsert("companies", GOLDEN_COMPANY_ID, company)
    report["company"] = {"id": GOLDEN_COMPANY_ID, "name": GOLDEN_COMPANY_NAME, "code": GOLDEN_COMPANY_CODE}

    from auth import DEFAULT_PERMISSIONS
    all_perm_codes = [p["code"] for p in DEFAULT_PERMISSIONS]
    desig = {
        "id": GOLDEN_DESIG_ID, "company_id": GOLDEN_COMPANY_ID,
        "name": "Super Admin", "description": "Full access",
        "is_admin": True, "permissions": all_perm_codes,
        "created_at": NOW_ISO(), "updated_at": NOW_ISO(), **_base_fields(),
    }
    await _upsert("designations", GOLDEN_DESIG_ID, desig)
    report["designation"] = {"id": GOLDEN_DESIG_ID, "name": "Super Admin"}

    for perm in DEFAULT_PERMISSIONS:
        perm_id = _det_id(f"perm_{perm['code']}")
        await _upsert("permissions", perm_id, {
            "id": perm_id, "company_id": GOLDEN_COMPANY_ID, **perm, **_base_fields(),
        })

    user = {
        "id": GOLDEN_OWNER_ID, "company_id": GOLDEN_COMPANY_ID,
        "phone": GOLDEN_OWNER_PHONE, "password_hash": "",
        "name": GOLDEN_OWNER_NAME, "designation_id": GOLDEN_DESIG_ID,
        "assigned_site_ids": [], "status": "approved", "is_owner": True,
        "created_at": NOW_ISO(), "updated_at": NOW_ISO(), **_base_fields(),
    }
    await _upsert("users", GOLDEN_OWNER_ID, user)
    report["user"] = {"id": GOLDEN_OWNER_ID, "name": GOLDEN_OWNER_NAME, "phone": GOLDEN_OWNER_PHONE}

    project = {
        "id": GOLDEN_PROJECT_ID, "company_id": GOLDEN_COMPANY_ID,
        "name": "Golden Construction Project", "code": "GCP",
        "description": "Golden Dataset v1 project", "status": "active",
        "created_by": GOLDEN_OWNER_ID,
        "created_at": NOW_ISO(), "updated_at": NOW_ISO(), **_base_fields(),
    }
    await _upsert("projects", GOLDEN_PROJECT_ID, project)
    report["project"] = {"id": GOLDEN_PROJECT_ID, "name": "Golden Construction Project"}

    office_site_id = _det_id("site_office_golden")
    office_site = {
        "id": office_site_id, "company_id": GOLDEN_COMPANY_ID,
        "project_id": GOLDEN_PROJECT_ID, "name": "OFFICE",
        "code": "OFFICE", "is_office": True, "status": "active",
        "created_by": GOLDEN_OWNER_ID,
        "created_at": NOW_ISO(), "updated_at": NOW_ISO(), **_base_fields(),
    }
    await _upsert("sites", office_site_id, office_site)
    report["sites"].append({"id": office_site_id, "name": "OFFICE"})

    for site_def in SITES:
        site = {
            "id": site_def["id"], "company_id": GOLDEN_COMPANY_ID,
            "project_id": GOLDEN_PROJECT_ID, "name": site_def["name"],
            "code": site_def["code"], "is_office": site_def["is_office"],
            "status": "active", "created_by": GOLDEN_OWNER_ID,
            "created_at": NOW_ISO(), "updated_at": NOW_ISO(), **_base_fields(),
        }
        await _upsert("sites", site_def["id"], site)
        report["sites"].append({"id": site_def["id"], "name": site_def["name"]})
    return report


# ═════════════════════════════════════════════════════════════════════════
# PHASE B: Items
# ═════════════════════════════════════════════════════════════════════════
async def seed_phase_b():
    report = {"items_created": 0, "items": []}
    for item_def in ITEMS:
        item = {
            "id": item_def["id"], "company_id": GOLDEN_COMPANY_ID,
            "name": item_def["name"], "name_lower": item_def["name"].lower().strip(),
            "code": item_def["code"], "unit": item_def["unit"],
            "hsn_code": item_def.get("hsn_code"), "category": item_def.get("category"),
            "status": "active", "created_by": GOLDEN_OWNER_ID,
            "created_at": NOW_ISO(), "updated_at": NOW_ISO(), **_base_fields(),
        }
        await _upsert("items", item_def["id"], item)
        report["items_created"] += 1
        report["items"].append({"id": item_def["id"], "name": item_def["name"], "unit": item_def["unit"]})
    return report


# ═════════════════════════════════════════════════════════════════════════
# PHASE C: Parties
# ═════════════════════════════════════════════════════════════════════════
async def seed_phase_c():
    report = {"parties_created": 0, "parties": []}
    for p in PARTIES:
        party = {
            "id": p["id"], "company_id": GOLDEN_COMPANY_ID,
            "party_type": p["party_type"], "name": p["name"],
            "name_lower": p["name"].lower().strip(),
            "code": p.get("code"), "phone": p.get("phone"), "gstin": p.get("gstin"),
            "opening_balance": p.get("opening_balance", 0),
            "opening_balance_type": p.get("opening_balance_type", "cr"),
            "status": "active", "created_by": GOLDEN_OWNER_ID,
            "created_at": NOW_ISO(), "updated_at": NOW_ISO(), **_base_fields(),
        }
        await _upsert("parties", p["id"], party)
        report["parties_created"] += 1
        report["parties"].append({
            "id": p["id"], "name": p["name"], "type": p["party_type"],
            "opening_balance": p.get("opening_balance", 0),
            "opening_balance_type": p.get("opening_balance_type", "cr"),
        })
    return report


# ═════════════════════════════════════════════════════════════════════════
# PHASE D: Supplier-Item Mappings
# ═════════════════════════════════════════════════════════════════════════
async def seed_phase_d():
    report = {"mappings_created": 0}
    for m in SUPPLIER_ITEM_MAPPINGS:
        mapping_key = f"map_{m['supplier_id']}_{m['item_id']}"
        mapping_id = _det_id(mapping_key)
        mapping = {
            "id": mapping_id, "company_id": GOLDEN_COMPANY_ID,
            "item_id": m["item_id"], "supplier_party_id": m["supplier_id"],
            "default_unit": m["default_unit"], "last_rate": m["default_rate"],
            "gst_percent": m.get("gst_percent", 18),
            "is_preferred": True, "status": "active", "created_by": GOLDEN_OWNER_ID,
            "created_at": NOW_ISO(), "updated_at": NOW_ISO(), **_base_fields(),
        }
        await _upsert("item_supplier_mappings", mapping_id, mapping)
        report["mappings_created"] += 1
    return report


# ═════════════════════════════════════════════════════════════════════════
# PHASE E: Opening Stock
# ═════════════════════════════════════════════════════════════════════════
async def seed_phase_e():
    report = {"stock_entries": []}
    stock_data = [
        (_det_id("site_a1"), _det_id("item_cement"), "Cement OPC 43", "bag", 100, 380),
        (_det_id("site_a1"), _det_id("item_tmt12"), "TMT 12mm Fe500D", "kg", 500, 65),
        (_det_id("site_a2"), _det_id("item_bricks"), "Red Bricks 9x4x3", "nos", 2000, 8),
        (_det_id("site_a2"), _det_id("item_wire15"), "Wire 1.5 sqmm", "mtr", 1000, 12),
    ]
    for site_id, item_id, item_name, unit, qty, rate in stock_data:
        stock_id = _det_id(f"stock_{site_id}_{item_id}")
        stock = {
            "id": stock_id, "company_id": GOLDEN_COMPANY_ID,
            "site_id": site_id, "item_id": item_id,
            "item_name": item_name, "unit": unit,
            "quantity": qty, "avg_rate": rate, "value": qty * rate,
            "min_stock": 0, "reorder_level": 0,
            "created_at": NOW_ISO(), "updated_at": NOW_ISO(), **_base_fields(),
        }
        await _upsert("inventory_stock", stock_id, stock)
        report["stock_entries"].append({"site_id": site_id, "item": item_name, "qty": qty})
    return report


# ═════════════════════════════════════════════════════════════════════════
# PHASE F: Challans
# ═════════════════════════════════════════════════════════════════════════
async def seed_phase_f():
    report = {"challans_created": 0, "challans": []}
    for ch in CHALLANS:
        site_id = _det_id(ch["site_key"])
        party_id = _det_id(ch["party_key"])
        line_items = []
        for li in ch["line_items"]:
            line_items.append({
                "item_id": _det_id(li["item_key"]),
                "item_name": li["name"], "unit": li["unit"],
                "quantity": li["quantity"], "rate": li["rate"], "amount": li["amount"],
            })
        challan = {
            "id": ch["id"], "company_id": GOLDEN_COMPANY_ID,
            "challan_no": ch["challan_no"], "challan_date": ch["challan_date"],
            "site_id": site_id, "project_id": GOLDEN_PROJECT_ID,
            "party_id": party_id, "party_type": "supplier",
            "vehicle_no": ch.get("vehicle_no"),
            "line_items": line_items,
            "total_amount": ch["total_amount"], "grand_total": ch["total_amount"],
            "discount_type": "flat", "discount_value": 0, "discount_amount": 0,
            "transport_charge": 0, "labour_charge": 0, "other_charge": 0,
            "gst_percent": 0, "gst_amount": 0,
            "remarks": f"Golden Dataset Challan {ch['challan_no']}",
            "attachments": [], "status": "submitted", "checked_status": "unchecked",
            "created_by": GOLDEN_OWNER_ID,
            "created_at": NOW_ISO(), "updated_at": NOW_ISO(), **_base_fields(),
        }
        await _upsert("challans", ch["id"], challan)
        report["challans_created"] += 1
        report["challans"].append({"id": ch["id"], "no": ch["challan_no"], "amount": ch["total_amount"]})
    return report


# ═════════════════════════════════════════════════════════════════════════
# PHASE G: Convert Challans → Bills
# ═════════════════════════════════════════════════════════════════════════
async def seed_phase_g():
    report = {"converted_bills": []}
    for ch_key in CONVERT_CHALLANS:
        ch_id = _det_id(ch_key)
        challan = await db.challans.find_one({"id": ch_id}, {"_id": 0})
        if not challan:
            report["converted_bills"].append({"challan_key": ch_key, "status": "CHALLAN_NOT_FOUND"})
            continue
        bill_id = _det_id(f"bill_from_{ch_key}")
        bill_no = f"GBL/C{ch_key[-1]}"
        bill_lines = []
        subtotal = 0
        for line in challan.get("line_items", []):
            bl = {
                "item_id": line.get("item_id"), "item_name": line["item_name"],
                "unit": line.get("unit", "nos"), "quantity": line.get("quantity", 0),
                "rate": line.get("rate", 0), "amount": line.get("amount", 0),
                "tax_percent": 0, "tax_amount": 0, "total_amount": line.get("amount", 0),
            }
            bill_lines.append(bl)
            subtotal += bl["amount"]
        bill = {
            "id": bill_id, "company_id": GOLDEN_COMPANY_ID,
            "bill_no": bill_no, "bill_date": challan["challan_date"],
            "bill_type": "supplier_bill",
            "site_id": challan["site_id"], "project_id": GOLDEN_PROJECT_ID,
            "party_id": challan["party_id"], "party_type": "supplier",
            "source_challan_id": ch_id,
            "line_items": bill_lines,
            "subtotal": subtotal,
            "discount_type": "flat", "discount_value": 0, "discount_amount": 0,
            "transport_charge": 0, "labour_charge": 0, "other_charge": 0,
            "gst_percent": 0, "gst_amount": 0, "tax_amount": 0,
            "total_amount": subtotal, "grand_total": subtotal,
            "remarks": f"Converted from {challan['challan_no']}",
            "attachments": [], "checked_status": "unchecked",
            "created_by": GOLDEN_OWNER_ID,
            "created_at": NOW_ISO(), "updated_at": NOW_ISO(), **_base_fields(),
        }
        await _upsert("bills", bill_id, bill)
        await db.challans.update_one({"id": ch_id}, {"$set": {"status": "converted"}})
        report["converted_bills"].append({"challan_key": ch_key, "bill_id": bill_id, "bill_no": bill_no, "amount": subtotal})
    return report


# ═════════════════════════════════════════════════════════════════════════
# PHASE H: Direct Bills
# ═════════════════════════════════════════════════════════════════════════
async def seed_phase_h():
    report = {"direct_bills": []}
    for bill_def in DIRECT_BILLS:
        site_id = _det_id(bill_def["site_key"])
        party_id = _det_id(bill_def["party_key"])
        line_items = []
        for li in bill_def["line_items"]:
            line_items.append({
                "item_id": _det_id(li["item_key"]),
                "item_name": li["name"], "unit": li["unit"],
                "quantity": li["quantity"], "rate": li["rate"], "amount": li["amount"],
                "tax_percent": 0, "tax_amount": 0, "total_amount": li["amount"],
            })
        bill = {
            "id": bill_def["id"], "company_id": GOLDEN_COMPANY_ID,
            "bill_no": bill_def["bill_no"], "bill_date": bill_def["bill_date"],
            "bill_type": bill_def["bill_type"],
            "site_id": site_id, "project_id": GOLDEN_PROJECT_ID,
            "party_id": party_id, "party_type": "supplier",
            "source_challan_id": None,
            "line_items": line_items,
            "subtotal": bill_def["subtotal"],
            "discount_type": "flat", "discount_value": 0, "discount_amount": 0,
            "transport_charge": 0, "labour_charge": 0, "other_charge": 0,
            "gst_percent": bill_def.get("gst_percent", 0),
            "gst_amount": bill_def.get("gst_amount", 0),
            "tax_amount": bill_def.get("gst_amount", 0),
            "total_amount": bill_def["total_amount"],
            "grand_total": bill_def["grand_total"],
            "remarks": f"Golden Dataset Direct Bill {bill_def['bill_no']}",
            "attachments": [], "checked_status": "unchecked",
            "created_by": GOLDEN_OWNER_ID,
            "created_at": NOW_ISO(), "updated_at": NOW_ISO(), **_base_fields(),
        }
        await _upsert("bills", bill_def["id"], bill)
        report["direct_bills"].append({"id": bill_def["id"], "bill_no": bill_def["bill_no"], "grand_total": bill_def["grand_total"]})
    return report


# ═════════════════════════════════════════════════════════════════════════
# PHASE I: Payments
# ═════════════════════════════════════════════════════════════════════════
async def seed_phase_i():
    report = {"payments_created": 0, "payments": []}
    for pay_def in PAYMENTS:
        site_id = _det_id(pay_def["site_key"])
        party_id = _det_id(pay_def["party_key"])
        payment = {
            "id": pay_def["id"], "company_id": GOLDEN_COMPANY_ID,
            "payment_no": pay_def["payment_no"], "payment_date": pay_def["payment_date"],
            "payment_type": pay_def["payment_type"],
            "site_id": site_id, "project_id": GOLDEN_PROJECT_ID,
            "party_id": party_id, "party_type": "supplier",
            "bank_account_id": None, "is_cash": pay_def["is_cash"],
            "amount": pay_def["amount"],
            "reference_no": pay_def.get("reference_no"),
            "bill_references": [],
            "remarks": pay_def.get("remarks"),
            "attachments": [], "checked_status": "unchecked",
            "created_by": GOLDEN_OWNER_ID,
            "created_at": NOW_ISO(), "updated_at": NOW_ISO(), **_base_fields(),
        }
        await _upsert("payments", pay_def["id"], payment)
        report["payments_created"] += 1
        report["payments"].append({"id": pay_def["id"], "no": pay_def["payment_no"], "amount": pay_def["amount"]})
    return report


# ═════════════════════════════════════════════════════════════════════════
# PHASE J: Site-to-Site Transfers
# ═════════════════════════════════════════════════════════════════════════
async def seed_phase_j():
    report = {"transfers_created": 0, "transfers": []}
    site_a1 = _det_id("site_a1")
    site_a2 = _det_id("site_a2")
    transfers = [
        {
            "id": _det_id("transfer_1"),
            "transfer_date": (BASE_DATE + timedelta(days=35)).strftime("%Y-%m-%d"),
            "source_site_id": site_a1, "destination_site_id": site_a2,
            "items": [{"item_key": "item_cement", "name": "Cement OPC 43", "unit": "bag", "qty": 20, "rate": 380}],
            "remarks": "Site A1 -> A2: Cement 20 bags",
        },
        {
            "id": _det_id("transfer_2"),
            "transfer_date": (BASE_DATE + timedelta(days=38)).strftime("%Y-%m-%d"),
            "source_site_id": site_a2, "destination_site_id": site_a1,
            "items": [{"item_key": "item_bricks", "name": "Red Bricks 9x4x3", "unit": "nos", "qty": 200, "rate": 8}],
            "remarks": "Site A2 -> A1: Bricks 200 nos",
        },
    ]
    for t in transfers:
        line_items = []
        total = 0
        for item in t["items"]:
            amt = item["qty"] * item["rate"]
            total += amt
            line_items.append({
                "item_id": _det_id(item["item_key"]),
                "item_name": item["name"], "unit": item["unit"],
                "quantity": item["qty"], "rate": item["rate"],
                "base_rate": item["rate"], "final_rate": item["rate"],
                "amount": amt, "adjustment_type": "none", "adjustment_pct": 0,
            })
        transfer_no = f"GST/{t['id'][-4:]}"
        transfer = {
            "id": t["id"], "company_id": GOLDEN_COMPANY_ID,
            "transfer_no": transfer_no, "transfer_date": t["transfer_date"],
            "source_site_id": t["source_site_id"], "destination_site_id": t["destination_site_id"],
            "line_items": line_items, "total_amount": total,
            "vehicle_no": None, "remarks": t["remarks"],
            "status": "completed", "created_by": GOLDEN_OWNER_ID,
            "created_at": NOW_ISO(), "updated_at": NOW_ISO(), **_base_fields(),
        }
        await _upsert("site_transfers_v2", t["id"], transfer)
        # Paired bills for source/destination
        for direction, sid in [("out", t["source_site_id"]), ("in", t["destination_site_id"])]:
            bill_id = _det_id(f"stbill_{direction}_{t['id']}")
            bill = {
                "id": bill_id, "company_id": GOLDEN_COMPANY_ID,
                "bill_no": f"STB/{direction.upper()}/{transfer_no}",
                "bill_date": t["transfer_date"], "bill_type": "site_transfer_bill",
                "site_id": sid, "project_id": GOLDEN_PROJECT_ID,
                "party_id": "", "party_type": "supplier",
                "source_challan_id": None, "line_items": line_items,
                "subtotal": total, "total_amount": total, "grand_total": total,
                "discount_type": "flat", "discount_value": 0, "discount_amount": 0,
                "transport_charge": 0, "labour_charge": 0, "other_charge": 0,
                "gst_percent": 0, "gst_amount": 0, "tax_amount": 0,
                "remarks": f"Site transfer {direction.upper()}: {t['remarks']}",
                "attachments": [], "checked_status": "unchecked",
                "site_transfer_id": t["id"], "transfer_direction": direction,
                "created_by": GOLDEN_OWNER_ID,
                "created_at": NOW_ISO(), "updated_at": NOW_ISO(), **_base_fields(),
            }
            await _upsert("bills", bill_id, bill)
        report["transfers_created"] += 1
        report["transfers"].append({"id": t["id"], "no": transfer_no, "amount": total})
    return report


# ═════════════════════════════════════════════════════════════════════════
# PHASE K: Other Expenses (12 entries: 6 per site)
# ═════════════════════════════════════════════════════════════════════════
async def seed_phase_k():
    """Seed deterministic Other Expenses for SITE_A1 and SITE_A2.
    Includes same-day entries and an update test."""
    report = {"expenses_created": 0, "expenses": [], "same_day_dates": [], "update_test": None}
    site_a1_total = 0
    site_a2_total = 0
    date_counter = {}

    for exp_def in OTHER_EXPENSES:
        site_id = _det_id(exp_def["site_key"])
        expense = {
            "id": exp_def["id"], "company_id": GOLDEN_COMPANY_ID,
            "expense_no": exp_def["expense_no"],
            "expense_date": exp_def["expense_date"],
            "expense_type": "daily_kharch",
            "site_id": site_id, "project_id": GOLDEN_PROJECT_ID,
            "category": exp_def["category"],
            "description": exp_def["description"],
            "party_id": None, "bank_account_id": None,
            "is_cash": exp_def["is_cash"],
            "amount": exp_def["amount"],
            "remarks": exp_def["remarks"],
            "attachments": [], "checked_status": "unchecked",
            "created_by": GOLDEN_OWNER_ID,
            "created_at": NOW_ISO(), "updated_at": NOW_ISO(),
            **_base_fields(),
        }
        await _upsert("expenses", exp_def["id"], expense)
        report["expenses_created"] += 1

        if exp_def["site_key"] == "site_a1":
            site_a1_total += exp_def["amount"]
        else:
            site_a2_total += exp_def["amount"]

        # Track same-day entries
        d = exp_def["expense_date"]
        date_counter[d] = date_counter.get(d, 0) + 1
        if date_counter[d] == 2:
            report["same_day_dates"].append(d)

        report["expenses"].append({
            "id": exp_def["id"], "no": exp_def["expense_no"],
            "date": exp_def["expense_date"], "category": exp_def["category"],
            "amount": exp_def["amount"], "site": exp_def["site_key"],
        })

    # Update test: modify exp_a2_petty amount + remarks
    await db.expenses.update_one(
        {"id": EXPENSE_UPDATE_TARGET_ID},
        {"$set": {
            "amount": EXPENSE_UPDATE_NEW_AMOUNT,
            "remarks": EXPENSE_UPDATE_NEW_REMARKS,
            "updated_at": NOW_ISO(),
        }}
    )
    site_a2_total = site_a2_total - 1200 + EXPENSE_UPDATE_NEW_AMOUNT  # adjust for update

    report["update_test"] = {
        "expense_id": EXPENSE_UPDATE_TARGET_ID,
        "old_amount": 1200, "new_amount": EXPENSE_UPDATE_NEW_AMOUNT,
        "old_remarks": "Same-day entry #3 (same date as tools -- update test target)",
        "new_remarks": EXPENSE_UPDATE_NEW_REMARKS,
    }
    report["totals"] = {
        "site_a1": site_a1_total,
        "site_a2": site_a2_total,
        "grand_total": site_a1_total + site_a2_total,
        "expected_a1": EXPECTED_OTHER_EXPENSES_TOTAL_A1,
        "expected_a2_updated": EXPECTED_OTHER_EXPENSES_TOTAL_A2_UPDATED,
        "expected_total_updated": EXPECTED_OTHER_EXPENSES_TOTAL_UPDATED,
        "match": site_a1_total == EXPECTED_OTHER_EXPENSES_TOTAL_A1 and site_a2_total == EXPECTED_OTHER_EXPENSES_TOTAL_A2_UPDATED,
    }
    return report


# ═════════════════════════════════════════════════════════════════════════
# PHASE L: Bulk Stress Data
# ═════════════════════════════════════════════════════════════════════════
async def seed_phase_l():
    report = {"bulk_parties": 0, "bulk_items": 0}
    for i in range(1, BULK_PARTY_COUNT + 1):
        p_id = _det_id(f"bulk_party_{i}")
        name = f"Bulk Supplier {i:04d}"
        party = {
            "id": p_id, "company_id": GOLDEN_COMPANY_ID,
            "party_type": "supplier", "name": name, "name_lower": name.lower(),
            "code": f"BSUP{i:04d}", "phone": f"90{i:08d}",
            "opening_balance": 0, "opening_balance_type": "cr",
            "status": "active", "created_by": GOLDEN_OWNER_ID,
            "created_at": NOW_ISO(), "updated_at": NOW_ISO(), **_base_fields(),
        }
        await _upsert("parties", p_id, party)
        report["bulk_parties"] += 1
    categories = ["Cement", "Steel", "Electrical", "Plumbing", "Paint", "Hardware", "Safety", "Other"]
    units = ["kg", "nos", "mtr", "bag", "ltr", "cum", "sqm"]
    for i in range(1, BULK_ITEM_COUNT + 1):
        it_id = _det_id(f"bulk_item_{i}")
        cat = categories[i % len(categories)]
        unit = units[i % len(units)]
        name = f"Bulk {cat} Item {i:04d}"
        item = {
            "id": it_id, "company_id": GOLDEN_COMPANY_ID,
            "name": name, "name_lower": name.lower(),
            "code": f"BITM{i:04d}", "unit": unit,
            "category": cat, "status": "active", "created_by": GOLDEN_OWNER_ID,
            "created_at": NOW_ISO(), "updated_at": NOW_ISO(), **_base_fields(),
        }
        await _upsert("items", it_id, item)
        report["bulk_items"] += 1
    return report



# ═════════════════════════════════════════════════════════════════════════
# PHASE M: Salary Test Data (5 staff + payroll run + payments)
# ═════════════════════════════════════════════════════════════════════════
async def seed_phase_m():
    """Seed salary staff, run payroll for Jan 2026, and create test payments."""
    report = {"staff_created": 0, "slips_generated": 0, "payments_made": 0, "staff": [], "slips": [], "payments": []}

    # Step 1: Create Staff
    for s in SALARY_STAFF:
        staff = {
            "id": s["id"], "company_id": GOLDEN_COMPANY_ID,
            "record_type": "staff_master",
            "name": s["name"], "phone": s["phone"],
            "designation": s["designation"],
            "salary_type": s["salary_type"],
            "base_salary": s["base_salary"],
            "pf_enabled": s["pf_enabled"],
            "esi_enabled": s["esi_enabled"],
            "site_allocations": s["site_allocations"],
            "status": "active",
            "created_by": GOLDEN_OWNER_ID,
            "created_at": NOW_ISO(), "updated_at": NOW_ISO(),
            **_base_fields(),
        }
        await _upsert("salary_staff", s["id"], staff)
        report["staff_created"] += 1
        report["staff"].append({"id": s["id"], "name": s["name"], "base": s["base_salary"]})

    # Step 2: Generate salary slips for each month
    PF_PCT_EMPLOYEE = 12.0
    ESI_PCT_EMPLOYEE = 0.75
    for month in SALARY_MONTHS:
        for s in SALARY_STAFF:
            slip_id = _det_id(f"slip_{s['id']}_{month}")
            base = s["base_salary"]

            # Earnings
            earnings = [{"name": "Basic Salary", "type": "fixed", "value": base, "amount": base}]
            if s["salary_type"] == "daily":
                # 26 working days for daily wage
                daily_amount = base * 26
                earnings = [{"name": "Daily Wage (26 days)", "type": "fixed", "value": base, "amount": daily_amount}]
                base = daily_amount

            gross = sum(e["amount"] for e in earnings)

            # Deductions
            deductions = []
            if s["pf_enabled"]:
                pf = round(base * PF_PCT_EMPLOYEE / 100, 2)
                deductions.append({"name": "PF (12%)", "type": "pf", "value": PF_PCT_EMPLOYEE, "amount": pf})
            if s["esi_enabled"]:
                esi = round(base * ESI_PCT_EMPLOYEE / 100, 2)
                deductions.append({"name": "ESI (0.75%)", "type": "esi", "value": ESI_PCT_EMPLOYEE, "amount": esi})

            total_ded = round(sum(d["amount"] for d in deductions), 2)
            net = round(gross - total_ded, 2)

            # Site costs
            site_costs = []
            for a in s["site_allocations"]:
                cost = round(net * a["allocation_pct"] / 100, 2)
                site_costs.append({
                    "site_id": a["site_id"],
                    "site_name": "SITE_A1 (Civil)" if a["site_id"] == _det_id("site_a1") else "SITE_A2 (Finishing)",
                    "allocation_pct": a["allocation_pct"],
                    "cost": cost,
                })

            slip = {
                "id": slip_id, "company_id": GOLDEN_COMPANY_ID,
                "staff_id": s["id"], "staff_name": s["name"],
                "month": month, "designation": s["designation"],
                "salary_type": s["salary_type"],
                "base_salary": s["base_salary"],
                "earnings": earnings, "deductions": deductions,
                "gross": gross, "total_deductions": total_ded,
                "net_salary": net,
                "paid_amount": 0, "balance": net,
                "payment_status": "unpaid",
                "site_costs": site_costs,
                "created_by": GOLDEN_OWNER_ID,
                "created_at": NOW_ISO(), "updated_at": NOW_ISO(),
                **_base_fields(),
            }
            await _upsert("salary_slips", slip_id, slip)
            report["slips_generated"] += 1
            report["slips"].append({"id": slip_id, "staff": s["name"], "month": month, "net": net})

    # Step 3: Test payments
    # Staff 1 (Rajesh): full payment
    slip1_id = _det_id(f"slip_{SALARY_STAFF[0]['id']}_2026-01")
    slip1 = await db.salary_slips.find_one({"id": slip1_id}, {"_id": 0})
    if slip1:
        pay1_id = _det_id("sal_pay_1")
        pay1 = {
            "id": pay1_id, "company_id": GOLDEN_COMPANY_ID,
            "pay_no": "GSPAY/001", "slip_id": slip1_id,
            "staff_id": SALARY_STAFF[0]["id"], "staff_name": SALARY_STAFF[0]["name"],
            "month": "2026-01", "amount": slip1["net_salary"],
            "payment_date": "2026-02-05", "payment_mode": "bank",
            "remarks": "Full salary Jan 2026",
            "created_by": GOLDEN_OWNER_ID, "created_at": NOW_ISO(), "updated_at": NOW_ISO(),
            **_base_fields(),
        }
        await _upsert("salary_payments", pay1_id, pay1)
        await db.salary_slips.update_one({"id": slip1_id}, {"$set": {
            "paid_amount": slip1["net_salary"], "balance": 0, "payment_status": "paid", "updated_at": NOW_ISO(),
        }})
        report["payments_made"] += 1
        report["payments"].append({"staff": SALARY_STAFF[0]["name"], "amount": slip1["net_salary"], "status": "paid"})

    # Staff 2 (Mohan): partial payment (10000 of 15840)
    slip2_id = _det_id(f"slip_{SALARY_STAFF[1]['id']}_2026-01")
    slip2 = await db.salary_slips.find_one({"id": slip2_id}, {"_id": 0})
    if slip2:
        partial_amount = 10000
        pay2_id = _det_id("sal_pay_2")
        pay2 = {
            "id": pay2_id, "company_id": GOLDEN_COMPANY_ID,
            "pay_no": "GSPAY/002", "slip_id": slip2_id,
            "staff_id": SALARY_STAFF[1]["id"], "staff_name": SALARY_STAFF[1]["name"],
            "month": "2026-01", "amount": partial_amount,
            "payment_date": "2026-02-05", "payment_mode": "cash",
            "remarks": "Partial salary - advance",
            "created_by": GOLDEN_OWNER_ID, "created_at": NOW_ISO(), "updated_at": NOW_ISO(),
            **_base_fields(),
        }
        await _upsert("salary_payments", pay2_id, pay2)
        new_balance = round(slip2["net_salary"] - partial_amount, 2)
        await db.salary_slips.update_one({"id": slip2_id}, {"$set": {
            "paid_amount": partial_amount, "balance": new_balance, "payment_status": "partial", "updated_at": NOW_ISO(),
        }})
        report["payments_made"] += 1
        report["payments"].append({"staff": SALARY_STAFF[1]["name"], "amount": partial_amount, "status": "partial", "balance": new_balance})

    # Staff 3, 4, 5: unpaid (no payment)

    return report


# ═════════════════════════════════════════════════════════════════════════
# ENDPOINTS
# ═════════════════════════════════════════════════════════════════════════

@router.post("/golden-v1/run")
async def run_golden_dataset(user: dict = Depends(_require_admin_seed)):
    """Run the Golden Dataset v1 seeder. Idempotent -- safe to re-run."""
    start = time.perf_counter()
    full_report = {
        "seed_run_id": SEED_RUN_ID,
        "seed_version": SEED_VERSION,
        "started_at": NOW_ISO(),
        "triggered_by": {"user_id": user.get("id"), "name": user.get("name")},
        "phases": {},
    }
    try:
        logger.info("Golden Dataset v1: Starting Phase A (Company + Sites)")
        full_report["phases"]["A_company_sites"] = await seed_phase_a()
        logger.info("Golden Dataset v1: Starting Phase B (Items)")
        full_report["phases"]["B_items"] = await seed_phase_b()
        logger.info("Golden Dataset v1: Starting Phase C (Parties)")
        full_report["phases"]["C_parties"] = await seed_phase_c()
        logger.info("Golden Dataset v1: Starting Phase D (Mappings)")
        full_report["phases"]["D_mappings"] = await seed_phase_d()
        logger.info("Golden Dataset v1: Starting Phase E (Opening Stock)")
        full_report["phases"]["E_opening_stock"] = await seed_phase_e()
        logger.info("Golden Dataset v1: Starting Phase F (Challans)")
        full_report["phases"]["F_challans"] = await seed_phase_f()
        logger.info("Golden Dataset v1: Starting Phase G (Challan->Bill conversions)")
        full_report["phases"]["G_converted_bills"] = await seed_phase_g()
        logger.info("Golden Dataset v1: Starting Phase H (Direct Bills)")
        full_report["phases"]["H_direct_bills"] = await seed_phase_h()
        logger.info("Golden Dataset v1: Starting Phase I (Payments)")
        full_report["phases"]["I_payments"] = await seed_phase_i()
        logger.info("Golden Dataset v1: Starting Phase J (Site Transfers)")
        full_report["phases"]["J_transfers"] = await seed_phase_j()
        logger.info("Golden Dataset v1: Starting Phase K (Other Expenses)")
        full_report["phases"]["K_other_expenses"] = await seed_phase_k()
        logger.info("Golden Dataset v1: Starting Phase L (Bulk Stress Data)")
        full_report["phases"]["L_bulk_stress"] = await seed_phase_l()
        logger.info("Golden Dataset v1: Starting Phase M (Salary Test Data)")
        full_report["phases"]["M_salary"] = await seed_phase_m()
    except Exception as e:
        full_report["error"] = str(e)
        logger.error(f"Golden Dataset v1 FAILED: {e}")
        raise HTTPException(status_code=500, detail=f"Seed failed: {e}")

    elapsed = (time.perf_counter() - start) * 1000
    full_report["completed_at"] = NOW_ISO()
    full_report["elapsed_ms"] = round(elapsed)
    full_report["summary"] = {
        "company": GOLDEN_COMPANY_NAME, "company_code": GOLDEN_COMPANY_CODE,
        "login_phone": GOLDEN_OWNER_PHONE,
        "sites": len(SITES) + 1,
        "core_items": len(ITEMS), "core_parties": len(PARTIES),
        "challans": len(CHALLANS),
        "converted_bills": len(CONVERT_CHALLANS),
        "direct_bills": len(DIRECT_BILLS),
        "total_bills": len(CONVERT_CHALLANS) + len(DIRECT_BILLS),
        "payments": len(PAYMENTS),
        "site_transfers": 2,
        "other_expenses": len(OTHER_EXPENSES),
        "other_expenses_total": EXPECTED_OTHER_EXPENSES_TOTAL_UPDATED,
        "salary_staff": len(SALARY_STAFF),
        "salary_slips": len(SALARY_STAFF) * len(SALARY_MONTHS),
        "salary_payments": 2,
        "bulk_parties": BULK_PARTY_COUNT, "bulk_items": BULK_ITEM_COUNT,
        "total_parties": len(PARTIES) + BULK_PARTY_COUNT,
        "total_items": len(ITEMS) + BULK_ITEM_COUNT,
    }
    logger.info(f"Golden Dataset v1: COMPLETED in {elapsed:.0f}ms")
    await _audit_seed(user, "run", {"elapsed_ms": round(elapsed), "summary": full_report["summary"]})
    return full_report


@router.post("/golden-v1/rollback")
async def rollback_golden_dataset(user: dict = Depends(_require_admin_seed)):
    """Delete all data created by the Golden Dataset v1 seeder."""
    start = time.perf_counter()
    deleted = {}
    collections = [
        "companies", "users", "projects", "sites", "parties", "items",
        "challans", "bills", "payments", "site_transfers_v2",
        "item_supplier_mappings", "inventory_stock", "stock_transactions",
        "designations", "permissions", "audit_logs", "number_series", "expenses",
        "salary_staff", "salary_slips", "salary_payments",
    ]
    for coll_name in collections:
        result = await db[coll_name].delete_many({"seed_run_id": SEED_RUN_ID})
        if result.deleted_count > 0:
            deleted[coll_name] = result.deleted_count
    elapsed = (time.perf_counter() - start) * 1000
    await _audit_seed(user, "rollback", {"deleted_counts": deleted, "elapsed_ms": round(elapsed)})
    return {
        "message": "Golden Dataset v1 rolled back",
        "seed_run_id": SEED_RUN_ID,
        "deleted_counts": deleted,
        "elapsed_ms": round(elapsed),
    }


@router.get("/golden-v1/report")
async def get_golden_report(user: dict = Depends(_require_admin_seed)):
    """Get a summary of currently seeded golden data."""
    counts = {}
    collections = [
        "companies", "users", "projects", "sites", "parties", "items",
        "challans", "bills", "payments", "site_transfers_v2",
        "item_supplier_mappings", "inventory_stock", "expenses",
        "salary_staff", "salary_slips", "salary_payments",
    ]
    for coll_name in collections:
        counts[coll_name] = await db[coll_name].count_documents({"seed_run_id": SEED_RUN_ID})

    # Verification checksums
    verification = {}

    # Total bills amount (excluding site_transfer_bill)
    bills = await db.bills.find(
        {"seed_run_id": SEED_RUN_ID, "bill_type": {"$ne": "site_transfer_bill"}},
        {"_id": 0, "grand_total": 1}
    ).to_list(1000)
    verification["total_bills_grand_total"] = sum(b.get("grand_total", 0) for b in bills)

    # Total payments
    payments = await db.payments.find({"seed_run_id": SEED_RUN_ID}, {"_id": 0, "amount": 1}).to_list(1000)
    verification["total_payments_amount"] = sum(p.get("amount", 0) for p in payments)

    # Supplier-1 ledger check
    sup1_id = _det_id("sup_1")
    sup1_bills = await db.bills.find(
        {"seed_run_id": SEED_RUN_ID, "party_id": sup1_id, "bill_type": {"$ne": "site_transfer_bill"}},
        {"_id": 0, "grand_total": 1}
    ).to_list(100)
    sup1_payments = await db.payments.find(
        {"seed_run_id": SEED_RUN_ID, "party_id": sup1_id}, {"_id": 0, "amount": 1}
    ).to_list(100)
    sup1_opening = 50000
    sup1_billed = sum(b.get("grand_total", 0) for b in sup1_bills)
    sup1_paid = sum(p.get("amount", 0) for p in sup1_payments)
    verification["supplier_1_ambuja"] = {
        "opening_balance_dr": sup1_opening,
        "total_billed": sup1_billed,
        "total_paid": sup1_paid,
        "expected_due": sup1_opening + sup1_billed - sup1_paid,
    }

    # Other Expenses verification
    site_a1_id = _det_id("site_a1")
    site_a2_id = _det_id("site_a2")
    exp_a1 = await db.expenses.find(
        {"seed_run_id": SEED_RUN_ID, "site_id": site_a1_id}, {"_id": 0, "amount": 1}
    ).to_list(100)
    exp_a2 = await db.expenses.find(
        {"seed_run_id": SEED_RUN_ID, "site_id": site_a2_id}, {"_id": 0, "amount": 1}
    ).to_list(100)
    verification["other_expenses"] = {
        "count_site_a1": len(exp_a1),
        "count_site_a2": len(exp_a2),
        "count_total": len(exp_a1) + len(exp_a2),
        "total_amount_site_a1": sum(e.get("amount", 0) for e in exp_a1),
        "total_amount_site_a2": sum(e.get("amount", 0) for e in exp_a2),
        "total_amount": sum(e.get("amount", 0) for e in exp_a1) + sum(e.get("amount", 0) for e in exp_a2),
        "expected_a1": EXPECTED_OTHER_EXPENSES_TOTAL_A1,
        "expected_a2_updated": EXPECTED_OTHER_EXPENSES_TOTAL_A2_UPDATED,
        "expected_total_updated": EXPECTED_OTHER_EXPENSES_TOTAL_UPDATED,
    }

    return {
        "seed_run_id": SEED_RUN_ID,
        "seed_version": SEED_VERSION,
        "counts": counts,
        "verification": verification,
        "login_info": {
            "company_code": GOLDEN_COMPANY_CODE,
            "phone": GOLDEN_OWNER_PHONE,
            "note": "Login with this company code and phone. Admin-only access to Seed Center.",
        },
    }
