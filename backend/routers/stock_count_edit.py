"""Edit of a stock count (owner 2026-12: "Har ek mein Edit button jodo"; a Rejected entry is fixed by Edit): a recount of the same site
(date, physical quantities, remarks). System quantities and variances are taken again; the count goes back to pending approval and
Checking. An approved count whose adjustments still count is not edited (its stock is posted: make a new count)."""
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from deps import create_audit_log, db, require_permission
from routers.stock_count import StockCountItemRequest, count_lines

router = APIRouter(prefix="/api/stock-count", tags=["Stock Count"])
UNCHECK = {"checked_by": "", "checked_at": "", "checker_comment": "", "first_opened_at": "", "opened_by": "", "page_session_id": "",
           "open_count": "", "flagged_by": "", "flagged_at": "", "flag_reason": "", "flag_kind": "", "flagged_by_name": ""}
DECISION = {"approved_by": "", "approved_at": "", "approve_remarks": "", "moved_since_count": "", "rejected_by": "", "rejected_at": "",
            "reject_remarks": "", "adjustments_withdrawn": ""}


class EditStockCountRequest(BaseModel):
    count_date: str
    items: List[StockCountItemRequest]
    remarks: Optional[str] = None
    correction_reason: str = Field(default="", max_length=500)


@router.put("/sessions/{session_id}")
async def edit_stock_count(session_id: str, request: EditStockCountRequest, user: dict = Depends(require_permission("bill_create"))):
    from ledger_periods import validate_period
    from material_movements import valid_site
    cid = user["company_id"]
    before = await db.stock_counts.find_one({"id": session_id, "company_id": cid}, {"_id": 0})
    if not before:
        raise HTTPException(404, "Stock count session not found")
    await valid_site(user, before["site_id"])
    rejected = before.get("checked_status") == "rejected"
    if before["status"] == "processing" or (before["status"] == "approved" and not (rejected and before.get("adjustments_withdrawn"))
                                            and not (rejected and not before.get("items_with_variance"))):
        raise HTTPException(409, "Approved stock count ka stock lag chuka hai; ise Edit nahi kar sakte. Nayi ginti bhariye.")
    reason = request.correction_reason.strip()
    if before.get("checked_status") == "checked" and len(reason) < 3:
        raise HTTPException(400, "A correction reason is required for a checked entry")
    validate_period(None, request.count_date)
    items, total = await count_lines(user, before["site_id"], request.items)
    now = datetime.now(timezone.utc).isoformat()
    update = {"count_date": request.count_date, "items": items, "total_items": len(items),
              "items_with_variance": len([i for i in items if i["variance_qty"] != 0]), "total_variance_value": total,
              "remarks": request.remarks, "status": "pending", "checked_status": "unchecked", "correction_reason": reason or None,
              "revision": int(before.get("revision") or 1) + 1, "updated_by": user["id"], "updated_at": now}
    history = {k: before.get(k) for k in ("count_date", "status", "checked_status", "total_variance_value", "items_with_variance")}
    done = await db.stock_counts.update_one({"id": session_id, "company_id": cid, "status": before["status"]},
                                            {"$set": update, "$unset": {**UNCHECK, **DECISION}, "$push": {"recounts": {**history, "at": now, "by": user["id"]}}})
    if not done.modified_count:
        raise HTTPException(409, "Stock count changed meanwhile. Open it again")
    await create_audit_log(cid, "stock_count", session_id, "update", user["id"], user.get("name", ""), before_data=before,
                           after_data={**before, **update})
    return {"message": "Stock count updated. It waits for approval and Checking again.", "session": {**before, **update}}
