"""
Bill Types Master — CRUD for dynamic bill types
FIX: A015, D006, C003, C004 — bill_types collection with auto-seed
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone
import uuid

from deps import db, get_current_user, require_permission, create_audit_log

router = APIRouter(prefix="/api/bill-types", tags=["Bill Types"])

DEFAULT_BILL_TYPES = [
    {"code": "supplier_bill", "label": "Supplier Bill", "party_type_code": "supplier", "sort_order": 1},
    {"code": "subcontractor_bill", "label": "Subcontractor Bill", "party_type_code": "subcontractor", "sort_order": 2},
    {"code": "labour_bill", "label": "Labour Bill", "party_type_code": "labour_contractor", "sort_order": 3},
    {"code": "staff_claim", "label": "Staff Claim", "party_type_code": "staff", "sort_order": 4},
    {"code": "interest_accrual", "label": "Interest Accrual", "party_type_code": "lender", "sort_order": 5},
]


async def ensure_bill_type_defaults(company_id: str):
    """Seed default bill types for a company if none exist."""
    count = await db.bill_types.count_documents({"company_id": company_id})
    if count == 0:
        now = datetime.now(timezone.utc).isoformat()
        docs = []
        for t in DEFAULT_BILL_TYPES:
            docs.append({
                "id": str(uuid.uuid4()),
                "company_id": company_id,
                "code": t["code"],
                "label": t["label"],
                "party_type_code": t["party_type_code"],
                "sort_order": t["sort_order"],
                "is_system": True,
                "is_active": True,
                "created_at": now,
                "updated_at": now,
            })
        await db.bill_types.insert_many(docs)


class BillTypeCreate(BaseModel):
    code: str
    label: str
    party_type_code: str


class BillTypeUpdate(BaseModel):
    label: Optional[str] = None
    party_type_code: Optional[str] = None
    is_active: Optional[bool] = None


@router.get("")
async def list_bill_types(user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    await ensure_bill_type_defaults(cid)
    types = await db.bill_types.find(
        {"company_id": cid, "is_active": True},
        {"_id": 0}
    ).sort("sort_order", 1).to_list(100)
    return {"bill_types": types}


@router.post("")
async def create_bill_type(req: BillTypeCreate, user: dict = Depends(require_permission("master_party"))):
    cid = user["company_id"]
    await ensure_bill_type_defaults(cid)

    code = req.code.lower().strip().replace(" ", "_")
    existing = await db.bill_types.find_one({"company_id": cid, "code": code}, {"_id": 0})
    if existing:
        if not existing.get("is_active"):
            await db.bill_types.update_one(
                {"company_id": cid, "code": code},
                {"$set": {"is_active": True, "label": req.label, "party_type_code": req.party_type_code, "updated_at": datetime.now(timezone.utc).isoformat()}}
            )
            return {"message": "Bill type re-activated", "code": code}
        raise HTTPException(400, f"Bill type '{code}' already exists")

    max_order = await db.bill_types.find_one(
        {"company_id": cid}, {"_id": 0, "sort_order": 1},
        sort=[("sort_order", -1)]
    )
    next_order = (max_order.get("sort_order", 0) if max_order else 0) + 1

    doc = {
        "id": str(uuid.uuid4()),
        "company_id": cid,
        "code": code,
        "label": req.label,
        "party_type_code": req.party_type_code,
        "sort_order": next_order,
        "is_system": False,
        "is_active": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.bill_types.insert_one(doc)
    return {"message": "Bill type created", "bill_type": {k: v for k, v in doc.items() if k != "_id"}}


@router.put("/{type_id}")
async def update_bill_type(type_id: str, req: BillTypeUpdate, user: dict = Depends(require_permission("master_party"))):
    cid = user["company_id"]
    existing = await db.bill_types.find_one({"company_id": cid, "id": type_id}, {"_id": 0})
    if not existing:
        raise HTTPException(404, "Bill type not found")

    update_data = {"updated_at": datetime.now(timezone.utc).isoformat()}
    if req.label is not None:
        update_data["label"] = req.label
    if req.party_type_code is not None:
        update_data["party_type_code"] = req.party_type_code
    if req.is_active is not None:
        if existing.get("is_system") and not req.is_active:
            raise HTTPException(400, "Cannot deactivate system bill type")
        update_data["is_active"] = req.is_active

    await db.bill_types.update_one({"company_id": cid, "id": type_id}, {"$set": update_data})
    return {"message": "Bill type updated"}
