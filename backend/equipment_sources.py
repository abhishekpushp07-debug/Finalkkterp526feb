"""Assignment history and explicit charge references, never inferred usage or hours."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import math
import uuid
from fastapi import HTTPException
from deps import db
from material_movements import valid_site
from transaction_queries import assert_site_access
from ledger_periods import validate_period


async def validate_equipment(request, user, previous=None):
    for value in (request.hourly_rate, request.daily_rate):
        if not math.isfinite(value) or value < 0:
            raise HTTPException(400, "Equipment rates must be finite and non-negative")
    if previous and previous.get("current_site_id"):
        assert_site_access(user, previous["current_site_id"])
    if request.current_site_id:
        await valid_site(user, request.current_site_id)
    if request.owner_party_id and not await db.parties.find_one({"company_id": user["company_id"], "id": request.owner_party_id}, {"_id": 0, "id": 1}):
        raise HTTPException(400, "Owner must belong to this company")


async def record_assignment(equipment, previous, user, effective_date=None, reason="Assignment recorded with equipment source"):
    if previous and previous.get("current_site_id") == equipment.get("current_site_id"):
        return
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()   # 1F.1 India date
    when = effective_date or today
    validate_period(when, when)
    if when > today:
        raise HTTPException(409, "Future assignment must not overwrite today's current site")
    scope = {"company_id": user["company_id"], "equipment_id": equipment["id"]}
    latest = await db.equipment_assignments.find_one(scope, {"_id": 0}, sort=[("effective_date", -1), ("created_at", -1)])
    if latest and when < latest["effective_date"]:
        raise HTTPException(409, "An earlier dated change cannot replace the current assignment; use its actual effective date")
    await db.equipment_assignments.insert_one({"id": str(uuid.uuid4()), **scope,
        "effective_date": when, "from_site_id": (previous or {}).get("current_site_id"),
        "site_id": equipment.get("current_site_id"), "created_by": user["id"], "reason": reason,
        "created_at": datetime.now(timezone.utc).isoformat(), "checked_status": "unchecked"})


async def equipment_charge_fields(request, user, previous=None):
    if not request.equipment_id:
        return {"equipment_id": None, "equipment_assignment_id": None}
    validate_period(request.expense_date, request.expense_date)
    await valid_site(user, request.site_id)
    if previous and all(previous.get(field) == getattr(request, field) for field in ("equipment_id", "site_id", "expense_date")):
        # Amount/remarks edits must not silently adopt today's assignment.
        return {key: previous[key] for key in ("equipment_id", "equipment_name", "equipment_assignment_id", "equipment_site_id", "equipment_attribution_basis") if key in previous}
    equipment = await db.equipment.find_one({"company_id": user["company_id"], "id": request.equipment_id, "status": "active"}, {"_id": 0})
    if not equipment:
        raise HTTPException(404, "Active company equipment not found")
    assignment = await db.equipment_assignments.find_one({"company_id": user["company_id"], "equipment_id": request.equipment_id,
        "effective_date": {"$lte": request.expense_date}}, {"_id": 0}, sort=[("effective_date", -1), ("created_at", -1)])
    # Cost responsibility and equipment location need not be identical (Office
    # overhead, transport, repairs). Preserve the user's authorized charge site;
    # never invent historic location or move old costs when a machine moves.
    assert_site_access(user, request.site_id)
    if assignment and assignment.get("site_id"):
        assert_site_access(user, assignment["site_id"])
    return {"equipment_id": equipment["id"], "equipment_name": equipment["name"],
            "equipment_assignment_id": assignment["id"] if assignment else None,
            "equipment_site_id": assignment.get("site_id") if assignment else None,
            "equipment_attribution_basis": "recorded_assignment" if assignment and assignment.get("site_id") == request.site_id else "declared_charge_site"}