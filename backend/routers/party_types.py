"""
Party Types Master — CRUD for dynamic party types
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone
import uuid, asyncio

from deps import db, get_current_user, create_audit_log, require_permission

router = APIRouter(prefix="/api/party-types", tags=["Party Types"])

DEFAULT_TYPES = [
    {"code": "supplier", "label": "Supplier", "icon": "Truck", "sort_order": 1},
    {"code": "subcontractor", "label": "Subcontractor", "icon": "Building2", "sort_order": 2},
    {"code": "labour_contractor", "label": "Labour Contractor", "icon": "UserCog", "sort_order": 3},
    {"code": "staff", "label": "Staff", "icon": "Users", "sort_order": 4},
    {"code": "lender", "label": "Lender", "icon": "Landmark", "sort_order": 5},
    {"code": "bank", "label": "Bank", "icon": "Building", "sort_order": 6},
    {"code": "government", "label": "Government", "icon": "Shield", "sort_order": 7},
]


async def ensure_defaults(company_id: str):
    """Seed default party types for a company if none exist."""
    count = await db.party_types.count_documents({"company_id": company_id})
    if count == 0:
        now = datetime.now(timezone.utc).isoformat()
        docs = []
        for t in DEFAULT_TYPES:
            docs.append({
                "id": str(uuid.uuid4()),
                "company_id": company_id,
                "code": t["code"],
                "label": t["label"],
                "icon": t["icon"],
                "sort_order": t["sort_order"],
                "is_system": True,
                "is_active": True,
                "created_at": now,
                "updated_at": now,
            })
        await db.party_types.insert_many(docs)


class PartyTypeCreate(BaseModel):
    code: str
    label: str
    icon: Optional[str] = "Users"
    hisaab_model: Optional[str] = None   # Phase 2.2: Kaam / Trip / Kiraya / Fees / Govt (older screens: guessed from the name)


class PartyTypeUpdate(BaseModel):
    label: Optional[str] = None
    icon: Optional[str] = None
    is_active: Optional[bool] = None
    hisaab_model: Optional[str] = None


@router.get("")
async def list_party_types(user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    from tax_office import ensure_tax_office
    await ensure_tax_office(cid)   # owner plan 1E: the protected Tax Office type and its two offices
    active = lambda: db.party_types.find({"company_id": cid, "is_active": True}, {"_id": 0}).sort("sort_order", 1).to_list(100)
    count, types = await asyncio.gather(db.party_types.count_documents({"company_id": cid}), active())
    if count == 0:
        await ensure_defaults(cid)
        types = await active()
    from party_models import with_model
    return {"party_types": [with_model(t) for t in types]}


@router.post("")
async def create_party_type(req: PartyTypeCreate, user: dict = Depends(require_permission("master_party"))):
    cid = user["company_id"]
    await ensure_defaults(cid)

    code = req.code.lower().strip().replace(" ", "_")
    # FIX G016: Reject empty code
    if not code:
        raise HTTPException(400, "Party type code cannot be empty")
    from party_models import SYSTEM, chosen, guessed
    model = chosen(req.hisaab_model) if req.hisaab_model else guessed(code, req.label)
    # FIX G017: Max length check
    if len(code) > 50:
        raise HTTPException(400, "Party type code too long (max 50 characters)")
    # FIX G018: Label max length
    if req.label and len(req.label) > 100:
        raise HTTPException(400, "Label too long (max 100 characters)")
    existing = await db.party_types.find_one({"company_id": cid, "code": code}, {"_id": 0})
    if existing:
        if not existing.get("is_active"):
            await db.party_types.update_one(
                {"company_id": cid, "code": code},
                {"$set": {"is_active": True, "label": req.label, "icon": req.icon or "Users", "updated_at": datetime.now(timezone.utc).isoformat(),
                          **({} if code in SYSTEM else {"hisaab_model": model})}}
            )
            return {"message": "Party type re-activated", "code": code}
        raise HTTPException(400, f"Party type '{code}' already exists")

    max_order = await db.party_types.find_one(
        {"company_id": cid}, {"_id": 0, "sort_order": 1},
        sort=[("sort_order", -1)]
    )
    next_order = (max_order.get("sort_order", 0) if max_order else 0) + 1

    doc = {
        "id": str(uuid.uuid4()),
        "company_id": cid,
        "code": code,
        "label": req.label,
        "icon": req.icon or "Users",
        "sort_order": next_order,
        "is_system": False,
        "is_active": True,
        "hisaab_model": model,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.party_types.insert_one(doc)
    doc.pop("_id", None)
    await create_audit_log(cid, "party_types", doc["id"], "create", user["id"], user["name"], after_data={"code": code, "label": req.label, "hisaab_model": model})

    # FIX C003: Auto-create associated bill_type for custom party type
    bill_type_code = f"{code}_bill"
    existing_bt = await db.bill_types.find_one({"company_id": cid, "code": bill_type_code}, {"_id": 0})
    if not existing_bt:
        now = datetime.now(timezone.utc).isoformat()
        await db.bill_types.insert_one({
            "id": str(uuid.uuid4()), "company_id": cid,
            "code": bill_type_code, "label": f"{req.label} Bill",
            "party_type_code": code, "sort_order": next_order + 100,
            "is_system": False, "is_active": True,
            "created_at": now, "updated_at": now,
        })

    # FIX C004: Register in payment_types applicable_party_types
    payment_type_code = f"{code}_payment"
    existing_pt = await db.payment_types.find_one({"company_id": cid, "code": payment_type_code}, {"_id": 0})
    if not existing_pt:
        now = datetime.now(timezone.utc).isoformat()
        await db.payment_types.insert_one({
            "id": str(uuid.uuid4()), "company_id": cid,
            "code": payment_type_code, "name": f"{req.label} Payment",
            "description": f"Payment for {req.label} party type",
            "applicable_party_types": [code],
            "is_system": False, "is_active": True,
            "created_at": now, "updated_at": now,
        })

    return {"message": "Party type created", "party_type": doc}


# FIX F015: Party type re-ordering endpoint (MUST be before /{type_id} to avoid path conflict)
class PartyTypeReorderRequest(BaseModel):
    ordered_ids: list  # List of type IDs in desired order


@router.put("/reorder")
async def reorder_party_types(req: PartyTypeReorderRequest, user: dict = Depends(require_permission("master_party"))):
    """FIX F015, E044: Re-order party types. Compacts sort_order with no gaps."""
    cid = user["company_id"]
    for idx, type_id in enumerate(req.ordered_ids):
        await db.party_types.update_one(
            {"company_id": cid, "id": type_id},
            {"$set": {"sort_order": idx + 1, "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
    return {"message": f"Re-ordered {len(req.ordered_ids)} party types"}


@router.put("/{type_id}")
async def update_party_type(type_id: str, req: PartyTypeUpdate, user: dict = Depends(require_permission("master_party"))):
    cid = user["company_id"]
    existing = await db.party_types.find_one({"company_id": cid, "id": type_id}, {"_id": 0})
    if not existing:
        raise HTTPException(404, "Party type not found")

    updates = {"updated_at": datetime.now(timezone.utc).isoformat()}
    if req.label is not None:
        updates["label"] = req.label
    if req.icon is not None:
        updates["icon"] = req.icon
    if req.hisaab_model is not None:
        from party_models import SYSTEM, chosen
        if existing.get("code") in SYSTEM:
            raise HTTPException(409, "Is type ka hisaab ka tareeka fix hai")
        updates["hisaab_model"] = chosen(req.hisaab_model)
        from kiraya_register import open_kiraya
        from trip_register import open_trips
        left = (await open_trips(cid, existing.get("code")) if updates["hisaab_model"] != "trip" else 0) \
            + (await open_kiraya(cid, existing.get("code")) if updates["hisaab_model"] != "kiraya" else 0)
        if left:     # Phase 2.3 / 2.4: never strand open register entries
            raise HTTPException(409, f"Is type ki {left} entry abhi bill ke bina chalu hain; pehle unka bill banaiye ya cancel kariye, phir tareeka badliye")
    if req.is_active is not None:
        # FIX A013: Prevent deactivating system party types
        if existing.get("is_system") and not req.is_active:
            raise HTTPException(400, "Cannot deactivate system party type")
        # FIX F011: Block deactivation if active parties exist with this type
        if not req.is_active:
            party_count = await db.parties.count_documents({"company_id": cid, "party_type": existing.get("code"), "status": "active"})
            if party_count > 0:
                raise HTTPException(400, f"Cannot deactivate: {party_count} active parties use this type. Reassign them first.")
        updates["is_active"] = req.is_active

    await db.party_types.update_one({"company_id": cid, "id": type_id}, {"$set": {k: v for k, v in updates.items() if not k.startswith("_")}})
    # FIX I009: Audit trail for party_type updates
    await create_audit_log(cid, "party_types", type_id, "update", user["id"], user["name"], existing, {**existing, **updates})
    return {"message": "Party type updated"}


# FIX E044: Compact sort_order (fill gaps from deactivations)
@router.post("/compact-sort")
async def compact_sort_order(user: dict = Depends(require_permission("master_party"))):
    """Remove gaps in sort_order by re-numbering active types sequentially."""
    cid = user["company_id"]
    types = await db.party_types.find(
        {"company_id": cid, "is_active": True}, {"_id": 0, "id": 1, "sort_order": 1}
    ).sort("sort_order", 1).to_list(100)
    for idx, t in enumerate(types):
        await db.party_types.update_one({"company_id": cid, "id": t["id"]}, {"$set": {"sort_order": idx + 1}})
    return {"message": f"Compacted {len(types)} party types"}
