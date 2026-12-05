"""
Site Transfer KPI Reports — 8 production-grade KPIs with advanced filters.
Source site income, destination cost, depreciation impact, stock utilization, ageing, etc.
"""
from fastapi import APIRouter, Depends, Query
from typing import Optional
from datetime import datetime, timezone
from collections import defaultdict

from deps import db, get_current_user
from rejected_rule import counting
from transaction_queries import site_scope

router = APIRouter(prefix="/api/site-transfer-kpi", tags=["Site Transfer KPIs"])


def _ends(user):
    """A site-limited person sees only transfers that start or end at one of his own sites."""
    allowed = site_scope(user).get("site_id", {}).get("$in")
    return {"$or": [{"source_site_id": {"$in": allowed}}, {"destination_site_id": {"$in": allowed}}]} if allowed else {}


async def _fetch_transfers(cid, source_site_id=None, dest_site_id=None, item_name=None, status=None, date_from=None, date_to=None, scope=None):
    q = {"company_id": cid, **(scope or {})}
    if source_site_id:
        q["source_site_id"] = source_site_id
    if dest_site_id:
        q["destination_site_id"] = dest_site_id
    if status:
        q["status"] = status
    if date_from:
        q["transfer_date"] = {"$gte": date_from}
    if date_to:
        q.setdefault("transfer_date", {})["$lte"] = date_to
    transfers = await db.site_transfers_v2.find(counting(q), {"_id": 0}).sort("transfer_date", -1).to_list(None)
    if item_name:
        transfers = [t for t in transfers if any(li.get("item_name", "").lower() == item_name.lower() for li in t.get("line_items", []))]
    return transfers


async def _fetch_accounting(cid, entry_type=None, site_id=None, date_from=None, date_to=None, user=None):
    q = {"company_id": cid, **site_scope(user, site_id or None)}
    if entry_type:
        q["entry_type"] = entry_type
    if date_from:
        q["entry_date"] = {"$gte": date_from}
    if date_to:
        q.setdefault("entry_date", {})["$lte"] = date_to
    return await db.transfer_accounting.find(q, {"_id": 0}).sort("entry_date", -1).to_list(None)


# ═══ FILTER OPTIONS ═══

@router.get("/filter-options")
async def filter_options(user: dict = Depends(get_current_user)):
    """Get all available filter options for dropdowns."""
    cid = user["company_id"]
    allowed = site_scope(user).get("site_id", {}).get("$in")
    sites = await db.sites.find({"company_id": cid, **({"id": {"$in": allowed}} if allowed is not None else {})},
                                {"_id": 0, "id": 1, "name": 1}).to_list(500)
    items = await db.items.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(None)
    return {
        "sites": [{"value": s["id"], "label": s["name"]} for s in sites],
        "items": [{"value": i["name"], "label": i["name"]} for i in items],
        "statuses": [
            {"value": "requested", "label": "Requested"},
            {"value": "approved", "label": "Approved"},
            {"value": "dispatched", "label": "Dispatched"},
            {"value": "received", "label": "Received"},
            {"value": "closed", "label": "Closed"},
        ],
    }


# ═══ KPI 1: TRANSFER SUMMARY ═══

