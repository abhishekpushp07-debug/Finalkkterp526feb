"""Inventory Management router: Dashboard, Stock, GRN, Consumption, Transfer, Adjustment, Reports"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from datetime import datetime, timezone
import uuid

from deps import db, get_current_user, require_permission, serialize_doc, get_next_number, create_audit_log, update_stock
from routers.site_lifecycle import guard_site_active
from transaction_queries import site_scope
from inventory_reconciliation import ReceiptReconcileRequest, reconcile_receipts
from consumption_service import ConsumptionReturnRequest, consume, return_consumption
from material_movements import valid_site
from ledger_periods import validate_period
import math
from rejected_rule import counted, counting

from stock_entry_edit import StockEntryEdit, blocked, edit_stock_entry
router = APIRouter(prefix="/api", tags=["Inventory"])


@router.post("/inventory/reconcile-receipts")
async def reconcile_receipt_stock(request: ReceiptReconcileRequest, user: dict = Depends(get_current_user)):
    return await reconcile_receipts(request, user)

# ── Request Models ──

class GRNRequest(BaseModel):
    grn_date: str
    site_id: str
    party_id: Optional[str] = None
    source_challan_id: Optional[str] = None
    items: List[dict]
    vehicle_no: Optional[str] = None
    remarks: Optional[str] = None

class ConsumptionRequest(BaseModel):
    consumption_date: str
    site_id: str
    items: List[dict]
    issued_to: Optional[str] = None
    work_description: Optional[str] = None
    remarks: Optional[str] = None
    usage_type: Literal["material", "vehicle_fuel"] = "material"
    vehicle_id: Optional[str] = None
    reference: Optional[str] = Field(None, max_length=150)
    meter_reading: Optional[float] = Field(None, ge=0, allow_inf_nan=False)
    meter_unit: Literal["km", "hours"] = "km"

class TransferRequest(BaseModel):
    transfer_date: str
    from_site_id: str
    to_site_id: str
    items: List[dict]
    remarks: Optional[str] = None

class AdjustmentRequest(BaseModel):
    adjustment_date: str
    site_id: str
    adjustment_type: str
    items: List[dict]
    remarks: Optional[str] = None

# ── Inventory Dashboard ──

@router.get("/inventory/dashboard")
async def inventory_dashboard(site_id: Optional[str] = None, user: dict = Depends(require_permission("challan_view"))):
    from inventory_overview import inventory_overview
    return await inventory_overview(user, site_id)


async def _retired_inventory_dashboard(site_id, user):
    query = {"company_id": user["company_id"], **site_scope(user, site_id)}
    stocks = await db.inventory_stock.find(query, {"_id": 0}).to_list(None)
    _all_sids = list({s.get("site_id") for s in stocks if s.get("site_id")})
    _site_map = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": _all_sids}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if _all_sids else {}
    site_summary = {}
    for s in stocks:
        sid = s["site_id"]
        if sid not in site_summary:
            site_summary[sid] = {"site_id": sid, "site_name": _site_map.get(sid, "?"), "item_count": 0, "total_value": 0, "low_stock_count": 0}
        site_summary[sid]["item_count"] += 1
        site_summary[sid]["total_value"] += s.get("value", 0)
        if s.get("quantity", 0) <= s.get("reorder_level", 0) and s.get("reorder_level", 0) > 0:
            site_summary[sid]["low_stock_count"] += 1
    total_items = len(set(s["item_id"] for s in stocks))
    total_value = sum(s.get("value", 0) for s in stocks)
    total_qty = sum(s.get("quantity", 0) for s in stocks)
    recent_txns = await db.stock_transactions.find({"company_id": user["company_id"]}, {"_id": 0}).sort("created_at", -1).limit(10).to_list(10)
    _rt_sids = {t.get("site_id") for t in recent_txns if t.get("site_id")}
    _rt_sm = {s["id"]: s for s in await db.sites.find({"id": {"$in": list(_rt_sids)}}, {"_id": 0}).to_list(500)} if _rt_sids else {}
    for t in recent_txns:
        site_obj = _rt_sm.get(t.get("site_id"))
        t["site_name"] = site_obj["name"] if site_obj else None
    return {"sites": list(site_summary.values()), "total_items": total_items, "total_value": total_value, "total_qty": total_qty, "recent_transactions": recent_txns}


@router.get("/inventory/items-company")
async def items_company(search: Optional[str] = None, site_ids: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Company-level item master. If site_ids provided, returns only items that have stock in those sites."""
    company_id = user["company_id"]

    # If site filter is active, find item_ids present in those sites first
    allowed_item_ids = None
    scoped = site_scope(user, site_ids)
    if scoped:
        ids = scoped.get("site_id", {}).get("$in", [])
        if ids:
            # Get distinct item_ids from inventory_stock for these sites
            stock_records = await db.inventory_stock.find(
                {"company_id": company_id, "site_id": {"$in": ids}},
                {"_id": 0, "item_id": 1}
            ).limit(10001).to_list(10001)
            if len(stock_records) > 10000:
                raise HTTPException(413, "Narrow the site/item selection")
            allowed_item_ids = list({r["item_id"] for r in stock_records if r.get("item_id")})

    query: dict = {"company_id": company_id}
    if search:
        import re
        query["name"] = {"$regex": re.escape(search[:100]), "$options": "i"}
    if allowed_item_ids is not None:
        query["id"] = {"$in": allowed_item_ids}

    items = await db.items.find(query, {"_id": 0, "id": 1, "name": 1, "unit": 1}).sort("name", 1).limit(501).to_list(501)
    if len(items) > 500:
        raise HTTPException(413, "Search by item name to narrow the selection")
    return {"items": [{"item_id": i["id"], "item_name": i["name"], "unit": i.get("unit", "")} for i in items], "total": len(items)}
