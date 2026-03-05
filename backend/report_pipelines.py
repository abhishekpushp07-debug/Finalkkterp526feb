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
from feature_flags import flag_enabled


def _bill_transfer_exclude():
    """Returns extra filter to exclude site_transfer_bill when S3 flag is active."""
    if flag_enabled("S3_PIPELINE_EXCLUDE_TRANSFERS_V1"):
        return {"bill_type": {"$ne": "site_transfer_bill"}}
    return {}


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
    bq = _build_match(cid, "bill_date",    site_filter, from_date, to_date, _bill_transfer_exclude())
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
    bq = _build_match(cid, "bill_date",    site_filter, from_date, to_date, _bill_transfer_exclude())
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


# ══ RPT-A1: suppliers/due-summary ════════════════════════════════════════
async def pipeline_supplier_due_summary(
    cid: str, site_filter: list, supplier_filter: list,
    from_date: Optional[str], to_date: Optional[str]
) -> dict:
    """Replace N+1 party loop with single $group aggregation."""
    bq = _build_match(cid, "bill_date", site_filter, from_date, to_date, _bill_transfer_exclude())
    pq = _build_match(cid, "payment_date", site_filter, from_date, to_date)
    if supplier_filter:
        bq["party_id"] = {"$in": supplier_filter}
        pq["party_id"] = {"$in": supplier_filter}

    bills_agg, pmts_agg, parties = await asyncio.gather(
        db.bills.aggregate([
            {"$match": bq},
            {"$group": {
                "_id": "$party_id",
                "billed": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}},
                "unchecked": {"$sum": {"$cond": [{"$ne": ["$checked_status", "checked"]},
                              {"$ifNull": ["$grand_total", "$total_amount"]}, 0]}},
                "oldest_date": {"$min": "$bill_date"},
                "count": {"$sum": 1}
            }}
        ]).to_list(5000),
        db.payments.aggregate([
            {"$match": pq},
            {"$group": {"_id": "$party_id", "paid": {"$sum": "$amount"}, "last_payment": {"$max": "$payment_date"}}}
        ]).to_list(5000),
        db.parties.find(
            {"company_id": cid, "party_type": {"$in": ["supplier", "subcontractor", "labour_contractor"]}, "status": "active"},
            {"_id": 0, "id": 1, "name": 1, "party_type": 1, "opening_balance": 1, "opening_balance_type": 1}
        ).to_list(5000),
    )

    party_map = {p["id"]: p for p in parties}
    bills_map = {r["_id"]: r for r in bills_agg}
    pmts_map = {r["_id"]: r for r in pmts_agg}

    results = []
    total_due = total_bills = total_paid = unchecked_amt = 0

    for p in parties:
        if supplier_filter and p["id"] not in supplier_filter:
            continue
        b = bills_map.get(p["id"], {})
        pm = pmts_map.get(p["id"], {})
        billed = b.get("billed", 0)
        paid = pm.get("paid", 0)
        ob = p.get("opening_balance", 0) * (1 if p.get("opening_balance_type") != "cr" else -1)
        due = ob + billed - paid
        unc = b.get("unchecked", 0)

        if billed > 0 or paid > 0 or abs(due) > 0:
            results.append({
                "supplier": p["name"], "type": p.get("party_type", ""),
                "bills": billed, "paid": paid, "due": due,
                "oldest_due_days": 0, "last_payment": pm.get("last_payment", ""), "unchecked": unc
            })
            total_due += due
            total_bills += billed
            total_paid += paid
            unchecked_amt += unc

    results.sort(key=lambda x: abs(x["due"]), reverse=True)
    return {
        "tiles": {"total_due": total_due, "total_bills": total_bills, "total_paid": total_paid, "unchecked_amount": unchecked_amt},
        "table": results
    }


