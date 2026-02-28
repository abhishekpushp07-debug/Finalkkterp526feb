"""
Company Insights — Born-Versioned KPI Module (CS8)
Separate from Current Status. 3-tab progressive response.
Feature-flagged. Tenant-isolated. Zero N+1.

CS8-S1: Skeleton with placeholder values.
CS8-S2: Real data for financial_summary via compute_partb_site_table wrapper.
CS8-S3: Real data for financial_kpis (10 KPIs). Shares Part-B call with S2.
"""
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from deps import get_current_user, db
from feature_flags import flag_enabled
from datetime import datetime, timezone
import time
import json
import hashlib

router = APIRouter(prefix="/api/dashboard/company-insights", tags=["company-insights"])

_SECURITY_HEADERS = {
    "Cache-Control": "no-store, no-cache, must-revalidate",
    "Vary": "Authorization, Cookie, X-Client",
}

# ══════════════════════════════════════════════════════════════════════════════
# BASE SPEC — UI governance catalog (static, 0 DB)
# ══════════════════════════════════════════════════════════════════════════════

_BASE_SPEC = {
    "spec_version": "1.0.0",
    "tabs": ["financial", "operational", "adhoc"],
    "sections": [
        {"key": "financial_summary", "tab": "financial", "title": "Financial Summary", "order": 1},
        {"key": "financial_kpis", "tab": "financial", "title": "Financial KPIs", "order": 2},
        {"key": "operational_summary", "tab": "operational", "title": "Operational Summary", "order": 1},
        {"key": "operational_kpis", "tab": "operational", "title": "Operational KPIs", "order": 2},
        {"key": "adhoc_summary", "tab": "adhoc", "title": "Ad-Hoc Insights", "order": 1},
        {"key": "adhoc_kpis", "tab": "adhoc", "title": "Ad-Hoc KPIs", "order": 2},
    ],
    "kpi_catalog": [
        # financial_summary (CS8-S2)
        {"kpi_key": "total_revenue", "label": "Total Revenue", "format": "money", "section": "financial_summary", "order": 1, "click_rule": None},
        {"kpi_key": "total_expenditure", "label": "Total Expenditure", "format": "money", "section": "financial_summary", "order": 2, "click_rule": None},
        {"kpi_key": "net_position", "label": "Net Position", "format": "money", "section": "financial_summary", "order": 3, "click_rule": None},
        # financial_kpis (CS8-S3) — 10 KPIs
        {"kpi_key": "outstanding_payables", "label": "Outstanding Payables", "format": "money", "section": "financial_kpis", "order": 1, "click_rule": "drilldown"},
        {"kpi_key": "outstanding_receivables", "label": "Outstanding Receivables", "format": "money", "section": "financial_kpis", "order": 2, "click_rule": "drilldown"},
        {"kpi_key": "cash_in_hand", "label": "Cash in Hand", "format": "money", "section": "financial_kpis", "order": 3, "click_rule": None},
        {"kpi_key": "total_bills_count", "label": "Total Bills", "format": "count", "section": "financial_kpis", "order": 4, "click_rule": None},
        {"kpi_key": "total_payments_count", "label": "Total Payments", "format": "count", "section": "financial_kpis", "order": 5, "click_rule": None},
        {"kpi_key": "avg_bill_value", "label": "Avg Bill Value", "format": "money", "section": "financial_kpis", "order": 6, "click_rule": None},
        {"kpi_key": "collection_efficiency_pct", "label": "Collection Efficiency", "format": "percent", "section": "financial_kpis", "order": 7, "click_rule": None},
        {"kpi_key": "cost_ratio_pct", "label": "Cost to Revenue Ratio", "format": "percent", "section": "financial_kpis", "order": 8, "click_rule": None},
        {"kpi_key": "transfer_net_effect", "label": "Transfer Net Effect", "format": "money", "section": "financial_kpis", "order": 9, "click_rule": None},
        {"kpi_key": "other_cost_total", "label": "Other Costs", "format": "money", "section": "financial_kpis", "order": 10, "click_rule": None},
        # operational_summary (CS8-S4) — 8 KPIs
        {"kpi_key": "active_sites", "label": "Active Sites", "format": "count", "section": "operational_summary", "order": 1, "click_rule": None},
        {"kpi_key": "inactive_sites", "label": "Inactive Sites", "format": "count", "section": "operational_summary", "order": 2, "click_rule": None},
        {"kpi_key": "total_parties", "label": "Total Parties", "format": "count", "section": "operational_summary", "order": 3, "click_rule": None},
        {"kpi_key": "total_challans", "label": "Total Challans", "format": "count", "section": "operational_summary", "order": 4, "click_rule": None},
        {"kpi_key": "pending_challans", "label": "Pending Challans", "format": "count", "section": "operational_summary", "order": 5, "click_rule": "drilldown"},
        {"kpi_key": "unchecked_bills", "label": "Unchecked Bills", "format": "count", "section": "operational_summary", "order": 6, "click_rule": "drilldown"},
        {"kpi_key": "unchecked_expenses", "label": "Unchecked Expenses", "format": "count", "section": "operational_summary", "order": 7, "click_rule": "drilldown"},
        {"kpi_key": "last_activity_days", "label": "Days Since Last Activity", "format": "days", "section": "operational_summary", "order": 8, "click_rule": None},
        # operational_kpis (placeholder)
        {"kpi_key": "avg_payment_days", "label": "Avg Payment Days", "format": "days", "section": "operational_kpis", "order": 1, "click_rule": None},
        # adhoc (placeholder)
        {"kpi_key": "retention_money", "label": "Retention Money", "format": "money", "section": "adhoc_summary", "order": 1, "click_rule": "drilldown"},
        {"kpi_key": "bg_amount", "label": "Bank Guarantee Amount", "format": "money", "section": "adhoc_summary", "order": 2, "click_rule": None},
        {"kpi_key": "interest_accrued", "label": "Interest Accrued", "format": "money", "section": "adhoc_kpis", "order": 1, "click_rule": None},
    ],
}

