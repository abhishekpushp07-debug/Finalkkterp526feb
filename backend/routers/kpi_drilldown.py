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
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from datetime import datetime, timezone, timedelta, date
from collections import defaultdict
from deps import db, get_current_user
from site_status import counted_sites
from rejected_rule import counting

IST = timezone(timedelta(hours=5, minutes=30))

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
    sites = await db.sites.find(counted_sites({"company_id": cid}), {"_id": 0, "id": 1, "name": 1, "is_office": 1}).to_list(200)
    return sites

def _status(billed, paid):
    diff = round(billed - paid, 2)
    if abs(diff) < 0.5: return "SETTLED", "settled"
    if diff > 0: return "DUE", "due"
    return "ADVANCE", "advance"


# ══════════════════════════════════════════════════════════════════
# UNIVERSAL DRILLDOWN ENDPOINT
# ══════════════════════════════════════════════════════════════════

COMPANY_WIDE = {"dues_by_type", "finance_fd", "finance_bg"}   # not split by site: never for a site-limited person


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
    s_filter = [s.strip() for s in site_ids.split(",") if s.strip()] if site_ids else None
    mine = None if user.get("is_owner") or user.get("is_admin") or user.get("is_super_admin") else set(user.get("assigned_site_ids") or []) or None
    if mine is not None:   # R-BUG-319: a site-limited person reads only his own sites, like the Insights page
        if (s_filter and not set(s_filter) <= mine) or type in COMPANY_WIDE:
            raise HTTPException(403, "Yeh site aapke haq me nahi" if type not in COMPANY_WIDE else "Yeh poori company ka hisaab hai: site wale haq me nahi")
        s_filter = s_filter or sorted(mine)

    sites = [s for s in await _active_sites(cid) if mine is None or s["id"] in mine]
    site_map = {s["id"]: s["name"] for s in sites}
    site_list = [{"id": s["id"], "name": s["name"]} for s in sites]

    handler = HANDLERS.get(type)
    if not handler:
        return {"error": f"Unknown drilldown type: {type}"}

    result = await handler(cid, df, dt, s_filter, site_map, site_list, party_type, source_key, user=user)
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
    docs = await db.govt_receipts.find(counting(q), {"_id": 0}).to_list(None)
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
    docs = [d for d in docs if d.get("retention_deduction", 0)]   # a reversal's minus line too: the total = the KPI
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
    docs = [d for d in docs if d.get(field, 0)]   # a reversal's minus line too: the total = the KPI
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
                 "pct": f"{round(d.get(field,0)/d['gross_amount']*100,1) if d.get('gross_amount') else 0}%"} for d in sorted(rows_data, key=lambda x: x.get("receipt_date",""), reverse=True)]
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
    docs = await db.expenses.find(counting(q), {"_id": 0}).to_list(None)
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
    q = {"company_id": cid, "expense_date": {"$gte": df, "$lte": dt}, "party_id": {"$in": [None, ""]}}  # category kharch only (same as the KPI)
    if s_filter: q["site_id"] = {"$in": s_filter}
    docs = await db.roznamcha_expenses.find(counting(q), {"_id": 0}).to_list(None)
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

async def _p2_period(cid, df, dt, s_filter, site_list):
    """Deals with dated commission postings (incl. contras) in the period and positions at the cutoff."""
    from status_commission import commission_components
    from p2_reporting import complete, deal_row
    _, posts = await commission_components(cid, df, dt, s_filter or [s["id"] for s in site_list])
    ids = sorted({p["deal_id"] for p in posts})
    deals = await complete("p2_deals", {"company_id": cid, "id": {"$in": ids}}) if ids else []
    receipts = await complete("p2_receipts", counting({"company_id": cid, "p2_deal_id": {"$in": ids}, "receipt_date": {"$lte": dt}})) if ids else []
    expenses = await complete("p2_expenses", counting({"company_id": cid, "p2_deal_id": {"$in": ids}})) if ids else []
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

