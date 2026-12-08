"""
Payment Type Master + Configurable Payment Types router.
Phase 3: Replace hardcoded 6 types with unlimited configurable types.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timezone
import uuid

from deps import db, get_current_user, require_permission, serialize_doc

router = APIRouter(prefix="/api/payment-types", tags=["Payment Types"])


class PaymentTypeRequest(BaseModel):
    name: str
    code: str
    description: Optional[str] = None
    applicable_party_types: List[str] = []
    is_active: bool = True


@router.get("")
async def list_payment_types(include_inactive: bool = False, user: dict = Depends(get_current_user)):
    # FIX B010, B027: Filter inactive payment types by default
    # Backward compatible: treat missing is_active as True
    query = {"company_id": user["company_id"]}
    if not include_inactive:
        query["$or"] = [{"is_active": True}, {"is_active": {"$exists": False}}]
    types = await db.payment_types.find(query, {"_id": 0}).to_list(200)
    # FIX B030: Auto-seed defaults if no payment types exist
    if not types:
        defaults = [
            {"code": "supplier_payment", "name": "Supplier Payment", "applicable_party_types": ["supplier"], "is_system": True},
            {"code": "subcontractor_payment", "name": "Subcontractor Payment", "applicable_party_types": ["subcontractor"], "is_system": True},
            {"code": "labour_payment", "name": "Labour Payment", "applicable_party_types": ["labour_contractor"], "is_system": True},
            {"code": "staff_salary", "name": "Salary", "applicable_party_types": ["staff"], "is_system": True},
            {"code": "staff_advance", "name": "Advance", "applicable_party_types": ["staff"], "is_system": True},
            {"code": "interest_payment", "name": "Interest Payment", "applicable_party_types": ["lender"], "is_system": True},
            {"code": "loan_repayment", "name": "Loan Repayment", "applicable_party_types": ["lender"], "is_system": True},
            {"code": "govt_fee", "name": "Government Fee", "applicable_party_types": ["government"], "is_system": True},
        ]
        for d in defaults:
            d.update({"id": str(uuid.uuid4()), "company_id": user["company_id"], "is_active": True, "description": "", "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()})
        await db.payment_types.insert_many(defaults)
        types = [{k: v for k, v in d.items() if k != "_id"} for d in defaults]
    if not any(t.get("code") == "tax_payment" for t in types) and (include_inactive or not await db.payment_types.find_one({"company_id": user["company_id"], "code": "tax_payment"}, {"_id": 1})):
        # owner plan 1E.3: Tax payment to the Income Tax (TDS) / GST office, made once per company
        from tax_office import ensure_tax_office
        await ensure_tax_office(user["company_id"])
        now = datetime.now(timezone.utc).isoformat()
        tax_type = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "code": "tax_payment", "name": "Tax Payment", "applicable_party_types": ["tax_office"],
                    "is_system": True, "is_active": True, "description": "Income Tax / GST: bank, challan / UTR, period", "created_at": now, "updated_at": now}
        try:
            await db.payment_types.insert_one(tax_type)
        except Exception as error:   # made a moment ago by another request
            if "E11000" not in str(error):
                raise
        types.append({k: v for k, v in tax_type.items() if k != "_id"})
    return {"payment_types": types}


@router.post("")
async def create_payment_type(request: PaymentTypeRequest, user: dict = Depends(require_permission("master_item"))):
    pt = {
        "id": str(uuid.uuid4()), "company_id": user["company_id"],
        "name": request.name, "code": request.code,
        "description": request.description,
        "applicable_party_types": request.applicable_party_types,
        "is_active": request.is_active,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    try:
        await db.payment_types.insert_one(pt)
    except Exception as e:
        if "duplicate" in str(e).lower() or "E11000" in str(e):
            raise HTTPException(status_code=409, detail=f"Payment type with code '{request.code}' already exists")
        raise
    return {"message": "Payment type created", "payment_type": serialize_doc(pt)}


@router.put("/{type_id}")
async def update_payment_type(type_id: str, request: PaymentTypeRequest, user: dict = Depends(require_permission("master_item"))):
    # FIX B028: Check if record exists before updating
    existing = await db.payment_types.find_one({"id": type_id, "company_id": user["company_id"]}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Payment type not found")
    # FIX F022: Prevent deactivating system payment types
    if existing.get("is_system") and request.is_active is False:
        raise HTTPException(400, "Cannot deactivate system payment type")
    await db.payment_types.update_one(
        {"id": type_id, "company_id": user["company_id"]},
        {"$set": {"name": request.name, "code": request.code, "description": request.description, "applicable_party_types": request.applicable_party_types, "is_active": request.is_active, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    return {"message": "Payment type updated"}


@router.post("/seed")
async def seed_payment_types(user: dict = Depends(require_permission("master_item"))):
    """Seed default payment types if none exist"""
    existing = await db.payment_types.count_documents({"company_id": user["company_id"]})
    if existing > 0:
        return {"message": f"Already have {existing} payment types", "seeded": 0}

    defaults = [
        {"name": "Supplier Payment", "code": "supplier_payment", "applicable_party_types": ["supplier"]},
        {"name": "Subcontractor Payment", "code": "subcontractor_payment", "applicable_party_types": ["subcontractor"]},
        {"name": "Labour Payment", "code": "labour_payment", "applicable_party_types": ["labour_contractor"]},
        {"name": "Staff Salary", "code": "staff_salary", "applicable_party_types": ["staff"]},
        {"name": "Staff Advance", "code": "staff_advance", "applicable_party_types": ["staff"]},
        {"name": "Staff Reimbursement", "code": "staff_reimbursement", "applicable_party_types": ["staff"]},
        {"name": "Loan Repayment", "code": "loan_repayment", "applicable_party_types": ["lender"]},
        {"name": "Interest Payment", "code": "interest_payment", "applicable_party_types": ["lender"]},
        {"name": "Rent Payment", "code": "rent_payment", "applicable_party_types": ["supplier"]},
        {"name": "Equipment Hire", "code": "equipment_hire", "applicable_party_types": ["supplier"]},
        {"name": "Vehicle Hire", "code": "vehicle_hire", "applicable_party_types": ["supplier"]},
        {"name": "Petty Cash", "code": "petty_cash", "applicable_party_types": ["staff"]},
        {"name": "Security Deposit", "code": "security_deposit", "applicable_party_types": ["supplier"]},
        {"name": "EMD / Tender Fee", "code": "emd_tender", "applicable_party_types": ["supplier", "government"]},
        {"name": "Insurance Premium", "code": "insurance", "applicable_party_types": ["supplier"]},
        {"name": "Government Fee", "code": "govt_fee", "applicable_party_types": ["government"]},
        {"name": "Miscellaneous", "code": "miscellaneous", "applicable_party_types": []},
    ]
    for d in defaults:
        await db.payment_types.insert_one({
            "id": str(uuid.uuid4()), "company_id": user["company_id"],
            **d, "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        })
    return {"message": f"Seeded {len(defaults)} payment types", "seeded": len(defaults)}