# ══ RPT-B1: sites/money-snapshot ═════════════════════════════════════════
async def pipeline_site_money_snapshot(
    cid: str, site_filter: list,
    from_date: Optional[str], to_date: Optional[str]
) -> dict:
    """Replace N site loops with 3 parallel $group aggregations."""
    rq = _build_match(cid, "receipt_date", site_filter, from_date, to_date)
    bq = _build_match(cid, "bill_date", site_filter, from_date, to_date, _bill_transfer_exclude())
    pq = _build_match(cid, "payment_date", site_filter, from_date, to_date)

    rcpts_by_site, bills_by_site, pmts_by_site, sites = await asyncio.gather(
        db.govt_receipts.aggregate([
            {"$match": rq},
            {"$group": {"_id": "$site_id", "received": {"$sum": "$net_amount"}}}
        ]).to_list(500),
        db.bills.aggregate([
            {"$match": bq},
            {"$group": {
                "_id": "$site_id",
                "billed": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}},
                "unchecked": {"$sum": {"$cond": [{"$ne": ["$checked_status", "checked"]},
                              {"$ifNull": ["$grand_total", "$total_amount"]}, 0]}}
            }}
        ]).to_list(500),
        db.payments.aggregate([
            {"$match": pq},
            {"$group": {"_id": "$site_id", "paid": {"$sum": "$amount"}}}
        ]).to_list(500),
        db.sites.find({"company_id": cid, "status": "active"}, {"_id": 0, "id": 1, "name": 1}).to_list(500),
    )

    site_map = {s["id"]: s["name"] for s in sites}
    rcpt_map = {r["_id"]: r["received"] for r in rcpts_by_site}
    bill_map = {r["_id"]: r for r in bills_by_site}
    pmt_map = {r["_id"]: r["paid"] for r in pmts_by_site}

    total_received = total_paid = total_due = 0
    rows = []

    for site in sites:
        if site_filter and site["id"] not in site_filter:
            continue
        sid = site["id"]
        received = rcpt_map.get(sid, 0)
        b = bill_map.get(sid, {})
        billed = b.get("billed", 0)
        paid = pmt_map.get(sid, 0)
        due = billed - paid
        unc = b.get("unchecked", 0)

        if received > 0 or billed > 0 or paid > 0:
            rows.append({"site": site["name"], "received": received, "paid": paid, "due": due, "net": received - paid, "unchecked": unc})
            total_received += received
            total_paid += paid
            total_due += due

    return {
        "tiles": {"received": total_received, "paid": total_paid, "due": total_due, "net": total_received - total_paid},
        "table": sorted(rows, key=lambda x: x["net"], reverse=True)
    }


# ══ RPT-B2: sites/cost-split ═════════════════════════════════════════════
async def pipeline_site_cost_split(
    cid: str, site_filter: list,
    from_date: Optional[str], to_date: Optional[str]
) -> dict:
    """Replace N site loops with $group by site + bill_type."""
    bq = _build_match(cid, "bill_date", site_filter, from_date, to_date, _bill_transfer_exclude())
    eq = _build_match(cid, "expense_date", site_filter, from_date, to_date, {"expense_type": {"$ne": "salary"}})

    bills_agg, exps_agg, sites = await asyncio.gather(
        db.bills.aggregate([
            {"$match": bq},
            {"$group": {
                "_id": {"site": "$site_id", "type": "$bill_type"},
                "total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}
            }}
        ]).to_list(2000),
        db.expenses.aggregate([
            {"$match": eq},
            {"$group": {"_id": "$site_id", "total": {"$sum": "$amount"}}}
        ]).to_list(500),
        db.sites.find({"company_id": cid, "status": "active"}, {"_id": 0, "id": 1, "name": 1}).to_list(500),
    )

    site_map = {s["id"]: s["name"] for s in sites}
    exp_map = {r["_id"]: r["total"] for r in exps_agg}

    # Build per-site cost breakdown
    site_costs = {}
    for r in bills_agg:
        sid = r["_id"]["site"]
        btype = r["_id"]["type"]
        site_costs.setdefault(sid, {"material": 0, "labour": 0, "subcontract": 0, "other": 0})
        if btype == "supplier_bill":
            site_costs[sid]["material"] += r["total"]
        elif btype == "labour_bill":
            site_costs[sid]["labour"] += r["total"]
        elif btype == "subcontractor_bill":
            site_costs[sid]["subcontract"] += r["total"]
        elif btype != "site_transfer_bill":
            site_costs[sid]["other"] += r["total"]

    t_mat = t_lab = t_sub = t_other = 0
    rows = []

    for site in sites:
        if site_filter and site["id"] not in site_filter:
            continue
        sid = site["id"]
        c = site_costs.get(sid, {"material": 0, "labour": 0, "subcontract": 0, "other": 0})
        exp_total = exp_map.get(sid, 0)
        c["other"] += exp_total

        if c["material"] or c["labour"] or c["subcontract"] or c["other"]:
            total = c["material"] + c["labour"] + c["subcontract"] + c["other"]
            rows.append({"site": site["name"], **c, "total": total})
            t_mat += c["material"]
            t_lab += c["labour"]
            t_sub += c["subcontract"]
            t_other += c["other"]

    return {
        "tiles": {"material": t_mat, "labour": t_lab, "subcontract": t_sub, "other": t_other},
        "table": sorted(rows, key=lambda x: x["total"], reverse=True)
    }


