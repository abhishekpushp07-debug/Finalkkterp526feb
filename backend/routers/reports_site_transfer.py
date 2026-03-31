"""
Site-to-Site Transfer Reports — 10 reports for internal material movement.
"""
from fastapi import APIRouter, Depends
from typing import Optional
from datetime import datetime, timezone, timedelta
from collections import defaultdict

from deps import db, get_current_user

router = APIRouter(prefix="/api/site-transfer-reports", tags=["Site Transfer Reports"])


def _parse(val):
    if not val or val.strip() == "": return []
    return [v.strip() for v in val.split(",") if v.strip()]


def _safe_div(a, b):
    return round(a / b, 2) if b else 0


async def _get_transfers(cid, source_sites=None, dest_sites=None, items=None, statuses=None, date_from=None, date_to=None):
    q = {"company_id": cid}
    if source_sites: q["source_site_id"] = {"$in": source_sites}
    if dest_sites: q["destination_site_id"] = {"$in": dest_sites}
    if statuses: q["status"] = {"$in": statuses}
    if date_from: q["transfer_date"] = {"$gte": date_from}
    if date_to: q.setdefault("transfer_date", {})["$lte"] = date_to
    transfers = await db.site_transfers_v2.find(q, {"_id": 0}).sort("transfer_date", -1).to_list(None)
    # Enrich with site names if missing
    if transfers:
        site_ids = set()
        for t in transfers:
            site_ids.add(t.get("source_site_id", ""))
            site_ids.add(t.get("destination_site_id", ""))
        site_ids.discard("")
        site_map = {}
        if site_ids:
            async for s in db.sites.find({"id": {"$in": list(site_ids)}}, {"_id": 0, "id": 1, "name": 1}):
                site_map[s["id"]] = s["name"]
        for t in transfers:
            if "source_site_name" not in t:
                t["source_site_name"] = site_map.get(t.get("source_site_id", ""), "Unknown Site")
            if "destination_site_name" not in t:
                t["destination_site_name"] = site_map.get(t.get("destination_site_id", ""), "Unknown Site")
    return transfers


