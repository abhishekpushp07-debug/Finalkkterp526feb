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
from site_status import money_counted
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
        # Owner rule: an inactive site takes entries like an active one; only new photos are blocked.
        if money_counted():
            return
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
    # One door only: routers/site_inactive.py checks every number before and after the change.
    raise HTTPException(status_code=410, detail="A site is made inactive or active again only by the owner, from the Inactive Sites screen.")