# ══════════════════════════════════════════════════════════════════
# PAYMENTS GROUP HANDLERS
# ══════════════════════════════════════════════════════════════════

async def _drilldown_payment_by_type(cid, df, dt, s_filter, site_map, site_list, party_type, *_a, **_kw):
    pq = {"company_id": cid, "source_module": {"$nin": ["salary","loan"]}, "payment_date": {"$gte": df, "$lte": dt}}
    if party_type: pq["party_type"] = party_type
    if s_filter: pq["site_id"] = {"$in": s_filter}
    docs = await db.payments.find(counting(pq), {"_id": 0}).to_list(None)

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

async def _drilldown_dues_by_type(cid, df, dt, s_filter, site_map, site_list, party_type, *_a, user=None, **_kw):
    """One party type, every party's own ledger from the beginning to today (owner rule 2026-11-30): same as the card and the
    Dues & Advance Book. Dates and sites of the Insights page are not used, exactly like the card. Outstanding: plus = we owe."""
    import party_dues_card
    pt = party_type or "supplier"
    view = await party_dues_card.view(user, None, [pt])
    found = next((t for t in view["types"] if t["party_type"] == pt), None)
    parties, total = (found["individuals"], found["subtotal"]) if found else ([], party_dues_card.jod([]))
    lender, has_tds = "principal_due" in total, bool(total["tds_total"])
    columns = [{"key": "billed", "label": "Bill", "type": "currency"},
               *([{"key": "tds", "label": "TDS (to Govt)", "type": "currency"}] if has_tds else []),
               {"key": "paid", "label": "Paid", "type": "currency"},
               *([{"key": "principal_due", "label": "Principal due", "type": "currency"}, {"key": "interest_due", "label": "Interest due", "type": "currency"}] if lender else []),
               {"key": "outstanding", "label": "Outstanding", "type": "currency"}]
    width = f"{round(100 / (len(columns) + 1))}%"
    columns = [{"key": "site", "label": "Site", "type": "text", "width": width}, *({**c, "width": width} for c in columns)]

    def figures(x):
        return {"billed": x["bill_total"], **({"tds": x["tds_total"]} if has_tds else {}), "paid": x["pay_total"],
                **({"principal_due": x.get("principal_due", 0.0), "interest_due": x.get("interest_due", 0.0)} if lender else {}),
                "outstanding": _fmt(round(-x["status"], 2))}

    groups = []
    for ind in parties:
        sub = figures(ind["subtotal"])
        groups.append({"key": ind["party_id"], "label": ind["party_name"], "outstanding": sub["outstanding"],
                       "subtotals": {k.replace("_", " "): v for k, v in sub.items() if k != "outstanding"},
                       "status": ind["subtotal"]["remarks"].lower(), "status_label": ind["subtotal"]["remarks"],
                       "rows": [{"site": r["site_name"], **figures(r)} for r in ind["rows"]]})
    order = {"DUE": 0, "ADVANCE": 1, "SETTLED": 2}   # the Dues & Advance Book order: whom we owe first, biggest first
    groups.sort(key=lambda g: (order[g["status_label"]], -abs(float(g["outstanding"])), g["label"].lower()))
    pt_label = pt.replace("_"," ").title()
    grand = [{"label": "Total Dues", "value": total["dues"], "type": "currency"},
             {"label": "Advance with them (not netted)", "value": total["advance"], "type": "currency"},
             {"label": "Parties", "value": total["count"], "type": "count"}]
    if has_tds:
        grand.append({"label": "TDS (to Govt)", "value": total["tds_total"], "type": "currency"})
    if lender:
        grand += [{"label": "Loan principal due", "value": total["principal_due"], "type": "currency"},
                  {"label": "Loan interest due", "value": total["interest_due"], "type": "currency"}]
    return {
        "config": {"title": f"{pt_label} Outstanding Ledger", "gradient": ["#dc2626", "#b91c1c"], "search_placeholder": "Search party..."},
        "grand_totals": grand, "columns": columns, "groups": groups, "as_of": view["as_of"], "lender": lender, "has_tds": has_tds,
        "unread": view["unread"],
    }


