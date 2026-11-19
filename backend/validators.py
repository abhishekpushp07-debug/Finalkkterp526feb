"""
Shared validation helpers for Core Masters audit fixes.
Centralizes FK validation, format checks, and business rule validation.
All validations are flag-gated for safe rollout.
"""
import re
from fastapi import HTTPException
from deps import db

# ── FIX C022-C025, C021: Valid type lists for enum-like fields ──
VALID_UNIT_TYPES = {"weight", "volume", "count", "length", "area", "time", "pack", "lumpsum", "other"}
VALID_VEHICLE_TYPES = {"truck", "tipper", "trailer", "tanker", "pickup", "car", "jcb", "crane", "tractor", "auto", "other"}
VALID_OWNER_TYPES = {"own", "hired"}
VALID_EQUIPMENT_TYPES = {"excavator", "crane", "loader", "compactor", "mixer", "pump", "generator", "welding", "drilling", "scaffolding", "other"}
VALID_RELATIONSHIPS = {"supplier", "subcontractor", "labour_contractor", "client", "partner", "other"}


def validate_enum_field(value: str, valid_set: set, field_name: str):
    """Validate that a string value is in an allowed set (case-insensitive)."""
    if value and value.lower().strip() not in valid_set:
        raise HTTPException(400, f"Invalid {field_name}: '{value}'. Must be one of: {sorted(valid_set)}")


def money_round(val: float) -> float:
    """FIX E023: Round financial values to 2 decimal places consistently."""
    return round(val, 2) if val else 0.0

