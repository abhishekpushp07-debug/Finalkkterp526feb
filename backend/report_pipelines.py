"""
Report MongoDB Aggregation Pipelines — Phase R3/R4
All pipelines start in OFF mode (per-endpoint flag).
Production always serves OLD output until per-endpoint gate passes.

ZERO-RISK guarantee:
  - All pipelines isolated in this module
  - Called ONLY when RPT_<SLUG>_MODE = on (after 7-day shadow + 0 diff gate)
  - Shadow only = sampled background task, OLD always returned
"""
import asyncio
from typing import Optional
from deps import db


async def _agg_one(collection: str, match: dict, group_fields: dict) -> dict:
    """Run a simple aggregation and return first result or empty dict."""
    r = await db[collection].aggregate([
        {"$match": match},
        {"$group": {"_id": None, **group_fields}}
    ]).to_list(1)
    return r[0] if r else {}


def _build_match(cid: str, date_field: str, site_filter: list,
                 from_date: Optional[str], to_date: Optional[str],
                 extra: dict = None) -> dict:
    """Build a standard match filter with IST date boundaries."""
    q = {"company_id": cid}
    if site_filter:
        q["site_id"] = {"$in": site_filter}
    if from_date:
        q[date_field] = {"$gte": from_date}
    if to_date:
        q.setdefault(date_field, {})["$lte"] = to_date
    if extra:
        q.update(extra)
    return q


# ══ RPT-W02: company/money-summary ══════════════════════════════════════
async def pipeline_money_summary(
    cid: str, site_filter: list,
    from_date: Optional[str], to_date: Optional[str]
) -> dict:
    """
    Replace: to_list(10000) for bills + payments + receipts
    With: 4 parallel $group aggregations
    Sort rule: table sorted by net desc (matches old Python sort)
    """
    bq = _build_match(cid, "bill_date",    site_filter, from_date, to_date)
    pq = _build_match(cid, "payment_date", site_filter, from_date, to_date)
    rq = _build_match(cid, "receipt_date", site_filter, from_date, to_date)
    eq = _build_match(cid, "expense_date", site_filter, from_date, to_date)

    # 4 parallel aggregations instead of 4 to_list(10k) calls
    bills_r, pmts_r, rcpts_r, banks_r = await asyncio.gather(
        db.bills.aggregate([
            {"$match": bq},
            {"$group": {"_id": None,
                        "total_due": {"$sum": {"$ifNull": ["$grand_total","$total_amount"]}},
                        "unchecked": {"$sum": {"$cond": [{"$ne": ["$checked_status","checked"]}, 1, 0]}}}}
        ]).to_list(1),
        db.payments.aggregate([
            {"$match": pq},
            {"$group": {"_id": None, "total_paid": {"$sum": "$amount"},
                        "cash": {"$sum": {"$cond": ["$is_cash","$amount",0]}},
                        "bank": {"$sum": {"$cond": [{"$not":"$is_cash"},"$amount",0]}}}}
        ]).to_list(1),
        db.govt_receipts.aggregate([
            {"$match": rq},
            {"$group": {"_id": None, "total_received": {"$sum": "$net_amount"}}}
        ]).to_list(1),
        db.bank_accounts.find({"company_id": cid, "status": "active"}, {"_id":0,"opening_balance":1}).to_list(100),
    )
    b   = bills_r[0] if bills_r else {}
    p   = pmts_r[0]  if pmts_r  else {}
    rc  = rcpts_r[0] if rcpts_r else {}
    banks_bal = sum(bk.get("opening_balance",0) for bk in banks_r)

    # Site breakdown via $group
    site_pipeline = [
        {"$match": bq},
        {"$group": {"_id": "$site_id",
                    "due": {"$sum": {"$ifNull": ["$grand_total","$total_amount"]}},
                    "unchecked": {"$sum": {"$cond": [{"$ne":["$checked_status","checked"]},1,0]}}}}
    ]
    site_pay_pipeline = [
        {"$match": pq},
        {"$group": {"_id": "$site_id", "paid": {"$sum": "$amount"}}}
    ]
    site_rec_pipeline = [
        {"$match": rq},
        {"$group": {"_id": "$site_id", "received": {"$sum": "$net_amount"}}}
    ]
    site_bills_r, site_pmts_r, site_rcpts_r, site_docs = await asyncio.gather(
        db.bills.aggregate(site_pipeline).to_list(500),
        db.payments.aggregate(site_pay_pipeline).to_list(500),
        db.govt_receipts.aggregate(site_rec_pipeline).to_list(500),
        db.sites.find({"company_id": cid}, {"_id":0,"id":1,"name":1}).to_list(500),
    )
    site_map = {s["id"]: s["name"] for s in site_docs}
    site_data = {}
    for row in site_bills_r:
        sid = row["_id"]
        site_data.setdefault(sid, {})
        site_data[sid]["due"] = row["due"]; site_data[sid]["unchecked"] = row["unchecked"]
    for row in site_pmts_r:
        sid = row["_id"]
        site_data.setdefault(sid, {})
        site_data[sid]["paid"] = row.get("paid", 0)
    for row in site_rcpts_r:
        sid = row["_id"]
        site_data.setdefault(sid, {})
        site_data[sid]["received"] = row.get("received", 0)

    rows = []
    for sid, v in site_data.items():
        if not sid: continue
        due = v.get("due", 0); paid = v.get("paid", 0); received = v.get("received", 0)
        rows.append({
            "site": site_map.get(sid, "Unknown"),
            "received": received, "paid": paid,
            "due": due - paid + received,
            "net": received - paid,
            "unchecked": v.get("unchecked", 0),
        })

    t_due = b.get("total_due", 0); t_paid = p.get("total_paid", 0); t_received = rc.get("total_received", 0)
    return {
        "tiles": {
            "total_received": round(t_received, 2),
            "total_paid":     round(t_paid, 2),
            "total_due":      round(t_due, 2),
            "bank_balance":   round(banks_bal, 2),
            "cash_balance":   0,
        },
        "table": sorted(rows, key=lambda x: x["net"], reverse=True)
    }


