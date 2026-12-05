"""Scoped transfer lifecycle. Internal movement is not external financial trade."""
from fastapi import APIRouter, Depends, HTTPException, Query

from deps import db, require_permission
from ledger_periods import validate_period
from material_movements import valid_site
from supplier_settlement import external_bill_query
from transaction_queries import site_scope, transaction_page
from transfer_models import SiteTransferRequest, TransferReceiptRequest
import transfer_service as service
from transfer_edit import SiteTransferEdit, edit_site_transfer
from rejected_rule import counting

router = APIRouter(prefix="/api/site-transfers", tags=["Site Transfers"])


@router.post("")
async def create_transfer(request: SiteTransferRequest, user: dict = Depends(require_permission("site_transfer_create"))):
    return await service.create_transfer(request, user)


@router.put("/{transfer_id}")
async def edit_transfer(transfer_id: str, request: SiteTransferEdit, user: dict = Depends(require_permission("site_transfer_create"))):
    return await edit_site_transfer(transfer_id, request, user)


@router.post("/{transfer_id}/approve")
async def approve_transfer(transfer_id: str, user: dict = Depends(require_permission("challan_check"))):
    return await service.approve_transfer(transfer_id, user)


@router.post("/{transfer_id}/dispatch")
async def dispatch_transfer(transfer_id: str, user: dict = Depends(require_permission("site_transfer_create"))):
    return await service.dispatch_transfer(transfer_id, user)


@router.post("/{transfer_id}/receive")
async def receive_transfer(transfer_id: str, request: TransferReceiptRequest | None = None,
                            user: dict = Depends(require_permission("site_transfer_create"))):
    return await service.receive_or_return(transfer_id, request, user)


@router.post("/{transfer_id}/return")
async def return_transfer(transfer_id: str, request: TransferReceiptRequest,
                          user: dict = Depends(require_permission("site_transfer_create"))):
    return await service.receive_or_return(transfer_id, request, user, returning=True)


@router.post("/{transfer_id}/close")
async def close_transfer(transfer_id: str, user: dict = Depends(require_permission("site_transfer_create"))):
    return await service.close_transfer(transfer_id, user)


@router.post("/{transfer_id}/quick-complete")
async def quick_complete_transfer(transfer_id: str, user: dict = Depends(require_permission("challan_check"))):
    transfer = service.live(await service.fetch_transfer(transfer_id, user, "source"))
    await valid_site(user, transfer["destination_site_id"])
    if transfer["status"] == "requested":
        await service.approve_transfer(transfer_id, user)
    if transfer["status"] in ("requested", "approved"):
        await service.dispatch_transfer(transfer_id, user)
    if transfer["status"] not in ("requested", "approved", "dispatched"):
        raise HTTPException(409, "Use explicit receipt/return actions for a partly completed transfer")
    await service.receive_or_return(transfer_id, None, user)
    await service.close_transfer(transfer_id, user)
    return {"message": "Transfer completed without a supplier bill or company income", "transfer_id": transfer_id}


def transfer_scope(user):
    scoped = site_scope(user)
    allowed = scoped.get("site_id", {}).get("$in")
    return {"$or": [{"source_site_id": {"$in": allowed}}, {"destination_site_id": {"$in": allowed}}]} if allowed is not None else {}


@router.get("")
async def list_transfers(status: str | None = None, source_site_id: str | None = None,
    destination_site_id: str | None = None, date_from: str | None = None, date_to: str | None = None,
    page: int = Query(1, ge=1, le=200), limit: int = Query(50, ge=1, le=100),
    cursor_date: str | None = None, cursor_id: str | None = None, include_total: bool = True,
    user: dict = Depends(require_permission("site_transfer_view"))):
    validate_period(date_from, date_to)
    query = {"company_id": user["company_id"], **transfer_scope(user)}
    if status: query["status"] = status
    if source_site_id: query["source_site_id"] = source_site_id
    if destination_site_id: query["destination_site_id"] = destination_site_id
    if date_from: query["transfer_date"] = {"$gte": date_from}
    if date_to: query.setdefault("transfer_date", {})["$lte"] = date_to
    records, meta = await transaction_page(db.site_transfers_v2, query, "transfer_date", page, limit,
                                          cursor_date, cursor_id, include_total, projection={"receipts": 0, "returns": 0, "rejected_journeys": 0})
    return {"transfers": records, **meta}