async def items_with_stock(site_id: Optional[str] = None, search: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Get items that have stock > 0. For stock ledger item dropdown."""
    query = {"company_id": user["company_id"], "quantity": {"$gt": 0}}
    if site_id:
        ids = [s.strip() for s in site_id.split(",") if s.strip()]
        query["site_id"] = {"$in": ids} if len(ids) > 1 else ids[0]
    stocks = await db.inventory_stock.find(query, {"_id": 0}).to_list(None)
    # Aggregate by item
    items_map = {}
    for s in stocks:
        key = (s.get("item_id") or s.get("item_name", ""), s.get("unit", "nos"))
        if key not in items_map:
            items_map[key] = {"item_id": s.get("item_id", ""), "item_name": s.get("item_name", ""), "unit": s.get("unit", "nos"), "total_qty": 0}
        items_map[key]["total_qty"] += s.get("quantity", 0)
    result = sorted(items_map.values(), key=lambda x: x["item_name"])
    if search:
        result = [r for r in result if search.lower() in r["item_name"].lower()]
    return {"items": result, "total": len(result)}


@router.get("/inventory/stock")
async def get_inventory_stock(site_id: Optional[str] = None, item_id: Optional[str] = None, category: Optional[str] = None, low_stock_only: bool = False, user: dict = Depends(require_permission("challan_view"))):
    query = {"company_id": user["company_id"], **site_scope(user, site_id)}
    if item_id: query["item_id"] = item_id
    stocks = await db.inventory_stock.find(query, {"_id": 0}).limit(2001).to_list(2001)
    if len(stocks) > 2000:
        raise HTTPException(413, "Select an item/site to narrow more than2000 stock positions")
    _st_sids = {s.get("site_id") for s in stocks if s.get("site_id")}
    _st_sm = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": list(_st_sids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if _st_sids else {}
    for s in stocks:
        s["site_name"] = _st_sm.get(s.get("site_id"))
    if low_stock_only:
        stocks = [s for s in stocks if s.get("quantity", 0) <= s.get("reorder_level", 0) and s.get("reorder_level", 0) > 0]
    return {"stocks": stocks, "total": len(stocks)}

@router.get("/inventory/stock-ledger-multi")
async def get_stock_ledger_multi(
    item_ids: Optional[str] = None,       # comma-separated item IDs; None = all items
    site_id: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    txn_type: Optional[str] = None,
    user: dict = Depends(require_permission("challan_view"))
):
    """Multi-item stock ledger — supports All / Single / Multiple item IDs."""
    cid = user["company_id"]
    validate_period(from_date, to_date)

    # Resolve item IDs and their names
    if item_ids and item_ids.strip().lower() not in ("", "all"):
        ids_list = [i.strip() for i in item_ids.split(",") if i.strip()]
        items_docs = await db.items.find({"id": {"$in": ids_list}, "company_id": cid}, {"_id": 0}).to_list(500)
    else:
        items_docs = await db.items.find({"company_id": cid}, {"_id": 0}).to_list(500)
        ids_list = [i["id"] for i in items_docs]

    id_to_item   = {i["id"]: i for i in items_docs}
    id_to_name   = {i["id"]: i.get("name", "") for i in items_docs}
    all_names    = list(id_to_name.values())

    # Build ledger query
    query: dict = {
        "company_id": cid,
        "$or": [{"items.item_id": {"$in": ids_list}},
                {"items": {"$elemMatch": {"item_id": {"$in": ["", None]}, "item_name": {"$in": all_names}}}}],
        **site_scope(user, site_id),
    }
    base_query = dict(query)
    if from_date: query["txn_date"] = {"$gte": from_date}
    if to_date:   query.setdefault("txn_date", {})["$lte"] = to_date

    txns = await db.stock_transactions.find(counting(query), {"_id": 0}).sort([("txn_date", 1), ("id", 1)]).limit(20001).to_list(20001)
    if len(txns) > 20000:
        raise HTTPException(413, "Stock ledger exceeds 20,000 transactions. Select a narrower date/item range.")

    # Bulk-fetch site names
    site_ids_seen = {t.get("site_id") for t in txns if t.get("site_id")}
    site_map = {s["id"]: s["name"] for s in
                await db.sites.find({"id": {"$in": list(site_ids_seen)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)
                } if site_ids_seen else {}

    IN_TYPES  = {"grn_receive", "transfer_in", "adjustment_plus", "opening_stock", "return_in", "bill_receive"}
    OUT_TYPES = {"consumption", "transfer_out", "adjustment_minus", "return_out", "issue"}

    # Build per-item running balances
    running: dict = {}   # (item_id, stock unit) -> running qty; one material may be stocked in kg and in pieces
    unit_names: dict = {}
    if from_date:
        prior_rows = await db.stock_transactions.aggregate(counted([
            {"$match": {**base_query, "txn_date": {"$lt": from_date}}}, {"$unwind": "$items"},
            {"$match": {"$or": [{"items.item_id": {"$in": ids_list}},
                {"items.item_id": {"$in": [None, ""]}, "items.item_name": {"$in": all_names}}]}},
            {"$group": {"_id": {"id": "$items.item_id", "name": "$items.item_name", "unit": "$items.unit"}, "quantity": {"$sum": {
                "$cond": [{"$in": ["$txn_type", list(IN_TYPES)]}, {"$abs": "$items.quantity"},
                    {"$cond": [{"$in": ["$txn_type", list(OUT_TYPES)]}, {"$multiply": [-1, {"$abs": "$items.quantity"}]}, 0]}]}}}},
        ]), maxTimeMS=10000).to_list(1000)
        for row in prior_rows:
            identity = row["_id"].get("id")
            if not identity:
                identity = next((i for i in ids_list if id_to_name.get(i) == row["_id"].get("name")), None)
            if identity in ids_list:
                ukey = (identity, (row["_id"].get("unit") or "").strip().lower())
                running[ukey] = running.get(ukey, 0) + row["quantity"]
                unit_names.setdefault(ukey, row["_id"].get("unit") or "")
    opening_balances = dict(running)
    entries = []

    for t in txns:
        for line in t.get("items", []):
            lid  = line.get("item_id", "")
            lnm  = line.get("item_name", "")
            # Match by id or name
            matched_id = lid if lid in ids_list else None
            if not matched_id and not lid:
                matched_id = next((i for i in ids_list if id_to_name.get(i) == lnm), None)
            if not matched_id:
                continue
            qty    = abs(line.get("quantity", 0))
            is_in  = t["txn_type"] in IN_TYPES
            is_out = t["txn_type"] in OUT_TYPES
            inbound  = qty if is_in  else 0
            outbound = qty if is_out else 0
            ukey = (matched_id, (line.get("unit") or "").strip().lower())
            unit_names.setdefault(ukey, line.get("unit") or "")
            running[ukey] = running.get(ukey, 0) + inbound - outbound
            if txn_type and t["txn_type"] != txn_type:
                continue
            entries.append({
                "id": t["id"],
                "item_id":   matched_id,
                "item_name": id_to_name.get(matched_id, lnm),
                "item_unit": line.get("unit") or id_to_item.get(matched_id, {}).get("unit") or "nos",
                "date":      t["txn_date"],
                "txn_type":  t["txn_type"],
                "txn_no":    t.get("txn_no", ""),
                "site_id":   t.get("site_id", ""),
                "site_name": site_map.get(t.get("site_id", ""), ""),
                "description": t.get("remarks", ""),
                "qty_in":    round(inbound, 3),
                "qty_out":   round(outbound, 3),
                "running_balance": round(running[ukey], 3),
                "rate":      line.get("rate", 0),
                "amount":    line.get("amount", round(qty * line.get("rate", 0), 2)),
                "source_challan_id": t.get("source_challan_id"), "source_bill_id": t.get("source_bill_id"),
                "source_consumption_id": t.get("source_consumption_id"), "transfer_id": t.get("transfer_id"),
                "checked_status": t.get("checked_status", "unchecked"),
            })

    # Stock summary per item
    stock_agg = await db.inventory_stock.aggregate([
        {"$match": {"company_id": cid, "item_id": {"$in": ids_list}, **site_scope(user, site_id)}},
        {"$group": {"_id": {"item": {"$ifNull": ["$item_id", "$item_name"]}, "unit": "$unit"}, "total_qty": {"$sum": "$quantity"}}}
    ]).to_list(2000)
    stock_map = {(s["_id"]["item"], (s["_id"].get("unit") or "").strip().lower()): s for s in stock_agg}
    for s in stock_agg:
        unit_names.setdefault((s["_id"]["item"], (s["_id"].get("unit") or "").strip().lower()), s["_id"].get("unit") or "")

    items_summary = [
        {
            "item_id":    iid,
            "item_name":  id_to_name.get(iid, iid),
            "unit":       unit_names.get(ukey) or id_to_item.get(iid, {}).get("unit") or "nos",
            "total_stock": round(stock_map.get(ukey, {}).get("total_qty", 0), 3),
            "opening_quantity": round(opening_balances.get(ukey, 0), 4),
            "closing_quantity": round(running.get(ukey, 0), 4),
        }
        for iid in ids_list
        for ukey in (sorted(k for k in unit_names if k[0] == iid) or [(iid, "")])
    ]

    return {
        "items_summary": items_summary,
        "ledger":        entries,
        "total_entries": len(entries),
        "items_count":   len(ids_list),
    }



@router.get("/inventory/stock-ledger/{item_id}")
async def get_stock_ledger(item_id: str, site_id: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, txn_type: Optional[str] = None, unit: Optional[str] = None, limit: int = Query(200, ge=1, le=200), cursor_date: Optional[str] = None, cursor_id: Optional[str] = None, user: dict = Depends(require_permission("challan_view"))):
    from stock_periods import stock_ledger
    return await stock_ledger(item_id, site_id, from_date, to_date, txn_type, user, limit, cursor_date, cursor_id, unit)


async def _retired_zero_opening_ledger(item_id, site_id, from_date, to_date, txn_type, user):
    # Find item to get name for matching
    item = await db.items.find_one({"id": item_id, "company_id": user["company_id"]}, {"_id": 0})
    item_name = item["name"] if item else ""
    
    # Search by BOTH item_id and item_name (some transactions use name only)
    query = {"company_id": user["company_id"], "$or": [{"items.item_id": item_id}, {"items.item_name": item_name}]}
    if site_id:
        ids = [s.strip() for s in site_id.split(",") if s.strip()]
        query["site_id"] = {"$in": ids} if len(ids) > 1 else ids[0]
    if from_date: query["txn_date"] = {"$gte": from_date}
    if to_date: query.setdefault("txn_date", {})["$lte"] = to_date
    if txn_type: query["txn_type"] = txn_type
    txns = await db.stock_transactions.find(counting(query), {"_id": 0}).sort("txn_date", 1).to_list(None)
    _txn_sids = {t.get("site_id") for t in txns if t.get("site_id")}
    _txn_sm = {s["id"]: s for s in await db.sites.find({"id": {"$in": list(_txn_sids)}}, {"_id": 0}).to_list(500)} if _txn_sids else {}
    
    # Get total stock across all sites
    stock_records = await db.inventory_stock.find({"company_id": user["company_id"], "$or": [{"item_id": item_id}, {"item_name": item_name}]}, {"_id": 0}).to_list(100)
    total_stock = sum(s.get("quantity", 0) for s in stock_records)
    
    IN_TYPES = {"grn_receive", "transfer_in", "adjustment_plus", "opening_stock", "return_in", "bill_receive"}
    OUT_TYPES = {"consumption", "transfer_out", "adjustment_minus", "return_out", "issue"}
    
    entries = []
    running_qty = 0
    for t in txns:
        site = _txn_sm.get(t.get("site_id"))
        for line in t.get("items", []):
            if line.get("item_id") == item_id or line.get("item_name") == item_name:
                qty = abs(line.get("quantity", 0))
                is_in = t["txn_type"] in IN_TYPES
                is_out = t["txn_type"] in OUT_TYPES
                inbound = qty if is_in else 0
                outbound = qty if is_out else 0
                running_qty += inbound - outbound
                entries.append({
                    "date": t["txn_date"], "txn_type": t["txn_type"], "txn_no": t.get("txn_no", ""),
                    "site_id": t.get("site_id", ""), "site_name": site["name"] if site else "",
                    "description": t.get("remarks", ""),
                    "qty_in": round(inbound, 3), "qty_out": round(outbound, 3),
                    "running_balance": round(running_qty, 3),
                    "rate": line.get("rate", 0),
                    "amount": round(qty * line.get("rate", 0), 2),
                    "checked_status": t.get("checked_status", "unchecked"),
                })
    return {
        "item": {"id": item_id, "name": item_name, "unit": item.get("unit", "nos") if item else "nos", "total_stock": round(total_stock, 3)},
        "ledger": entries, "closing_qty": round(running_qty, 3),
    }

# ── GRN ──

@router.post("/inventory/grn")
async def create_grn(request: GRNRequest, user: dict = Depends(require_permission("challan_create"))):
    await valid_site(user, request.site_id)
    validate_period(None, request.grn_date)
    if not request.items or len(request.items) > 100:
        raise HTTPException(400, "Use1–100 receipt lines")
    for item in request.items:
        quantity, rate = float(item.get("quantity", 0)), float(item.get("rate", 0))
        if not math.isfinite(quantity) or not math.isfinite(rate) or quantity <= 0 or rate < 0:
            raise HTTPException(400, "Receipt quantity/rate is invalid")
        item["amount"] = round(quantity * rate, 2)
        item["quantity"], item["rate"] = quantity, rate
    from item_identity import reject_service_items, assert_party_items
    await reject_service_items(user["company_id"], [item.get("item_id") for item in request.items])
    if not request.source_challan_id:
        await assert_party_items(user["company_id"], request.party_id, [item.get("item_id") for item in request.items])
    if request.source_challan_id:
        source = await db.challans.find_one({"company_id": user["company_id"], "id": request.source_challan_id}, {"_id": 0})
        if not source or source["site_id"] != request.site_id or source.get("party_id") != request.party_id:
            raise HTTPException(400, "Linked receipt site/supplier does not match")
        if source.get("document_type") == "site_to_site":
            raise HTTPException(409, "Receive internal cargo through its transfer journey")
        receipt = await db.stock_transactions.find_one({"company_id": user["company_id"],
            "source_challan_id": source["id"], "txn_type": "grn_receive"}, {"_id": 0})
        if not receipt:
            raise HTTPException(409, "Linked receipt needs reconciliation; do not receive it again")
        def quantities(items):
            return sorted((i.get("item_id") or i.get("item_name"), i.get("wp_stage_id") or "", float(i.get("quantity", 0))) for i in items)
        if quantities(request.items) != quantities(receipt.get("items", [])):
            raise HTTPException(409, "Linked challan was already received with different quantities")
        return {"message": "This challan was already physically received", "grn": receipt, "reused_existing_receipt": True}
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    guard_site_active(site)
    grn_no = await get_next_number(user["company_id"], "grn", "GRN")
    total = sum(i.get("amount", i.get("quantity", 0) * i.get("rate", 0)) for i in request.items)
    from stock_units import unit_table, stock_line
    unit_tbl = await unit_table(user["company_id"])
    request.items = [stock_line(unit_tbl, i) for i in request.items]
    txn = {
        "id": str(uuid.uuid4()), "company_id": user["company_id"],
        "txn_no": grn_no, "txn_type": "grn_receive", "txn_date": request.grn_date,
        "site_id": request.site_id, "project_id": site.get("project_id"),
        "party_id": request.party_id, "source_challan_id": request.source_challan_id,
        "items": request.items, "total_amount": total,
        "vehicle_no": " ".join(str(request.vehicle_no or "").split()).upper() or None, "remarks": request.remarks,
        "checked_status": "unchecked", "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.stock_transactions.insert_one(txn)
    for item in request.items:
        await update_stock(user["company_id"], request.site_id, item.get("item_id", ""), item.get("item_name", ""), item.get("unit", "nos"), item.get("quantity", 0), item.get("rate", 0), item.get("wp_stage_id"))
    await create_audit_log(user["company_id"], "inventory_grn", txn["id"], "create", user["id"], user["name"], after_data={"txn_no": grn_no, "items": len(request.items), "total": total})
    return {"message": "GRN created", "grn": serialize_doc(txn)}

# ── Consumption ──

@router.post("/inventory/consumption")
async def create_consumption(request: ConsumptionRequest, user: dict = Depends(require_permission("challan_create"))):
    return await consume(request, user)


@router.post("/inventory/consumptions/{consumption_id}/return")
async def return_unused_material(consumption_id: str, request: ConsumptionReturnRequest,
                                 user: dict = Depends(require_permission("challan_create"))):
    return await return_consumption(consumption_id, request, user)


@router.get("/inventory/transactions/{transaction_id}")
async def get_stock_transaction(transaction_id: str, user: dict = Depends(require_permission("challan_view"))):
    txn = await db.stock_transactions.find_one({"id": transaction_id, "company_id": user["company_id"]}, {"_id": 0})
    if not txn:
        raise HTTPException(404, "Stock movement not found")
    site_scope(user, txn["site_id"])
    returns = []
    if txn["txn_type"] == "consumption":
        totals = await db.stock_transactions.aggregate([
            {"$match": counting({"company_id": user["company_id"], "source_consumption_id": transaction_id})},
            {"$unwind": "$items"}, {"$group": {"_id": "$items.source_line_index", "quantity": {"$sum": "$items.quantity"}}},
        ]).to_list(100)
        returned = {row["_id"]: row["quantity"] for row in totals}
        for index, line in enumerate(txn["items"]):
            line["returnable_quantity"] = round(line["quantity"] - returned.get(index, 0), 4)
        returns = await db.stock_transactions.find({"company_id": user["company_id"], "source_consumption_id": transaction_id},
            {"_id": 0, "id": 1, "txn_no": 1, "txn_date": 1, "total_amount": 1, "remarks": 1}).sort("txn_date", -1).limit(20).to_list(20)
    return {"transaction": txn, "recent_returns": returns, "edit_blocked": blocked(txn)}

@router.put("/inventory/transactions/{transaction_id}")
async def edit_stock_transaction(transaction_id: str, request: StockEntryEdit, user: dict = Depends(require_permission("challan_edit"))):
    return await edit_stock_entry(transaction_id, request, user)

# ── Transfer ──

@router.post("/inventory/transfer")
async def create_transfer(request: TransferRequest, user: dict = Depends(require_permission("site_transfer_create"))):
    from transfer_models import SiteTransferRequest
    from transfer_service import create_transfer as canonical_create
    return await canonical_create(SiteTransferRequest(transfer_date=request.transfer_date,
        source_site_id=request.from_site_id, destination_site_id=request.to_site_id,
        line_items=request.items, remarks=request.remarks), user)


async def _retired_immediate_transfer(request, user):
    from_site = await db.sites.find_one({"id": request.from_site_id, "company_id": user["company_id"]}, {"_id": 0})
    to_site = await db.sites.find_one({"id": request.to_site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not from_site: raise HTTPException(status_code=404, detail="Source site not found")
    if not to_site: raise HTTPException(status_code=404, detail="Destination site not found")
    guard_site_active(from_site)
    guard_site_active(to_site)
    if request.from_site_id == request.to_site_id: raise HTTPException(status_code=400, detail="Cannot transfer to same site")
    transfer_no = await get_next_number(user["company_id"], "transfer", "TRF")
    transfer = {
        "id": str(uuid.uuid4()), "company_id": user["company_id"],
        "transfer_no": transfer_no, "transfer_date": request.transfer_date,
        "from_site_id": request.from_site_id, "to_site_id": request.to_site_id,
        "from_site_name": from_site["name"], "to_site_name": to_site["name"],
        "items": request.items, "status": "pending", "remarks": request.remarks,
        "checked_status": "unchecked", "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.stock_transfers.insert_one(transfer)
    await create_audit_log(user["company_id"], "stock_transfer", transfer["id"], "create", user["id"], user["name"], after_data={"transfer_no": transfer_no})
    return {"message": "Transfer request created", "transfer": serialize_doc(transfer)}

@router.get("/inventory/transfers")
async def get_transfers(status: Optional[str] = None,
    source_site_id: Optional[str] = None, destination_site_id: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    page: int = Query(1, ge=1, le=200), limit: int = Query(50, ge=1, le=100),
    cursor_date: Optional[str] = None, cursor_id: Optional[str] = None,
    include_total: bool = True, user: dict = Depends(require_permission("site_transfer_view"))):
    from routers.site_transfers import list_transfers
    return await list_transfers(status, source_site_id, destination_site_id,
        date_from, date_to, page, limit, cursor_date, cursor_id, include_total, user)

@router.post("/inventory/transfer/{transfer_id}/approve")
async def approve_transfer(transfer_id: str, user: dict = Depends(require_permission("challan_check"))):
    from transfer_service import approve_transfer as canonical_approve
    return await canonical_approve(transfer_id, user)


async def _retired_immediate_transfer_approval(transfer_id, user):
    transfer = await db.stock_transfers.find_one({"id": transfer_id, "company_id": user["company_id"]}, {"_id": 0})
    if not transfer: raise HTTPException(status_code=404, detail="Transfer not found")
    if transfer["status"] != "pending": raise HTTPException(status_code=400, detail="Transfer already processed")
    out_no = await get_next_number(user["company_id"], "transfer_out", "TRF-OUT")
    out_txn = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "txn_no": out_no, "txn_type": "transfer_out", "txn_date": transfer["transfer_date"], "site_id": transfer["from_site_id"], "transfer_id": transfer_id, "items": transfer["items"], "remarks": f"Transfer to {transfer['to_site_name']}", "checked_status": "unchecked", "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.stock_transactions.insert_one(out_txn)
    in_no = await get_next_number(user["company_id"], "transfer_in", "TRF-IN")
    in_txn = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "txn_no": in_no, "txn_type": "transfer_in", "txn_date": transfer["transfer_date"], "site_id": transfer["to_site_id"], "transfer_id": transfer_id, "items": transfer["items"], "remarks": f"Transfer from {transfer['from_site_name']}", "checked_status": "unchecked", "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.stock_transactions.insert_one(in_txn)
    for item in transfer["items"]:
        await update_stock(user["company_id"], transfer["from_site_id"], item.get("item_id", ""), item.get("item_name", ""), item.get("unit", "nos"), -item.get("quantity", 0))
        await update_stock(user["company_id"], transfer["to_site_id"], item.get("item_id", ""), item.get("item_name", ""), item.get("unit", "nos"), item.get("quantity", 0))
    await db.stock_transfers.update_one({"id": transfer_id}, {"$set": {"status": "completed", "approved_by": user["id"], "approved_at": datetime.now(timezone.utc).isoformat()}})
    await create_audit_log(user["company_id"], "stock_transfer", transfer_id, "approve", user["id"], user["name"])
    return {"message": "Transfer approved and completed"}

# ── Adjustment ──

@router.post("/inventory/adjustment")
async def create_adjustment(request: AdjustmentRequest, user: dict = Depends(require_permission("challan_check"))):
    from material_movements import carrying_lines, move_lines, record_movement, validate_stages
    await valid_site(user, request.site_id)
    validate_period(None, request.adjustment_date)
    await validate_stages(user, request.site_id, request.items)
    if request.adjustment_type not in ("increase", "decrease"):
        raise HTTPException(400, "Invalid stock adjustment direction")
    if len((request.remarks or "").strip()) < 3 or not request.items or len(request.items) > 100:
        raise HTTPException(400, "A reason and1–100 material lines are required")
    if request.adjustment_type == "decrease":
        lines = await carrying_lines(user, request.site_id, request.items)
    else:
        from item_identity import reject_service_items
        await reject_service_items(user["company_id"], [item.get("item_id") for item in request.items])
        lines, seen = [], set()
        for item in request.items:
            quantity, rate = float(item.get("quantity", 0)), float(item.get("rate", 0))
            if not math.isfinite(quantity) or not math.isfinite(rate) or quantity <= 0 or rate < 0:
                raise HTTPException(400, "Adjustment quantity/rate is invalid")
            if not (item.get("unit") or "").strip(): raise HTTPException(400, "Choose the unit of the material being added")
            key = (item.get("item_id"), item.get("wp_stage_id"), item["unit"].strip().lower())
            if key in seen: raise HTTPException(400, "Combine duplicate stock positions")
            seen.add(key)
            master = await db.items.find_one({"id": item.get("item_id"), "company_id": user["company_id"]}, {"_id": 0})
            if not master: raise HTTPException(400, "Material is not in this company")
            lines.append({**item, "item_name": master["name"], "quantity": quantity, "rate": rate, "amount": round(quantity * rate, 2)})
    increasing = request.adjustment_type == "increase"
    await move_lines(user, request.site_id, lines, 1 if increasing else -1)
    txn = await record_movement(user, request.site_id, "adjustment_plus" if increasing else "adjustment_minus",
        request.adjustment_date, lines, remarks=request.remarks, valuation_source="reviewed_stock_adjustment")
    await create_audit_log(user["company_id"], "stock_adjustment", txn["id"], "create", user["id"], user["name"], after_data=txn)
    return {"message": "Stock variance recorded with reason", "adjustment": txn}


async def _retired_unvalidated_adjustment(request, user):
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    guard_site_active(site)
    adj_no = await get_next_number(user["company_id"], "adjustment", "ADJ")
    txn_type = "adjustment_plus" if request.adjustment_type == "increase" else "adjustment_minus"
    txn = {
        "id": str(uuid.uuid4()), "company_id": user["company_id"],
        "txn_no": adj_no, "txn_type": txn_type, "txn_date": request.adjustment_date,
        "site_id": request.site_id, "project_id": site.get("project_id"),
        "items": request.items, "remarks": request.remarks,
        "checked_status": "unchecked", "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.stock_transactions.insert_one(txn)
    multiplier = 1 if request.adjustment_type == "increase" else -1
    for item in request.items:
        await update_stock(user["company_id"], request.site_id, item.get("item_id", ""), item.get("item_name", ""), item.get("unit", "nos"), multiplier * item.get("quantity", 0))
    await create_audit_log(user["company_id"], "stock_adjustment", txn["id"], "create", user["id"], user["name"], after_data={"txn_no": adj_no, "type": request.adjustment_type})
    return {"message": "Adjustment recorded", "adjustment": serialize_doc(txn)}

# ── Transactions List ──

@router.get("/inventory/transactions")
async def get_stock_transactions(site_id: Optional[str] = None, txn_type: Optional[str] = None, checked_status: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, page: int = Query(1, ge=1, le=200), limit: int = Query(50, ge=1, le=100), user: dict = Depends(require_permission("challan_view"))):
    validate_period(from_date, to_date)
    query = {"company_id": user["company_id"], **site_scope(user, site_id)}
    if txn_type: query["txn_type"] = txn_type
    if checked_status: query["checked_status"] = checked_status
    if from_date: query["txn_date"] = {"$gte": from_date}
    if to_date: query.setdefault("txn_date", {})["$lte"] = to_date
    skip = (page - 1) * limit
    total = await db.stock_transactions.count_documents(query)
    txns = await db.stock_transactions.find(query, {"_id": 0}).sort("txn_date", -1).skip(skip).limit(limit).to_list(limit)
    _tx_sids = {t.get("site_id") for t in txns if t.get("site_id")}
    _tx_sm = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": list(_tx_sids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if _tx_sids else {}
    for t in txns:
        t["site_name"] = _tx_sm.get(t.get("site_id"))
    return {"transactions": txns, "total": total, "page": page, "pages": (total + limit - 1) // limit}

# ── Inventory Reports ──

@router.get("/inventory/reports/valuation")
async def inventory_valuation(site_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    query = {"company_id": user["company_id"], **site_scope(user, site_id)}
    stocks = await db.inventory_stock.find(query, {"_id": 0}).limit(2001).to_list(2001)
    if len(stocks) > 2000: raise HTTPException(413, "Narrow the valuation scope; a full large report requires bounded export")
    _val_sids = {s.get("site_id") for s in stocks if s.get("site_id")}
    _val_sm = {s["id"]: s["name"] for s in await db.sites.find({"id": {"$in": list(_val_sids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if _val_sids else {}
    for s in stocks:
        s["site_name"] = _val_sm.get(s.get("site_id"))
    by_item = {}
    for s in stocks:
        iid = s["item_id"]
        if iid not in by_item:
            by_item[iid] = {"item_id": iid, "item_name": s["item_name"], "unit": s["unit"], "total_qty": 0, "total_value": 0, "sites": []}
        by_item[iid]["total_qty"] += s.get("quantity", 0)
        by_item[iid]["total_value"] += s.get("value", 0)
        by_item[iid]["sites"].append({"site_name": s.get("site_name"), "quantity": s.get("quantity", 0), "value": s.get("value", 0), "avg_rate": s.get("avg_rate", 0)})
    data = sorted(by_item.values(), key=lambda x: x["total_value"], reverse=True)
    total_value = sum(d["total_value"] for d in data)
    return {"data": data, "total_value": total_value}

@router.get("/inventory/reports/movement")
async def inventory_movement(site_id: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, user: dict = Depends(get_current_user)):
    validate_period(from_date, to_date)
    query = {"company_id": user["company_id"], **site_scope(user, site_id)}
    date_filter = {}
    if from_date: date_filter["$gte"] = from_date
    if to_date: date_filter["$lte"] = to_date
    if date_filter:
        query["$or"] = [{"txn_date": date_filter}, {"transaction_date": date_filter}]
    totals = await db.stock_transactions.aggregate(counted([
        {"$match": query}, {"$group": {"_id": {"$ifNull": ["$txn_type", "$transaction_type"]},
            "count": {"$sum": 1}, "total_qty": {"$sum": {"$sum": "$items.quantity"}}}},
        {"$project": {"_id": 0, "txn_type": "$_id", "count": 1, "total_qty": 1}},
    ]), maxTimeMS=10000).to_list(100)
    by_type = {r["txn_type"]: {"count": r["count"], "total_qty": r["total_qty"]} for r in totals}
    inbound_types = {"grn_receive", "bill_receive", "transfer_in", "adjustment_plus", "opening_stock", "return_in"}
    outbound_types = {"consumption", "issue", "transfer_out", "adjustment_minus", "return_out"}
    summary = {"by_type": by_type, "total_inbound": sum(by_type.get(t, {}).get("total_qty", 0) for t in inbound_types),
               "total_outbound": sum(by_type.get(t, {}).get("total_qty", 0) for t in outbound_types)}
    return {"summary": summary}

@router.put("/inventory/stock/{stock_id}/reorder")
async def set_reorder_level(stock_id: str, min_stock: float = 0, reorder_level: float = 0, user: dict = Depends(require_permission("challan_create"))):
    stock = await db.inventory_stock.find_one({"id": stock_id, "company_id": user["company_id"]}, {"_id": 0, "site_id": 1})
    if not stock: raise HTTPException(404, "Stock position not found")
    site_scope(user, stock["site_id"])
    if not math.isfinite(min_stock) or not math.isfinite(reorder_level) or min_stock < 0 or reorder_level < 0:
        raise HTTPException(400, "Reorder quantities must be finite and nonnegative")
    await db.inventory_stock.update_one({"id": stock_id, "company_id": user["company_id"]}, {"$set": {"min_stock": min_stock, "reorder_level": reorder_level, "updated_at": datetime.now(timezone.utc).isoformat()}})
    return {"message": "Reorder level updated"}