_CHANGE_POLICY = {
    "ui_only_changes_allowed": True,
    "kpi_add_delete_rename_regroup_allowed_via_registry": True,
    "formula_change_requires_new_version": True,
    "proof_gates": ["flag_off_by_default", "rollback", "parity", "golden_diff", "staged_rollout"],
    "v1_contract_stable": True,
}


def _spec_hash(obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def _placeholder_kpis(kpi_keys, unit="INR"):
    return [{"kpi_key": k, "value": None, "unit": unit, "meta": {"source": "placeholder", "db_queries": 0}} for k in kpi_keys]


def _placeholder_section(key, tab, title, kpi_defs):
    """kpi_defs: list of (kpi_key, unit) tuples or just kpi_key strings."""
    kpis = []
    for d in kpi_defs:
        if isinstance(d, tuple):
            kpis.append({"kpi_key": d[0], "value": None, "unit": d[1], "meta": {"source": "placeholder", "db_queries": 0}})
        else:
            kpis.append({"kpi_key": d, "value": None, "unit": "INR", "meta": {"source": "placeholder", "db_queries": 0}})
    return {"key": key, "tab": tab, "title": title, "status": "placeholder", "kpis": kpis}


# ══════════════════════════════════════════════════════════════════════════════
# SHARED Part-B call (used by S1 + S2 to avoid duplicate queries)
# ══════════════════════════════════════════════════════════════════════════════

async def _get_partb_data(company_id: str, from_date: str, to_date: str):
    """Call compute_partb_site_table once, return (sites, company_totals, db_queries)."""
    from routers.dashboard_widgets import compute_partb_site_table
    return await compute_partb_site_table(
        company_id=company_id, from_date=from_date, to_date=to_date, site_ids=None,
    )


# ══════════════════════════════════════════════════════════════════════════════
# CS8-S2: Financial Summary from Part-B company_totals
# ══════════════════════════════════════════════════════════════════════════════

def _build_financial_summary(company_totals, partb_dbq):
    total_revenue = round(company_totals.get("gross_received", 0) + company_totals.get("income_from_source", 0), 2)
    total_expenditure = round(company_totals.get("total_expense", 0), 2)
    net_position = round(company_totals.get("status_value", 0), 2)
    src = "compute_partb_site_table"
    return {
        "key": "financial_summary", "tab": "financial", "title": "Financial Summary", "status": "ready",
        "kpis": [
            {"kpi_key": "total_revenue", "value": total_revenue, "unit": "INR", "meta": {"source": src, "db_queries": partb_dbq}},
            {"kpi_key": "total_expenditure", "value": total_expenditure, "unit": "INR", "meta": {"source": src, "db_queries": 0}},
            {"kpi_key": "net_position", "value": net_position, "unit": "INR", "meta": {"source": src, "db_queries": 0}},
        ],
    }


# ══════════════════════════════════════════════════════════════════════════════
# CS8-S3: Financial KPIs (10 KPIs) — Part-B + 2 extra queries
# ══════════════════════════════════════════════════════════════════════════════

async def _build_financial_kpis(company_id, company_totals, from_date, to_date, partb_already_counted):
    """
    Build 10 financial KPIs. Reuses company_totals from shared Part-B call.
    2 NEW queries: outstanding_payables (bills aggregate) + cash_in_hand (bank_accounts).
    """
    extra_dbq = 0
    src_partb = "compute_partb_site_table"

    # ── KPIs from Part-B (0 extra queries) ────────────────────────────────
    total_bill_value = company_totals.get("total_bill_value", 0)
    gross_received = company_totals.get("gross_received", 0)
    income_from_source = company_totals.get("income_from_source", 0)
    total_expense = company_totals.get("total_expense", 0)
    transfer_net = round(company_totals.get("transfer_net_effect", 0), 2)
    other_cost = round(company_totals.get("other_cost", 0), 2)

    outstanding_receivables = round(total_bill_value - gross_received, 2)
    total_revenue = gross_received + income_from_source

    # collection_efficiency: % of billed amount actually received
    collection_eff = round((gross_received / total_bill_value * 100), 2) if total_bill_value > 0 else 0.0
    # cost_ratio: expenditure as % of revenue
    cost_ratio = round((total_expense / total_revenue * 100), 2) if total_revenue > 0 else 0.0

    # ── KPI: outstanding_payables (1 new query) ──────────────────────────
    try:
        pipeline = [
            {"$match": {"company_id": company_id, "bill_date": {"$gte": from_date, "$lte": to_date}}},
            {"$group": {"_id": None, "total_grand": {"$sum": "$grand_total"}, "total_paid": {"$sum": {"$ifNull": ["$paid_amount", 0]}}, "count": {"$sum": 1}}},
        ]
        agg_result = await db.bills.aggregate(pipeline).to_list(1)
        extra_dbq += 1
        if agg_result:
            bills_total = agg_result[0].get("total_grand", 0) or 0
            bills_paid = agg_result[0].get("total_paid", 0) or 0
            bills_count = agg_result[0].get("count", 0)
            outstanding_payables = round(bills_total - bills_paid, 2)
        else:
            outstanding_payables = 0.0
            bills_count = 0
    except Exception:
        outstanding_payables = None
        bills_count = 0

    # ── KPI: cash_in_hand (1 new query) ──────────────────────────────────
    try:
        bank_docs = await db.bank_accounts.find(
            {"company_id": company_id}, {"_id": 0, "balance": 1}
        ).to_list(100)
        extra_dbq += 1
        cash_in_hand = round(sum(d.get("balance", 0) or 0 for d in bank_docs), 2)
    except Exception:
        cash_in_hand = None

    # ── KPI: total_payments_count (1 new query) ─────────────────────────
    try:
        payments_count = await db.payments.count_documents(
            {"company_id": company_id, "payment_date": {"$gte": from_date, "$lte": to_date}}
        )
        extra_dbq += 1
    except Exception:
        payments_count = 0

    # ── KPI: avg_bill_value (derived, 0 extra queries) ──────────────────
    avg_bill = round(total_bill_value / bills_count, 2) if bills_count > 0 else 0.0

    kpis = [
        {"kpi_key": "outstanding_payables", "value": outstanding_payables, "unit": "INR", "meta": {"source": "bills_aggregate", "db_queries": 1}},
        {"kpi_key": "outstanding_receivables", "value": outstanding_receivables, "unit": "INR", "meta": {"source": src_partb, "db_queries": 0}},
        {"kpi_key": "cash_in_hand", "value": cash_in_hand, "unit": "INR", "meta": {"source": "bank_accounts", "db_queries": 1}},
        {"kpi_key": "total_bills_count", "value": bills_count, "unit": "count", "meta": {"source": "bills_aggregate", "db_queries": 0}},
        {"kpi_key": "total_payments_count", "value": payments_count, "unit": "count", "meta": {"source": "payments_count", "db_queries": 1}},
        {"kpi_key": "avg_bill_value", "value": avg_bill, "unit": "INR", "meta": {"source": "derived", "db_queries": 0}},
        {"kpi_key": "collection_efficiency_pct", "value": collection_eff, "unit": "%", "meta": {"source": "derived", "db_queries": 0}},
        {"kpi_key": "cost_ratio_pct", "value": cost_ratio, "unit": "%", "meta": {"source": "derived", "db_queries": 0}},
        {"kpi_key": "transfer_net_effect", "value": transfer_net, "unit": "INR", "meta": {"source": src_partb, "db_queries": 0}},
        {"kpi_key": "other_cost_total", "value": other_cost, "unit": "INR", "meta": {"source": src_partb, "db_queries": 0}},
    ]

    return {
        "key": "financial_kpis", "tab": "financial", "title": "Financial KPIs",
        "status": "ready", "kpis": kpis,
    }, extra_dbq


# ══════════════════════════════════════════════════════════════════════════════
# CS8-S4: Operational Summary (8 KPIs) — Part-B reuse + 4 count queries
# ══════════════════════════════════════════════════════════════════════════════

async def _build_operational_summary(company_id, company_totals, from_date, to_date):
    """
    Build 8 operational KPIs.
    Reuses company_totals.active_sites from shared Part-B call.
    4 NEW queries: sites count, parties count, challans aggregate, bills/expenses unchecked.
    """
    extra_dbq = 0

    # ── KPI: active_sites (from Part-B, 0 extra queries) ─────────────────
    active_sites = company_totals.get("active_sites", 0)

    # ── KPI: inactive_sites + total sites (1 query) ─────────────────────
    try:
        pipeline = [
            {"$match": {"company_id": company_id}},
            {"$group": {"_id": "$status", "count": {"$sum": 1}}},
        ]
        status_counts = await db.sites.aggregate(pipeline).to_list(10)
        extra_dbq += 1
        status_map = {r["_id"]: r["count"] for r in status_counts}
        inactive_sites = status_map.get("inactive", 0)
    except Exception:
        inactive_sites = None

    # ── KPI: total_parties (1 query) ─────────────────────────────────────
    try:
        total_parties = await db.parties.count_documents({"company_id": company_id})
        extra_dbq += 1
    except Exception:
        total_parties = None

    # ── KPI: total_challans + pending_challans (1 query) ─────────────────
    try:
        ch_pipeline = [
            {"$match": {"company_id": company_id, "challan_date": {"$gte": from_date, "$lte": to_date}}},
            {"$group": {"_id": "$status", "count": {"$sum": 1}}},
        ]
        ch_counts = await db.challans.aggregate(ch_pipeline).to_list(20)
        extra_dbq += 1
        ch_map = {r["_id"]: r["count"] for r in ch_counts}
        total_challans = sum(ch_map.values())
        pending_challans = total_challans - ch_map.get("converted", 0)
    except Exception:
        total_challans = None
        pending_challans = None

    # ── KPI: unchecked_bills + unchecked_expenses (1 query with union) ───
    try:
        unchecked_bills = await db.bills.count_documents(
            {"company_id": company_id, "checked_status": {"$ne": "checked"}}
        )
        extra_dbq += 1
        unchecked_expenses = await db.expenses.count_documents(
            {"company_id": company_id, "checked_status": {"$ne": "checked"}}
        )
        extra_dbq += 1
    except Exception:
        unchecked_bills = None
        unchecked_expenses = None

    # ── KPI: last_activity_days (derived from latest bill/payment date) ──
    try:
        from datetime import date
        today = date.today()
        latest_bill = await db.bills.find_one(
            {"company_id": company_id}, {"_id": 0, "bill_date": 1},
            sort=[("bill_date", -1)],
        )
        extra_dbq += 1
        latest_pay = await db.payments.find_one(
            {"company_id": company_id}, {"_id": 0, "payment_date": 1},
            sort=[("payment_date", -1)],
        )
        extra_dbq += 1
        dates = []
        if latest_bill and latest_bill.get("bill_date"):
            dates.append(latest_bill["bill_date"])
        if latest_pay and latest_pay.get("payment_date"):
            dates.append(latest_pay["payment_date"])
        if dates:
            latest_str = max(dates)
            latest_date = date.fromisoformat(latest_str) if isinstance(latest_str, str) else latest_str
            last_activity_days = (today - latest_date).days
        else:
            last_activity_days = None
    except Exception:
        last_activity_days = None

    kpis = [
        {"kpi_key": "active_sites", "value": active_sites, "unit": "count", "meta": {"source": "compute_partb_site_table", "db_queries": 0}},
        {"kpi_key": "inactive_sites", "value": inactive_sites, "unit": "count", "meta": {"source": "sites_aggregate", "db_queries": 1}},
        {"kpi_key": "total_parties", "value": total_parties, "unit": "count", "meta": {"source": "parties_count", "db_queries": 1}},
        {"kpi_key": "total_challans", "value": total_challans, "unit": "count", "meta": {"source": "challans_aggregate", "db_queries": 1}},
        {"kpi_key": "pending_challans", "value": pending_challans, "unit": "count", "meta": {"source": "challans_aggregate", "db_queries": 0}},
        {"kpi_key": "unchecked_bills", "value": unchecked_bills, "unit": "count", "meta": {"source": "bills_count", "db_queries": 1}},
        {"kpi_key": "unchecked_expenses", "value": unchecked_expenses, "unit": "count", "meta": {"source": "expenses_count", "db_queries": 1}},
        {"kpi_key": "last_activity_days", "value": last_activity_days, "unit": "days", "meta": {"source": "bills+payments_latest", "db_queries": 2}},
    ]

    return {
        "key": "operational_summary", "tab": "operational", "title": "Operational Summary",
        "status": "ready", "kpis": kpis,
    }, extra_dbq


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/insights_registry_v1")
async def insights_registry_v1(user: dict = Depends(get_current_user)):
    """Company Insights Registry — pure static JSON, zero DB queries."""
    if not flag_enabled("FF_DASH_INSIGHTS_REGISTRY_V1"):
        return JSONResponse(
            content={"error": "FF_DASH_INSIGHTS_REGISTRY_V1 is DISABLED", "version": "insights_registry_v1"},
            headers=_SECURITY_HEADERS,
        )
    return JSONResponse(
        content={
            "version": "v1",
            "base_spec": _BASE_SPEC,
            "hashes": {"base_spec_sha256": _spec_hash(_BASE_SPEC), "change_policy_sha256": _spec_hash(_CHANGE_POLICY)},
            "change_policy": _CHANGE_POLICY,
            "meta": {"db_queries": 0, "computed_at": datetime.now(timezone.utc).isoformat()},
        },
        headers=_SECURITY_HEADERS,
    )


@router.get("/insights_v1")
async def insights_v1(user: dict = Depends(get_current_user)):
    """
    Company Insights v1 — Born-Versioned Sectioned Response.
    CS8-S2: financial_summary real data (REALDATA_S1).
    CS8-S3: financial_kpis real data (REALDATA_S2).
    Shared Part-B call avoids duplicate queries.
    """
    if not flag_enabled("FF_DASH_INSIGHTS_V1"):
        return JSONResponse(
            content={"error": "FF_DASH_INSIGHTS_V1 is DISABLED", "version": "insights_v1"},
            headers=_SECURITY_HEADERS,
        )

    t0 = time.time()
    total_db_queries = 0
    s1_on = flag_enabled("FF_DASH_INSIGHTS_V1_REALDATA_S1")
    s2_on = flag_enabled("FF_DASH_INSIGHTS_V1_REALDATA_S2")
    o1_on = flag_enabled("FF_DASH_INSIGHTS_V1_REALDATA_O1")

    # ── Shared Part-B call (if any financial or operational section needs it) ─
    company_totals = None
    partb_dbq = 0
    company_id = ""
    fy_start = ""
    to_date = ""
    if s1_on or s2_on or o1_on:
        company_id = user.get("company_id", "")
        now = datetime.now(timezone.utc)
        fy_start = f"{now.year if now.month >= 4 else now.year - 1}-04-01"
        to_date = now.strftime("%Y-%m-%d")
        try:
            _sites, company_totals, partb_dbq = await _get_partb_data(company_id, fy_start, to_date)
            total_db_queries += partb_dbq
        except Exception:
            company_totals = {}
            partb_dbq = 0

    # ── financial_summary ─────────────────────────────────────────────────
    if s1_on and company_totals is not None:
        financial_summary = _build_financial_summary(company_totals, partb_dbq)
    else:
        financial_summary = _placeholder_section(
            "financial_summary", "financial", "Financial Summary",
            ["total_revenue", "total_expenditure", "net_position"],
        )

    # ── financial_kpis ────────────────────────────────────────────────────
    if s2_on and company_totals is not None:
        try:
            financial_kpis, fk_extra_dbq = await _build_financial_kpis(
                company_id, company_totals, fy_start, to_date, partb_dbq,
            )
            total_db_queries += fk_extra_dbq
        except Exception:
            financial_kpis = _placeholder_section(
                "financial_kpis", "financial", "Financial KPIs",
                [("outstanding_payables", "INR"), ("outstanding_receivables", "INR"), ("cash_in_hand", "INR"),
                 ("total_bills_count", "count"), ("total_payments_count", "count"), ("avg_bill_value", "INR"),
                 ("collection_efficiency_pct", "%"), ("cost_ratio_pct", "%"),
                 ("transfer_net_effect", "INR"), ("other_cost_total", "INR")],
            )
            financial_kpis["status"] = "degraded"
    else:
        financial_kpis = _placeholder_section(
            "financial_kpis", "financial", "Financial KPIs",
            [("outstanding_payables", "INR"), ("outstanding_receivables", "INR"), ("cash_in_hand", "INR"),
             ("total_bills_count", "count"), ("total_payments_count", "count"), ("avg_bill_value", "INR"),
             ("collection_efficiency_pct", "%"), ("cost_ratio_pct", "%"),
             ("transfer_net_effect", "INR"), ("other_cost_total", "INR")],
        )

    # ── operational_summary ──────────────────────────────────────────────
    if o1_on and company_totals is not None:
        try:
            operational_summary, os_extra_dbq = await _build_operational_summary(
                company_id, company_totals, fy_start, to_date,
            )
            total_db_queries += os_extra_dbq
        except Exception:
            operational_summary = _placeholder_section(
                "operational_summary", "operational", "Operational Summary",
                [("active_sites", "count"), ("inactive_sites", "count"), ("total_parties", "count"),
                 ("total_challans", "count"), ("pending_challans", "count"), ("unchecked_bills", "count"),
                 ("unchecked_expenses", "count"), ("last_activity_days", "days")],
            )
            operational_summary["status"] = "degraded"
    else:
        operational_summary = _placeholder_section(
            "operational_summary", "operational", "Operational Summary",
            [("active_sites", "count"), ("inactive_sites", "count"), ("total_parties", "count"),
             ("total_challans", "count"), ("pending_challans", "count"), ("unchecked_bills", "count"),
             ("unchecked_expenses", "count"), ("last_activity_days", "days")],
        )

    # ── Other sections: always placeholders ───────────────────────────────
    sections = [
        financial_summary,
        financial_kpis,
        operational_summary,
        _placeholder_section("operational_kpis", "operational", "Operational KPIs",
                             [("avg_payment_days", "days")]),
        _placeholder_section("adhoc_summary", "adhoc", "Ad-Hoc Insights",
                             [("retention_money", "INR"), ("bg_amount", "INR")]),
        _placeholder_section("adhoc_kpis", "adhoc", "Ad-Hoc KPIs",
                             [("interest_accrued", "INR")]),
    ]

    perf_ms = round((time.time() - t0) * 1000, 1)

    return JSONResponse(
        content={
            "version": "v1",
            "tabs": ["financial", "operational", "adhoc"],
            "sections": sections,
            "meta": {
                "perf_ms": perf_ms,
                "db_queries": total_db_queries,
                "source": "insights_v1",
                "flags": {
                    "FF_DASH_INSIGHTS_V1": True,
                    "FF_DASH_INSIGHTS_V1_REALDATA_S1": s1_on,
                    "FF_DASH_INSIGHTS_V1_REALDATA_S2": s2_on,
                    "FF_DASH_INSIGHTS_V1_REALDATA_O1": o1_on,
                },
                "computed_at": datetime.now(timezone.utc).isoformat(),
            },
        },
        headers=_SECURITY_HEADERS,
    )
