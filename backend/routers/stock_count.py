"""Physical Stock Counting / Inventory Reconciliation router"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timezone
import uuid

from deps import db, get_current_user, require_permission, serialize_doc, get_next_number, create_audit_log, update_stock

router = APIRouter(prefix="/api/stock-count", tags=["Stock Count"])

# ── Request Models ──

class StockCountItemRequest(BaseModel):
    item_id: str
    item_name: str
    unit: str
    physical_qty: float
    remarks: Optional[str] = None

class CreateStockCountRequest(BaseModel):
    site_id: str
    count_date: str
    items: List[StockCountItemRequest]
    remarks: Optional[str] = None

class ApproveStockCountRequest(BaseModel):
    approve: bool = True
    remarks: Optional[str] = None
    accept_moved: bool = False   # A21: approver saw that stock moved after the count and still wants the counted difference


def stock_of(rows, item_id, unit):
    """The site stock row a counted line belongs to (same rule as when the count was made)."""
    unit = (unit or "").strip().lower()
    same = [r for r in rows if r["item_id"] == item_id]
    return next((r for r in same if r["unit"].strip().lower() == unit), same[0] if len(same) == 1 and not unit else None)


async def moved_since_count(user, session):
    """A21: lines whose system quantity changed between the count and its approval (stock came or went in between)."""
    rows = await db.inventory_stock.find({"company_id": user["company_id"], "site_id": session["site_id"],
                                          "item_id": {"$in": [i["item_id"] for i in session["items"]]}, "wp_stage_id": None},
                                         {"_id": 0, "item_id": 1, "unit": 1, "quantity": 1}).to_list(None)
    moved = []
    for i in session["items"]:
        now = (stock_of(rows, i["item_id"], i.get("unit")) or {}).get("quantity", 0) or 0
        if round(now - (i.get("system_qty") or 0), 4):
            moved.append({"item_name": i["item_name"], "unit": i.get("unit"), "at_count": i.get("system_qty") or 0, "now": now,
                          "physical_qty": i["physical_qty"], "variance_qty": i["variance_qty"]})
    return moved

# ── Endpoints ──

@router.get("/sessions")
async def list_stock_counts(site_id: Optional[str] = None, status: Optional[str] = None, user: dict = Depends(get_current_user)):
    """List all stock count sessions"""
    query = {"company_id": user["company_id"]}
    if site_id: query["site_id"] = site_id
    if status: query["status"] = status
    sessions = await db.stock_counts.find(query, {"_id": 0}).sort("created_at", -1).to_list(500)
    _sids = {s.get("site_id") for s in sessions if s.get("site_id")}
    _sm = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": list(_sids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if _sids else {}
    for s in sessions:
        s["site_name"] = _sm.get(s.get("site_id"))
    return {"sessions": sessions, "total": len(sessions)}


@router.get("/sessions/{session_id}")
async def get_stock_count(session_id: str, user: dict = Depends(get_current_user)):
    """Get stock count session details"""
    session = await db.stock_counts.find_one({"id": session_id, "company_id": user["company_id"]}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Stock count session not found")
    site = await db.sites.find_one({"id": session["site_id"]}, {"_id": 0})
    session["site_name"] = site["name"] if site else None
    return {"session": session}


@router.post("/sessions")
async def create_stock_count(request: CreateStockCountRequest, user: dict = Depends(require_permission("bill_create"))):
    """Create a new physical stock count session.
    Automatically fetches system quantities and computes variances."""
    from material_movements import valid_site
    from ledger_periods import validate_period
    site = await valid_site(user, request.site_id)
    validate_period(None, request.count_date)
    items, total_variance_value = await count_lines(user, request.site_id, request.items)
    count_no = await get_next_number(user["company_id"], "stock_count", "SC")

    session = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "count_no": count_no,
        "count_date": request.count_date,
        "site_id": request.site_id,
        "project_id": site.get("project_id"),
        "items": items,
        "total_items": len(items),
        "items_with_variance": len([i for i in items if i["variance_qty"] != 0]),
        "total_variance_value": total_variance_value,
        "status": "pending",  # pending -> approved -> adjusted | rejected
        "remarks": request.remarks,
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.stock_counts.insert_one(session)
    await create_audit_log(user["company_id"], "stock_count", session["id"], "create",
                           user["id"], user["name"], after_data={"count_no": count_no, "items": len(items)})
    return {"message": "Stock count session created", "session": serialize_doc(session)}


async def count_lines(user, site_id, req_items):
    """Counted lines with the site's system quantity, variance and value now (create and Edit / recount)."""
    if not req_items or len({(i.item_id, i.unit.strip().lower()) for i in req_items}) != len(req_items):
        raise HTTPException(400, "Count each material once")
    if any(not (i.physical_qty >= 0) or round(i.physical_qty, 4) != i.physical_qty for i in req_items):
        raise HTTPException(400, "Physical quantity must be zero or more with at most 4 decimal places")
    _sc_item_ids = [ri.item_id for ri in req_items]
    _sc_stocks = await db.inventory_stock.find(
        {"company_id": user["company_id"], "site_id": site_id, "item_id": {"$in": _sc_item_ids}, "wp_stage_id": None},
        {"_id": 0}
    ).to_list(None)
    _sc_stock_map = {(s["item_id"], s["unit"].strip().lower()): s for s in _sc_stocks}
    _sc_only = {}
    for s in _sc_stocks:
        _sc_only.setdefault(s["item_id"], []).append(s)

    items = []
    total_variance_value = 0
    for req_item in req_items:
        stock = _sc_stock_map.get((req_item.item_id, req_item.unit.strip().lower()))
        if not stock and len(_sc_only.get(req_item.item_id, [])) == 1 and not req_item.unit.strip():
            stock = _sc_only[req_item.item_id][0]
        system_qty = stock.get("quantity", 0) if stock else 0
        avg_rate = stock.get("avg_rate", 0) if stock else 0
        variance_qty = round(req_item.physical_qty - system_qty, 4)
        variance_value = variance_qty * avg_rate

        items.append({
            "item_id": req_item.item_id,
            "item_name": req_item.item_name,
            "unit": req_item.unit,
            "system_qty": system_qty,
            "physical_qty": req_item.physical_qty,
            "variance_qty": variance_qty,
            "avg_rate": avg_rate,
            "variance_value": variance_value,
            "remarks": req_item.remarks
        })
        total_variance_value += variance_value
    return items, total_variance_value


