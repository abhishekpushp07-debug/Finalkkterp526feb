"""
Inventory Reports Router - 10 Dynamic Filterable Inventory Reports
"""
from fastapi import APIRouter, Depends
from typing import Optional
from datetime import datetime, timezone, timedelta
from collections import defaultdict

from deps import db, get_current_user

router = APIRouter(prefix="/api/inventory-reports", tags=["Inventory Reports"])


def parse_multi(val: Optional[str]) -> list:
    if not val or val.strip() == "":
        return []
    return [v.strip() for v in val.split(",") if v.strip()]


def apply_multi(query: dict, field: str, values: list):
    if values:
        query[field] = {"$in": values}


def apply_date_range(query: dict, field: str, df: Optional[str], dt: Optional[str]):
    if df:
        query[field] = {"$gte": df}
    if dt:
        query.setdefault(field, {})["$lte"] = dt


async def _site_map(cid):
    sites = await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(500)
    return {s["id"]: s["name"] for s in sites}


async def _party_map(cid):
    parties = await db.parties.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(5000)
    return {p["id"]: p["name"] for p in parties}


def _safe_div(a, b):
    return round(a / b, 2) if b else 0


# ── 1. Current Stock Valuation ──

@router.get("/valuation")
async def stock_valuation(
    sites: Optional[str] = None, items: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_multi(q, "site_id", parse_multi(sites))
    apply_multi(q, "item_id", parse_multi(items))

    stocks = await db.inventory_stock.find(q, {"_id": 0}).to_list(10000)
    sm = await _site_map(cid)
    total_value = sum(s.get("value", s.get("quantity", 0) * s.get("avg_rate", 0)) for s in stocks)

    data = [{"item": s.get("item_name"), "site": sm.get(s.get("site_id"), "Unknown"), "quantity": s.get("quantity", 0), "unit": s.get("unit", ""), "avg_rate": s.get("avg_rate", 0), "value": s.get("value", s.get("quantity", 0) * s.get("avg_rate", 0))} for s in stocks]
    data.sort(key=lambda x: x["value"], reverse=True)

    return {"report_name": "Stock Valuation Report", "total_value": total_value, "total_items": len(stocks), "data": data}


# ── 2. Stock Movement Register ──

@router.get("/movement")
async def stock_movement(
    sites: Optional[str] = None, txn_types: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_multi(q, "site_id", parse_multi(sites))
    apply_multi(q, "txn_type", parse_multi(txn_types))
    apply_date_range(q, "txn_date", date_from, date_to)

    txns = await db.stock_transactions.find(q, {"_id": 0}).sort("txn_date", -1).to_list(10000)
    sm = await _site_map(cid)

    inbound_types = {"grn_receive", "transfer_in", "adjustment_plus", "opening_stock", "return_in"}
    inbound = sum(1 for t in txns if t.get("txn_type") in inbound_types)
    outbound = len(txns) - inbound

    by_type = defaultdict(lambda: {"count": 0, "total": 0})
    for t in txns:
        tt = t.get("txn_type", "unknown")
        by_type[tt]["count"] += 1
        by_type[tt]["total"] += t.get("total_amount", 0)

    data = [{"txn_no": t.get("txn_no"), "type": t.get("txn_type"), "date": t.get("txn_date"), "site": sm.get(t.get("site_id"), "Unknown"), "items_count": len(t.get("items", [])), "total": t.get("total_amount", 0)} for t in txns[:100]]

    return {"report_name": "Stock Movement Register", "summary": {"total_txns": len(txns), "inbound": inbound, "outbound": outbound}, "by_type": [{"type": k, **v} for k, v in by_type.items()], "data": data}


# ── 3. Low Stock Alert ──

@router.get("/low-stock")
async def low_stock_alert(
    sites: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_multi(q, "site_id", parse_multi(sites))

    stocks = await db.inventory_stock.find(q, {"_id": 0}).to_list(10000)
    sm = await _site_map(cid)

    low = [s for s in stocks if s.get("quantity", 0) <= s.get("reorder_level", 0) and s.get("reorder_level", 0) > 0]
    zero = [s for s in stocks if s.get("quantity", 0) == 0]
    normal = [s for s in stocks if s.get("quantity", 0) > s.get("reorder_level", 0) or s.get("reorder_level", 0) == 0]

    low_data = [{"item": s.get("item_name"), "site": sm.get(s.get("site_id"), "Unknown"), "current_qty": s.get("quantity", 0), "reorder_level": s.get("reorder_level", 0), "unit": s.get("unit", ""), "deficit": s.get("reorder_level", 0) - s.get("quantity", 0)} for s in low]

    return {"report_name": "Low Stock Alert", "summary": {"total_items": len(stocks), "low_stock": len(low), "zero_stock": len(zero), "normal": len(normal)}, "low_stock_items": sorted(low_data, key=lambda x: x["deficit"], reverse=True)}


# ── 4. Item-wise Stock Summary ──

@router.get("/by-item")
async def stock_by_item(
    sites: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_multi(q, "site_id", parse_multi(sites))

    stocks = await db.inventory_stock.find(q, {"_id": 0}).to_list(10000)
    sm = await _site_map(cid)

    by_item = defaultdict(lambda: {"unit": "", "total_qty": 0, "total_value": 0, "sites": []})
    for s in stocks:
        iid = s.get("item_id", s.get("item_name", "Unknown"))
        name = s.get("item_name", "Unknown")
        by_item[name]["unit"] = s.get("unit", "")
        by_item[name]["total_qty"] += s.get("quantity", 0)
        by_item[name]["total_value"] += s.get("value", 0)
        by_item[name]["sites"].append({"site": sm.get(s.get("site_id"), "Unknown"), "qty": s.get("quantity", 0), "value": s.get("value", 0)})

    data = sorted([{"item": k, **{kk: vv for kk, vv in v.items() if kk != "sites"}, "site_count": len(v["sites"])} for k, v in by_item.items()], key=lambda x: x["total_value"], reverse=True)
    return {"report_name": "Item-wise Stock Summary", "total_items": len(by_item), "total_value": sum(d["total_value"] for d in data), "data": data}


# ── 5. Site-wise Stock Distribution ──

@router.get("/by-site")
async def stock_by_site(
    items: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_multi(q, "item_id", parse_multi(items))

    stocks = await db.inventory_stock.find(q, {"_id": 0}).to_list(10000)
    sm = await _site_map(cid)

    by_site = defaultdict(lambda: {"name": "", "items": 0, "total_qty": 0, "total_value": 0})
    for s in stocks:
        sid = s.get("site_id", "unknown")
        by_site[sid]["name"] = sm.get(sid, "Unknown")
        by_site[sid]["items"] += 1
        by_site[sid]["total_qty"] += s.get("quantity", 0)
        by_site[sid]["total_value"] += s.get("value", 0)

    data = sorted([{"site_id": k, **v} for k, v in by_site.items()], key=lambda x: x["total_value"], reverse=True)
    return {"report_name": "Site-wise Stock Distribution", "total_sites": len(by_site), "data": data}


# ── 6. Purchase Rate History ──

@router.get("/rate-history")
async def rate_history(
    items: Optional[str] = None, parties: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_multi(q, "party_id", parse_multi(parties))
    apply_date_range(q, "challan_date", date_from, date_to)

    challans = await db.challans.find(q, {"_id": 0}).to_list(10000)
    pm = await _party_map(cid)
    item_filter = parse_multi(items)

    item_rates = defaultdict(list)
    for c in challans:
        for li in c.get("line_items", []):
            name = li.get("item_name", "Unknown")
            if item_filter and li.get("item_id") not in item_filter and name not in item_filter:
                continue
            if li.get("rate", 0) > 0:
                item_rates[name].append({"rate": li["rate"], "date": c.get("challan_date"), "supplier": pm.get(c.get("party_id"), "Unknown"), "qty": li.get("quantity", 0)})

    data = []
    for item, rates in item_rates.items():
        r_vals = [r["rate"] for r in rates]
        data.append({"item": item, "min_rate": min(r_vals), "max_rate": max(r_vals), "avg_rate": _safe_div(sum(r_vals), len(r_vals)), "variance_pct": _safe_div((max(r_vals) - min(r_vals)) * 100, min(r_vals)), "purchases": len(rates), "latest_rate": rates[-1]["rate"] if rates else 0})

    return {"report_name": "Purchase Rate History", "data": sorted(data, key=lambda x: x["variance_pct"], reverse=True)}


# ── 7. Supplier Purchase Summary ──

@router.get("/supplier-purchase")
async def supplier_purchase(
    sites: Optional[str] = None, parties: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_multi(q, "site_id", parse_multi(sites))
    apply_multi(q, "party_id", parse_multi(parties))
    apply_date_range(q, "challan_date", date_from, date_to)

    challans = await db.challans.find(q, {"_id": 0}).to_list(10000)
    pm = await _party_map(cid)

    by_supplier = defaultdict(lambda: {"name": "", "challans": 0, "amount": 0, "items": set()})
    for c in challans:
        pid = c.get("party_id")
        if not pid:
            continue
        by_supplier[pid]["name"] = pm.get(pid, "Unknown")
        by_supplier[pid]["challans"] += 1
        by_supplier[pid]["amount"] += c.get("total_amount", 0)
        for li in c.get("line_items", []):
            by_supplier[pid]["items"].add(li.get("item_name", ""))

    data = sorted([{"party_id": k, "name": v["name"], "challans": v["challans"], "amount": v["amount"], "unique_items": len(v["items"])} for k, v in by_supplier.items()], key=lambda x: x["amount"], reverse=True)
    total = sum(d["amount"] for d in data)
    return {"report_name": "Supplier Purchase Summary", "total": total, "data": data}


# ── 8. Consumption Analysis ──

@router.get("/consumption")
async def consumption_analysis(
    sites: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid, "txn_type": "consumption"}
    apply_multi(q, "site_id", parse_multi(sites))
    apply_date_range(q, "txn_date", date_from, date_to)

    txns = await db.stock_transactions.find(q, {"_id": 0}).to_list(10000)
    sm = await _site_map(cid)

    by_item = defaultdict(lambda: {"total_qty": 0, "total_value": 0})
    for t in txns:
        for item in t.get("items", []):
            name = item.get("item_name", "Unknown")
            by_item[name]["total_qty"] += item.get("quantity", 0)
            by_item[name]["total_value"] += item.get("quantity", 0) * item.get("rate", 0)

    by_site = defaultdict(lambda: {"name": "", "count": 0})
    for t in txns:
        sid = t.get("site_id", "unknown")
        by_site[sid]["name"] = sm.get(sid, "Unknown")
        by_site[sid]["count"] += 1

    return {
        "report_name": "Consumption Analysis",
        "summary": {"total_transactions": len(txns)},
        "by_item": sorted([{"item": k, **v} for k, v in by_item.items()], key=lambda x: x["total_value"], reverse=True),
        "by_site": [{"site_id": k, **v} for k, v in by_site.items()],
    }


# ── 9. Dead Stock Report ──

@router.get("/dead-stock")
async def dead_stock(
    sites: Optional[str] = None, days: int = 90,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid, "quantity": {"$gt": 0}}
    apply_multi(q, "site_id", parse_multi(sites))

    stocks = await db.inventory_stock.find(q, {"_id": 0}).to_list(10000)
    sm = await _site_map(cid)
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()[:10]

    recent_txns = await db.stock_transactions.find({"company_id": cid, "txn_date": {"$gte": cutoff}}, {"_id": 0, "items": 1}).to_list(10000)
    moved_items = set()
    for t in recent_txns:
        for item in t.get("items", []):
            moved_items.add(item.get("item_id") or item.get("item_name"))

    dead = [s for s in stocks if s.get("item_id") not in moved_items and s.get("item_name") not in moved_items]
    dead_value = sum(s.get("value", s.get("quantity", 0) * s.get("avg_rate", 0)) for s in dead)

    data = [{"item": s.get("item_name"), "site": sm.get(s.get("site_id"), "Unknown"), "qty": s.get("quantity", 0), "value": s.get("value", 0), "unit": s.get("unit", ""), "last_updated": s.get("updated_at", "")} for s in dead]

    return {"report_name": f"Dead Stock (No movement in {days} days)", "summary": {"dead_items": len(dead), "dead_value": dead_value, "threshold_days": days}, "data": sorted(data, key=lambda x: x["value"], reverse=True)}


# ── 10. Stock Transfer Summary ──

@router.get("/transfers")
async def transfer_summary(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_date_range(q, "transfer_date", date_from, date_to)

    transfers = await db.stock_transfers.find(q, {"_id": 0}).to_list(10000)
    sm = await _site_map(cid)

    completed = [t for t in transfers if t.get("status") == "completed"]
    pending = [t for t in transfers if t.get("status") == "pending"]

    from_count = defaultdict(lambda: {"name": "", "count": 0})
    to_count = defaultdict(lambda: {"name": "", "count": 0})
    for t in transfers:
        fid = t.get("from_site_id", "unknown")
        tid = t.get("to_site_id", "unknown")
        from_count[fid]["name"] = sm.get(fid, t.get("from_site_name", "Unknown"))
        from_count[fid]["count"] += 1
        to_count[tid]["name"] = sm.get(tid, t.get("to_site_name", "Unknown"))
        to_count[tid]["count"] += 1

    data = [{"date": t.get("transfer_date"), "transfer_no": t.get("transfer_no"), "from_site": t.get("from_site_name", sm.get(t.get("from_site_id"), "Unknown")), "to_site": t.get("to_site_name", sm.get(t.get("to_site_id"), "Unknown")), "items": len(t.get("items", [])), "status": t.get("status")} for t in transfers]

    return {
        "report_name": "Stock Transfer Summary",
        "summary": {"total_transfers": len(transfers), "completed": len(completed), "pending": len(pending)},
        "from_sites": [{"site_id": k, **v} for k, v in from_count.items()],
        "to_sites": [{"site_id": k, **v} for k, v in to_count.items()],
        "data": data[:50],
    }


# ── Catalog ──

@router.get("/catalog")
async def inventory_report_catalog(user: dict = Depends(get_current_user)):
    return {
        "total_reports": 10,
        "section_name": "Inventory Reports",
        "reports": [
            {"id": 1, "name": "Stock Valuation", "endpoint": "/valuation", "description": "Current stock value across all sites and items"},
            {"id": 2, "name": "Stock Movement", "endpoint": "/movement", "description": "Inbound/outbound transaction register"},
            {"id": 3, "name": "Low Stock Alert", "endpoint": "/low-stock", "description": "Items below reorder level or out of stock"},
            {"id": 4, "name": "Item-wise Summary", "endpoint": "/by-item", "description": "Stock distribution by item across sites"},
            {"id": 5, "name": "Site-wise Distribution", "endpoint": "/by-site", "description": "Stock value and item count per site"},
            {"id": 6, "name": "Rate History", "endpoint": "/rate-history", "description": "Purchase rate fluctuations and variance"},
            {"id": 7, "name": "Supplier Purchase", "endpoint": "/supplier-purchase", "description": "Purchase breakdown by supplier"},
            {"id": 8, "name": "Consumption Analysis", "endpoint": "/consumption", "description": "Material consumption patterns"},
            {"id": 9, "name": "Dead Stock", "endpoint": "/dead-stock", "description": "Non-moving inventory identification"},
            {"id": 10, "name": "Transfer Summary", "endpoint": "/transfers", "description": "Inter-site stock transfer overview"},
        ]
    }
