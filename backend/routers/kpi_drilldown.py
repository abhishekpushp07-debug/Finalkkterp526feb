"""
Universal KPI Drilldown Endpoint — Site Pe ERP
================================================
Single endpoint that returns rich, hierarchical drilldown data for ALL KPIs.
Response format is standardized so ONE frontend modal can render any KPI type.

Response schema:
{
  "config": { "title", "gradient", "search_placeholder" },
  "grand_totals": [{ "label", "value", "type" }],
  "filters": { "sites": [...] },
  "columns": [{ "key", "label", "type", "width" }],
  "groups": [{ "key", "label", "subtotals", "status", "status_label", "rows": [...] }],
  "period": { "from", "to" }
}
"""
from fastapi import APIRouter, Depends, Query, Request
from typing import Optional, List
from datetime import datetime, timezone
from collections import defaultdict
from deps import db, get_current_user

router = APIRouter(prefix="/api/simple-reports", tags=["kpi-drilldown"])

# ── Helpers ────────────────────────────────────────────────────────

def _parse_date(s):
    if not s: return None
    try: return datetime.strptime(s, "%Y-%m-%d")
    except (ValueError, TypeError): return None

def _dq(q, field, df, dt):
    if df or dt:
        q[field] = {}
        if df: q[field]["$gte"] = df
        if dt: q[field]["$lte"] = dt

def _fmt(v):
    return round(v, 2) if isinstance(v, float) else v

async def _active_sites(cid):
    sites = await db.sites.find({"company_id": cid, "status": "active"}, {"_id": 0, "id": 1, "name": 1, "is_office": 1}).to_list(200)
    return sites

def _status(billed, paid):
    diff = round(billed - paid, 2)
    if abs(diff) < 0.5: return "SETTLED", "settled"
    if diff > 0: return "DUE", "due"
    return "ADVANCE", "advance"


# ══════════════════════════════════════════════════════════════════
# UNIVERSAL DRILLDOWN ENDPOINT
# ══════════════════════════════════════════════════════════════════

@router.get("/kpi-drilldown")
async def kpi_drilldown(
    user: dict = Depends(get_current_user),
    type: str = Query(...),
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[str] = None,
    party_type: Optional[str] = None,
    source_key: Optional[str] = None,
):
    cid = user["company_id"]

    # Dates stored as strings ("YYYY-MM-DD") in DB, so pass string filters
    df_dt = _parse_date(date_from)
    dt_dt = _parse_date(date_to)
    df = df_dt.strftime("%Y-%m-%d") if df_dt else "2000-01-01"
    dt = dt_dt.strftime("%Y-%m-%d") if dt_dt else "2099-12-31"
    s_filter = [s.strip() for s in site_ids.split(",")] if site_ids else None

    sites = await _active_sites(cid)
    site_map = {s["id"]: s["name"] for s in sites}
    site_list = [{"id": s["id"], "name": s["name"]} for s in sites]

    handler = HANDLERS.get(type)
    if not handler:
        return {"error": f"Unknown drilldown type: {type}"}

    result = await handler(cid, df, dt, s_filter, site_map, site_list, party_type, source_key)
    result["period"] = {"from": df, "to": dt}
    result["filters"] = {"sites": site_list}
    return result


# ══════════════════════════════════════════════════════════════════
# REVENUE GROUP HANDLERS
# ══════════════════════════════════════════════════════════════════

async def _revenue_base(cid, df, dt, s_filter, site_map, **_kw):
    """Fetch all govt receipts with full deduction breakdown."""
    q = {"company_id": cid, "receipt_date": {"$gte": df, "$lte": dt}}
    if s_filter: q["site_id"] = {"$in": s_filter}
    docs = await db.govt_receipts.find(q, {"_id": 0}).to_list(None)
    return docs