@router.post("/sessions/{session_id}/approve")
async def approve_stock_count(session_id: str, request: ApproveStockCountRequest, user: dict = Depends(require_permission("challan_approve"))):
    """Approve or reject a stock count. On approval, auto-creates adjustment transactions."""
    session = await db.stock_counts.find_one({"id": session_id, "company_id": user["company_id"]}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Stock count session not found")
    if session["status"] != "pending":
        raise HTTPException(status_code=400, detail=f"Cannot process session in '{session['status']}' status")
    from stock_count_rejects import refuse_approve
    if request.approve:
        refuse_approve(session)   # a Rejected count is fixed by Edit; closing it by an approval-Reject stays open
    from material_movements import valid_site, carrying_lines, move_lines, record_movement
    from supplier_settlement import money
    await valid_site(user, session["site_id"])
    claimed = await db.stock_counts.update_one({"id": session_id, "company_id": user["company_id"], "status": "pending"},
                                               {"$set": {"status": "processing"}})
    if not claimed.modified_count:
        raise HTTPException(status_code=400, detail="Stock count is already being processed")

    if not request.approve:
        # Reject
        await db.stock_counts.update_one({"id": session_id}, {"$set": {
            "status": "rejected",
            "rejected_by": user["id"],
            "rejected_at": datetime.now(timezone.utc).isoformat(),
            "reject_remarks": request.remarks,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }})
        return {"message": "Stock count rejected"}

    moved = await moved_since_count(user, session)
    if moved and not request.accept_moved:
        await db.stock_counts.update_one({"id": session_id, "status": "processing"}, {"$set": {"status": "pending"}})
        names = ", ".join(f"{m['item_name']} ({m['at_count']:g} -> {m['now']:g})" for m in moved[:5])
        raise HTTPException(409, {"code": "STOCK_MOVED_SINCE_COUNT", "items": moved,
                                  "message": f"Count ke baad stock badla: {names}. Dobara ginti karein, ya ginti ke waqt ka farq hi lagayein."})
    # Approve: post each variance as a valued, dated stock adjustment (carrying value out, average rate in).
    variance_items = [i for i in session["items"] if i["variance_qty"] != 0]
    note = f"Stock count {session['count_no']}"
    decrease = [{"item_id": i["item_id"], "item_name": i["item_name"], "unit": i["unit"], "quantity": round(-i["variance_qty"], 4),
                 "reason": i.get("remarks") or "physical count"} for i in variance_items if i["variance_qty"] < 0]
    increase = []
    for i in (i for i in variance_items if i["variance_qty"] > 0):
        rows = await db.inventory_stock.find({"company_id": user["company_id"], "site_id": session["site_id"],
            "item_id": i["item_id"], "wp_stage_id": None}, {"_id": 0}).to_list(50)
        stock = next((r for r in rows if r["unit"].strip().lower() == (i.get("unit") or "").strip().lower()), rows[0] if len(rows) == 1 else {})
        rate = stock["value"] / stock["quantity"] if stock.get("quantity", 0) > 0 else stock.get("avg_rate", 0) or 0
        increase.append({"item_id": i["item_id"], "item_name": stock.get("item_name") or i["item_name"], "unit": stock.get("unit") or i["unit"],
                         "quantity": i["variance_qty"], "rate": rate, "amount": money(i["variance_qty"] * rate), "wp_stage_id": None,
                         "reason": i.get("remarks") or "physical count"})
    try:
        lines_out = await carrying_lines(user, session["site_id"], decrease) if decrease else []
    except HTTPException:
        await db.stock_counts.update_one({"id": session_id}, {"$set": {"status": "pending"}})
        raise
    for kind, lines, direction in (("adjustment_minus", lines_out, -1), ("adjustment_plus", increase, 1)):
        if not lines:
            continue
        await move_lines(user, session["site_id"], lines, direction)
        await record_movement(user, session["site_id"], kind, session["count_date"], lines, remarks=f"Auto-adjustment from {note}",
            source_stock_count_id=session_id, project_id=session.get("project_id"),
            valuation_source="stock_count_carrying_value" if direction < 0 else "stock_count_average_rate")

    await db.stock_counts.update_one({"id": session_id}, {"$set": {
        "status": "approved",
        "approved_by": user["id"],
        "approved_at": datetime.now(timezone.utc).isoformat(),
        "approve_remarks": request.remarks,
        "moved_since_count": moved,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }})
    await create_audit_log(user["company_id"], "stock_count", session_id, "approve",
                           user["id"], user["name"], after_data={"variance_items": len(variance_items)})
    return {"message": f"Stock count approved. {len(variance_items)} items adjusted.", "adjustments": len(variance_items)}


@router.get("/site-stock/{site_id}")
async def get_site_stock_for_count(site_id: str, user: dict = Depends(get_current_user)):
    """Helper: get all stock items at a site for creating a count session"""
    stocks = await db.inventory_stock.find(
        {"company_id": user["company_id"], "site_id": site_id}, {"_id": 0}
    ).to_list(None)
    return {"items": [{"item_id": s["item_id"], "item_name": s["item_name"], "unit": s["unit"], "system_qty": s.get("quantity", 0), "avg_rate": s.get("avg_rate", 0)} for s in stocks]}