# ══ RPT-W04: suppliers/due-summary ══════════════════════════════════════
async def pipeline_due_summary(
    cid: str, site_filter: list,
    from_date: Optional[str], to_date: Optional[str]
) -> dict:
    """Replace to_list(50k) bills + to_list(50k) payments with $group per party."""
    bq = _build_match(cid, "bill_date",    site_filter, from_date, to_date)
    pq = _build_match(cid, "payment_date", site_filter, from_date, to_date)

    bills_by_party, pmts_by_party, parties = await asyncio.gather(
        db.bills.aggregate([
            {"$match": bq},
            {"$group": {"_id": "$party_id",
                        "total_billed": {"$sum": {"$ifNull":["$grand_total","$total_amount"]}},
                        "count": {"$sum": 1}}}
        ]).to_list(5000),
        db.payments.aggregate([
            {"$match": pq},
            {"$group": {"_id": "$party_id", "total_paid": {"$sum": "$amount"}}}
        ]).to_list(5000),
        db.parties.find({"company_id": cid}, {"_id":0,"id":1,"name":1,"party_type":1}).to_list(5000),
    )
    party_map = {p["id"]: p for p in parties}
    pay_map   = {r["_id"]: r["total_paid"] for r in pmts_by_party}

    suppliers = []
    for row in bills_by_party:
        pid = row["_id"]
        if not pid: continue
        billed = row["total_billed"]; paid = pay_map.get(pid, 0)
        pinfo  = party_map.get(pid, {})
        suppliers.append({
            "party_id":    pid,
            "party_name":  pinfo.get("name","Unknown"),
            "party_type":  pinfo.get("party_type",""),
            "total_billed":round(billed,2),
            "total_paid":  round(paid,2),
            "outstanding": round(billed - paid, 2),
        })
    suppliers.sort(key=lambda x: x["outstanding"], reverse=True)
    return {
        "suppliers":    suppliers,
        "total_billed": round(sum(r["total_billed"] for r in suppliers), 2),
        "total_paid":   round(sum(r["total_paid"]   for r in suppliers), 2),
        "outstanding":  round(sum(r["outstanding"]  for r in suppliers), 2),
    }


