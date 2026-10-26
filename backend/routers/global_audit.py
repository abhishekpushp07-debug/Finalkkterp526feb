from datetime import date
from typing import Optional, Any
from fastapi import APIRouter, Depends, Query, HTTPException
from pydantic import BaseModel
from deps import db, get_current_user
from access_control.service import require_super
from global_audit.service import clean
from transaction_queries import site_scope

router = APIRouter(prefix="/api/global-audit", tags=["Global Audit"])


class AuditResponse(BaseModel):
    events: list[dict[str, Any]]
    has_more: bool
    next_cursor: Optional[dict[str, str]]


async def query_events(query, before_time, before_id, limit):
    if bool(before_time) != bool(before_id): raise HTTPException(400, "Both audit cursor fields are required")
    if before_time: query["$or"] = [{"created_at": {"$lt": before_time}}, {"created_at": before_time, "id": {"$lt": before_id}}]
    rows = await db.audit_logs.find(query, {"_id": 0}).sort([("created_at", -1), ("id", -1)]).limit(limit + 1).max_time_ms(10000).to_list(limit + 1)
    more, rows = len(rows) > limit, rows[:limit]
    return {"events": clean(rows), "has_more": more, "next_cursor": {"before_time": rows[-1]["created_at"], "before_id": rows[-1]["id"]} if more else None}


@router.get("", response_model=AuditResponse)
async def history(module: Optional[str] = None, record_id: Optional[str] = None, actor_id: Optional[str] = None,
                  from_date: Optional[date] = None, to_date: Optional[date] = None, before_time: Optional[str] = None,
                  before_id: Optional[str] = None, limit: int = Query(25, ge=1, le=100), user=Depends(get_current_user)):
    require_super(user)
    q = {"company_id": user["company_id"], "audit_version": 2}
    if module: q["module_name"] = module
    if record_id: q["record_id"] = record_id
    if actor_id: q["user_id"] = actor_id
    if from_date and to_date and from_date > to_date: raise HTTPException(400, "Invalid date range")
    if from_date: q["created_at"] = {"$gte": from_date.isoformat()}
    if to_date: q.setdefault("created_at", {})["$lte"] = to_date.isoformat() + "T23:59:59.999999+00:00"
    return await query_events(q, before_time, before_id, limit)


@router.get("/record", response_model=AuditResponse)
async def record_history(module: str, record_id: str, before_time: Optional[str] = None, before_id: Optional[str] = None,
                         limit: int = Query(25, ge=1, le=100), user=Depends(get_current_user)):
    if not user.get("is_super_admin") and "audit.history.view" not in user.get("permission_keys", []): raise HTTPException(403, "Record history permission required")
    q = {"company_id": user["company_id"], "audit_version": 2, "module_name": module, "record_id": record_id}
    if not user.get("is_super_admin"):
        from access_control.catalog import resource_for
        base = {"loans_v2": "loans-v2", "govt_receipts": "govt-receipts", "bank_accounts": "bank-accounts"}.get(module, module.replace("_", "-"))
        mod, feature = resource_for(f"/api/{base}")
        if f"{mod}.{feature}.view" not in user.get("permission_keys", []): raise HTTPException(403, "Source view permission required")
        # Company masters have no site_id; require their own view grant instead.
        # Operational/financial records still require the user's allowed sites.
        if mod != "masters": q.update(site_scope(user))
    return await query_events(q, before_time, before_id, limit)