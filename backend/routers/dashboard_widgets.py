"""
Dashboard Widgets — Canonical Site Summary (Part-B) + Summary Wrapper
Single source of truth: compute_partb_site_table()
No N+1. Feature-flagged. Tenant-isolated.
"""
from fastapi import APIRouter, Depends, Query
from deps import db, get_current_user, get_payable_party_types
from feature_flags import flag_enabled
from datetime import datetime, timezone
from typing import Optional
from collections import defaultdict
from ledger_periods import validate_period
from transaction_queries import site_scope
from status_salary import salary_components
from status_commission import commission_components
import time
import json
import logging

router = APIRouter(prefix="/api/dashboard/company-report", tags=["dashboard-widgets"])
logger = logging.getLogger("dashboard_widgets")

# ── Drilldown field enum (strict — reject unknown) ───────────────────────────
DRILLDOWN_FIELD_ENUM = {
    "bill_value",           # Data #1 total_bill_value
    "non_supplier_cost",    # Data #2
    "other_cost",           # Data #3
    "transfer_net",         # Data #4 transfer_net_effect
    "total_cost",           # Data #5
    "gross_received",       # Data #6
    "cheque_received",      # Data #7
    "income_from_source",   # Data #8
    "total_expense",        # Data #10
    "retention_money",      # Company KPI (from govt_receipts)
    "p2_receivables",       # Company KPI (from p2_deals)
    "bg_amount",            # Company KPI (from bg_master)
    "interest_accrued",     # Company KPI (from loan_schedule_v2)
}


# ══════════════════════════════════════════════════════════════════════════════
# CANONICAL FUNCTION — single source of truth for Part-B Site Table
# ══════════════════════════════════════════════════════════════════════════════