# ══ RPT-W06: expense-reports/summary ════════════════════════════════════
async def pipeline_expense_summary(
    cid: str, site_filter: list,
    from_date: Optional[str], to_date: Optional[str]
) -> dict:
    """Replace to_list(10k) expenses with $group by category + site."""
    eq = _build_match(cid, "expense_date", site_filter, from_date, to_date)
    bq = _build_match(cid, "bill_date",    site_filter, from_date, to_date)

    by_cat, by_site, total_r = await asyncio.gather(
        db.expenses.aggregate([
            {"$match": eq},
            {"$group": {"_id": "$expense_type", "total": {"$sum": "$amount"}, "count": {"$sum": 1}}}
        ]).to_list(500),
        db.expenses.aggregate([
            {"$match": eq},
            {"$group": {"_id": "$site_id", "total": {"$sum": "$amount"}}}
        ]).to_list(500),
        db.expenses.aggregate([
            {"$match": eq},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}, "count": {"$sum": 1}}}
        ]).to_list(1),
    )
    total = total_r[0] if total_r else {}
    return {
        "total_expenses": round(total.get("total", 0), 2),
        "total_count":    total.get("count", 0),
        "by_category":    [{"category": r["_id"] or "Other", "total": round(r["total"],2), "count": r["count"]} for r in sorted(by_cat, key=lambda x: x["total"], reverse=True)],
        "by_site":        [{"site_id": r["_id"], "total": round(r["total"],2)} for r in sorted(by_site, key=lambda x: x["total"], reverse=True)],
    }


# ══ RPT-W07: inventory-reports/valuation ════════════════════════════════
async def pipeline_inventory_valuation(cid: str) -> dict:
    """Replace to_list(10k) stock with $group by item."""
    stock_r = await db.inventory_stock.aggregate([
        {"$match": {"company_id": cid, "quantity": {"$gt": 0}}},
        {"$group": {"_id": "$item_id",
                    "total_qty":   {"$sum": "$quantity"},
                    "total_value": {"$sum": {"$multiply": ["$quantity","$average_rate"]}},
                    "sites":       {"$sum": 1}}}
    ]).to_list(2000)

    item_ids = [r["_id"] for r in stock_r if r["_id"]]
    items = await db.items.find({"id": {"$in": item_ids}}, {"_id":0,"id":1,"name":1,"unit":1}).to_list(2000)
    item_map = {i["id"]: i for i in items}

    rows = []
    for r in stock_r:
        if not r["_id"]: continue
        info = item_map.get(r["_id"], {})
        rows.append({
            "item_id":    r["_id"],
            "item_name":  info.get("name","Unknown"),
            "unit":       info.get("unit",""),
            "total_qty":  round(r["total_qty"],2),
            "total_value":round(r["total_value"],2),
        })
    rows.sort(key=lambda x: x["total_value"], reverse=True)
    return {
        "total_value": round(sum(r["total_value"] for r in rows), 2),
        "by_item":     rows,
        "by_site":     [],  # site-level aggregation separate endpoint
    }


# ══ RPT-W08: detailed-reports/bills ═════════════════════════════════════
async def pipeline_bills_detail(
    cid: str, site_filter: list,
    from_date: Optional[str], to_date: Optional[str],
    page: int = 1, limit: int = 50,
    cursor_date: str = None, cursor_id: str = None
) -> dict:
    """Cursor-based bills list — already uses indexes, add projection."""
    q = _build_match(cid, "bill_date", site_filter, from_date, to_date)
    if cursor_date and cursor_id:
        q["$or"] = [{"bill_date": {"$lt": cursor_date}},
                    {"bill_date": cursor_date, "_id": {"$lt": cursor_id}}]
        skip = 0
    else:
        skip = (page - 1) * limit

    total, bills = await asyncio.gather(
        db.bills.count_documents(q),
        db.bills.find(q, {"_id": 1, "line_items": 0}).sort([("bill_date",-1),("_id",-1)]).skip(skip).limit(limit).to_list(limit)
    )
    for b in bills: b.pop("_id", None)
    return {"bills": bills, "total": total, "page": page, "limit": limit, "pages": max(1,-(-total//limit))}