# ══════════════════════════════════════════════════════════════════
# FINANCE GROUP HANDLERS
# ══════════════════════════════════════════════════════════════════

def _days_left(day):
    """Whole days from today (IST) to a YYYY-MM-DD date; 0 when the date is missing."""
    try:
        return (date.fromisoformat(str(day)[:10]) - datetime.now(IST).date()).days
    except ValueError:
        return 0


# Same source as Insights cards #30/#31 (fd_master / bg_master, status ACTIVE): card and popup always agree.
async def _drilldown_finance_fd(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    docs = await db.fd_master.find(counting({"company_id": cid, "status": "ACTIVE"}), {"_id": 0}).to_list(500)
    total = round(sum(d.get("principal_amount", 0) for d in docs), 2)
    groups = []
    for d in sorted(docs, key=lambda x: -x.get("principal_amount", 0)):
        days_left = _days_left(d.get("maturity_date"))
        aging = "SAFE" if days_left > 90 else ("MATURING" if days_left > 30 else "IMMINENT")
        sc = "settled" if days_left > 90 else ("advance" if days_left > 30 else "due")
        groups.append({
            "key": d.get("id", ""), "label": f"{d.get('bank_name', '')} · {d.get('fd_number', '')}".strip(" ·"),
            "subtotals": {"amount": _fmt(d.get("principal_amount", 0))},
            "status": sc, "status_label": aging,
            "rows": [{"fd_no": d.get("fd_number", ""), "bank": d.get("bank_name", ""), "amount": _fmt(d.get("principal_amount", 0)),
                       "rate": f"{d.get('interest_rate', 0)}%", "start": str(d.get("start_date", ""))[:10],
                       "maturity": str(d.get("maturity_date") or "")[:10], "days_left": days_left,
                       "site": d.get("site_name") or site_map.get(d.get("site_id", ""), "")}],
        })
    return {
        "config": {"title": "Fixed Deposit Portfolio", "gradient": ["#2563eb", "#1d4ed8"], "search_placeholder": "Search bank..."},
        "grand_totals": [{"label": "Total FD Value", "value": _fmt(total), "type": "currency"}, {"label": "Active FDs", "value": len(docs), "type": "count"}],
        "columns": [{"key":"fd_no","label":"FD No","type":"text","width":"13%"},{"key":"bank","label":"Bank","type":"text","width":"16%"},{"key":"amount","label":"Principal","type":"currency","width":"14%"},{"key":"rate","label":"Rate","type":"text","width":"8%"},{"key":"start","label":"Start","type":"date","width":"11%"},{"key":"maturity","label":"Maturity","type":"date","width":"11%"},{"key":"days_left","label":"Days Left","type":"number","width":"9%"},{"key":"site","label":"Site","type":"text","width":"18%"}],
        "groups": groups,
    }

async def _drilldown_finance_bg(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    docs = await db.bg_master.find(counting({"company_id": cid, "status": "ACTIVE"}), {"_id": 0}).to_list(500)
    total = round(sum(d.get("bg_amount", 0) for d in docs), 2)
    groups = []
    for d in sorted(docs, key=lambda x: -x.get("bg_amount", 0)):
        days_left = _days_left(d.get("expiry_date"))
        aging = "SAFE" if days_left > 90 else ("EXPIRING" if days_left > 30 else "CRITICAL")
        sc = "settled" if days_left > 90 else ("advance" if days_left > 30 else "due")
        groups.append({
            "key": d.get("id", ""), "label": d.get("bg_number") or d.get("bank_name", ""),
            "subtotals": {"amount": _fmt(d.get("bg_amount", 0))},
            "status": sc, "status_label": aging,
            "rows": [{"bg_no": d.get("bg_number", ""), "bank": d.get("bank_name", ""), "beneficiary": d.get("beneficiary_name") or "",
                       "amount": _fmt(d.get("bg_amount", 0)), "expiry": str(d.get("expiry_date") or "")[:10], "days_left": days_left,
                       "site": d.get("site_name") or site_map.get(d.get("site_id", ""), "")}],
        })
    return {
        "config": {"title": "Bank Guarantee Portfolio", "gradient": ["#2563eb", "#1d4ed8"], "search_placeholder": "Search BG..."},
        "grand_totals": [{"label": "Total BG Value", "value": _fmt(total), "type": "currency"}, {"label": "Active BGs", "value": len(docs), "type": "count"}],
        "columns": [{"key":"bg_no","label":"BG No","type":"text","width":"12%"},{"key":"bank","label":"Bank","type":"text","width":"15%"},{"key":"beneficiary","label":"Beneficiary","type":"text","width":"16%"},{"key":"amount","label":"Amount","type":"currency","width":"14%"},{"key":"expiry","label":"Expiry","type":"date","width":"12%"},{"key":"days_left","label":"Days","type":"number","width":"9%"},{"key":"site","label":"Site","type":"text","width":"22%"}],
        "groups": groups,
    }

# ══════════════════════════════════════════════════════════════════
# REMAINING HANDLERS (Analysis, Income, Materials, Salary-All)
# ══════════════════════════════════════════════════════════════════

async def _drilldown_analysis_bill_pct(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    sites = await _active_sites(cid)
    rq = {"company_id": cid, "receipt_date": {"$gte": df, "$lte": dt}}
    if s_filter: rq["site_id"] = {"$in": s_filter}
    recs = await db.govt_receipts.find(counting(rq), {"_id":0,"site_id":1,"net_amount":1}).to_list(None)
    bq = {"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}, "bill_date": {"$gte": df, "$lte": dt}}
    if s_filter: bq["site_id"] = {"$in": s_filter}
    bills = await db.bills.find(counting(bq), {"_id":0,"site_id":1,"grand_total":1}).to_list(None)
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

# Same source as Insights card #36: line items of supplier bills in the period, newest first.
async def _drilldown_material_rates(cid, df, dt, s_filter, site_map, site_list, *_a, **_kw):
    site_ids = s_filter or [s["id"] for s in await _active_sites(cid)]
    bills = await db.bills.find(counting({"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}, "bill_date": {"$gte": df, "$lte": dt},
                                 "site_id": {"$in": site_ids}}),
                                {"_id": 0, "bill_date": 1, "bill_no": 1, "site_id": 1, "party_id": 1, "line_items": 1}).to_list(None)
    parties = {p["id"]: p.get("name", "") for p in await db.parties.find(
        {"company_id": cid, "id": {"$in": list({b.get("party_id") for b in bills if b.get("party_id")})}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)}
    by_item = defaultdict(list)
    names = {}
    for bill in sorted(bills, key=lambda b: b.get("bill_date", ""), reverse=True):
        for li in bill.get("line_items", []):
            iid = li.get("item_id")
            if not iid:
                continue
            names.setdefault(iid, li.get("item_name", "") or iid)
            by_item[iid].append({"unit": li.get("unit", ""), "rate": _fmt(li.get("rate", 0)), "supplier": parties.get(bill.get("party_id"), ""),
                                 "site": site_map.get(bill.get("site_id", ""), ""), "date": str(bill.get("bill_date", ""))[:10],
                                 "bill": bill.get("bill_no", "")})
    groups = [{"key": iid, "label": names[iid], "subtotals": {"latest rate": rows[0]["rate"], "bills": len(rows)}, "rows": rows[:5]}
              for iid, rows in sorted(by_item.items(), key=lambda kv: names[kv[0]].lower())]
    return {
        "config": {"title": "Material Rate Book — Latest Prices", "gradient": ["#64748b", "#475569"], "search_placeholder": "Search material..."},
        "grand_totals": [{"label": "Unique Items", "value": len(groups), "type": "count"}, {"label": "Bill lines", "value": sum(len(r) for r in by_item.values()), "type": "count"}],
        "columns": [{"key":"date","label":"Bill Date","type":"date","width":"12%"},{"key":"rate","label":"Rate","type":"currency","width":"14%"},{"key":"unit","label":"Unit","type":"text","width":"9%"},{"key":"supplier","label":"Supplier","type":"text","width":"22%"},{"key":"site","label":"Site","type":"text","width":"22%"},{"key":"bill","label":"Bill No","type":"text","width":"15%"}],
        "groups": groups,
    }


# ══════════════════════════════════════════════════════════════════
# HANDLER REGISTRY
# ══════════════════════════════════════════════════════════════════

# Owner-rule cards: drilldowns read the SAME Insights computation, so card and drilldown always agree.
import insights_drilldowns as _rd


async def _rule_salary(cid, df, dt, s_filter, *_a, user=None, **_kw):
    return await _rd.salary_drilldown(user, df, dt, s_filter)


async def _rule_cost_other(cid, df, dt, s_filter, *_a, user=None, **_kw):
    return await _rd.components_drilldown(user, df, dt, s_filter, "cost_other", "Other Cost to Company — Component Breakdown", ["#dc2626", "#b91c1c"])


async def _rule_total_expense(cid, df, dt, s_filter, *_a, user=None, **_kw):
    return await _rd.components_drilldown(user, df, dt, s_filter, "cost_total_expense", "Complete Expense Statement", ["#991b1b", "#7f1d1d"])


async def _rule_profit_gross(cid, df, dt, s_filter, *_a, user=None, **_kw):
    return await _rd.profit_drilldown(user, df, dt, s_filter, net=False)


async def _rule_profit_net(cid, df, dt, s_filter, *_a, user=None, **_kw):
    return await _rd.profit_drilldown(user, df, dt, s_filter, net=True)


async def _rule_profit_gross_pct(*args, **kw):
    result = await _rule_profit_gross(*args, **kw)
    result["config"]["title"] = "Gross Margin Analysis — Site Comparison"
    return result


async def _rule_profit_net_pct(*args, **kw):
    result = await _rule_profit_net(*args, **kw)
    result["config"]["title"] = "Net Margin Analysis — Site Comparison"
    return result


async def _rule_interest(cid, df, dt, s_filter, *_a, user=None, **_kw):
    return await _rd.interest_drilldown(user, df, dt, s_filter)


async def _rule_income(cid, df, dt, s_filter, site_map, site_list, _pt=None, source_key=None, user=None, **_kw):
    return await _rd.income_drilldown(user, df, dt, s_filter, source_key)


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
    "cost_salary":         _rule_salary,
    "cost_p2":             _drilldown_cost_p2,
    "cost_other":          _rule_cost_other,
    "cost_total_expense":  _rule_total_expense,
    # Profit (4)
    "profit_gross":        _rule_profit_gross,
    "profit_gross_pct":    _rule_profit_gross_pct,
    "profit_net":          _rule_profit_net,
    "profit_net_pct":      _rule_profit_net_pct,
    # Payments (2)
    "payment_by_type":     _drilldown_payment_by_type,
    "payment_all":         _drilldown_payment_all,
    # Dues (1 — Total Dues already has its own modal)
    "dues_by_type":        _drilldown_dues_by_type,
    # Finance (3 — Loans already has LoanAggregateModal)
    "finance_fd":          _drilldown_finance_fd,
    "finance_bg":          _drilldown_finance_bg,
    "finance_interest":    _rule_interest,
    # Analysis + Income + Materials
    "analysis_bill_pct":   _drilldown_analysis_bill_pct,
    "income_total":        _rule_income,
    "income_by_source":    _rule_income,  # same handler, filtered by source_key
    "material_rates":      _drilldown_material_rates,
    "salary_all":          _rule_salary,  # earned (cost) vs paid (cash), same as cost_salary
}