async def compute_partb_site_table(
    company_id: str,
    from_date: str,
    to_date: str,
    site_ids: list = None,
    user: dict = None,
):
    """
    Compute Part-B Site Summary for a company.
    Returns (sites_list, company_totals, db_queries).
    All formulas are canonical Data #1-#10. Zero N+1.

    Args:
        company_id: Tenant ID from auth context
        from_date: YYYY-MM-DD
        to_date: YYYY-MM-DD
        site_ids: Optional list of site IDs to filter (None = all active sites)
    """
    db_queries = 0
    df, dt = from_date, to_date
    validate_period(df, dt)
    actor = user or {"company_id": company_id, "is_owner": True}
    scoped_ids = site_scope(actor, ",".join(site_ids) if site_ids else None).get("site_id", {}).get("$in")
    if scoped_ids:
        site_ids = scoped_ids

    # ── Resolve sites ────────────────────────────────────────────────────
    all_sites = await db.sites.find(
        {"company_id": company_id, "status": "active"},
        {"_id": 0, "id": 1, "name": 1, "is_office": 1},
    ).to_list(500)
    db_queries += 1

    if site_ids:
        valid_ids = {s["id"] for s in all_sites}
        target_sites = [s for s in all_sites if s["id"] in set(site_ids) & valid_ids]
    else:
        target_sites = all_sites

    active_site_ids = [s["id"] for s in target_sites]

    # ── Data #1: Bills — bulk $group by site_id ──────────────────────────
    bill_match = {
        "company_id": company_id,
        "bill_type": {"$ne": "site_transfer_bill"},
        "bill_date": {"$gte": df, "$lte": dt},
    }
    if active_site_ids:
        bill_match["site_id"] = {"$in": active_site_ids}

    bills_agg = await db.bills.aggregate([
        {"$match": bill_match},
        {"$group": {
            "_id": "$site_id",
            "total_bill_value": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}},
            "count": {"$sum": 1},
        }},
    ]).to_list(500)
    db_queries += 1
    bills_by_site = {r["_id"]: r for r in bills_agg}

    # ── Data #2: Non-supplier payments — bulk $group by site_id ──────────
    # FIX D015: Dynamic party types instead of hardcoded $ne "supplier"
    # FIX D016: Exclude dual-write payments (salary/loan already in Other Cost/Interest)
    payable_types = await get_payable_party_types(company_id)
    pay_match = {
        "company_id": company_id,
        "party_type": {"$nin": payable_types},
        "payment_date": {"$gte": df, "$lte": dt},
        "source_module": {"$nin": ["salary", "loan", "staff_advance", "staff_advance_refund", "staff_advance_refund_reversal"]},
        "cost_basis": {"$ne": "liability_settlement"},
        "source_expense_id": {"$in": [None, ""]},
    }
    if active_site_ids:
        pay_match["site_id"] = {"$in": active_site_ids}

    pays_agg = await db.payments.aggregate([
        {"$match": pay_match},
        {"$group": {
            "_id": "$site_id",
            "non_supplier_cost": {"$sum": "$amount"},
            "count": {"$sum": 1},
        }},
    ]).to_list(500)
    db_queries += 1
    pays_by_site = {r["_id"]: r for r in pays_agg}

    # ── Data #3: Other Cost (DK + Salary allocated + Wallet + P2 + BG) ───

    # 3a. Daily Kharch (non-salary expenses)
    dk_match = {
        "company_id": company_id,
        "expense_type": {"$ne": "salary"},
        "expense_date": {"$gte": df, "$lte": dt},
    }
    if active_site_ids:
        dk_match["site_id"] = {"$in": active_site_ids}
    dk_agg = await db.expenses.aggregate([
        {"$match": dk_match},
        {"$group": {"_id": "$site_id", "total": {"$sum": "$amount"}, "count": {"$sum": 1}}},
    ]).to_list(500)
    db_queries += 1
    dk_by_site = {r["_id"]: r for r in dk_agg}

    # Earned cost and actual cash retain immutable original source allocations.
    salary = await salary_components(company_id, df, dt, active_site_ids, actor)
    salary_by_site = {sid: values["earned"] + values["legacy_cash"] for sid, values in salary["by_site"].items()}
    salary_count_by_site = {sid: values["count"] for sid, values in salary["by_site"].items()}
    salary_cash_by_site = {sid: values["cash"] for sid, values in salary["by_site"].items()}
    db_queries += 3

    # 3c. Wallet / Roznamcha
    roz_match = {"company_id": company_id}
    if active_site_ids:
        roz_match["site_id"] = {"$in": active_site_ids}
    roz_entries = await db.roznamcha_expenses.find(
        roz_match, {"_id": 0, "amount": 1, "site_id": 1, "entry_date": 1, "expense_date": 1}
    ).to_list(None)
    db_queries += 1
    roz_by_site = defaultdict(float)
    roz_count_by_site = defaultdict(int)
    for e in roz_entries:
        edate = e.get("entry_date") or e.get("expense_date") or ""
        if edate < df or edate > dt:
            continue
        sid_ = e.get("site_id", "")
        roz_by_site[sid_] += e.get("amount", 0)
        roz_count_by_site[sid_] += 1

    # 3d. P2 Commission
    p2_by_site, p2_source_rows = await commission_components(company_id, df, dt, active_site_ids)
    db_queries += 2

    # 3e. BG Charges (site-tagged)
    bg_match = {"company_id": company_id, "expense_date": {"$gte": df, "$lte": dt}}
    if active_site_ids:
        bg_match["site_id"] = {"$in": active_site_ids}
    bg_agg = await db.bg_expenses.aggregate([
        {"$match": bg_match},
        {"$group": {"_id": "$site_id", "total": {"$sum": "$amount"}, "count": {"$sum": 1}}},
    ]).to_list(500)
    db_queries += 1
    bg_by_site = {r["_id"]: r for r in bg_agg}

    # ── Data #4: Transfer net — only completed (no draft/cancelled) ──────
    tr_match = {
        "company_id": company_id,
        "transfer_date": {"$gte": df, "$lte": dt},
        "status": "completed",
    }
    if active_site_ids:
        tr_match["$or"] = [
            {"source_site_id": {"$in": active_site_ids}},
            {"destination_site_id": {"$in": active_site_ids}},
        ]
    all_transfers = await db.site_transfers_v2.find(
        tr_match,
        {"_id": 0, "source_site_id": 1, "destination_site_id": 1, "total_amount": 1},
    ).to_list(None)
    db_queries += 1
    transfer_sent = defaultdict(float)
    transfer_recv = defaultdict(float)
    transfer_count = defaultdict(int)
    for t in all_transfers:
        val = t.get("total_amount", 0)
        src = t.get("source_site_id", "")
        dst = t.get("destination_site_id", "")
        if not active_site_ids or src in active_site_ids:
            transfer_sent[src] += val
            transfer_count[src] += 1
        if not active_site_ids or dst in active_site_ids:
            transfer_recv[dst] += val
            transfer_count[dst] += 1

    # ── Data #6 & #7: Govt Receipts — bulk $group ────────────────────────
    rec_match = {"company_id": company_id, "receipt_date": {"$gte": df, "$lte": dt}}
    if active_site_ids:
        rec_match["site_id"] = {"$in": active_site_ids}
    rec_agg = await db.govt_receipts.aggregate([
        {"$match": rec_match},
        {"$group": {
            "_id": "$site_id",
            "gross_received": {"$sum": "$gross_amount"},
            "cheque_received": {"$sum": "$net_amount"},
            "retention": {"$sum": "$retention_deduction"},
            "tds": {"$sum": "$tds_deduction"},
            "gst": {"$sum": "$gst_deduction"},
            "other_ded": {"$sum": "$other_deduction"},
            "recognized": {"$sum": {"$ifNull": ["$recognized_revenue", {"$subtract": ["$gross_amount", {"$ifNull": ["$retention_deduction", 0]}]}]}},
            "deduction_expense": {"$sum": {"$ifNull": ["$deduction_expense", {"$add": [{"$ifNull": ["$tds_deduction", 0]}, {"$ifNull": ["$gst_deduction", 0]}, {"$ifNull": ["$other_deduction", 0]}]}]}},
            "count": {"$sum": 1},
        }},
    ]).to_list(500)
    db_queries += 1
    rec_by_site = {r["_id"]: r for r in rec_agg}

    # ── Data #8: Other Income — bulk $group ──────────────────────────────
    oi_match = {"company_id": company_id, "income_date": {"$gte": df, "$lte": dt}, "auto_source": {"$ne": "fd_interest"}}
    if active_site_ids:
        oi_match["site_id"] = {"$in": active_site_ids}
    oi_agg = await db.other_income.aggregate([
        {"$match": oi_match},
        {"$group": {"_id": "$site_id", "total": {"$sum": "$total_amount"}}},
    ]).to_list(500)
    db_queries += 1
    oi_by_site = {r["_id"]: r for r in oi_agg}
    fd_income = await db.fd_income.aggregate([
        {"$match": {"company_id": company_id, "site_id": {"$in": active_site_ids}, "income_date": {"$gte": df, "$lte": dt}}},
        {"$group": {"_id": "$site_id", "total": {"$sum": "$amount"}}},
    ]).to_list(None)
    db_queries += 1
    for row in fd_income:
        oi_by_site.setdefault(row["_id"], {"total": 0})["total"] += row["total"]

    # ── Assemble per-site rows ───────────────────────────────────────────
    sites_result = []
    company_totals = {
        "total_bill_value": 0.0,
        "non_supplier_cost": 0.0,
        "other_cost": 0.0,
        "transfer_net_effect": 0.0,
        "total_cost": 0.0,
        "total_expense": 0.0,
        "gross_received": 0.0,
        "cheque_received": 0.0,
        "income_from_source": 0.0,
        "status_value": 0.0,
        "effective_revenue": 0.0,
        "retention_money": 0.0,
        "salary_earned": 0.0,
        "salary_paid": 0.0,
        "salary_legacy_cash": 0.0,
        "salary_basis_difference": 0.0,
        "cash_salary_status_value": 0.0,
        "active_sites": len(target_sites),
    }

    for site in sorted(target_sites, key=lambda x: (1 if x.get("is_office") else 0, x["name"])):
        sid = site["id"]

        s_bills = round(bills_by_site.get(sid, {}).get("total_bill_value", 0), 2)
        s_bills_count = bills_by_site.get(sid, {}).get("count", 0)

        s_nsc = round(pays_by_site.get(sid, {}).get("non_supplier_cost", 0), 2)
        s_nsc_count = pays_by_site.get(sid, {}).get("count", 0)

        s_dk = dk_by_site.get(sid, {}).get("total", 0)
        s_sal = salary_by_site.get(sid, 0)
        s_roz = roz_by_site.get(sid, 0)
        s_p2 = p2_by_site.get(sid, {}).get("total", 0)
        s_bg = bg_by_site.get(sid, {}).get("total", 0)
        # Rule 3: Govt Expense (TDS+GST+Other) from receipts — NOT retention
        s_govt_exp = round(rec_by_site.get(sid, {}).get("deduction_expense", 0), 2)
        s_other_cost = round(s_dk + s_sal + s_roz + s_p2 + s_bg + s_govt_exp, 2)
        s_other_count = (
            dk_by_site.get(sid, {}).get("count", 0)
            + salary_count_by_site.get(sid, 0)
            + roz_count_by_site.get(sid, 0)
            + p2_by_site.get(sid, {}).get("count", 0)
            + bg_by_site.get(sid, {}).get("count", 0)
        )

        s_sent = round(transfer_sent.get(sid, 0), 2)
        s_recv = round(transfer_recv.get(sid, 0), 2)
        s_transfer_net = round(s_sent - s_recv, 2)
        s_transfer_count = transfer_count.get(sid, 0)

        s_total_cost = round(s_nsc + s_other_cost, 2)

        s_gross = round(rec_by_site.get(sid, {}).get("gross_received", 0), 2)
        s_cheque = round(rec_by_site.get(sid, {}).get("cheque_received", 0), 2)
        s_retention = round(rec_by_site.get(sid, {}).get("retention", 0), 2)
        s_rec_count = rec_by_site.get(sid, {}).get("count", 0)
        # Effective Revenue = Gross - Retention (Rule 2+3: avoids double-counting govt deductions)
        s_effective_revenue = round(rec_by_site.get(sid, {}).get("recognized", 0), 2)

        s_income = round(oi_by_site.get(sid, {}).get("total", 0), 2)

        s_total_expense = round(s_bills + s_total_cost, 2)

        # Data #9: status uses effective_revenue (Gross-Retention) since other_cost now includes govt deductions
        if s_transfer_net >= 0:
            s_status = round((s_effective_revenue + s_income + s_transfer_net) - s_total_expense, 2)
        else:
            s_status = round((s_effective_revenue + s_income) - (s_total_expense + abs(s_transfer_net)), 2)

        row = {
            "site_id": sid,
            "site_name": site["name"],
            "is_office": site.get("is_office", False),
            "total_bill_value": s_bills,
            "non_supplier_cost": s_nsc,
            "other_cost": s_other_cost,
            "govt_expense": s_govt_exp,
            "transfer_sent": s_sent,
            "transfer_received": s_recv,
            "transfer_net_effect": s_transfer_net,
            "total_cost": s_total_cost,
            "total_expense": s_total_expense,
            "gross_received": s_gross,
            "cheque_received": s_cheque,
            "effective_revenue": s_effective_revenue,
            "retention_money": s_retention,
            "income_from_source": s_income,
            "status_value": s_status,
            "salary_earned": salary["by_site"].get(sid, {}).get("earned", 0),
            "salary_legacy_cash": salary["by_site"].get(sid, {}).get("legacy_cash", 0),
            "salary_paid": salary_cash_by_site.get(sid, 0),
            "salary_basis_difference": round(s_sal - salary_cash_by_site.get(sid, 0), 2),
            "cash_salary_status_value": round(s_status + s_sal - salary_cash_by_site.get(sid, 0), 2),
            "cost_components": {"daily_kharch": round(s_dk, 2), "salary": round(s_sal, 2),
                "wallet": round(s_roz, 2), "p2_commission": round(s_p2, 2), "bg_charges": round(s_bg, 2), "govt_deductions": s_govt_exp},
            "counts": {
                "bills": s_bills_count,
                "payments": s_nsc_count,
                "other_cost_entries": s_other_count,
                "govt_receipts": s_rec_count,
                "transfers": s_transfer_count,
            },
        }
        sites_result.append(row)

        for k in [
            "total_bill_value", "non_supplier_cost", "other_cost",
            "transfer_net_effect", "total_cost", "total_expense",
            "gross_received", "cheque_received", "income_from_source",
            "status_value", "effective_revenue", "retention_money", "salary_earned", "salary_paid", "salary_legacy_cash",
            "salary_basis_difference", "cash_salary_status_value",
        ]:
            company_totals[k] += row[k]

    for k in company_totals:
        if k != "active_sites":
            company_totals[k] = round(float(company_totals[k]), 2)

    company_totals["calculation_basis"] = "earned_source_cost_v162"
    company_totals["salary_coverage"] = {"unresolved_source_count": salary["unresolved_source_count"],
        "unallocated_earned_cost": salary["unallocated_earned_cost"], "legacy_cash_basis": company_totals["salary_legacy_cash"]}
    company_totals["unresolved_commission_count"] = sum(r["basis"].startswith("Unlinked") for r in p2_source_rows)
    from status_references import reference_sources, reference_totals
    reference_rows = await reference_sources(actor, df, dt, active_site_ids)
    company_totals.update(reference_totals(reference_rows))
    for site in sites_result:
        site.update(reference_totals({key: [r for r in rows if r.get("site_id") == site["site_id"]]
            for key, rows in reference_rows.items()}))
    return sites_result, company_totals, db_queries


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT: summary_v1 — Dashboard Summary Card (Part-B wrapper)
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/summary_v1")
async def dashboard_summary_v1(
    site_id: str = Query("all"),
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    party_type: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    """Dashboard Summary Card — canonical Part-B site table + company totals."""
    t0 = time.perf_counter()

    if not flag_enabled("FF_DASH_SUMMARY_V1"):
        return {"error": "FF_DASH_SUMMARY_V1 is DISABLED", "version": "summary_v1"}

    cid = user["company_id"]
    now = datetime.now(timezone.utc)
    fy_start = f"{now.year if now.month >= 4 else now.year - 1}-04-01"
    df = from_date or fy_start
    dt = to_date or now.strftime("%Y-%m-%d")

    site_filter = None if site_id == "all" else [site_id]

    sites_result, company_totals, db_queries = await compute_partb_site_table(
        company_id=cid, from_date=df, to_date=dt, site_ids=site_filter, user=user
    )

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

    return {
        "version": "summary_v1",
        "filters": {"site_id": site_id, "from_date": df, "to_date": dt, "party_type": party_type},
        "company_totals": company_totals,
        "site_table": sites_result,
        "drilldown_fields": sorted(DRILLDOWN_FIELD_ENUM),
        "drilldown_base": "/api/simple-reports/company/partb-drilldown",
        "meta": {
            "computed_at": datetime.now(timezone.utc).isoformat(),
            "perf": {"time_ms": elapsed_ms, "db_queries": db_queries},
        },
    }


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT: current_status_v1 — Alias for summary_v1 (NO formula change)
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/current_status_v1")
async def dashboard_current_status_v1(
    site_id: str = Query("all"),
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    party_type: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    """Current Status Card — alias for summary_v1. Same canonical Part-B site table."""
    t0 = time.perf_counter()

    # The implemented source-cost view is a stable alias, not the old disabled
    # scaffold. Existing feature-flag settings are not rewritten.

    cid = user["company_id"]
    now = datetime.now(timezone.utc)
    fy_start = f"{now.year if now.month >= 4 else now.year - 1}-04-01"
    df = from_date or fy_start
    dt = to_date or now.strftime("%Y-%m-%d")

    site_filter = None if site_id == "all" else [site_id]

    sites_result, company_totals, db_queries = await compute_partb_site_table(
        company_id=cid, from_date=df, to_date=dt, site_ids=site_filter, user=user
    )

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

    return {
        "version": "current_status_v1",
        "filters": {"site_id": site_id, "from_date": df, "to_date": dt, "party_type": party_type},
        "company_totals": company_totals,
        "site_table": sites_result,
        "drilldown_fields": sorted(DRILLDOWN_FIELD_ENUM),
        "drilldown_base": "/api/simple-reports/company/partb-drilldown",
        "meta": {
            "alias_of": "summary_v1",
            "calculation_basis": "earned_source_cost_v162",
            "ignored_filters": ["party_type"] if party_type else [],
            "computed_at": datetime.now(timezone.utc).isoformat(),
            "perf": {"time_ms": elapsed_ms, "db_queries": db_queries},
        },
    }


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT: widget1_site_summary_v2 — kept for backward compat, calls canonical
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/widget1_site_summary_v2")
async def widget1_site_summary_v2(
    site_id: str = Query("all"),
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    party_type: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    """Widget-1 (legacy name) — delegates to canonical compute_partb_site_table."""
    t0 = time.perf_counter()

    if not flag_enabled("FF_DASH_WIDGET1_V2"):
        return {"error": "FF_DASH_WIDGET1_V2 is DISABLED", "version": "widget1_site_summary_v2"}

    cid = user["company_id"]
    now = datetime.now(timezone.utc)
    fy_start = f"{now.year if now.month >= 4 else now.year - 1}-04-01"
    df = from_date or fy_start
    dt = to_date or now.strftime("%Y-%m-%d")

    site_filter = None if site_id == "all" else [site_id]

    sites_result, company_totals, db_queries = await compute_partb_site_table(
        company_id=cid, from_date=df, to_date=dt, site_ids=site_filter, user=user
    )

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

    return {
        "version": "widget1_site_summary_v2",
        "filters": {"site_id": site_id, "from_date": df, "to_date": dt, "party_type": party_type},
        "company_totals": company_totals,
        "sites": sites_result,
        "meta": {
            "computed_at": datetime.now(timezone.utc).isoformat(),
            "perf": {"time_ms": elapsed_ms, "db_queries": db_queries},
        },
    }


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT: current_status_contract_v1 — Read-only contract registry (CS4)
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/current_status_contract_v1")
async def dashboard_current_status_contract_v1(
    user: dict = Depends(get_current_user),
):
    """Contract Registry for current_status_v1. Read-only. No DB queries."""
    if not flag_enabled("FF_DASH_CURRENT_STATUS_CONTRACT_V1"):
        return {"error": "FF_DASH_CURRENT_STATUS_CONTRACT_V1 is DISABLED", "version": "current_status_contract_v1"}

    return {
        "version": "current_status_contract_v1",
        "applies_to": "current_status_v1",
        "alias_of": "summary_v1",
        "canonical_compute": "compute_partb_site_table(tenant, from_date, to_date, site_filter)",
        "endpoints": {
            "current_status_v1": "/api/dashboard/company-report/current_status_v1",
            "summary_v1": "/api/dashboard/company-report/summary_v1",
            "drilldown": "/api/simple-reports/company/partb-drilldown",
        },
        "fields": {
            "site_row_fields": [
                "total_bill_value",
                "non_supplier_cost",
                "other_cost",
                "transfer_sent",
                "transfer_received",
                "transfer_net_effect",
                "total_cost",
                "total_expense",
                "gross_received",
                "cheque_received",
                "income_from_source",
                "status_value",
            ],
            "company_totals_fields": [
                "total_bill_value",
                "non_supplier_cost",
                "other_cost",
                "transfer_net_effect",
                "total_cost",
                "total_expense",
                "gross_received",
                "cheque_received",
                "income_from_source",
                "status_value",
                "active_sites",
            ],
            "derived_fields": [
                {
                    "field": "status_value",
                    "rule": "income - expense (sign-aware transfer_net_effect). No direct drilldown.",
                    "formula": "(cheque_received + income_from_source + max(transfer_net,0)) - (total_expense + abs(min(transfer_net,0)))",
                },
            ],
            "context_fields": [
                "site_id",
                "site_name",
                "is_office",
            ],
            "counts_fields": [
                "counts.bills",
                "counts.payments",
                "counts.other_cost_entries",
                "counts.govt_receipts",
                "counts.transfers",
            ],
        },
        "drilldown": {
            "allowed_fields": sorted(DRILLDOWN_FIELD_ENUM),
            "field_mapping_notes": {
                "bill_value": "Maps to total_bill_value in site_row. Source: bill records (grand_total).",
                "non_supplier_cost": "Direct. Source: payment records (non-supplier type).",
                "other_cost": "Aggregate of daily expense + salary + wage + receivable deals + guarantee entries.",
                "transfer_net": "Maps to transfer_net_effect. Source: inter-site transfer records (sent - received).",
                "total_cost": "non_supplier_cost + other_cost. Composite — drilldown shows both.",
                "gross_received": "Direct. Source: receipt records (gross_amount).",
                "cheque_received": "Direct. Source: receipt records (cheque_amount).",
                "income_from_source": "Direct. Source: other income records (total_amount).",
                "total_expense": "total_bill_value + total_cost. Composite.",
                "retention_money": "Company KPI. Source: receipt records (retention field).",
                "p2_receivables": "Company KPI. Source: receivable deal records.",
                "bg_amount": "Company KPI. Source: guarantee records.",
                "interest_accrued": "Company KPI. Source: loan schedule records (interest).",
            },
        },
        "change_policy": {
            "add_field_rule": "Registry-first additive-only in v1",
            "deprecate_rule": "Deprecate in v1, remove only in v2/v3",
            "formula_change_rule": "FORBIDDEN in v1; must be v2 compute + v2 endpoint",
            "client_visibility_rule": "Future: tag fields for erp/app if needed",
        },
        "meta": {
            "computed_at": datetime.now(timezone.utc).isoformat(),
        },
    }


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT: current_status_registry_v1 — UI Registry (CS5-S1, read-only)
# ══════════════════════════════════════════════════════════════════════════════

import hashlib as _hashlib

# Static UI spec — no formulas, no collection names, no tenant data
_BASE_SPEC = {
    "spec_version": "1.0.0",
    "card": {
        "id": "current_status",
        "title": "Current Status",
        "subtitle": "Site Summary · Drilldown",
        "icon": "ActivityPulse",
        "theme_hint": "status",
    },
    "filters_ui": {
        "allowed_filters": ["site_id", "from_date", "to_date"],
        "defaults": {
            "site_id": "all",
            "from_date": "FY_START",
            "to_date": "TODAY",
        },
        "notes": [
            "party_type accepted by APIs but intentionally not used in Part-B calculations",
            "filters are UI-only guidance; canonical computations remain unchanged",
        ],
    },
    "sections": [
        {
            "id": "company_card",
            "title": "Company",
            "icon": "Building2",
            "field_keys": [
                "total_bill_value", "non_supplier_cost", "other_cost",
                "transfer_net_effect", "total_cost", "total_expense",
                "gross_received", "cheque_received", "income_from_source",
                "status_value",
            ],
        },
        {
            "id": "site_cards",
            "title": "Sites",
            "icon": "MapPin",
            "field_keys": [
                "total_bill_value", "non_supplier_cost", "other_cost",
                "transfer_net_effect", "total_cost", "total_expense",
                "gross_received", "cheque_received", "income_from_source",
                "status_value",
            ],
        },
    ],
    "fields": [
        {"key": "total_bill_value", "label_en": "Bills", "format": "money", "order": 10, "clickable": True, "drilldown_key": "bill_value"},
        {"key": "non_supplier_cost", "label_en": "Non-Supplier Cost", "format": "money", "order": 20, "clickable": True, "drilldown_key": "non_supplier_cost"},
        {"key": "other_cost", "label_en": "Other Cost", "format": "money", "order": 30, "clickable": True, "drilldown_key": "other_cost"},
        {"key": "transfer_net_effect", "label_en": "Transfer Net", "format": "money", "order": 40, "clickable": True, "drilldown_key": "transfer_net"},
        {"key": "total_cost", "label_en": "Total Cost", "format": "money", "order": 50, "clickable": True, "drilldown_key": "total_cost"},
        {"key": "total_expense", "label_en": "Total Expense", "format": "money", "order": 60, "clickable": True, "drilldown_key": "total_expense"},
        {"key": "gross_received", "label_en": "Gross Received", "format": "money", "order": 70, "clickable": True, "drilldown_key": "gross_received"},
        {"key": "cheque_received", "label_en": "Cheque Received", "format": "money", "order": 80, "clickable": True, "drilldown_key": "cheque_received"},
        {"key": "income_from_source", "label_en": "Other Income", "format": "money", "order": 90, "clickable": True, "drilldown_key": "income_from_source"},
        {"key": "status_value", "label_en": "Status", "format": "money", "order": 100, "clickable": False, "drilldown_key": None},
        {"key": "transfer_sent", "label_en": "Transfer Sent", "format": "money", "order": 110, "clickable": False, "visibility": "context"},
        {"key": "transfer_received", "label_en": "Transfer Received", "format": "money", "order": 120, "clickable": False, "visibility": "context"},
        {"key": "is_office", "label_en": "Office Site", "format": "text", "order": 130, "clickable": False, "visibility": "context"},
        {"key": "counts", "label_en": "Counts", "format": "object", "order": 140, "clickable": False, "visibility": "context"},
    ],
}

_CHANGE_POLICY = {
    "allowed_without_version_bump": [
        "rename labels",
        "reorder fields",
        "change icons/theme hints",
        "hide/show fields (UI only)",
        "regroup fields into sections",
        "add UI-only fields (MUST map to an existing response key)",
    ],
    "requires_new_version": [
        "any formula change",
        "any new computed numeric field",
        "any DB query change",
        "any change to Part-B canonical meanings",
        "any change to drilldown semantics",
    ],
    "hard_blocked": [
        "expose tenant identifiers",
        "include DB collection names",
        "enable public caching",
    ],
    "enforcement_rule": "If any non-meta canonical field behavior diverges from compute_partb_site_table -> FAIL + rollback immediately.",
}


def _spec_hash(obj: dict) -> str:
    """Deterministic SHA-256 of a dict: sorted keys, compact separators, utf-8."""
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "sha256:" + _hashlib.sha256(raw).hexdigest()


@router.get("/current_status_registry_v1")
async def dashboard_current_status_registry_v1(
    user: dict = Depends(get_current_user),
):
    """Current Status UI Registry — pure static JSON, zero DB queries."""
    if not flag_enabled("FF_DASH_CURRENT_STATUS_REGISTRY_V1"):
        return {"error": "FF_DASH_CURRENT_STATUS_REGISTRY_V1 is DISABLED", "version": "current_status_registry_v1"}

    base_hash = _spec_hash(_BASE_SPEC)
    effective_spec = _BASE_SPEC  # S1: no overrides yet

    return {
        "version": "current_status_registry_v1",
        "base_spec_hash": base_hash,
        "effective_spec_hash": _spec_hash(effective_spec),
        "override_present": False,
        "base_spec": _BASE_SPEC,
        "effective_spec": effective_spec,
        "change_policy": _CHANGE_POLICY,
        "meta": {
            "computed_at": datetime.now(timezone.utc).isoformat(),
            "db_queries": 0,
            "hash_method": "sha256(json.dumps(obj, sort_keys=True, separators=(',',':'), ensure_ascii=False).encode('utf-8'))",
        },
    }


# ══════════════════════════════════════════════════════════════════════════════
# CS6 — Born-Versioned "Current Status v2" Skeleton
# v1 frozen forever. v2 is the ONLY path for future formula/meaning changes.
# ══════════════════════════════════════════════════════════════════════════════

# ── v2 Base Spec (skeleton: empty fields, stable schema) ─────────────────────
_V2_BASE_SPEC = {
    "spec_version": "2.0.0",
    "card": {
        "id": "current_status_v2",
        "title": "Current Status",
        "subtitle": "v2 — Born-Versioned Skeleton",
        "icon": "ActivityPulse",
        "theme_hint": "status",
    },
    "fields": [],
    "sections": [],
    "notes": "CS6-S1 skeleton. Fields and sections will be defined in CS6-S2+.",
}

# ── v2 Change Policy ─────────────────────────────────────────────────────────
_V2_CHANGE_POLICY = {
    "ui_only_changes_allowed": True,
    "formula_change_requires_new_version": True,
    "proof_gates": [
        "flag_off_by_default",
        "rollback",
        "parity",
        "golden_diff",
        "staged_rollout",
    ],
    "v1_is_frozen_forever": True,
    "v2_evolution_rules": [
        "v2 fields can be added (additive only) without new version",
        "v2 formula changes require CS6-S3+ stage with full parity proof",
        "v2 field removal requires deprecation cycle (hidden → removed in v3)",
        "v2 drilldown changes are BREAKING → require proof gate + flag",
    ],
}


@router.get("/current_status_v2")
async def dashboard_current_status_v2(
    user: dict = Depends(get_current_user),
):
    """
    Current Status v2 — Born-Versioned Skeleton.
    Returns minimal valid payload shape. No formulas, no computation.
    v1 stays frozen forever.
    """
    from fastapi.responses import JSONResponse

    if not flag_enabled("FF_DASH_CURRENT_STATUS_V2"):
        return JSONResponse(
            content={"error": "FF_DASH_CURRENT_STATUS_V2 is DISABLED", "version": "current_status_v2"},
            headers={
                "Cache-Control": "no-store, no-cache, must-revalidate",
                "Vary": "Authorization, Cookie, X-Client",
            },
        )

    t0 = time.time()
    payload = {
        "version": "v2",
        "company_totals": {},
        "site_table": [],
        "drilldown_fields": [],
        "drilldown_base": {},
        "meta": {
            "perf_ms": round((time.time() - t0) * 1000, 1),
            "db_queries": 0,
            "source": "current_status_v2",
            "flags": {"FF_DASH_CURRENT_STATUS_V2": True},
            "computed_at": datetime.now(timezone.utc).isoformat(),
        },
    }

    return JSONResponse(
        content=payload,
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate",
            "Vary": "Authorization, Cookie, X-Client",
        },
    )


@router.get("/current_status_contract_v2")
async def dashboard_current_status_contract_v2(
    user: dict = Depends(get_current_user),
):
    """
    Current Status v2 Contract Registry — pure static JSON, zero DB queries.
    Governance doc: schema, hashes, change policy.
    """
    from fastapi.responses import JSONResponse

    if not flag_enabled("FF_DASH_CURRENT_STATUS_CONTRACT_V2"):
        return JSONResponse(
            content={"error": "FF_DASH_CURRENT_STATUS_CONTRACT_V2 is DISABLED", "version": "current_status_contract_v2"},
            headers={
                "Cache-Control": "no-store, no-cache, must-revalidate",
                "Vary": "Authorization, Cookie, X-Client",
            },
        )

    base_hash = _spec_hash(_V2_BASE_SPEC)
    policy_hash = _spec_hash(_V2_CHANGE_POLICY)

    contract = {
        "version": "v2",
        "base_spec": _V2_BASE_SPEC,
        "hashes": {
            "base_spec_sha256": base_hash,
            "change_policy_sha256": policy_hash,
        },
        "change_policy": _V2_CHANGE_POLICY,
        "meta": {
            "db_queries": 0,
            "computed_at": datetime.now(timezone.utc).isoformat(),
        },
    }

    return JSONResponse(
        content=contract,
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate",
            "Vary": "Authorization, Cookie, X-Client",
        },
    )
