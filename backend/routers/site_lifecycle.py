"""
Site Lifecycle V1 — Guard helper + status transition endpoint.
Flag: FF_SITE_LIFECYCLE_V1 (default OFF).
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone

from deps import db
from feature_flags import flag_enabled
from deps import get_current_user, require_permission, create_audit_log

router = APIRouter(prefix="/api/sites", tags=["site_lifecycle"])


# ── Guard (ZERO extra queries — uses already-fetched site doc) ────────
def guard_site_active(site: dict):
    """
    Call AFTER you already fetched the site doc.
    If FF_SITE_LIFECYCLE_V1 is OFF → no-op.
    If site.status is 'inactive' or 'archived' → raise 409.
    """
    if not flag_enabled("FF_SITE_LIFECYCLE_V1"):
        return
    status = site.get("status", "active")
    if status == "inactive":
        raise HTTPException(
            status_code=409,
            detail={
                "code": "SITE_INACTIVE",
                "message": f"Site '{site.get('name', '')}' is inactive. New transactions are blocked.",
                "site_id": site.get("id"),
                "site_status": "inactive",
            },
        )
    if status == "archived":
        raise HTTPException(
            status_code=409,
            detail={
                "code": "SITE_ARCHIVED",
                "message": f"Site '{site.get('name', '')}' is archived (read-only). No writes allowed.",
                "site_id": site.get("id"),
                "site_status": "archived",
            },
        )


# ── Status transition endpoint ────────────────────────────────────────
_VALID_TRANSITIONS = {
    "active":   ["inactive"],
    "inactive": ["active", "archived"],
    "archived": ["inactive"],
}


class StatusChangeRequest(BaseModel):
    new_status: str
    reason: Optional[str] = None


@router.put("/{site_id}/lifecycle")
async def change_site_status(
    site_id: str,
    request: StatusChangeRequest,
    user: dict = Depends(require_permission("master_site")),
):
    if not flag_enabled("FF_SITE_LIFECYCLE_V1"):
        raise HTTPException(status_code=400, detail="FF_SITE_LIFECYCLE_V1 is DISABLED")

    site = await db.sites.find_one(
        {"id": site_id, "company_id": user["company_id"]}, {"_id": 0}
    )
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")

    current = site.get("status", "active")
    target = request.new_status

    if target not in ("active", "inactive", "archived"):
        raise HTTPException(status_code=400, detail=f"Invalid status: {target}")

    allowed = _VALID_TRANSITIONS.get(current, [])
    if target not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot transition from '{current}' to '{target}'. Allowed: {allowed}",
        )

    # OFFICE invariant: cannot deactivate/archive the office site
    if site.get("is_office") and target != "active":
        raise HTTPException(
            status_code=400,
            detail="Cannot deactivate or archive the Office site.",
        )

    now = datetime.now(timezone.utc).isoformat()
    update = {
        "status": target,
        "status_reason": request.reason or "",
        "updated_by": user["id"],
        "updated_at": now,
    }
    if target == "inactive":
        update["inactivated_at"] = now
    elif target == "archived":
        update["archived_at"] = now
    elif target == "active":
        update["inactivated_at"] = None
        update["archived_at"] = None

    before = {**site}
    await db.sites.update_one({"id": site_id}, {"$set": update})
    after = {**site, **update}
    await create_audit_log(
        user["company_id"], "site", site_id, "status_change",
        user["id"], user["name"], before, after,
    )

    return {
        "message": f"Site status changed to '{target}'",
        "site_id": site_id,
        "previous_status": current,
        "new_status": target,
    }