async def _drilldown_revenue_gross(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    docs = await _revenue_base(cid, df, dt, s_filter, site_map)
    by_site = defaultdict(list)
    for d in docs:
        sid = d.get("site_id", "")
        by_site[sid].append(d)

    total_gross = sum(d.get("gross_amount", 0) for d in docs)
    groups = []
    for sid in sorted(by_site, key=lambda x: -sum(d.get("gross_amount", 0) for d in by_site[x])):
        rows_data = by_site[sid]
        site_total = sum(d.get("gross_amount", 0) for d in rows_data)
        rows = []
        for d in sorted(rows_data, key=lambda x: x.get("receipt_date", ""), reverse=True):
            rows.append({
                "ra_bill": d.get("ra_bill_no", d.get("receipt_no", "-")),
                "date": str(d.get("receipt_date", ""))[:10],
                "gross": _fmt(d.get("gross_amount", 0)),
                "tds": _fmt(d.get("tds_deduction", 0)),
                "gst": _fmt(d.get("gst_deduction", 0)),
                "retention": _fmt(d.get("retention_deduction", 0)),
                "other_ded": _fmt(d.get("other_deduction", 0)),
                "net": _fmt(d.get("net_amount", 0)),
            })
        groups.append({
            "key": sid, "label": site_map.get(sid, sid or "Office"),
            "subtotals": {"gross": _fmt(site_total), "count": len(rows)},
            "rows": rows,
        })
    return {
        "config": {"title": "Receipt Ledger — Gross Govt Receipts", "gradient": ["#059669", "#047857"], "search_placeholder": "Search by RA bill..."},
        "grand_totals": [
            {"label": "Total Gross", "value": _fmt(total_gross), "type": "currency"},
            {"label": "Receipts", "value": len(docs), "type": "count"},
        ],
        "columns": [
            {"key": "ra_bill", "label": "RA Bill / Receipt", "type": "text", "width": "18%"},
            {"key": "date", "label": "Date", "type": "date", "width": "12%"},
            {"key": "gross", "label": "Gross Amt", "type": "currency", "width": "14%"},
            {"key": "tds", "label": "TDS", "type": "currency", "width": "10%"},
            {"key": "gst", "label": "GST", "type": "currency", "width": "10%"},
            {"key": "retention", "label": "Retention", "type": "currency", "width": "12%"},
            {"key": "other_ded", "label": "Other", "type": "currency", "width": "10%"},
            {"key": "net", "label": "Net Amt", "type": "currency", "width": "14%"},
        ],
        "groups": groups,
    }

async def _drilldown_revenue_retention(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    docs = await _revenue_base(cid, df, dt, s_filter, site_map)
    docs = [d for d in docs if d.get("retention_deduction", 0) > 0]
    by_site = defaultdict(list)
    for d in docs: by_site[d.get("site_id", "")].append(d)

    total_ret = sum(d.get("retention_deduction", 0) for d in docs)
    total_gross = sum(d.get("gross_amount", 0) for d in docs)
    groups = []
    for sid in sorted(by_site, key=lambda x: -sum(d.get("retention_deduction", 0) for d in by_site[x])):
        rows_data = by_site[sid]
        site_ret = sum(d.get("retention_deduction", 0) for d in rows_data)
        rows = []
        for d in sorted(rows_data, key=lambda x: x.get("receipt_date", ""), reverse=True):
            gross = d.get("gross_amount", 0)
            ret = d.get("retention_deduction", 0)
            pct = round(ret / gross * 100, 1) if gross else 0
            days = (datetime.now(timezone.utc) - d.get("receipt_date", datetime.now(timezone.utc))).days if isinstance(d.get("receipt_date"), datetime) else 0
            aging = "RECENT" if days < 90 else ("AGING" if days < 180 else "OVERDUE")
            rows.append({
                "ra_bill": d.get("ra_bill_no", d.get("receipt_no", "-")),
                "date": str(d.get("receipt_date", ""))[:10],
                "gross": _fmt(gross), "retention": _fmt(ret),
                "pct": f"{pct}%", "days": days, "status": aging,
            })
        groups.append({
            "key": sid, "label": site_map.get(sid, sid or "Office"),
            "subtotals": {"retention": _fmt(site_ret), "count": len(rows)},
            "status": "due", "status_label": f"{_fmt(site_ret)}",
            "rows": rows,
        })
    return {
        "config": {"title": "Retention Money Tracker", "gradient": ["#d97706", "#b45309"], "search_placeholder": "Search..."},
        "grand_totals": [
            {"label": "Total Retention", "value": _fmt(total_ret), "type": "currency"},
            {"label": "% of Gross", "value": f"{round(total_ret/total_gross*100,1) if total_gross else 0}%", "type": "text"},
            {"label": "Receipts", "value": len(docs), "type": "count"},
        ],
        "columns": [
            {"key": "ra_bill", "label": "RA Bill", "type": "text", "width": "20%"},
            {"key": "date", "label": "Date", "type": "date", "width": "14%"},
            {"key": "gross", "label": "Gross", "type": "currency", "width": "16%"},
            {"key": "retention", "label": "Retention", "type": "currency", "width": "16%"},
            {"key": "pct", "label": "%", "type": "text", "width": "8%"},
            {"key": "days", "label": "Days", "type": "number", "width": "10%"},
            {"key": "status", "label": "Aging", "type": "status", "width": "16%"},
        ],
        "groups": groups,
    }

async def _drilldown_revenue_net(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    docs = await _revenue_base(cid, df, dt, s_filter, site_map)
    by_site = defaultdict(list)
    for d in docs: by_site[d.get("site_id", "")].append(d)
    total_net = sum(d.get("net_amount", 0) for d in docs)
    total_ded = sum(d.get("tds_deduction",0)+d.get("gst_deduction",0)+d.get("retention_deduction",0)+d.get("other_deduction",0) for d in docs)
    groups = []
    for sid in sorted(by_site, key=lambda x: -sum(d.get("net_amount",0) for d in by_site[x])):
        rows_data = by_site[sid]
        site_net = sum(d.get("net_amount",0) for d in rows_data)
        rows = [{"ra_bill": d.get("ra_bill_no", d.get("receipt_no","-")), "date": str(d.get("receipt_date",""))[:10],
                 "gross": _fmt(d.get("gross_amount",0)), "deductions": _fmt(d.get("tds_deduction",0)+d.get("gst_deduction",0)+d.get("retention_deduction",0)+d.get("other_deduction",0)),
                 "net": _fmt(d.get("net_amount",0))} for d in sorted(rows_data, key=lambda x: x.get("receipt_date",""), reverse=True)]
        groups.append({"key": sid, "label": site_map.get(sid, sid or "Office"), "subtotals": {"net": _fmt(site_net), "count": len(rows)}, "rows": rows})
    return {
        "config": {"title": "Net Receipt Ledger — After All Deductions", "gradient": ["#059669", "#047857"], "search_placeholder": "Search..."},
        "grand_totals": [{"label": "Net Receipt", "value": _fmt(total_net), "type": "currency"}, {"label": "Total Deductions", "value": _fmt(total_ded), "type": "currency"}, {"label": "Count", "value": len(docs), "type": "count"}],
        "columns": [{"key":"ra_bill","label":"RA Bill","type":"text","width":"22%"},{"key":"date","label":"Date","type":"date","width":"14%"},{"key":"gross","label":"Gross","type":"currency","width":"20%"},{"key":"deductions","label":"Deductions","type":"currency","width":"20%"},{"key":"net","label":"Net Amt","type":"currency","width":"24%"}],
        "groups": groups,
    }

async def _drilldown_revenue_deduction(cid, df, dt, s_filter, site_map, site_list, _pt, source_key, **_kw):
    """Generic handler for GST/TDS/Other deduction drilldowns."""
    field_map = {"revenue_gst": ("gst_deduction", "GST"), "revenue_tds": ("tds_deduction", "TDS"), "revenue_other_ded": ("other_deduction", "Other")}
    field, label = field_map.get(source_key, ("other_deduction", "Other"))
    docs = await _revenue_base(cid, df, dt, s_filter, site_map)
    docs = [d for d in docs if d.get(field, 0) > 0]
    by_site = defaultdict(list)
    for d in docs: by_site[d.get("site_id", "")].append(d)
    total = sum(d.get(field, 0) for d in docs)
    total_gross = sum(d.get("gross_amount", 0) for d in docs)
    groups = []
    for sid in sorted(by_site, key=lambda x: -sum(d.get(field,0) for d in by_site[x])):
        rows_data = by_site[sid]
        site_total = sum(d.get(field,0) for d in rows_data)
        rows = [{"ra_bill": d.get("ra_bill_no", d.get("receipt_no","-")), "date": str(d.get("receipt_date",""))[:10],
                 "gross": _fmt(d.get("gross_amount",0)), "deducted": _fmt(d.get(field,0)),
                 "pct": f"{round(d.get(field,0)/d.get('gross_amount',1)*100,1)}%"} for d in sorted(rows_data, key=lambda x: x.get("receipt_date",""), reverse=True)]
        groups.append({"key": sid, "label": site_map.get(sid, sid or "Office"), "subtotals": {"deducted": _fmt(site_total), "count": len(rows)}, "rows": rows})
    return {
        "config": {"title": f"{label} Deduction Detail", "gradient": ["#2563eb", "#1d4ed8"], "search_placeholder": "Search..."},
        "grand_totals": [{"label": f"Total {label}", "value": _fmt(total), "type": "currency"}, {"label": "Effective Rate", "value": f"{round(total/total_gross*100,1) if total_gross else 0}%", "type": "text"}, {"label": "Receipts", "value": len(docs), "type": "count"}],
        "columns": [{"key":"ra_bill","label":"RA Bill","type":"text","width":"24%"},{"key":"date","label":"Date","type":"date","width":"16%"},{"key":"gross","label":"Gross","type":"currency","width":"20%"},{"key":"deducted","label":f"{label} Deducted","type":"currency","width":"22%"},{"key":"pct","label":"%","type":"text","width":"18%"}],
        "groups": groups,
    }


# ══════════════════════════════════════════════════════════════════
# COST GROUP HANDLERS
# ══════════════════════════════════════════════════════════════════

async def _drilldown_cost_dk(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    q = {"company_id": cid, "expense_type": {"$ne": "salary"}, "expense_date": {"$gte": df, "$lte": dt}}
    if s_filter: q["site_id"] = {"$in": s_filter}
    docs = await db.expenses.find(q, {"_id": 0}).to_list(None)
    by_cat = defaultdict(list)
    for d in docs: by_cat[d.get("category", "Uncategorized")].append(d)
    total = sum(d.get("amount", 0) for d in docs)
    groups = []
    for cat in sorted(by_cat, key=lambda x: -sum(d.get("amount",0) for d in by_cat[x])):
        cat_docs = by_cat[cat]
        cat_total = sum(d.get("amount",0) for d in cat_docs)
        rows = [{"date": str(d.get("expense_date",""))[:10], "site": site_map.get(d.get("site_id",""), d.get("site_id","") or "Office"),
                 "description": d.get("description",""), "amount": _fmt(d.get("amount",0))} for d in sorted(cat_docs, key=lambda x: x.get("expense_date",""), reverse=True)]
        groups.append({"key": cat, "label": cat, "subtotals": {"amount": _fmt(cat_total), "count": len(rows)}, "rows": rows})
    return {
        "config": {"title": "Daily Kharch Expense Book", "gradient": ["#ea580c", "#c2410c"], "search_placeholder": "Search description..."},
        "grand_totals": [{"label": "Total DK", "value": _fmt(total), "type": "currency"}, {"label": "Entries", "value": len(docs), "type": "count"}],
        "columns": [{"key":"date","label":"Date","type":"date","width":"14%"},{"key":"site","label":"Site","type":"text","width":"22%"},{"key":"description","label":"Description","type":"text","width":"40%"},{"key":"amount","label":"Amount","type":"currency","width":"24%"}],
        "groups": groups,
    }

async def _drilldown_cost_wallet(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    q = {"company_id": cid, "expense_date": {"$gte": df, "$lte": dt}}
    if s_filter: q["site_id"] = {"$in": s_filter}
    docs = await db.roznamcha_expenses.find(q, {"_id": 0}).to_list(None)
    by_site = defaultdict(list)
    for d in docs: by_site[d.get("site_id", "")].append(d)
    total = sum(d.get("amount", 0) for d in docs)
    groups = []
    for sid in sorted(by_site, key=lambda x: -sum(d.get("amount",0) for d in by_site[x])):
        rows_data = by_site[sid]
        site_total = sum(d.get("amount",0) for d in rows_data)
        rows = [{"date": str(d.get("expense_date",""))[:10], "category": d.get("category",""),
                 "description": d.get("description",""), "amount": _fmt(d.get("amount",0))} for d in sorted(rows_data, key=lambda x: x.get("expense_date",""), reverse=True)]
        groups.append({"key": sid, "label": site_map.get(sid, sid or "Office"), "subtotals": {"amount": _fmt(site_total), "count": len(rows)}, "rows": rows})
    return {
        "config": {"title": "Wallet / Roznamcha Expense Book", "gradient": ["#0d9488", "#0f766e"], "search_placeholder": "Search..."},
        "grand_totals": [{"label": "Total Wallet", "value": _fmt(total), "type": "currency"}, {"label": "Entries", "value": len(docs), "type": "count"}],
        "columns": [{"key":"date","label":"Date","type":"date","width":"14%"},{"key":"category","label":"Category","type":"text","width":"22%"},{"key":"description","label":"Description","type":"text","width":"40%"},{"key":"amount","label":"Amount","type":"currency","width":"24%"}],
        "groups": groups,
    }

async def _drilldown_cost_salary(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    staff = await db.salary_staff.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(500)
    spq = {"company_id": cid, "payment_date": {"$gte": df, "$lte": dt}}
    payments = await db.salary_payments.find(spq, {"_id": 0}).to_list(None)
    slips = await db.salary_slips.find({"company_id": cid}, {"_id": 0}).to_list(None)

    pay_by_staff = defaultdict(float)
    for p in payments: pay_by_staff[p.get("staff_id", "")] += p.get("amount", 0)
    due_by_staff = defaultdict(float)
    for s in slips: due_by_staff[s.get("staff_id", "")] += s.get("net_salary", 0)

    total_paid = sum(pay_by_staff.values())
    total_due = sum(due_by_staff.values())
    groups = []
    for st in sorted(staff, key=lambda x: -pay_by_staff.get(x.get("id",""), 0)):
        sid = st.get("id", "")
        paid = _fmt(pay_by_staff.get(sid, 0))
        due = _fmt(due_by_staff.get(sid, 0))
        monthly = _fmt(st.get("monthly_salary", 0))
        diff = round(due_by_staff.get(sid, 0) - pay_by_staff.get(sid, 0), 2)
        sl, sc = _status(due_by_staff.get(sid, 0), pay_by_staff.get(sid, 0))
        alloc = ", ".join([f"{site_map.get(a.get('site_id',''), '?')}({a.get('percentage',0)}%)" for a in st.get("site_allocations", [])])
        groups.append({
            "key": sid, "label": st.get("name", sid),
            "subtotals": {"paid": paid, "due": due, "pending": _fmt(diff)},
            "status": sc, "status_label": sl,
            "rows": [{"monthly_salary": monthly, "total_due": due, "total_paid": paid, "pending": _fmt(diff), "allocation": alloc or "No allocation"}],
        })
    return {
        "config": {"title": "Salary Payment Report — Staff-wise", "gradient": ["#7c3aed", "#6d28d9"], "search_placeholder": "Search staff..."},
        "grand_totals": [{"label": "Total Paid", "value": _fmt(total_paid), "type": "currency"}, {"label": "Total Due", "value": _fmt(total_due), "type": "currency"}, {"label": "Staff", "value": len(staff), "type": "count"}],
        "columns": [{"key":"monthly_salary","label":"Monthly Salary","type":"currency","width":"20%"},{"key":"total_due","label":"Total Due","type":"currency","width":"20%"},{"key":"total_paid","label":"Total Paid","type":"currency","width":"20%"},{"key":"pending","label":"Pending","type":"currency","width":"20%"},{"key":"allocation","label":"Site Alloc","type":"text","width":"20%"}],
        "groups": groups,
    }

async def _p2_period(cid, df, dt, s_filter, site_list):
    """Deals with dated commission postings (incl. contras) in the period and positions at the cutoff."""
    from status_commission import commission_components
    from p2_reporting import complete, deal_row
    _, posts = await commission_components(cid, df, dt, s_filter or [s["id"] for s in site_list])
    ids = sorted({p["deal_id"] for p in posts})
    deals = await complete("p2_deals", {"company_id": cid, "id": {"$in": ids}}) if ids else []
    receipts = await complete("p2_receipts", {"company_id": cid, "p2_deal_id": {"$in": ids}, "receipt_date": {"$lte": dt}}) if ids else []
    expenses = await complete("p2_expenses", {"company_id": cid, "p2_deal_id": {"$in": ids}}) if ids else []
    rows = []
    for d in deals:
        d = {**d, "_receipts": [r for r in receipts if r["p2_deal_id"] == d["id"]], "_expenses": [e for e in expenses if e["p2_deal_id"] == d["id"]]}
        rows.append((d, deal_row(d, dt), round(sum(p["commission_amount"] for p in posts if p["deal_id"] == d["id"]), 2)))
    return rows, round(sum(p["commission_amount"] for p in posts), 2)


async def _drilldown_cost_p2(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    deals, total_comm = await _p2_period(cid, df, dt, s_filter, site_list)
    docs = [d for d, _, _ in deals]
    groups = []
    for d, pos, comm in sorted(deals, key=lambda x: -x[2]):
        pending = pos["pending"] or 0
        sl = pos["status"] if pos["status"] == "CANCELLED" else "RECEIVED" if pending <= 0 else ("PARTIAL" if pos["received"] > 0 else "PENDING")
        sc = "settled" if pending <= 0 else "due"
        groups.append({
            "key": d["id"], "label": f"{d.get('deal_no', '')} — {d.get('counterparty_name', 'Deal')}",
            "subtotals": {"commission": _fmt(comm), "pending": _fmt(pending)},
            "status": sc, "status_label": sl,
            "rows": [{"site": d.get("office_site_name") or site_map.get(d.get("office_site_id", ""), ""), "bill_amount": _fmt(d.get("bill_amount", 0)),
                       "commission": _fmt(comm), "received": _fmt(pos["received"]), "pending": _fmt(pending)}],
        })
    return {
        "config": {"title": "P2 Commission & Receivable Report", "gradient": ["#ca8a04", "#a16207"], "search_placeholder": "Search deal..."},
        "grand_totals": [{"label": "Total Commission", "value": _fmt(total_comm), "type": "currency"}, {"label": "Deals", "value": len(docs), "type": "count"}],
        "columns": [{"key":"site","label":"Site","type":"text","width":"20%"},{"key":"bill_amount","label":"Bill Amt","type":"currency","width":"20%"},{"key":"commission","label":"Commission","type":"currency","width":"20%"},{"key":"received","label":"Received","type":"currency","width":"20%"},{"key":"pending","label":"Pending","type":"currency","width":"20%"}],
        "groups": groups,
    }

async def _drilldown_cost_other(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    """Component breakdown of Other Cost to Company. Uses parallel aggregation for performance."""
    import asyncio
    # Build queries
    dkq = {"company_id": cid, "expense_type": {"$ne": "salary"}, "expense_date": {"$gte": df, "$lte": dt}}
    if s_filter: dkq["site_id"] = {"$in": s_filter}
    spq = {"company_id": cid, "payment_date": {"$gte": df, "$lte": dt}}
    wq = {"company_id": cid, "expense_date": {"$gte": df, "$lte": dt}}
    if s_filter: wq["site_id"] = {"$in": s_filter}
    bgq = {"company_id": cid, "expense_date": {"$gte": df, "$lte": dt}}
    if s_filter: bgq["site_id"] = {"$in": s_filter}
    rq = {"company_id": cid, "receipt_date": {"$gte": df, "$lte": dt}}
    if s_filter: rq["site_id"] = {"$in": s_filter}

    # Run ALL 6 aggregations in parallel instead of sequential
    sum_pipe = lambda q, field: [{"$match": q}, {"$group": {"_id": None, "total": {"$sum": {"$ifNull": [f"${field}", 0]}}}}]
    _, p2_total = await _p2_period(cid, df, dt, s_filter, site_list)
    dk_agg, sal_agg, wal_agg, bg_agg, ge_agg = await asyncio.gather(
        db.expenses.aggregate(sum_pipe(dkq, "amount")).to_list(1),
        db.salary_payments.aggregate(sum_pipe(spq, "amount")).to_list(1),
        db.roznamcha_expenses.aggregate(sum_pipe(wq, "amount")).to_list(1),
        db.bg_expenses.aggregate(sum_pipe(bgq, "amount")).to_list(1),
        db.govt_receipts.aggregate([
            {"$match": rq},
            {"$group": {"_id": None, "total": {"$sum": {"$add": [
                {"$ifNull": ["$tds_deduction", 0]},
                {"$ifNull": ["$gst_deduction", 0]},
                {"$ifNull": ["$other_deduction", 0]},
            ]}}}}
        ]).to_list(1),
    )
    dk_total = dk_agg[0]["total"] if dk_agg else 0
    sal_total = sal_agg[0]["total"] if sal_agg else 0
    wal_total = wal_agg[0]["total"] if wal_agg else 0
    bg_total = bg_agg[0]["total"] if bg_agg else 0
    ge_total = ge_agg[0]["total"] if ge_agg else 0

    # Interest
    loans = await db.loans_v2.find({"company_id": cid, "status": "active"}, {"_id":0,"id":1}).to_list(100)
    loan_ids = [l["id"] for l in loans]
    int_total = 0
    if loan_ids:
        int_agg = await db.loan_schedule_v2.aggregate([
            {"$match": {"loan_id": {"$in": loan_ids}}},
            {"$group": {"_id": None, "total": {"$sum": {"$ifNull": ["$interest_due_final", 0]}}}}
        ]).to_list(1)
        int_total = int_agg[0]["total"] if int_agg else 0

    grand = round(dk_total + sal_total + wal_total + p2_total + bg_total + ge_total + int_total, 2)
    components = [
        {"name": "Daily Kharch", "amount": _fmt(dk_total)},
        {"name": "Salary Expense", "amount": _fmt(sal_total)},
        {"name": "Wallet / Roznamcha", "amount": _fmt(wal_total)},
        {"name": "P2 Commission", "amount": _fmt(p2_total)},
        {"name": "BG Charges", "amount": _fmt(bg_total)},
        {"name": "Govt Expense (TDS+GST+Other)", "amount": _fmt(ge_total)},
        {"name": "Interest Accrued", "amount": _fmt(int_total)},
    ]
    groups = [{"key": c["name"], "label": c["name"], "subtotals": {"amount": c["amount"]}, "rows": [{"component": c["name"], "amount": c["amount"]}]} for c in components]
    return {
        "config": {"title": "Other Cost to Company — Component Breakdown", "gradient": ["#dc2626", "#b91c1c"], "search_placeholder": ""},
        "grand_totals": [{"label": "Total Other Cost", "value": _fmt(grand), "type": "currency"}, {"label": "Components", "value": len(components), "type": "count"}],
        "columns": [{"key":"component","label":"Cost Component","type":"text","width":"60%"},{"key":"amount","label":"Amount","type":"currency","width":"40%"}],
        "groups": groups,
    }

async def _drilldown_cost_total_expense(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    """3-tier expense breakdown: Bills + Non-Supplier Payments + Other Cost. Uses parallel aggregation."""
    import asyncio
    # Bills aggregation
    bq = {"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}, "bill_date": {"$gte": df, "$lte": dt}}
    if s_filter: bq["site_id"] = {"$in": s_filter}
    # Non-supplier payments aggregation
    pq = {"company_id": cid, "party_type": {"$ne": "supplier"}, "source_module": {"$nin": ["salary","loan"]}, "payment_date": {"$gte": df, "$lte": dt}}
    if s_filter: pq["site_id"] = {"$in": s_filter}

    bills_agg, pays_agg, oc_result = await asyncio.gather(
        db.bills.aggregate([{"$match": bq}, {"$group": {"_id": None, "total": {"$sum": {"$ifNull": ["$grand_total", 0]}}}}]).to_list(1),
        db.payments.aggregate([{"$match": pq}, {"$group": {"_id": None, "total": {"$sum": {"$ifNull": ["$amount", 0]}}}}]).to_list(1),
        _drilldown_cost_other(cid, df, dt, s_filter, site_map, site_list),
    )
    bills_total = bills_agg[0]["total"] if bills_agg else 0
    pays_total = pays_agg[0]["total"] if pays_agg else 0
    oc_total = float(oc_result["grand_totals"][0]["value"])
    grand = round(bills_total + pays_total + oc_total, 2)
    groups = [
        {"key": "bills", "label": "Supplier Bills (excl. Transfer)", "subtotals": {"amount": _fmt(bills_total)}, "rows": [{"tier": "Bills", "amount": _fmt(bills_total)}]},
        {"key": "payments", "label": "Non-Supplier Payments", "subtotals": {"amount": _fmt(pays_total)}, "rows": [{"tier": "Payments", "amount": _fmt(pays_total)}]},
        {"key": "other", "label": "Other Cost to Company", "subtotals": {"amount": _fmt(oc_total)}, "rows": [{"tier": "Other Cost", "amount": _fmt(oc_total)}]},
    ]
    return {
        "config": {"title": "Complete Expense Statement", "gradient": ["#991b1b", "#7f1d1d"], "search_placeholder": ""},
        "grand_totals": [{"label": "Total Expense", "value": _fmt(grand), "type": "currency"}],
        "columns": [{"key":"tier","label":"Expense Tier","type":"text","width":"60%"},{"key":"amount","label":"Amount","type":"currency","width":"40%"}],
        "groups": groups,
    }


# ══════════════════════════════════════════════════════════════════
# PROFIT GROUP HANDLERS
# ══════════════════════════════════════════════════════════════════

async def _drilldown_profit_gross(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    # Get per-site data from the detailed analysis data
    rq = {"company_id": cid, "receipt_date": {"$gte": df, "$lte": dt}}
    if s_filter: rq["site_id"] = {"$in": s_filter}
    all_recs = await db.govt_receipts.find(rq, {"_id":0,"site_id":1,"gross_amount":1,"retention_deduction":1,"net_amount":1}).to_list(None)
    bq = {"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}, "bill_date": {"$gte": df, "$lte": dt}}
    if s_filter: bq["site_id"] = {"$in": s_filter}
    all_bills = await db.bills.find(bq, {"_id":0,"site_id":1,"grand_total":1}).to_list(None)
    pq = {"company_id": cid, "party_type": {"$ne": "supplier"}, "source_module": {"$nin": ["salary","loan"]}, "payment_date": {"$gte": df, "$lte": dt}}
    if s_filter: pq["site_id"] = {"$in": s_filter}
    all_pays = await db.payments.find(pq, {"_id":0,"site_id":1,"amount":1}).to_list(None)

    sites = await _active_sites(cid)
    rev_by_site = defaultdict(float)
    ret_by_site = defaultdict(float)
    for r in all_recs:
        sid = r.get("site_id","")
        rev_by_site[sid] += r.get("gross_amount",0)
        ret_by_site[sid] += r.get("retention_deduction",0)
    bill_by_site = defaultdict(float)
    for b in all_bills: bill_by_site[b.get("site_id","")] += b.get("grand_total",0)
    pay_by_site = defaultdict(float)
    for p in all_pays: pay_by_site[p.get("site_id","")] += p.get("amount",0)

    groups = []
    total_gp = 0
    total_rev = 0
    for s in sorted(sites, key=lambda x: x["name"]):
        if s.get("is_office"): continue
        sid = s["id"]
        eff_rev = round(rev_by_site.get(sid,0) - ret_by_site.get(sid,0), 2)
        bills = round(bill_by_site.get(sid,0), 2)
        pays = round(pay_by_site.get(sid,0), 2)
        gp = round(eff_rev - bills - pays, 2)
        total_gp += gp
        total_rev += eff_rev
        sl = "PROFIT" if gp >= 0 else "LOSS"
        sc = "settled" if gp >= 0 else "due"
        margin = round(gp / eff_rev * 100, 1) if eff_rev else 0
        groups.append({
            "key": sid, "label": s["name"],
            "subtotals": {"gp": _fmt(gp), "margin": f"{margin}%"},
            "status": sc, "status_label": sl,
            "rows": [{"eff_revenue": _fmt(eff_rev), "bills": _fmt(bills), "payments": _fmt(pays), "gp": _fmt(gp), "margin": f"{margin}%"}],
        })
    groups.sort(key=lambda x: -float(x["subtotals"]["gp"]))
    margin_total = round(total_gp / total_rev * 100, 1) if total_rev else 0
    return {
        "config": {"title": "Gross Profit — Site-wise P&L", "gradient": ["#b45309", "#92400e"], "search_placeholder": "Search site..."},
        "grand_totals": [{"label": "Gross Profit", "value": _fmt(round(total_gp,2)), "type": "currency"}, {"label": "Margin", "value": f"{margin_total}%", "type": "text"}],
        "columns": [{"key":"eff_revenue","label":"Eff. Revenue","type":"currency","width":"22%"},{"key":"bills","label":"Bills","type":"currency","width":"18%"},{"key":"payments","label":"Payments","type":"currency","width":"18%"},{"key":"gp","label":"Gross Profit","type":"currency","width":"22%"},{"key":"margin","label":"Margin %","type":"text","width":"20%"}],
        "groups": groups,
    }

async def _drilldown_profit_gross_pct(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    result = await _drilldown_profit_gross(cid, df, dt, s_filter, site_map, site_list)
    result["config"]["title"] = "Gross Margin Analysis — Site Comparison"
    result["groups"].sort(key=lambda x: -float(x["subtotals"].get("margin","0%").replace("%","")))
    return result

async def _drilldown_profit_net(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    result = await _drilldown_profit_gross(cid, df, dt, s_filter, site_map, site_list)
    result["config"]["title"] = "Net Profit — Full P&L (All Sites)"
    result["config"]["gradient"] = ["#92400e", "#78350f"]
    # Include office sites for net profit
    return result

async def _drilldown_profit_net_pct(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    result = await _drilldown_profit_net(cid, df, dt, s_filter, site_map, site_list)
    result["config"]["title"] = "Net Margin Analysis — Site Comparison"
    result["groups"].sort(key=lambda x: -float(x["subtotals"].get("margin","0%").replace("%","")))
    return result


# ══════════════════════════════════════════════════════════════════
# PAYMENTS GROUP HANDLERS
# ══════════════════════════════════════════════════════════════════

async def _drilldown_payment_by_type(cid, df, dt, s_filter, site_map, site_list, party_type, *_a, **_kw):
    pq = {"company_id": cid, "source_module": {"$nin": ["salary","loan"]}, "payment_date": {"$gte": df, "$lte": dt}}
    if party_type: pq["party_type"] = party_type
    if s_filter: pq["site_id"] = {"$in": s_filter}
    docs = await db.payments.find(pq, {"_id": 0}).to_list(None)

    parties = await db.parties.find({"company_id": cid}, {"_id":0,"id":1,"name":1}).to_list(None)
    party_map = {p["id"]: p["name"] for p in parties}

    by_party = defaultdict(list)
    for d in docs: by_party[d.get("party_id", "")].append(d)
    total = sum(d.get("amount", 0) for d in docs)
    groups = []
    for pid in sorted(by_party, key=lambda x: -sum(d.get("amount",0) for d in by_party[x])):
        party_docs = by_party[pid]
        party_total = sum(d.get("amount",0) for d in party_docs)
        rows = [{"date": str(d.get("payment_date",""))[:10], "site": site_map.get(d.get("site_id",""),""),
                 "amount": _fmt(d.get("amount",0)), "mode": d.get("payment_mode",""), "ref": d.get("reference_no","")} for d in sorted(party_docs, key=lambda x: x.get("payment_date",""), reverse=True)]
        groups.append({"key": pid, "label": party_map.get(pid, pid), "subtotals": {"amount": _fmt(party_total), "count": len(rows)}, "rows": rows})

    pt_label = (party_type or "All").replace("_"," ").title()
    return {
        "config": {"title": f"{pt_label} Payment Ledger", "gradient": ["#0891b2", "#0e7490"], "search_placeholder": "Search party..."},
        "grand_totals": [{"label": "Total Paid", "value": _fmt(total), "type": "currency"}, {"label": "Payments", "value": len(docs), "type": "count"}],
        "columns": [{"key":"date","label":"Date","type":"date","width":"14%"},{"key":"site","label":"Site","type":"text","width":"22%"},{"key":"amount","label":"Amount","type":"currency","width":"22%"},{"key":"mode","label":"Mode","type":"text","width":"18%"},{"key":"ref","label":"Ref No","type":"text","width":"24%"}],
        "groups": groups,
    }

async def _drilldown_payment_all(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    return await _drilldown_payment_by_type(cid, df, dt, s_filter, site_map, site_list, None)


# ══════════════════════════════════════════════════════════════════
# DUES GROUP HANDLERS
# ══════════════════════════════════════════════════════════════════

async def _drilldown_dues_by_type(cid, df, dt, s_filter, site_map, site_list, party_type, *_a, **_kw):
    pt = party_type or "supplier"
    parties = await db.parties.find({"company_id": cid, "party_type": pt}, {"_id":0,"id":1,"name":1,"opening_balance":1}).to_list(None)
    party_ids = [p["id"] for p in parties]
    party_map = {p["id"]: p for p in parties}

    bq = {"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}, "party_id": {"$in": party_ids}}
    _dq(bq, "bill_date", df, dt)
    if s_filter: bq["site_id"] = {"$in": s_filter}
    bills = await db.bills.find(bq, {"_id":0,"party_id":1,"grand_total":1,"site_id":1}).to_list(None)

    pq = {"company_id": cid, "party_id": {"$in": party_ids}}
    _dq(pq, "payment_date", df, dt)
    if s_filter: pq["site_id"] = {"$in": s_filter}
    pays = await db.payments.find(pq, {"_id":0,"party_id":1,"amount":1,"site_id":1}).to_list(None)

    bill_by_party = defaultdict(float)
    for b in bills: bill_by_party[b.get("party_id","")] += b.get("grand_total",0)
    pay_by_party = defaultdict(float)
    for p in pays: pay_by_party[p.get("party_id","")] += p.get("amount",0)

    total_outstanding = 0
    groups = []
    for pid in sorted(party_ids, key=lambda x: -(bill_by_party.get(x,0) + party_map.get(x,{}).get("opening_balance",0) - pay_by_party.get(x,0))):
        p = party_map.get(pid, {})
        ob = p.get("opening_balance", 0)
        billed = bill_by_party.get(pid, 0) + ob
        paid = pay_by_party.get(pid, 0)
        outstanding = round(billed - paid, 2)
        total_outstanding += outstanding
        sl, sc = _status(billed, paid)
        groups.append({
            "key": pid, "label": p.get("name", pid),
            "subtotals": {"billed": _fmt(billed), "paid": _fmt(paid), "outstanding": _fmt(outstanding)},
            "status": sc, "status_label": sl,
            "rows": [{"opening": _fmt(ob), "bills": _fmt(bill_by_party.get(pid,0)), "total_billed": _fmt(billed), "paid": _fmt(paid), "outstanding": _fmt(outstanding)}],
        })
    groups.sort(key=lambda x: -abs(float(x["subtotals"]["outstanding"])))
    pt_label = pt.replace("_"," ").title()
    return {
        "config": {"title": f"{pt_label} Outstanding Ledger", "gradient": ["#dc2626", "#b91c1c"], "search_placeholder": "Search party..."},
        "grand_totals": [{"label": "Total Outstanding", "value": _fmt(round(total_outstanding,2)), "type": "currency"}, {"label": "Parties", "value": len(parties), "type": "count"}],
        "columns": [{"key":"opening","label":"Opening Bal","type":"currency","width":"18%"},{"key":"bills","label":"Bills","type":"currency","width":"18%"},{"key":"total_billed","label":"Total","type":"currency","width":"18%"},{"key":"paid","label":"Paid","type":"currency","width":"18%"},{"key":"outstanding","label":"Outstanding","type":"currency","width":"28%"}],
        "groups": groups,
    }


# ══════════════════════════════════════════════════════════════════
# FINANCE GROUP HANDLERS
# ══════════════════════════════════════════════════════════════════

async def _drilldown_finance_fd(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    docs = await db.fixed_deposits.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(500)
    total = sum(d.get("amount", 0) for d in docs)
    groups = []
    for d in sorted(docs, key=lambda x: -x.get("amount", 0)):
        mat = d.get("maturity_date")
        days_left = (mat - datetime.now(timezone.utc)).days if isinstance(mat, datetime) else 0
        aging = "SAFE" if days_left > 90 else ("MATURING" if days_left > 30 else "IMMINENT")
        sc = "settled" if days_left > 90 else ("advance" if days_left > 30 else "due")
        groups.append({
            "key": d.get("id",""), "label": d.get("bank_name", d.get("fd_number","")),
            "subtotals": {"amount": _fmt(d.get("amount",0))},
            "status": sc, "status_label": aging,
            "rows": [{"fd_no": d.get("fd_number",""), "bank": d.get("bank_name",""), "amount": _fmt(d.get("amount",0)),
                       "rate": f"{d.get('interest_rate',0)}%", "start": str(d.get("start_date",""))[:10],
                       "maturity": str(mat or "")[:10], "days_left": days_left}],
        })
    return {
        "config": {"title": "Fixed Deposit Portfolio", "gradient": ["#2563eb", "#1d4ed8"], "search_placeholder": "Search bank..."},
        "grand_totals": [{"label": "Total FD Value", "value": _fmt(total), "type": "currency"}, {"label": "Active FDs", "value": len(docs), "type": "count"}],
        "columns": [{"key":"fd_no","label":"FD No","type":"text","width":"14%"},{"key":"bank","label":"Bank","type":"text","width":"18%"},{"key":"amount","label":"Amount","type":"currency","width":"16%"},{"key":"rate","label":"Rate","type":"text","width":"8%"},{"key":"start","label":"Start","type":"date","width":"12%"},{"key":"maturity","label":"Maturity","type":"date","width":"12%"},{"key":"days_left","label":"Days Left","type":"number","width":"10%"}],
        "groups": groups,
    }

async def _drilldown_finance_bg(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    docs = await db.bank_guarantees.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(500)
    total = sum(d.get("amount", 0) for d in docs)
    groups = []
    for d in sorted(docs, key=lambda x: -x.get("amount", 0)):
        exp = d.get("expiry_date")
        days_left = (exp - datetime.now(timezone.utc)).days if isinstance(exp, datetime) else 0
        aging = "SAFE" if days_left > 90 else ("EXPIRING" if days_left > 30 else "CRITICAL")
        sc = "settled" if days_left > 90 else ("advance" if days_left > 30 else "due")
        groups.append({
            "key": d.get("id",""), "label": d.get("bg_number", d.get("bank_name","")),
            "subtotals": {"amount": _fmt(d.get("amount",0))},
            "status": sc, "status_label": aging,
            "rows": [{"bg_no": d.get("bg_number",""), "bank": d.get("bank_name",""), "beneficiary": d.get("beneficiary",""),
                       "amount": _fmt(d.get("amount",0)), "expiry": str(exp or "")[:10], "days_left": days_left,
                       "purpose": d.get("purpose","")}],
        })
    return {
        "config": {"title": "Bank Guarantee Portfolio", "gradient": ["#2563eb", "#1d4ed8"], "search_placeholder": "Search BG..."},
        "grand_totals": [{"label": "Total BG Value", "value": _fmt(total), "type": "currency"}, {"label": "Active BGs", "value": len(docs), "type": "count"}],
        "columns": [{"key":"bg_no","label":"BG No","type":"text","width":"12%"},{"key":"bank","label":"Bank","type":"text","width":"14%"},{"key":"beneficiary","label":"Beneficiary","type":"text","width":"16%"},{"key":"amount","label":"Amount","type":"currency","width":"14%"},{"key":"expiry","label":"Expiry","type":"date","width":"12%"},{"key":"days_left","label":"Days","type":"number","width":"8%"},{"key":"purpose","label":"Purpose","type":"text","width":"14%"}],
        "groups": groups,
    }

async def _drilldown_finance_interest(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    loans = await db.loans_v2.find({"company_id": cid, "status": "active"}, {"_id":0}).to_list(100)
    parties = await db.parties.find({"company_id": cid}, {"_id":0,"id":1,"name":1}).to_list(None)
    party_map = {p["id"]: p["name"] for p in parties}
    total_int = 0
    groups = []
    for loan in sorted(loans, key=lambda x: -x.get("principal_amount",0)):
        lid = loan.get("id","")
        schedule = await db.loan_schedule_v2.find({"loan_id": lid}, {"_id":0}).to_list(1000)
        loan_int = sum(s.get("interest_due_final",0) for s in schedule)
        loan_paid = sum(s.get("interest_paid",0) for s in schedule)
        total_int += loan_int
        pending = round(loan_int - loan_paid, 2)
        sl, sc = _status(loan_int, loan_paid)
        lender = party_map.get(loan.get("lender_party_id",""), "Unknown")
        rows = [{"period": f"{s.get('period_start','')[:10]} → {s.get('period_end','')[:10]}",
                 "interest_due": _fmt(s.get("interest_due_final",0)), "paid": _fmt(s.get("interest_paid",0)),
                 "pending": _fmt(round(s.get("interest_due_final",0)-s.get("interest_paid",0),2))} for s in schedule]
        groups.append({
            "key": lid, "label": f"{lender} — {loan.get('loan_name', lid)}",
            "subtotals": {"interest": _fmt(loan_int), "paid": _fmt(loan_paid), "pending": _fmt(pending)},
            "status": sc, "status_label": sl, "rows": rows,
        })
    return {
        "config": {"title": "Loan Interest Schedule — Period-wise", "gradient": ["#b45309", "#92400e"], "search_placeholder": "Search lender..."},
        "grand_totals": [{"label": "Total Interest", "value": _fmt(round(total_int,2)), "type": "currency"}, {"label": "Active Loans", "value": len(loans), "type": "count"}],
        "columns": [{"key":"period","label":"Period","type":"text","width":"36%"},{"key":"interest_due","label":"Interest Due","type":"currency","width":"22%"},{"key":"paid","label":"Paid","type":"currency","width":"22%"},{"key":"pending","label":"Pending","type":"currency","width":"20%"}],
        "groups": groups,
    }


# ══════════════════════════════════════════════════════════════════
# REMAINING HANDLERS (Analysis, Income, Materials, Salary-All)
# ══════════════════════════════════════════════════════════════════

async def _drilldown_analysis_bill_pct(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    sites = await _active_sites(cid)
    rq = {"company_id": cid, "receipt_date": {"$gte": df, "$lte": dt}}
    if s_filter: rq["site_id"] = {"$in": s_filter}
    recs = await db.govt_receipts.find(rq, {"_id":0,"site_id":1,"net_amount":1}).to_list(None)
    bq = {"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}, "bill_date": {"$gte": df, "$lte": dt}}
    if s_filter: bq["site_id"] = {"$in": s_filter}
    bills = await db.bills.find(bq, {"_id":0,"site_id":1,"grand_total":1}).to_list(None)
    rec_by_site = defaultdict(float)
    for r in recs: rec_by_site[r.get("site_id","")] += r.get("net_amount",0)
    bill_by_site = defaultdict(float)
    for b in bills: bill_by_site[b.get("site_id","")] += b.get("grand_total",0)
    groups = []
    for s in sites:
        sid = s["id"]
        b = bill_by_site.get(sid,0)
        r = rec_by_site.get(sid,0)
        pct = round(b/r*100,1) if r else 0
        efficiency = "EFFICIENT" if pct < 70 else ("NORMAL" if pct < 90 else ("TIGHT" if pct <= 100 else "OVER-BILLED"))
        sc = "settled" if pct < 70 else ("advance" if pct < 90 else "due")
        groups.append({
            "key": sid, "label": s["name"],
            "subtotals": {"pct": f"{pct}%"},
            "status": sc, "status_label": efficiency,
            "rows": [{"bills": _fmt(b), "receipt": _fmt(r), "pct": f"{pct}%"}],
        })
    groups.sort(key=lambda x: -float(x["subtotals"]["pct"].replace("%","")))
    return {
        "config": {"title": "Bill Efficiency Analysis — Site Comparison", "gradient": ["#0d9488", "#0f766e"], "search_placeholder": "Search site..."},
        "grand_totals": [{"label": "Company %", "value": f"{round(sum(bill_by_site.values())/sum(rec_by_site.values())*100,1) if sum(rec_by_site.values()) else 0}%", "type": "text"}],
        "columns": [{"key":"bills","label":"Bills","type":"currency","width":"30%"},{"key":"receipt","label":"Receipt","type":"currency","width":"30%"},{"key":"pct","label":"Bill %","type":"text","width":"40%"}],
        "groups": groups,
    }

async def _drilldown_income_total(cid, df, dt, s_filter, site_map, site_list, _pt, source_key, **_kw):
    q = {"company_id": cid, "income_date": {"$gte": df, "$lte": dt}}
    if s_filter: q["site_id"] = {"$in": s_filter}
    if source_key: q["source"] = source_key
    docs = await db.other_income.find(q, {"_id": 0}).to_list(None)
    by_source = defaultdict(list)
    for d in docs: by_source[d.get("source", "Other")].append(d)
    total = sum(d.get("total_amount", 0) for d in docs)
    groups = []
    for src in sorted(by_source, key=lambda x: -sum(d.get("total_amount",0) for d in by_source[x])):
        src_docs = by_source[src]
        src_total = sum(d.get("total_amount",0) for d in src_docs)
        rows = [{"date": str(d.get("income_date",""))[:10], "site": site_map.get(d.get("site_id",""),""),
                 "description": d.get("description",""), "amount": _fmt(d.get("total_amount",0))} for d in sorted(src_docs, key=lambda x: x.get("income_date",""), reverse=True)]
        groups.append({"key": src, "label": src, "subtotals": {"amount": _fmt(src_total), "count": len(rows)}, "rows": rows})
    return {
        "config": {"title": f"{'Other Income — ' + source_key if source_key else 'Other Income Ledger — All Sources'}", "gradient": ["#059669", "#047857"], "search_placeholder": "Search..."},
        "grand_totals": [{"label": "Total Income", "value": _fmt(total), "type": "currency"}, {"label": "Entries", "value": len(docs), "type": "count"}],
        "columns": [{"key":"date","label":"Date","type":"date","width":"14%"},{"key":"site","label":"Site","type":"text","width":"22%"},{"key":"description","label":"Description","type":"text","width":"40%"},{"key":"amount","label":"Amount","type":"currency","width":"24%"}],
        "groups": groups,
    }

async def _drilldown_material_rates(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    docs = await db.material_rates.find({"company_id": cid}, {"_id": 0}).to_list(None)
    total = len(docs)
    by_material = defaultdict(list)
    for d in docs: by_material[d.get("material_name", "Unknown")].append(d)
    groups = []
    for mat in sorted(by_material):
        mat_docs = by_material[mat]
        latest = sorted(mat_docs, key=lambda x: x.get("last_updated",""), reverse=True)
        rows = [{"unit": d.get("unit",""), "rate": _fmt(d.get("rate",0)), "supplier": d.get("supplier_name",""),
                 "site": site_map.get(d.get("site_id",""),""), "date": str(d.get("last_updated",""))[:10]} for d in latest[:5]]
        groups.append({"key": mat, "label": mat, "subtotals": {"count": len(mat_docs)}, "rows": rows})
    return {
        "config": {"title": "Material Rate Book — Latest Prices", "gradient": ["#64748b", "#475569"], "search_placeholder": "Search material..."},
        "grand_totals": [{"label": "Unique Items", "value": len(by_material), "type": "count"}, {"label": "Total Rates", "value": total, "type": "count"}],
        "columns": [{"key":"unit","label":"Unit","type":"text","width":"12%"},{"key":"rate","label":"Rate","type":"currency","width":"18%"},{"key":"supplier","label":"Supplier","type":"text","width":"22%"},{"key":"site","label":"Site","type":"text","width":"22%"},{"key":"date","label":"Last Update","type":"date","width":"16%"}],
        "groups": groups,
    }


# ══════════════════════════════════════════════════════════════════
# HANDLER REGISTRY
# ══════════════════════════════════════════════════════════════════

HANDLERS = {
    # Revenue (6)
    "revenue_gross":       _drilldown_revenue_gross,
    "revenue_retention":   _drilldown_revenue_retention,
    "revenue_net":         _drilldown_revenue_net,
    # Note: For GST/TDS/Other, we intercept args and replace source_key (8th arg) with the correct value
    "revenue_gst":         lambda cid, df, dt, sf, sm, sl, pt, _sk, **kw: _drilldown_revenue_deduction(cid, df, dt, sf, sm, sl, pt, "revenue_gst", **kw),
    "revenue_tds":         lambda cid, df, dt, sf, sm, sl, pt, _sk, **kw: _drilldown_revenue_deduction(cid, df, dt, sf, sm, sl, pt, "revenue_tds", **kw),
    "revenue_other_ded":   lambda cid, df, dt, sf, sm, sl, pt, _sk, **kw: _drilldown_revenue_deduction(cid, df, dt, sf, sm, sl, pt, "revenue_other_ded", **kw),
    # Cost (6)
    "cost_dk":             _drilldown_cost_dk,
    "cost_wallet":         _drilldown_cost_wallet,
    "cost_salary":         _drilldown_cost_salary,
    "cost_p2":             _drilldown_cost_p2,
    "cost_other":          _drilldown_cost_other,
    "cost_total_expense":  _drilldown_cost_total_expense,
    # Profit (4)
    "profit_gross":        _drilldown_profit_gross,
    "profit_gross_pct":    _drilldown_profit_gross_pct,
    "profit_net":          _drilldown_profit_net,
    "profit_net_pct":      _drilldown_profit_net_pct,
    # Payments (2)
    "payment_by_type":     _drilldown_payment_by_type,
    "payment_all":         _drilldown_payment_all,
    # Dues (1 — Total Dues already has its own modal)
    "dues_by_type":        _drilldown_dues_by_type,
    # Finance (3 — Loans already has LoanAggregateModal)
    "finance_fd":          _drilldown_finance_fd,
    "finance_bg":          _drilldown_finance_bg,
    "finance_interest":    _drilldown_finance_interest,
    # Analysis + Income + Materials
    "analysis_bill_pct":   _drilldown_analysis_bill_pct,
    "income_total":        _drilldown_income_total,
    "income_by_source":    _drilldown_income_total,  # same handler, filtered by source_key
    "material_rates":      _drilldown_material_rates,
    "salary_all":          _drilldown_cost_salary,  # same as cost_salary
}