# ══ RPT-B4: sites/due-snapshot ═══════════════════════════════════════════
async def pipeline_site_due_snapshot(cid: str, site_filter: list) -> dict:
    """Replace N site loops with $group by site + type."""
    bq = {"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}}
    pq = {"company_id": cid}
    if site_filter:
        bq["site_id"] = {"$in": site_filter}
        pq["site_id"] = {"$in": site_filter}

    bills_agg, pmts_agg, sites = await asyncio.gather(
        db.bills.aggregate([
            {"$match": bq},
            {"$group": {
                "_id": {"site": "$site_id", "type": "$bill_type"},
                "total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}
            }}
        ]).to_list(2000),
        db.payments.aggregate([
            {"$match": pq},
            {"$group": {
                "_id": {"site": "$site_id", "type": "$payment_type"},
                "total": {"$sum": "$amount"}
            }}
        ]).to_list(2000),
        db.sites.find({"company_id": cid, "status": "active"}, {"_id": 0, "id": 1, "name": 1}).to_list(500),
    )

    site_map = {s["id"]: s["name"] for s in sites}

    # Build per-site due breakdown
    site_bills = {}
    for r in bills_agg:
        sid = r["_id"]["site"]
        btype = r["_id"]["type"]
        site_bills.setdefault(sid, {})
        site_bills[sid][btype] = r["total"]

    site_pmts = {}
    for r in pmts_agg:
        sid = r["_id"]["site"]
        ptype = r["_id"]["type"]
        site_pmts.setdefault(sid, {})
        site_pmts[sid][ptype] = r["total"]

    rows = []
    for site in sites:
        if site_filter and site["id"] not in site_filter:
            continue
        sid = site["id"]
        b = site_bills.get(sid, {})
        p = site_pmts.get(sid, {})
        sup_due = b.get("supplier_bill", 0) - p.get("supplier_payment", 0)
        lab_due = b.get("labour_bill", 0) - p.get("labour_payment", 0)
        sub_due = b.get("subcontractor_bill", 0) - p.get("subcontractor_payment", 0)

        if sup_due or lab_due or sub_due:
            rows.append({"site": site["name"], "suppliers_due": sup_due, "labour_due": lab_due,
                        "subcontract_due": sub_due, "total_due": sup_due + lab_due + sub_due})

    return {"table": sorted(rows, key=lambda x: x["total_due"], reverse=True)}


# ══ RPT-B5: sites/unchecked-control ══════════════════════════════════════
async def pipeline_site_unchecked_control(cid: str, site_filter: list) -> dict:
    """Replace N×4 count queries with 4 parallel $group aggregations."""
    match_base = {"company_id": cid, "checked_status": {"$ne": "checked"}}
    if site_filter:
        match_base["site_id"] = {"$in": site_filter}

    ch_agg, bi_agg, pa_agg, st_agg, sites = await asyncio.gather(
        db.challans.aggregate([{"$match": match_base}, {"$group": {"_id": "$site_id", "count": {"$sum": 1}}}]).to_list(500),
        db.bills.aggregate([{"$match": match_base}, {"$group": {"_id": "$site_id", "count": {"$sum": 1}}}]).to_list(500),
        db.payments.aggregate([{"$match": match_base}, {"$group": {"_id": "$site_id", "count": {"$sum": 1}}}]).to_list(500),
        db.stock_transactions.aggregate([{"$match": match_base}, {"$group": {"_id": "$site_id", "count": {"$sum": 1}}}]).to_list(500),
        db.sites.find({"company_id": cid, "status": "active"}, {"_id": 0, "id": 1, "name": 1}).to_list(500),
    )

    ch_map = {r["_id"]: r["count"] for r in ch_agg}
    bi_map = {r["_id"]: r["count"] for r in bi_agg}
    pa_map = {r["_id"]: r["count"] for r in pa_agg}
    st_map = {r["_id"]: r["count"] for r in st_agg}

    rows = []
    for site in sites:
        if site_filter and site["id"] not in site_filter:
            continue
        sid = site["id"]
        ch_c = ch_map.get(sid, 0)
        bi_c = bi_map.get(sid, 0)
        pa_c = pa_map.get(sid, 0)
        st_c = st_map.get(sid, 0)
        rows.append({"site": site["name"], "challans": ch_c, "bills": bi_c, "payments": pa_c,
                    "inventory": st_c, "total": ch_c + bi_c + pa_c + st_c})

    return {"table": sorted(rows, key=lambda x: x["total"], reverse=True)}


# ══ RPT-C1: people/party-summary ═════════════════════════════════════════
async def pipeline_party_summary(
    cid: str, party_filter: list, site_filter: list, party_type_filter: list,
    from_date: Optional[str], to_date: Optional[str]
) -> dict:
    """Replace N party loops with parallel $group aggregations."""
    pq = {"company_id": cid, "status": "active"}
    if party_filter:
        pq["id"] = {"$in": party_filter}
    if party_type_filter:
        pq["party_type"] = {"$in": party_type_filter}

    bq = _build_match(cid, "bill_date", site_filter, from_date, to_date, {"bill_type": {"$ne": "site_transfer_bill"}})
    payq = _build_match(cid, "payment_date", site_filter, from_date, to_date)

    bills_agg, pmts_agg, parties = await asyncio.gather(
        db.bills.aggregate([
            {"$match": bq},
            {"$group": {
                "_id": "$party_id",
                "billed": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}},
                "unchecked": {"$sum": {"$cond": [{"$ne": ["$checked_status", "checked"]},
                              {"$ifNull": ["$grand_total", "$total_amount"]}, 0]}},
                "last_bill": {"$max": "$bill_date"}
            }}
        ]).to_list(5000),
        db.payments.aggregate([
            {"$match": payq},
            {"$group": {"_id": "$party_id", "paid": {"$sum": "$amount"}, "last_pmt": {"$max": "$payment_date"}}}
        ]).to_list(5000),
        db.parties.find(pq, {"_id": 0}).to_list(5000),
    )

    bills_map = {r["_id"]: r for r in bills_agg}
    pmts_map = {r["_id"]: r for r in pmts_agg}

    total_bills = total_paid = total_due = total_unc = 0
    rows = []

    for p in parties:
        b = bills_map.get(p["id"], {})
        pm = pmts_map.get(p["id"], {})
        billed = b.get("billed", 0)
        paid = pm.get("paid", 0)
        due = billed - paid + p.get("opening_balance", 0) * (1 if p.get("opening_balance_type") != "cr" else -1)
        unc = b.get("unchecked", 0)
        last = max(b.get("last_bill", ""), pm.get("last_pmt", ""))

        if billed or paid or abs(due) > 0:
            rows.append({"party": p["name"], "type": p.get("party_type", ""), "bills": billed, "paid": paid,
                        "due": due, "last_activity": last, "unchecked": unc})
            total_bills += billed
            total_paid += paid
            total_due += due
            total_unc += unc

    rows.sort(key=lambda x: abs(x["due"]), reverse=True)
    return {
        "tiles": {"total_bills": total_bills, "total_paid": total_paid, "total_due": total_due, "unchecked": total_unc},
        "table": rows
    }