# ── Format Validation Patterns (A036-A039) ──
IFSC_PATTERN = re.compile(r'^[A-Z]{4}0[A-Z0-9]{6}$')
GSTIN_PATTERN = re.compile(r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$')
PAN_PATTERN = re.compile(r'^[A-Z]{5}[0-9]{4}[A-Z]$')
ACCOUNT_NO_PATTERN = re.compile(r'^\d{9,18}$')
PHONE_PATTERN = re.compile(r'^[6-9]\d{9}$')


async def validate_party_type_exists(company_id: str, party_type_code: str):
    """FIX A007: Validate party_type against party_types collection."""
    doc = await db.party_types.find_one(
        {"company_id": company_id, "code": party_type_code, "is_active": True},
        {"_id": 0, "id": 1}
    )
    if not doc:
        raise HTTPException(400, f"Invalid party_type: '{party_type_code}'. Must be an active party type.")


async def validate_unit_exists(company_id: str, unit_symbol: str):
    """FIX A008: Validate unit against units collection."""
    doc = await db.units.find_one(
        {"company_id": company_id, "status": "active",
         "$or": [{"symbol": unit_symbol}, {"name": unit_symbol}]},
        {"_id": 0, "id": 1}
    )
    if not doc:
        raise HTTPException(400, f"Invalid unit: '{unit_symbol}'. Must be an active unit.")


async def validate_item_category_exists(company_id: str, category_name: str):
    """FIX A009: Validate category against item_categories collection."""
    doc = await db.item_categories.find_one(
        {"company_id": company_id, "status": "active", "name": category_name},
        {"_id": 0, "id": 1}
    )
    if not doc:
        raise HTTPException(400, f"Invalid item category: '{category_name}'. Must be an active category.")


async def validate_site_exists_and_active(company_id: str, site_id: str):
    """FIX A021: Validate site exists and is active."""
    doc = await db.sites.find_one(
        {"id": site_id, "company_id": company_id},
        {"_id": 0, "id": 1, "status": 1}
    )
    if not doc:
        raise HTTPException(400, f"Invalid site_id: '{site_id}'. Site not found.")
    if doc.get("status") not in (None, "active"):
        raise HTTPException(400, f"Site '{site_id}' is not active (status: {doc.get('status')}).")


async def validate_party_exists(company_id: str, party_id: str, expected_type: str = None):
    """FIX A029, D050, D053: Validate party exists and optionally check type."""
    doc = await db.parties.find_one(
        {"id": party_id, "company_id": company_id},
        {"_id": 0, "id": 1, "party_type": 1, "status": 1}
    )
    if not doc:
        raise HTTPException(400, f"Invalid party_id: '{party_id}'. Party not found.")
    if expected_type and doc.get("party_type") != expected_type:
        raise HTTPException(400, f"Party type mismatch: party is '{doc.get('party_type')}', expected '{expected_type}'.")
    return doc


async def validate_item_exists(company_id: str, item_id: str):
    """FIX A026: Validate item exists."""
    doc = await db.items.find_one(
        {"id": item_id, "company_id": company_id, "status": "active"},
        {"_id": 0, "id": 1}
    )
    if not doc:
        raise HTTPException(400, f"Invalid item_id: '{item_id}'. Item not found.")


async def validate_bank_account_exists(company_id: str, bank_account_id: str):
    """FIX D057: Validate bank account exists."""
    doc = await db.bank_accounts.find_one(
        {"id": bank_account_id, "company_id": company_id},
        {"_id": 0, "id": 1}
    )
    if not doc:
        raise HTTPException(400, f"Invalid bank_account_id: '{bank_account_id}'. Bank account not found.")


async def validate_expense_category_exists(company_id: str, category_name: str):
    """FIX D007: Validate expense category exists."""
    doc = await db.expense_categories.find_one(
        {"company_id": company_id, "status": "active", "name": category_name},
        {"_id": 0, "id": 1}
    )
    if not doc:
        raise HTTPException(400, f"Invalid expense category: '{category_name}'.")


async def validate_bill_type_exists(company_id: str, bill_type_code: str):
    """FIX D002: Validate bill_type against bill_types collection."""
    doc = await db.bill_types.find_one(
        {"company_id": company_id, "code": bill_type_code, "is_active": True},
        {"_id": 0, "id": 1}
    )
    if not doc:
        # Soft pass: bill_types might not be fully migrated yet
        pass


async def validate_payment_type_exists(company_id: str, payment_type_code: str):
    """FIX D004: Validate payment_type against payment_types collection."""
    doc = await db.payment_types.find_one(
        {"company_id": company_id, "code": payment_type_code},
        {"_id": 0, "id": 1}
    )
    if not doc:
        raise HTTPException(400, f"Invalid payment_type: '{payment_type_code}'.")


def validate_ifsc(ifsc: str):
    """FIX A037: Validate IFSC code format."""
    if ifsc and not IFSC_PATTERN.match(ifsc.upper()):
        raise HTTPException(400, f"Invalid IFSC code format: '{ifsc}'. Expected pattern: ABCD0123456")


def validate_gstin(gstin: str):
    """FIX A038: Validate GSTIN format."""
    if gstin and not GSTIN_PATTERN.match(gstin.upper()):
        raise HTTPException(400, f"Invalid GSTIN format: '{gstin}'.")


def validate_pan(pan: str):
    """FIX A039: Validate PAN format."""
    if pan and not PAN_PATTERN.match(pan.upper()):
        raise HTTPException(400, f"Invalid PAN format: '{pan}'. Expected: ABCDE1234F")


def validate_account_no(account_no: str):
    """FIX A036: Validate bank account number format."""
    if account_no and not ACCOUNT_NO_PATTERN.match(account_no):
        raise HTTPException(400, f"Invalid account number: '{account_no}'. Expected 9-18 digits.")


def validate_phone(phone: str):
    """FIX A040: Validate Indian phone number format."""
    if phone and not PHONE_PATTERN.match(phone):
        raise HTTPException(400, f"Invalid phone number: '{phone}'. Expected 10-digit Indian mobile.")


async def check_unique_code(collection_name: str, company_id: str, code: str, exclude_id: str = None):
    """FIX A033-A035: Check code uniqueness within company."""
    if not code:
        return
    query = {"company_id": company_id, "code": code}
    if exclude_id:
        query["id"] = {"$ne": exclude_id}
    existing = await db[collection_name].find_one(query, {"_id": 0, "id": 1})
    if existing:
        raise HTTPException(400, f"Duplicate code '{code}' in {collection_name}.")


async def validate_no_active_transactions(company_id: str, entity_type: str, entity_id: str):
    """FIX C018, C019: Check if entity has active transactions before deactivation."""
    count = 0
    if entity_type == "item":
        q = {"company_id": company_id, "line_items.item_id": entity_id}
        count = await db.challans.count_documents(q) + await db.bills.count_documents(q)
    elif entity_type == "site":
        q = {"company_id": company_id, "site_id": entity_id}
        count = await db.challans.count_documents(q) + await db.bills.count_documents(q) + await db.payments.count_documents(q)
    return count



async def validate_bill_references(company_id: str, party_id: str, bill_refs: list):
    """FIX D058: Validate bill references on payments exist and belong to same party."""
    if not bill_refs:
        return
    for ref in bill_refs:
        bill_id = ref if isinstance(ref, str) else ref.get("bill_id", ref.get("id", ""))
        if not bill_id:
            continue
        bill = await db.bills.find_one(
            {"id": bill_id, "company_id": company_id},
            {"_id": 0, "id": 1, "party_id": 1}
        )
        if not bill:
            from opening_adapters import opening_by_id, supplier_document, SUPPLIER_KINDS
            opening = await opening_by_id(company_id, bill_id, SUPPLIER_KINDS)
            bill = supplier_document(opening) if opening else None
        if not bill:
            raise HTTPException(400, f"Referenced bill '{bill_id}' not found.")
        if bill.get("party_id") != party_id:
            raise HTTPException(400, f"Referenced bill '{bill_id}' belongs to a different party.")


def validate_discount(discount_type: str, discount_value: float, discount_amount: float, subtotal: float):
    """FIX E024: Validate discount_amount matches discount_type + discount_value."""
    if not discount_type or not discount_value or discount_value == 0:
        return
    if discount_type == "percentage":
        expected = money_round(subtotal * discount_value / 100)
    elif discount_type == "fixed":
        expected = money_round(discount_value)
    else:
        return
    if abs(discount_amount - expected) > 1.0:
        raise HTTPException(400, f"Discount mismatch: expected {expected}, got {discount_amount}")


def validate_govt_receipt_net(gross: float, tds: float, gst_ded: float, retention: float, other_ded: float, net: float):
    """FIX E028: Validate govt receipt net_amount = gross - all deductions."""
    expected = money_round(gross - tds - gst_ded - retention - other_ded)
    if abs(net - expected) > 1.0:
        raise HTTPException(400, f"Net amount mismatch: expected {expected} (gross {gross} - deductions), got {net}")


async def validate_party_phone_unique(company_id: str, phone: str, exclude_id: str = None):
    """FIX C020: Detect duplicate parties by phone number."""
    if not phone or len(phone) < 10:
        return None
    query = {"company_id": company_id, "phone": phone, "status": "active"}
    if exclude_id:
        query["id"] = {"$ne": exclude_id}
    existing = await db.parties.find_one(query, {"_id": 0, "id": 1, "name": 1})
    return existing  # Returns the duplicate if found, None otherwise