@router.get("/available-stock/{site_id}")
async def available_stock(site_id: str, user: dict = Depends(require_permission("site_transfer_create"))):
    site = await valid_site(user, site_id)
    stocks = await db.inventory_stock.find({"company_id": user["company_id"], "site_id": site_id,
        "quantity": {"$gt": 0}}, {"_id": 0}).sort("id", 1).limit(501).to_list(501)
    if len(stocks) > 500:
        raise HTTPException(413, "More than500 stock positions: a filtered item search is required")
    return {"site_id": site_id, "site_name": site["name"], "total_items": len(stocks), "items": [
        {"stock_position_id": stock.get("id") or f"{stock['item_id']}:{stock.get('wp_stage_id') or ''}", "item_id": stock["item_id"], "item_name": stock["item_name"], "unit": stock["unit"],
         "available_quantity": stock["quantity"], "avg_rate": stock.get("avg_rate", 0),
         "value": stock.get("value", 0), "source_wp_stage_id": stock.get("wp_stage_id")} for stock in stocks]}


@router.get("/latest-purchase-rate/{item_id}")
async def latest_rate(item_id: str, source_site_id: str | None = None,
                       user: dict = Depends(require_permission("site_transfer_view"))):
    scope = site_scope(user, source_site_id)
    rows = await db.bills.aggregate([
        {"$match": {"company_id": user["company_id"], **scope, **external_bill_query(), "line_items.item_id": item_id}},
        {"$sort": {"bill_date": -1, "id": -1}}, {"$limit": 1}, {"$unwind": "$line_items"},
        {"$match": {"line_items.item_id": item_id}}, {"$limit": 1},
        {"$project": {"_id": 0, "rate": "$line_items.rate", "bill_date": 1, "bill_no": 1, "site_id": 1}},
    ]).to_list(1)
    return {"item_id": item_id, "found": bool(rows), "latest_rate": rows[0]["rate"] if rows else 0,
            "rate_source": "authorised_external_purchase", **(rows[0] if rows else {})}


@router.get("/accounting/{report_name}")
async def movement_accounting(report_name: str, site_id: str | None = None, date_from: str | None = None,
    date_to: str | None = None, user: dict = Depends(require_permission("site_transfer_view"))):
    validate_period(date_from, date_to)
    if report_name not in ("income-from-transfers", "cost-from-transfers", "transfer-summary", "valuation-report"):
        raise HTTPException(404, "Transfer report not found")
    query = {"company_id": user["company_id"], **site_scope(user, site_id), "transfer_id": {"$exists": True}}
    if report_name == "income-from-transfers": query["txn_type"] = "transfer_out"
    elif report_name == "cost-from-transfers": query["txn_type"] = "transfer_in"
    if date_from: query["txn_date"] = {"$gte": date_from}
    if date_to: query.setdefault("txn_date", {})["$lte"] = date_to
    summary = await db.stock_transactions.aggregate([
        {"$match": counting(query)}, {"$group": {"_id": {"site_id": "$site_id", "type": "$txn_type"},
            "movements": {"$sum": 1}, "value": {"$sum": {"$ifNull": ["$total_amount", {"$sum": "$items.amount"}]}}}},
        {"$project": {"_id": 0, "site_id": "$_id.site_id", "movement_type": "$_id.type", "movements": 1, "value": 1}},
    ], maxTimeMS=10000).to_list(1000)
    return {"data": summary, "entries": summary, "total": sum(r["movements"] for r in summary),
            "total_amount": sum(r["value"] for r in summary), "company_income": 0, "company_purchase": 0,
            "report_name": "Internal material movement — not revenue or purchase"}


@router.get("/{transfer_id}")
async def get_transfer(transfer_id: str, user: dict = Depends(require_permission("site_transfer_view"))):
    transfer = await service.fetch_transfer(transfer_id, user)
    for line in transfer.get("line_items", []):
        if "received_quantity" not in line and transfer["status"] in ("received", "closed"):
            line["received_quantity"] = line["quantity"]
        line["pending_quantity"] = service.pending(line)
    return {"transfer": transfer}