# ══ RPT-D4: company/where-money-went ═════════════════════════════════════
async def pipeline_where_money_went(
    cid: str, site_filter: list,
    from_date: Optional[str], to_date: Optional[str]
) -> dict:
    """Replace 6+ to_list calls with parallel $group aggregations."""
    bq = _build_match(cid, "bill_date", site_filter, from_date, to_date)
    eq = _build_match(cid, "expense_date", site_filter, from_date, to_date, {"expense_type": {"$ne": "salary"}})
    spq = _build_match(cid, "payment_date", None, from_date, to_date)

    bills_agg, exps_agg, sal_agg, roz_agg, p2_agg, bg_agg = await asyncio.gather(
        db.bills.aggregate([
            {"$match": bq},
            {"$group": {
                "_id": "$bill_type",
                "amount": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}},
                "unchecked": {"$sum": {"$cond": [{"$ne": ["$checked_status", "checked"]},
                              {"$ifNull": ["$grand_total", "$total_amount"]}, 0]}}
            }}
        ]).to_list(20),
        db.expenses.aggregate([
            {"$match": eq},
            {"$group": {"_id": "$category", "amount": {"$sum": "$amount"},
                       "unchecked": {"$sum": {"$cond": [{"$ne": ["$checked_status", "checked"]}, "$amount", 0]}}}}
        ]).to_list(100),
        db.salary_payments.aggregate([
            {"$match": spq},
            {"$group": {"_id": None, "amount": {"$sum": "$amount"}}}
        ]).to_list(1),
        db.roznamcha_expenses.aggregate([
            {"$match": {"company_id": cid, **({"site_id": {"$in": site_filter}} if site_filter else {})}},
            {"$group": {"_id": None, "amount": {"$sum": "$amount"}}}
        ]).to_list(1),
        db.p2_deals.aggregate([
            {"$match": _build_match(cid, "deal_date", site_filter, from_date, to_date)},
            {"$group": {"_id": None, "amount": {"$sum": "$commission_amount"}}}
        ]).to_list(1),
        db.bg_expenses.aggregate([
            {"$match": _build_match(cid, "expense_date", site_filter, from_date, to_date)},
            {"$group": {"_id": None, "amount": {"$sum": "$amount"}}}
        ]).to_list(1),
    )

    type_labels = {
        "supplier_bill": "Material / Supplier", "labour_bill": "Labour",
        "subcontractor_bill": "Subcontractor", "staff_claim": "Staff Claims",
        "office_expense": "Office Expense", "site_transfer_bill": "Site Transfers (Internal)",
    }

    costs = {}
    for r in bills_agg:
        label = type_labels.get(r["_id"], r["_id"] or "Other Bills")
        costs[label] = {"amount": r["amount"], "unchecked": r["unchecked"]}

    for r in exps_agg:
        label = r["_id"] or "Daily Kharch"
        costs.setdefault(label, {"amount": 0, "unchecked": 0})
        costs[label]["amount"] += r["amount"]
        costs[label]["unchecked"] += r.get("unchecked", 0)

    if sal_agg and sal_agg[0].get("amount"):
        costs["Salaries"] = {"amount": sal_agg[0]["amount"], "unchecked": 0}
    if roz_agg and roz_agg[0].get("amount"):
        costs["Roznamcha / Wallet"] = {"amount": roz_agg[0]["amount"], "unchecked": 0}
    if p2_agg and p2_agg[0].get("amount"):
        costs["P2 Commission"] = {"amount": p2_agg[0]["amount"], "unchecked": 0}
    if bg_agg and bg_agg[0].get("amount"):
        costs["BG Charges"] = {"amount": bg_agg[0]["amount"], "unchecked": 0}

    rows = sorted([{"cost_head": k, "amount": round(v["amount"], 2), "sites_count": 0,
                   "unchecked": round(v["unchecked"], 2)} for k, v in costs.items()],
                  key=lambda x: x["amount"], reverse=True)
    grand_total = sum(r["amount"] for r in rows)

    return {"tiles": {"grand_total": round(grand_total, 2), "categories": len(rows)}, "table": rows}