@router.get("/1-summary")
async def kpi_summary(
    source_site_id: Optional[str] = None, dest_site_id: Optional[str] = None,
    item_name: Optional[str] = None, status: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    transfers = await _fetch_transfers(user["company_id"], source_site_id, dest_site_id, item_name, status, date_from, date_to, scope=_ends(user))
    total_qty = sum(sum(li.get("quantity", 0) for li in t.get("line_items", [])) for t in transfers)
    total_val = sum(t.get("total_amount", 0) for t in transfers)
    by_status = defaultdict(lambda: {"count": 0, "value": 0})
    for t in transfers:
        by_status[t["status"]]["count"] += 1
        by_status[t["status"]]["value"] += t.get("total_amount", 0)
    monthly = defaultdict(lambda: {"count": 0, "value": 0})
    for t in transfers:
        m = (t.get("transfer_date") or "")[:7]
        if m:
            monthly[m]["count"] += 1
            monthly[m]["value"] += t.get("total_amount", 0)
    return {
        "kpi_name": "Transfer Summary",
        "tiles": {
            "total_transfers": len(transfers),
            "total_quantity": round(total_qty, 2),
            "total_value": round(total_val, 2),
            "avg_transfer_value": round(total_val / len(transfers), 2) if transfers else 0,
        },
        "by_status": [{"status": k, **v} for k, v in sorted(by_status.items())],
        "monthly_trend": [{"month": k, **v} for k, v in sorted(monthly.items())],
    }


# ═══ KPI 2: SITE-WISE NET VOLUME ═══

@router.get("/2-site-volume")
async def kpi_site_volume(
    source_site_id: Optional[str] = None, dest_site_id: Optional[str] = None,
    item_name: Optional[str] = None, status: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    transfers = await _fetch_transfers(user["company_id"], source_site_id, dest_site_id, item_name, status, date_from, date_to, scope=_ends(user))
    sites_map = {}
    for t in transfers:
        src = t.get("source_site_name", "Unknown")
        dst = t.get("destination_site_name", "Unknown")
        val = t.get("total_amount", 0)
        qty = sum(li.get("quantity", 0) for li in t.get("line_items", []))
        if src not in sites_map:
            sites_map[src] = {"site": src, "sent_count": 0, "sent_value": 0, "sent_qty": 0, "received_count": 0, "received_value": 0, "received_qty": 0}
        if dst not in sites_map:
            sites_map[dst] = {"site": dst, "sent_count": 0, "sent_value": 0, "sent_qty": 0, "received_count": 0, "received_value": 0, "received_qty": 0}
        sites_map[src]["sent_count"] += 1
        sites_map[src]["sent_value"] += val
        sites_map[src]["sent_qty"] += qty
        sites_map[dst]["received_count"] += 1
        sites_map[dst]["received_value"] += val
        sites_map[dst]["received_qty"] += qty
    data = []
    for s in sites_map.values():
        s["net_value"] = round(s["received_value"] - s["sent_value"], 2)
        s["net_qty"] = round(s["received_qty"] - s["sent_qty"], 2)
        s["transfer_net"] = round(s["sent_value"] - s["received_value"], 2)  # sent - received (positive = income)
        s["sent_value"] = round(s["sent_value"], 2)
        s["received_value"] = round(s["received_value"], 2)
        data.append(s)
    data.sort(key=lambda x: abs(x["net_value"]), reverse=True)
    return {
        "kpi_name": "Site-wise Transfer Volume",
        "tiles": {
            "total_sites_involved": len(data),
            "net_sender_sites": sum(1 for d in data if d["net_value"] < 0),
            "net_receiver_sites": sum(1 for d in data if d["net_value"] > 0),
        },
        "data": data,
    }


# ═══ KPI 3: ITEM-WISE REGISTER ═══

@router.get("/3-item-register")
async def kpi_item_register(
    source_site_id: Optional[str] = None, dest_site_id: Optional[str] = None,
    item_name: Optional[str] = None, status: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    transfers = await _fetch_transfers(user["company_id"], source_site_id, dest_site_id, item_name, status, date_from, date_to, scope=_ends(user))
    items = defaultdict(lambda: {"unit": "", "total_qty": 0, "total_value": 0, "transfer_count": 0, "avg_rate": 0, "routes": set()})
    for t in transfers:
        route = f"{t.get('source_site_name', '?')} → {t.get('destination_site_name', '?')}"
        for li in t.get("line_items", []):
            name = li.get("item_name", "Unknown")
            items[name]["unit"] = li.get("unit", "nos")
            items[name]["total_qty"] += li.get("quantity", 0)
            items[name]["total_value"] += li.get("amount", 0)
            items[name]["transfer_count"] += 1
            items[name]["routes"].add(route)
    data = []
    for name, d in items.items():
        d["item_name"] = name
        d["avg_rate"] = round(d["total_value"] / d["total_qty"], 2) if d["total_qty"] > 0 else 0
        d["total_qty"] = round(d["total_qty"], 3)
        d["total_value"] = round(d["total_value"], 2)
        d["unique_routes"] = len(d["routes"])
        del d["routes"]
        data.append(d)
    data.sort(key=lambda x: x["total_value"], reverse=True)
    return {
        "kpi_name": "Item-wise Transfer Register",
        "tiles": {
            "unique_items": len(data),
            "total_value": round(sum(d["total_value"] for d in data), 2),
            "top_item": data[0]["item_name"] if data else "N/A",
        },
        "data": data,
    }


# ═══ KPI 4: INCOME FROM TRANSFERS ═══

@router.get("/4-income")
async def kpi_income(
    source_site_id: Optional[str] = None, dest_site_id: Optional[str] = None,
    item_name: Optional[str] = None, status: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    entries = await _fetch_accounting(cid, "income_from_transfer", source_site_id, date_from, date_to, user)
    total_income = sum(e.get("amount", 0) for e in entries)
    by_site = defaultdict(lambda: {"count": 0, "amount": 0})
    by_month = defaultdict(lambda: {"count": 0, "amount": 0})
    for e in entries:
        sn = e.get("site_name", "Unknown")
        by_site[sn]["count"] += 1
        by_site[sn]["amount"] += e.get("amount", 0)
        m = (e.get("entry_date") or "")[:7]
        if m:
            by_month[m]["count"] += 1
            by_month[m]["amount"] += e.get("amount", 0)
    details = []
    for e in entries[:50]:
        details.append({
            "date": e.get("entry_date", ""),
            "source_site": e.get("site_name", ""),
            "dest_site": e.get("counterpart_site_name", ""),
            "transfer_no": e.get("transfer_no", ""),
            "amount": round(e.get("amount", 0), 2),
            "items": ", ".join(li.get("item_name", "") for li in e.get("line_items", [])[:3]),
        })
    return {
        "kpi_name": "Income from Transfers",
        "tiles": {
            "total_income": round(total_income, 2),
            "total_entries": len(entries),
            "sites_earning_income": len(by_site),
        },
        "by_site": sorted([{"site": k, **v} for k, v in by_site.items()], key=lambda x: x["amount"], reverse=True),
        "monthly_trend": [{"month": k, **v} for k, v in sorted(by_month.items())],
        "details": details,
    }


# ═══ KPI 5: COST FROM TRANSFERS ═══

@router.get("/5-cost")
async def kpi_cost(
    source_site_id: Optional[str] = None, dest_site_id: Optional[str] = None,
    item_name: Optional[str] = None, status: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    entries = await _fetch_accounting(cid, "cost_from_transfer", dest_site_id, date_from, date_to, user)
    total_cost = sum(e.get("amount", 0) for e in entries)
    by_site = defaultdict(lambda: {"count": 0, "amount": 0})
    by_month = defaultdict(lambda: {"count": 0, "amount": 0})
    for e in entries:
        sn = e.get("site_name", "Unknown")
        by_site[sn]["count"] += 1
        by_site[sn]["amount"] += e.get("amount", 0)
        m = (e.get("entry_date") or "")[:7]
        if m:
            by_month[m]["count"] += 1
            by_month[m]["amount"] += e.get("amount", 0)
    details = []
    for e in entries[:50]:
        details.append({
            "date": e.get("entry_date", ""),
            "dest_site": e.get("site_name", ""),
            "source_site": e.get("counterpart_site_name", ""),
            "transfer_no": e.get("transfer_no", ""),
            "amount": round(e.get("amount", 0), 2),
            "items": ", ".join(li.get("item_name", "") for li in e.get("line_items", [])[:3]),
        })
    return {
        "kpi_name": "Cost from Transfers",
        "tiles": {
            "total_cost": round(total_cost, 2),
            "total_entries": len(entries),
            "sites_incurring_cost": len(by_site),
        },
        "by_site": sorted([{"site": k, **v} for k, v in by_site.items()], key=lambda x: x["amount"], reverse=True),
        "monthly_trend": [{"month": k, **v} for k, v in sorted(by_month.items())],
        "details": details,
    }


# ═══ KPI 6: VALUATION / DEPRECIATION IMPACT ═══

@router.get("/6-valuation-impact")
async def kpi_valuation_impact(
    source_site_id: Optional[str] = None, dest_site_id: Optional[str] = None,
    item_name: Optional[str] = None, status: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    transfers = await _fetch_transfers(user["company_id"], source_site_id, dest_site_id, item_name, status, date_from, date_to, scope=_ends(user))
    total_base = 0
    total_final = 0
    dep_impact = 0
    app_impact = 0
    dep_count = 0
    app_count = 0
    rows = []
    for t in transfers:
        for li in t.get("line_items", []):
            base = li.get("base_rate", li.get("rate", 0))
            final = li.get("final_rate", li.get("rate", 0))
            qty = li.get("quantity", 0)
            base_val = base * qty
            final_val = final * qty
            total_base += base_val
            total_final += final_val
            adj_type = li.get("adjustment_type", "none")
            adj_pct = li.get("adjustment_pct", 0)
            impact = final_val - base_val
            if adj_type == "depreciation":
                dep_impact += impact
                dep_count += 1
            elif adj_type == "appreciation":
                app_impact += impact
                app_count += 1
            if adj_type != "none":
                rows.append({
                    "transfer_no": t.get("transfer_no", ""),
                    "date": t.get("transfer_date", ""),
                    "item": li.get("item_name", ""),
                    "qty": round(qty, 3),
                    "base_rate": round(base, 2),
                    "type": adj_type,
                    "adj_pct": round(adj_pct, 1),
                    "final_rate": round(final, 2),
                    "base_value": round(base_val, 2),
                    "final_value": round(final_val, 2),
                    "impact": round(impact, 2),
                })
    return {
        "kpi_name": "Valuation & Depreciation Impact",
        "tiles": {
            "total_base_value": round(total_base, 2),
            "total_final_value": round(total_final, 2),
            "net_valuation_impact": round(total_final - total_base, 2),
            "depreciation_impact": round(dep_impact, 2),
            "appreciation_impact": round(app_impact, 2),
            "items_depreciated": dep_count,
            "items_appreciated": app_count,
        },
        "adjusted_items": sorted(rows, key=lambda x: abs(x["impact"]), reverse=True),
    }


# ═══ KPI 7: TRANSFER AGEING / PENDING ═══

@router.get("/7-ageing")
async def kpi_ageing(
    source_site_id: Optional[str] = None, dest_site_id: Optional[str] = None,
    item_name: Optional[str] = None, status: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    # Fetch non-closed transfers
    q = {"company_id": cid, "status": {"$in": ["requested", "approved", "dispatched"]}, **_ends(user)}
    if source_site_id:
        q["source_site_id"] = source_site_id
    if dest_site_id:
        q["destination_site_id"] = dest_site_id
    if date_from:
        q["transfer_date"] = {"$gte": date_from}
    if date_to:
        q.setdefault("transfer_date", {})["$lte"] = date_to
    pending = await db.site_transfers_v2.find(counting(q), {"_id": 0}).sort("transfer_date", 1).to_list(None)

    now = datetime.now(timezone.utc)
    buckets = {"0-3 days": 0, "4-7 days": 0, "8-14 days": 0, "15-30 days": 0, "30+ days": 0}
    rows = []
    total_pending_value = 0
    for t in pending:
        try:
            td = datetime.strptime(t.get("transfer_date", "")[:10], "%Y-%m-%d")
            age = (now - td).days
        except Exception:
            age = 0
        val = t.get("total_amount", 0)
        total_pending_value += val
        if age <= 3:
            buckets["0-3 days"] += 1
        elif age <= 7:
            buckets["4-7 days"] += 1
        elif age <= 14:
            buckets["8-14 days"] += 1
        elif age <= 30:
            buckets["15-30 days"] += 1
        else:
            buckets["30+ days"] += 1
        rows.append({
            "transfer_no": t.get("transfer_no", ""),
            "date": t.get("transfer_date", ""),
            "from": t.get("source_site_name", ""),
            "to": t.get("destination_site_name", ""),
            "status": t["status"],
            "days_pending": age,
            "value": round(val, 2),
        })
    rows.sort(key=lambda x: x["days_pending"], reverse=True)
    return {
        "kpi_name": "Transfer Ageing & Pending",
        "tiles": {
            "total_pending": len(pending),
            "total_pending_value": round(total_pending_value, 2),
            "oldest_days": rows[0]["days_pending"] if rows else 0,
            "critical_30plus": buckets["30+ days"],
        },
        "ageing_buckets": [{"bucket": k, "count": v} for k, v in buckets.items()],
        "data": rows[:50],
    }


# ═══ KPI 8: SOURCE STOCK UTILIZATION ═══

@router.get("/8-stock-utilization")
async def kpi_stock_utilization(
    source_site_id: Optional[str] = None, dest_site_id: Optional[str] = None,
    item_name: Optional[str] = None, status: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    transfers = await _fetch_transfers(cid, source_site_id, dest_site_id, item_name, status, date_from, date_to, scope=_ends(user))

    # Aggregate transferred qty per source_site + item
    transferred = defaultdict(lambda: defaultdict(lambda: {"qty": 0, "value": 0, "unit": "nos"}))
    for t in transfers:
        src = t.get("source_site_id", "")
        src_name = t.get("source_site_name", "")
        for li in t.get("line_items", []):
            iname = li.get("item_name", "Unknown")
            transferred[src][iname]["qty"] += li.get("quantity", 0)
            transferred[src][iname]["value"] += li.get("amount", 0)
            transferred[src][iname]["unit"] = li.get("unit", "nos")
            transferred[src][iname]["site_name"] = src_name

    # Get current stock at those sites (a site-limited person: only his own source sites)
    allowed = site_scope(user).get("site_id", {}).get("$in")
    site_ids = [s for s in transferred if not allowed or s in allowed]
    transferred = {s: transferred[s] for s in site_ids}
    if not site_ids:
        return {"kpi_name": "Source Stock Utilization", "tiles": {"sites_analyzed": 0}, "data": []}

    stocks = await db.inventory_stock.find(
        {"company_id": cid, "site_id": {"$in": site_ids}},
        {"_id": 0}
    ).to_list(None)
    stock_map = defaultdict(lambda: defaultdict(float))
    for s in stocks:
        stock_map[s.get("site_id", "")][s.get("item_name", "")] += s.get("quantity", 0)

    rows = []
    for site_id, items in transferred.items():
        for item_name_key, data in items.items():
            current = stock_map[site_id].get(item_name_key, 0)
            total_original = current + data["qty"]
            pct = round((data["qty"] / total_original) * 100, 1) if total_original > 0 else 0
            rows.append({
                "source_site": data.get("site_name", site_id),
                "item": item_name_key,
                "unit": data["unit"],
                "transferred_qty": round(data["qty"], 3),
                "current_stock": round(current, 3),
                "original_stock": round(total_original, 3),
                "utilization_pct": pct,
                "transferred_value": round(data["value"], 2),
            })
    rows.sort(key=lambda x: x["utilization_pct"], reverse=True)
    high_util = sum(1 for r in rows if r["utilization_pct"] > 50)
    return {
        "kpi_name": "Source Stock Utilization",
        "tiles": {
            "sites_analyzed": len(transferred),
            "items_tracked": len(rows),
            "high_utilization_items": high_util,
            "avg_utilization_pct": round(sum(r["utilization_pct"] for r in rows) / len(rows), 1) if rows else 0,
        },
        "data": rows[:50],
    }


# ═══ CATALOG ═══

@router.get("/catalog")
async def kpi_catalog(user: dict = Depends(get_current_user)):
    return {
        "total": 8,
        "kpis": [
            {"id": 1, "name": "Transfer Summary", "endpoint": "/1-summary", "icon": "clipboard-list", "description": "Total transfers, value, quantity, by status and monthly trend"},
            {"id": 2, "name": "Site-wise Net Volume", "endpoint": "/2-site-volume", "icon": "building-2", "description": "Each site's sent vs received transfers with net value"},
            {"id": 3, "name": "Item-wise Register", "endpoint": "/3-item-register", "icon": "package", "description": "Most transferred items by quantity, value, and frequency"},
            {"id": 4, "name": "Income from Transfers", "endpoint": "/4-income", "icon": "trending-up", "description": "Source site income breakdown from material transfers"},
            {"id": 5, "name": "Cost from Transfers", "endpoint": "/5-cost", "icon": "trending-down", "description": "Destination site cost breakdown from received materials"},
            {"id": 6, "name": "Valuation Impact", "endpoint": "/6-valuation-impact", "icon": "percent", "description": "Depreciation/appreciation impact on transfer values"},
            {"id": 7, "name": "Transfer Ageing", "endpoint": "/7-ageing", "icon": "clock", "description": "Pending/stuck transfers with ageing buckets"},
            {"id": 8, "name": "Stock Utilization", "endpoint": "/8-stock-utilization", "icon": "pie-chart", "description": "% of source stock transferred out per site and item"},
        ],
    }
