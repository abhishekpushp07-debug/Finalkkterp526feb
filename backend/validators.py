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


async def validate_party_phone_unique(company_id: str, phone: str, exclude_id: str = None):
    """FIX C020: Detect duplicate parties by phone number."""
    if not phone or len(phone) < 10:
        return None
    query = {"company_id": company_id, "phone": phone, "status": "active"}
    if exclude_id:
        query["id"] = {"$ne": exclude_id}
    existing = await db.parties.find_one(query, {"_id": 0, "id": 1, "name": 1})
    return existing  # Returns the duplicate if found, None otherwise