# 1. Transfer Summary
@router.get("/summary")
async def transfer_summary(source_sites: Optional[str] = None, dest_sites: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    transfers = await _get_transfers(user["company_id"], _parse(source_sites), _parse(dest_sites), date_from=date_from, date_to=date_to)
    total_qty = sum(sum(li.get("quantity", 0) for li in t.get("line_items", [])) for t in transfers)
    total_val = sum(t.get("total_amount", 0) for t in transfers)
    by_status = defaultdict(lambda: {"count": 0, "value": 0})
    for t in transfers:
        by_status[t["status"]]["count"] += 1
        by_status[t["status"]]["value"] += t.get("total_amount", 0)
    monthly = defaultdict(lambda: {"count": 0, "value": 0})
    for t in transfers:
        m = (t.get("transfer_date") or "")[:7]
        if m: monthly[m]["count"] += 1; monthly[m]["value"] += t.get("total_amount", 0)
    return {"report_name": "Site-to-Site Transfer Summary", "tiles": {"total_transfers": len(transfers), "total_qty": total_qty, "total_value": total_val}, "by_status": [{"status": k, **v} for k, v in by_status.items()], "monthly": [{"month": k, **v} for k, v in sorted(monthly.items())]}

# 2. In Transit
@router.get("/in-transit")
async def in_transit(date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    transfers = await _get_transfers(user["company_id"], statuses=["dispatched"], date_from=date_from, date_to=date_to)
    data = []
    for t in transfers:
        age = 0
        try: age = (datetime.now(timezone.utc) - datetime.strptime(t.get("dispatched_at", t["transfer_date"])[:10], "%Y-%m-%d")).days
        except Exception: pass
        data.append({"transfer_no": t["transfer_no"], "date": t["transfer_date"], "from": t["source_site_name"], "to": t["destination_site_name"], "value": t["total_amount"], "days_in_transit": age})
    return {"report_name": "Transfers In Transit", "tiles": {"in_transit": len(data), "total_value": sum(d["value"] for d in data)}, "data": sorted(data, key=lambda x: x["days_in_transit"], reverse=True)}

# 3. By Source Site
@router.get("/by-source")
async def by_source(date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    transfers = await _get_transfers(user["company_id"], date_from=date_from, date_to=date_to)
    by_site = defaultdict(lambda: {"count": 0, "value": 0, "qty": 0})
    for t in transfers:
        by_site[t["source_site_name"]]["count"] += 1
        by_site[t["source_site_name"]]["value"] += t.get("total_amount", 0)
        by_site[t["source_site_name"]]["qty"] += sum(li.get("quantity", 0) for li in t.get("line_items", []))
    data = sorted([{"source_site": k, **v} for k, v in by_site.items()], key=lambda x: x["value"], reverse=True)
    return {"report_name": "Transfers by Source Site", "data": data}

# 4. By Destination Site
@router.get("/by-destination")
async def by_destination(date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    transfers = await _get_transfers(user["company_id"], date_from=date_from, date_to=date_to)
    by_site = defaultdict(lambda: {"count": 0, "value": 0, "qty": 0})
    for t in transfers:
        by_site[t["destination_site_name"]]["count"] += 1
        by_site[t["destination_site_name"]]["value"] += t.get("total_amount", 0)
        by_site[t["destination_site_name"]]["qty"] += sum(li.get("quantity", 0) for li in t.get("line_items", []))
    data = sorted([{"destination_site": k, **v} for k, v in by_site.items()], key=lambda x: x["value"], reverse=True)
    return {"report_name": "Transfers by Destination Site", "data": data}

# 5. Item-wise
@router.get("/by-item")
async def by_item(date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    transfers = await _get_transfers(user["company_id"], date_from=date_from, date_to=date_to)
    by_item = defaultdict(lambda: {"unit": "", "total_qty": 0, "total_value": 0, "transfers": 0})
    for t in transfers:
        for li in t.get("line_items", []):
            name = li.get("item_name", "Unknown")
            by_item[name]["unit"] = li.get("unit", "")
            by_item[name]["total_qty"] += li.get("quantity", 0)
            by_item[name]["total_value"] += li.get("amount", 0)
            by_item[name]["transfers"] += 1
    data = sorted([{"item": k, **v} for k, v in by_item.items()], key=lambda x: x["total_value"], reverse=True)
    return {"report_name": "Item-wise Transfers", "data": data}

# 6. Transfer Register
@router.get("/register")
async def transfer_register(source_sites: Optional[str] = None, dest_sites: Optional[str] = None, statuses: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    transfers = await _get_transfers(user["company_id"], _parse(source_sites), _parse(dest_sites), statuses=_parse(statuses) or None, date_from=date_from, date_to=date_to)
    data = [{"transfer_no": t["transfer_no"], "date": t["transfer_date"], "from": t["source_site_name"], "to": t["destination_site_name"], "items": len(t.get("line_items", [])), "value": t["total_amount"], "status": t["status"]} for t in transfers]
    return {"report_name": "Transfer Register", "tiles": {"total": len(data), "total_value": sum(d["value"] for d in data)}, "data": data}

# 7. Value Impact
@router.get("/value-impact")
async def value_impact(date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    transfers = await _get_transfers(user["company_id"], statuses=["received", "closed"], date_from=date_from, date_to=date_to)
    source_income = defaultdict(float)
    dest_expense = defaultdict(float)
    for t in transfers:
        source_income[t["source_site_name"]] += t.get("total_amount", 0)
        dest_expense[t["destination_site_name"]] += t.get("total_amount", 0)
    all_sites = set(list(source_income.keys()) + list(dest_expense.keys()))
    data = [{"site": s, "internal_income": source_income.get(s, 0), "internal_expense": dest_expense.get(s, 0), "net_impact": source_income.get(s, 0) - dest_expense.get(s, 0)} for s in all_sites]
    total_income = sum(source_income.values())
    total_expense = sum(dest_expense.values())
    return {"report_name": "Transfer Value Impact (Site-level P&L)", "tiles": {"total_internal_income": total_income, "total_internal_expense": total_expense, "company_net_impact": 0}, "data": sorted(data, key=lambda x: abs(x["net_impact"]), reverse=True), "note": "At company level, internal transfers cancel out (net zero). Site-level shows reallocation."}

# 8. Warehouse Movement (simplified: site = warehouse)
@router.get("/warehouse-movement")
async def warehouse_movement(date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    transfers = await _get_transfers(user["company_id"], date_from=date_from, date_to=date_to)
    flows = defaultdict(lambda: {"count": 0, "value": 0})
    for t in transfers:
        key = f"{t['source_site_name']} → {t['destination_site_name']}"
        flows[key]["count"] += 1
        flows[key]["value"] += t.get("total_amount", 0)
    data = sorted([{"route": k, **v} for k, v in flows.items()], key=lambda x: x["value"], reverse=True)
    return {"report_name": "Warehouse-wise Transfer Movement", "data": data}

# 9. Delayed Receipts
@router.get("/delayed-receipts")
async def delayed_receipts(days_threshold: int = 3, user: dict = Depends(get_current_user)):
    transfers = await _get_transfers(user["company_id"], statuses=["dispatched"])
    delayed = []
    for t in transfers:
        try:
            dispatch_date = datetime.strptime((t.get("dispatched_at") or t["transfer_date"])[:10], "%Y-%m-%d")
            age = (datetime.now(timezone.utc) - dispatch_date).days
            if age >= days_threshold:
                delayed.append({"transfer_no": t["transfer_no"], "date": t["transfer_date"], "from": t["source_site_name"], "to": t["destination_site_name"], "value": t["total_amount"], "days_pending": age})
        except Exception: pass
    return {"report_name": f"Delayed Receipts (>{days_threshold} days)", "tiles": {"delayed_count": len(delayed), "delayed_value": sum(d["value"] for d in delayed)}, "data": sorted(delayed, key=lambda x: x["days_pending"], reverse=True)}

# 10. Exceptions
@router.get("/exceptions")
async def transfer_exceptions(date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    transfers = await _get_transfers(user["company_id"], date_from=date_from, date_to=date_to)
    exceptions = []
    for t in transfers:
        # Check for zero-value transfers
        if t.get("total_amount", 0) == 0:
            exceptions.append({"transfer_no": t["transfer_no"], "type": "Zero Value", "detail": "Transfer has zero total amount"})
        # Check for same source/dest (should not happen but defensive)
        if t.get("source_site_id") == t.get("destination_site_id"):
            exceptions.append({"transfer_no": t["transfer_no"], "type": "Same Site", "detail": "Source equals destination"})
        # Check empty line items
        if not t.get("line_items"):
            exceptions.append({"transfer_no": t["transfer_no"], "type": "No Items", "detail": "Transfer has no line items"})
    return {"report_name": "Transfer Exceptions", "tiles": {"total_exceptions": len(exceptions)}, "data": exceptions}


# ── Catalog ──
@router.get("/catalog")
async def catalog(user: dict = Depends(get_current_user)):
    return {
        "total_reports": 10,
        "section_name": "Site to Site",
        "reports": [
            {"id": 1, "name": "Transfer Summary", "endpoint": "/summary", "description": "Total qty + value by period and status"},
            {"id": 2, "name": "In Transit", "endpoint": "/in-transit", "description": "Aging + pending receipt transfers"},
            {"id": 3, "name": "By Source Site", "endpoint": "/by-source", "description": "Transfers grouped by sending site"},
            {"id": 4, "name": "By Destination Site", "endpoint": "/by-destination", "description": "Transfers grouped by receiving site"},
            {"id": 5, "name": "Item-wise Transfers", "endpoint": "/by-item", "description": "Top items moved between sites"},
            {"id": 6, "name": "Transfer Register", "endpoint": "/register", "description": "Complete transfer list with status"},
            {"id": 7, "name": "Value Impact", "endpoint": "/value-impact", "description": "Source income vs destination expense"},
            {"id": 8, "name": "Warehouse Movement", "endpoint": "/warehouse-movement", "description": "Transfer routes and volumes"},
            {"id": 9, "name": "Delayed Receipts", "endpoint": "/delayed-receipts", "description": "In transit beyond threshold days"},
            {"id": 10, "name": "Exceptions", "endpoint": "/exceptions", "description": "Zero value, same-site, missing items"},
        ]
    }
