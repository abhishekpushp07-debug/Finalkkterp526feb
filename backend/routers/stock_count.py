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
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")

    count_no = await get_next_number(user["company_id"], "stock_count", "SC")

    # Build items with system qty and variance (bulk prefetch)
    _sc_item_ids = [ri.item_id for ri in request.items]
    _sc_stocks = await db.inventory_stock.find(
        {"company_id": user["company_id"], "site_id": request.site_id, "item_id": {"$in": _sc_item_ids}},
        {"_id": 0}
    ).to_list(None)
    _sc_stock_map = {s["item_id"]: s for s in _sc_stocks}

    items = []
    total_variance_value = 0
    for req_item in request.items:
        stock = _sc_stock_map.get(req_item.item_id)
        system_qty = stock.get("quantity", 0) if stock else 0
        avg_rate = stock.get("avg_rate", 0) if stock else 0
        variance_qty = req_item.physical_qty - system_qty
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


@router.post("/sessions/{session_id}/approve")
async def approve_stock_count(session_id: str, request: ApproveStockCountRequest, user: dict = Depends(require_permission("challan_approve"))):
    """Approve or reject a stock count. On approval, auto-creates adjustment transactions."""
    session = await db.stock_counts.find_one({"id": session_id, "company_id": user["company_id"]}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Stock count session not found")
    if session["status"] != "pending":
        raise HTTPException(status_code=400, detail=f"Cannot process session in '{session['status']}' status")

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

    # Approve and create adjustments for items with variance
    variance_items = [i for i in session["items"] if i["variance_qty"] != 0]

    if variance_items:
        increase_items = [i for i in variance_items if i["variance_qty"] > 0]
        decrease_items = [i for i in variance_items if i["variance_qty"] < 0]

        # Create increase adjustment
        if increase_items:
            adj_no = await get_next_number(user["company_id"], "adjustment", "ADJ")
            adj_items = [{"item_id": i["item_id"], "item_name": i["item_name"], "unit": i["unit"], "quantity": i["variance_qty"], "reason": f"Stock count variance ({i['remarks'] or 'physical count'})"} for i in increase_items]
            txn = {
                "id": str(uuid.uuid4()), "company_id": user["company_id"],
                "txn_no": adj_no, "txn_type": "adjustment_plus", "txn_date": session["count_date"],
                "site_id": session["site_id"], "project_id": session.get("project_id"),
                "items": adj_items, "remarks": f"Auto-adjustment from stock count {session['count_no']}",
                "source_stock_count_id": session_id,
                "checked_status": "unchecked", "created_by": user["id"],
                "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()
            }
            await db.stock_transactions.insert_one(txn)
            for i in increase_items:
                await update_stock(user["company_id"], session["site_id"], i["item_id"], i["item_name"], i["unit"], i["variance_qty"])

        # Create decrease adjustment
        if decrease_items:
            adj_no = await get_next_number(user["company_id"], "adjustment", "ADJ")
            adj_items = [{"item_id": i["item_id"], "item_name": i["item_name"], "unit": i["unit"], "quantity": abs(i["variance_qty"]), "reason": f"Stock count variance ({i['remarks'] or 'physical count'})"} for i in decrease_items]
            txn = {
                "id": str(uuid.uuid4()), "company_id": user["company_id"],
                "txn_no": adj_no, "txn_type": "adjustment_minus", "txn_date": session["count_date"],
                "site_id": session["site_id"], "project_id": session.get("project_id"),
                "items": adj_items, "remarks": f"Auto-adjustment from stock count {session['count_no']}",
                "source_stock_count_id": session_id,
                "checked_status": "unchecked", "created_by": user["id"],
                "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()
            }
            await db.stock_transactions.insert_one(txn)
            for i in decrease_items:
                await update_stock(user["company_id"], session["site_id"], i["item_id"], i["item_name"], i["unit"], i["variance_qty"])  # already negative

    await db.stock_counts.update_one({"id": session_id}, {"$set": {
        "status": "approved",
        "approved_by": user["id"],
        "approved_at": datetime.now(timezone.utc).isoformat(),
        "approve_remarks": request.remarks,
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