# ══ RPT-D5: company/cashflow ═════════════════════════════════════════════
async def pipeline_cashflow(
    cid: str, site_filter: list,
    from_date: Optional[str], to_date: Optional[str]
) -> dict:
    """Replace 6+ to_list calls with parallel $group aggregations."""
    rq = _build_match(cid, "receipt_date", site_filter, from_date, to_date)
    oiq = _build_match(cid, "income_date", site_filter, from_date, to_date)
    pq = _build_match(cid, "payment_date", site_filter, from_date, to_date)
    spq = _build_match(cid, "payment_date", None, from_date, to_date)
    eq = _build_match(cid, "expense_date", site_filter, from_date, to_date, {"expense_type": {"$ne": "salary"}})

    rcpts, other_in, pmts, sal, dk, roz, bg = await asyncio.gather(
        db.govt_receipts.aggregate([{"$match": rq}, {"$group": {"_id": None, "total": {"$sum": "$net_amount"}}}]).to_list(1),
        db.other_income.aggregate([{"$match": oiq}, {"$group": {"_id": None, "total": {"$sum": "$total_amount"}}}]).to_list(1),
        db.payments.aggregate([{"$match": pq}, {"$group": {"_id": None, "total": {"$sum": "$amount"}}}]).to_list(1),
        db.salary_payments.aggregate([{"$match": spq}, {"$group": {"_id": None, "total": {"$sum": "$amount"}}}]).to_list(1),
        db.expenses.aggregate([{"$match": eq}, {"$group": {"_id": None, "total": {"$sum": "$amount"}}}]).to_list(1),
        db.roznamcha_expenses.aggregate([
            {"$match": {"company_id": cid, **({"site_id": {"$in": site_filter}} if site_filter else {})}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1),
        db.bg_expenses.aggregate([
            {"$match": _build_match(cid, "expense_date", site_filter, from_date, to_date)},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1),
    )

    money_in = round((rcpts[0]["total"] if rcpts else 0), 2)
    other_income = round((other_in[0]["total"] if other_in else 0), 2)
    total_in = money_in + other_income

    pay_out = round((pmts[0]["total"] if pmts else 0), 2)
    sal_out = round((sal[0]["total"] if sal else 0), 2)
    dk_out = round((dk[0]["total"] if dk else 0), 2)
    roz_out = round((roz[0]["total"] if roz else 0), 2)
    bg_out = round((bg[0]["total"] if bg else 0), 2)
    total_out = pay_out + sal_out + dk_out + roz_out + bg_out
    net_cash = total_in - total_out

    return {
        "tiles": {"money_in": total_in, "money_out": round(total_out, 2), "net_cash": round(net_cash, 2),
                  "govt_receipts": money_in, "other_income": other_income},
        "table": [
            {"item": "Govt Receipts (Net)", "category": "Cash In", "amount": money_in},
            {"item": "Other Income Received", "category": "Cash In", "amount": other_income},
            {"item": "Payments to Parties", "category": "Cash Out", "amount": pay_out},
            {"item": "Salary Payments", "category": "Cash Out", "amount": sal_out},
            {"item": "Daily Kharch", "category": "Cash Out", "amount": dk_out},
            {"item": "Roznamcha / Wallet", "category": "Cash Out", "amount": roz_out},
            {"item": "BG Charges", "category": "Cash Out", "amount": bg_out},
            {"item": "Net Cash Flow", "category": "Net", "amount": round(net_cash, 2)},
        ]
    }


# ══ RPT-E1: payments/summary ═════════════════════════════════════════════
async def pipeline_payment_summary(
    cid: str, site_filter: list, party_filter: list, bank_filter: list,
    from_date: Optional[str], to_date: Optional[str]
) -> dict:
    """Replace to_list(10k) with $group aggregation."""
    pq = _build_match(cid, "payment_date", site_filter, from_date, to_date)
    if party_filter:
        pq["party_id"] = {"$in": party_filter}
    if bank_filter:
        pq["bank_account_id"] = {"$in": bank_filter}

    agg_result, parties, sites = await asyncio.gather(
        db.payments.aggregate([
            {"$match": pq},
            {"$group": {
                "_id": None,
                "total": {"$sum": "$amount"},
                "count": {"$sum": 1},
                "cash": {"$sum": {"$cond": ["$is_cash", "$amount", 0]}},
                "bank": {"$sum": {"$cond": [{"$not": "$is_cash"}, "$amount", 0]}},
                "unchecked": {"$sum": {"$cond": [{"$ne": ["$checked_status", "checked"]}, "$amount", 0]}}
            }}
        ]).to_list(1),
        db.parties.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(5000),
        db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(500),
    )

    agg = agg_result[0] if agg_result else {}
    total = agg.get("total", 0)
    count = agg.get("count", 0)

    # Get recent payments for table (limit 500)
    recent = await db.payments.find(pq, {"_id": 0}).sort("payment_date", -1).limit(500).to_list(500)
    party_map = {p["id"]: p["name"] for p in parties}
    site_map = {s["id"]: s["name"] for s in sites}

    rows = [{"date": p.get("payment_date"), "site": site_map.get(p.get("site_id"), ""),
             "paid_to": party_map.get(p.get("party_id"), ""), "type": p.get("payment_type", ""),
             "amount": p.get("amount", 0), "status": p.get("checked_status", "unchecked")} for p in recent]

    return {
        "tiles": {"total_paid": total, "unchecked_paid": agg.get("unchecked", 0), "count": count,
                  "avg_payment": round(total / count, 0) if count else 0,
                  "bank_paid": agg.get("bank", 0), "cash_paid": agg.get("cash", 0)},
        "table": rows
    }


# ══ RPT-E3: payments/by-party-type ═══════════════════════════════════════
async def pipeline_payments_by_party_type(
    cid: str, site_filter: list,
    from_date: Optional[str], to_date: Optional[str]
) -> dict:
    """Replace to_list + Python grouping with $group by party_type."""
    pq = _build_match(cid, "payment_date", site_filter, from_date, to_date)

    agg_result = await db.payments.aggregate([
        {"$match": pq},
        {"$group": {
            "_id": "$party_type",
            "paid": {"$sum": "$amount"},
            "count": {"$sum": 1},
            "unchecked": {"$sum": {"$cond": [{"$ne": ["$checked_status", "checked"]}, "$amount", 0]}}
        }}
    ]).to_list(20)

    tiles = {}
    rows = []
    for r in agg_result:
        pt = (r["_id"] or "other").replace("_", " ").title()
        rows.append({"party_type": pt, "paid": r["paid"], "count": r["count"],
                    "top_party": "", "top_site": "", "unchecked": r["unchecked"]})
        tiles[pt.lower().replace(" ", "_") + "_paid"] = r["paid"]

    return {"tiles": tiles, "table": sorted(rows, key=lambda x: x["paid"], reverse=True)}


# ══ RPT-E4: payments/due-vs-paid ═════════════════════════════════════════
async def pipeline_due_vs_paid(
    cid: str, site_filter: list, party_filter: list,
    from_date: Optional[str], to_date: Optional[str]
) -> dict:
    """Replace N party loops with parallel $group aggregations."""
    bq = {"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}}
    pq = _build_match(cid, "payment_date", site_filter, from_date, to_date)
    if site_filter:
        bq["site_id"] = {"$in": site_filter}

    bills_agg, pmts_agg, parties = await asyncio.gather(
        db.bills.aggregate([
            {"$match": bq},
            {"$group": {"_id": "$party_id", "billed": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}}
        ]).to_list(5000),
        db.payments.aggregate([
            {"$match": pq},
            {"$group": {"_id": "$party_id", "paid": {"$sum": "$amount"}, "last": {"$max": "$payment_date"}}}
        ]).to_list(5000),
        db.parties.find(
            {"company_id": cid, "party_type": {"$in": ["supplier", "subcontractor", "labour_contractor"]}, "status": "active"},
            {"_id": 0, "id": 1, "name": 1, "opening_balance": 1, "opening_balance_type": 1}
        ).to_list(5000),
    )

    bills_map = {r["_id"]: r["billed"] for r in bills_agg}
    pmts_map = {r["_id"]: r for r in pmts_agg}

    total_due = total_paid = 0
    rows = []

    for p in parties:
        if party_filter and p["id"] not in party_filter:
            continue
        billed = bills_map.get(p["id"], 0)
        pm = pmts_map.get(p["id"], {})
        paid_period = pm.get("paid", 0)
        ob = p.get("opening_balance", 0) * (1 if p.get("opening_balance_type") != "cr" else -1)
        due = billed - paid_period + ob

        if billed or paid_period or abs(due) > 0:
            rows.append({"party": p["name"], "due": due, "paid_period": paid_period,
                        "remaining": due, "last_paid": pm.get("last", "")})
            total_due += due
            total_paid += paid_period

    rows.sort(key=lambda x: x["due"], reverse=True)
    return {
        "tiles": {"total_due": total_due, "total_paid": total_paid, "remaining": total_due,
                  "highest_due_party": rows[0]["party"] if rows else ""},
        "table": rows
    }


# ══ RPT-W01: company/net-profit ══════════════════════════════════════════
async def pipeline_net_profit(
    cid: str, site_filter: list,
    from_date: Optional[str], to_date: Optional[str]
) -> dict:
    """Replace multiple to_list calls with parallel $group aggregations."""
    rq = _build_match(cid, "receipt_date", site_filter, from_date, to_date)
    bq = _build_match(cid, "bill_date", site_filter, from_date, to_date, {"bill_type": {"$ne": "site_transfer_bill"}})
    eq = _build_match(cid, "expense_date", site_filter, from_date, to_date, {"expense_type": {"$ne": "salary"}})
    spq = _build_match(cid, "payment_date", None, from_date, to_date)

    rcpts, bills, exps, sal, roz = await asyncio.gather(
        db.govt_receipts.aggregate([{"$match": rq}, {"$group": {"_id": None, "total": {"$sum": "$net_amount"}}}]).to_list(1),
        db.bills.aggregate([{"$match": bq}, {"$group": {"_id": None, "total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}}]).to_list(1),
        db.expenses.aggregate([{"$match": eq}, {"$group": {"_id": None, "total": {"$sum": "$amount"}}}]).to_list(1),
        db.salary_payments.aggregate([{"$match": spq}, {"$group": {"_id": None, "total": {"$sum": "$amount"}}}]).to_list(1),
        db.roznamcha_expenses.aggregate([
            {"$match": {"company_id": cid, **({"site_id": {"$in": site_filter}} if site_filter else {})}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1),
    )

    income = rcpts[0]["total"] if rcpts else 0
    cost_bills = bills[0]["total"] if bills else 0
    cost_exp = exps[0]["total"] if exps else 0
    cost_sal = sal[0]["total"] if sal else 0
    cost_roz = roz[0]["total"] if roz else 0
    total_cost = cost_bills + cost_exp + cost_sal + cost_roz
    net_profit = income - total_cost

    return {
        "tiles": {
            "total_income": round(income, 2),
            "total_cost": round(total_cost, 2),
            "net_profit": round(net_profit, 2),
            "margin_pct": round((net_profit / income * 100) if income else 0, 1),
        },
        "breakdown": {
            "income": {"govt_receipts": round(income, 2)},
            "costs": {"bills": round(cost_bills, 2), "expenses": round(cost_exp, 2),
                     "salary": round(cost_sal, 2), "roznamcha": round(cost_roz, 2)},
        }
    }


# ══ RPT-W02: company/money-summary (already exists above) ════════════════


# ══ RPT-W03: company/detailed-analysis ═══════════════════════════════════
async def pipeline_detailed_analysis(
    cid: str, site_filter: list,
    from_date: Optional[str], to_date: Optional[str]
) -> dict:
    """Detailed financial analysis with breakdowns."""
    bq = _build_match(cid, "bill_date", site_filter, from_date, to_date)
    pq = _build_match(cid, "payment_date", site_filter, from_date, to_date)
    rq = _build_match(cid, "receipt_date", site_filter, from_date, to_date)

    bills_by_type, pmts_by_type, rcpts_by_site = await asyncio.gather(
        db.bills.aggregate([
            {"$match": bq},
            {"$group": {"_id": "$bill_type", "total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}, "count": {"$sum": 1}}}
        ]).to_list(20),
        db.payments.aggregate([
            {"$match": pq},
            {"$group": {"_id": "$payment_type", "total": {"$sum": "$amount"}, "count": {"$sum": 1}}}
        ]).to_list(20),
        db.govt_receipts.aggregate([
            {"$match": rq},
            {"$group": {"_id": "$site_id", "total": {"$sum": "$net_amount"}, "count": {"$sum": 1}}}
        ]).to_list(500),
    )

    total_billed = sum(r["total"] for r in bills_by_type)
    total_paid = sum(r["total"] for r in pmts_by_type)
    total_received = sum(r["total"] for r in rcpts_by_site)

    return {
        "tiles": {
            "total_billed": round(total_billed, 2),
            "total_paid": round(total_paid, 2),
            "total_received": round(total_received, 2),
            "outstanding": round(total_billed - total_paid, 2),
        },
        "bills_by_type": [{"type": r["_id"] or "other", "total": round(r["total"], 2), "count": r["count"]} for r in bills_by_type],
        "payments_by_type": [{"type": r["_id"] or "other", "total": round(r["total"], 2), "count": r["count"]} for r in pmts_by_type],
    }


# ══ RPT-W06: expense-reports/summary (already exists above as pipeline_expense_summary) ══


# ══ RPT-W09: reports/financial/summary ═══════════════════════════════════
async def pipeline_financial_summary(
    cid: str, site_filter: list,
    from_date: Optional[str], to_date: Optional[str]
) -> dict:
    """Financial summary with income/expense/profit breakdown."""
    rq = _build_match(cid, "receipt_date", site_filter, from_date, to_date)
    oiq = _build_match(cid, "income_date", site_filter, from_date, to_date)
    bq = _build_match(cid, "bill_date", site_filter, from_date, to_date, {"bill_type": {"$ne": "site_transfer_bill"}})
    eq = _build_match(cid, "expense_date", site_filter, from_date, to_date)

    rcpts, other_in, bills, exps = await asyncio.gather(
        db.govt_receipts.aggregate([{"$match": rq}, {"$group": {"_id": None, "total": {"$sum": "$net_amount"}}}]).to_list(1),
        db.other_income.aggregate([{"$match": oiq}, {"$group": {"_id": None, "total": {"$sum": "$total_amount"}}}]).to_list(1),
        db.bills.aggregate([{"$match": bq}, {"$group": {"_id": "$bill_type", "total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}}]).to_list(20),
        db.expenses.aggregate([{"$match": eq}, {"$group": {"_id": "$category", "total": {"$sum": "$amount"}}}]).to_list(100),
    )

    total_income = (rcpts[0]["total"] if rcpts else 0) + (other_in[0]["total"] if other_in else 0)
    total_expense = sum(r["total"] for r in bills) + sum(r["total"] for r in exps)

    return {
        "tiles": {
            "total_income": round(total_income, 2),
            "total_expense": round(total_expense, 2),
            "net_profit": round(total_income - total_expense, 2),
        },
        "income_breakdown": {
            "govt_receipts": round(rcpts[0]["total"] if rcpts else 0, 2),
            "other_income": round(other_in[0]["total"] if other_in else 0, 2),
        },
        "expense_by_type": [{"type": r["_id"] or "other", "total": round(r["total"], 2)} for r in bills],
        "expense_by_category": [{"category": r["_id"] or "other", "total": round(r["total"], 2)} for r in exps],
    }


# ══ RPT-W10: site-transfer-reports/summary ═══════════════════════════════
async def pipeline_transfer_summary(
    cid: str, site_filter: list,
    from_date: Optional[str], to_date: Optional[str]
) -> dict:
    """Site transfer summary."""
    tq = {"company_id": cid}
    if site_filter:
        tq["$or"] = [{"source_site_id": {"$in": site_filter}}, {"destination_site_id": {"$in": site_filter}}]
    if from_date:
        tq["transfer_date"] = {"$gte": from_date}
    if to_date:
        tq.setdefault("transfer_date", {})["$lte"] = to_date

    transfers_agg, sites = await asyncio.gather(
        db.site_transfers.aggregate([
            {"$match": tq},
            {"$group": {
                "_id": {"src": "$source_site_id", "dst": "$destination_site_id"},
                "total_value": {"$sum": "$total_value"},
                "count": {"$sum": 1}
            }}
        ]).to_list(1000),
        db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(500),
    )

    site_map = {s["id"]: s["name"] for s in sites}
    total_value = sum(r["total_value"] for r in transfers_agg)
    total_count = sum(r["count"] for r in transfers_agg)

    rows = [{"from_site": site_map.get(r["_id"]["src"], "Unknown"),
             "to_site": site_map.get(r["_id"]["dst"], "Unknown"),
             "value": round(r["total_value"], 2), "count": r["count"]}
            for r in transfers_agg]

    return {
        "tiles": {"total_transfers": total_count, "total_value": round(total_value, 2)},
        "table": sorted(rows, key=lambda x: x["value"], reverse=True)
    }


# ══ RPT-W11: salary-v2/ctc-reports/month-wise ════════════════════════════
async def pipeline_salary_ctc(
    cid: str, site_filter: list,
    from_date: Optional[str], to_date: Optional[str]
) -> dict:
    """Salary CTC month-wise report."""
    spq = _build_match(cid, "payment_date", None, from_date, to_date)

    sal_by_month, staff = await asyncio.gather(
        db.salary_payments.aggregate([
            {"$match": spq},
            {"$addFields": {"month": {"$substr": ["$payment_date", 0, 7]}}},
            {"$group": {"_id": "$month", "total": {"$sum": "$amount"}, "count": {"$sum": 1}}}
        ]).to_list(24),
        db.salary_staff.find({"company_id": cid, "status": "active"}, {"_id": 0, "id": 1, "name": 1, "ctc": 1}).to_list(1000),
    )

    total_paid = sum(r["total"] for r in sal_by_month)
    total_ctc = sum(s.get("ctc", 0) for s in staff)

    return {
        "tiles": {
            "total_paid": round(total_paid, 2),
            "total_ctc": round(total_ctc, 2),
            "active_staff": len(staff),
        },
        "by_month": sorted([{"month": r["_id"], "paid": round(r["total"], 2), "count": r["count"]}
                           for r in sal_by_month], key=lambda x: x["month"], reverse=True)
    }


# ══ RPT-W12: roznamcha-reports/wallet-balances ═══════════════════════════
async def pipeline_roznamcha_wallets(cid: str, site_filter: list) -> dict:
    """Roznamcha wallet balances."""
    wq = {"company_id": cid}
    if site_filter:
        wq["site_id"] = {"$in": site_filter}

    wallets_agg, sites = await asyncio.gather(
        db.roznamcha_wallets.aggregate([
            {"$match": wq},
            {"$group": {"_id": "$site_id", "total_balance": {"$sum": "$balance"}, "count": {"$sum": 1}}}
        ]).to_list(500),
        db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(500),
    )

    site_map = {s["id"]: s["name"] for s in sites}
    total_balance = sum(r["total_balance"] for r in wallets_agg)

    rows = [{"site": site_map.get(r["_id"], "Unknown"), "balance": round(r["total_balance"], 2), "wallets": r["count"]}
            for r in wallets_agg]

    return {
        "tiles": {"total_balance": round(total_balance, 2), "total_wallets": sum(r["wallets"] for r in rows)},
        "table": sorted(rows, key=lambda x: x["balance"], reverse=True)
    }

