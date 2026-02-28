"""
Company Insights — Born-Versioned KPI Module (CS8)
Separate from Current Status. 3-tab progressive response.
Feature-flagged. Tenant-isolated. Zero N+1.

CS8-S1: Skeleton with placeholder values.
CS8-S2: Real data for financial_summary via compute_partb_site_table wrapper.
"""
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from deps import get_current_user
from feature_flags import flag_enabled
from datetime import datetime, timezone
import time
import json
import hashlib

router = APIRouter(prefix="/api/dashboard/company-insights", tags=["company-insights"])

# ── Security headers (applied to every response) ─────────────────────────────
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
        {"kpi_key": "total_revenue", "label": "Total Revenue", "format": "money", "section": "financial_summary", "order": 1, "click_rule": None},
        {"kpi_key": "total_expenditure", "label": "Total Expenditure", "format": "money", "section": "financial_summary", "order": 2, "click_rule": None},
        {"kpi_key": "net_position", "label": "Net Position", "format": "money", "section": "financial_summary", "order": 3, "click_rule": None},
        {"kpi_key": "outstanding_payables", "label": "Outstanding Payables", "format": "money", "section": "financial_kpis", "order": 1, "click_rule": "drilldown"},
        {"kpi_key": "outstanding_receivables", "label": "Outstanding Receivables", "format": "money", "section": "financial_kpis", "order": 2, "click_rule": "drilldown"},
        {"kpi_key": "cash_in_hand", "label": "Cash in Hand", "format": "money", "section": "financial_kpis", "order": 3, "click_rule": None},
        {"kpi_key": "active_sites", "label": "Active Sites", "format": "count", "section": "operational_summary", "order": 1, "click_rule": None},
        {"kpi_key": "active_parties", "label": "Active Parties", "format": "count", "section": "operational_summary", "order": 2, "click_rule": None},
        {"kpi_key": "pending_challans", "label": "Pending Challans", "format": "count", "section": "operational_kpis", "order": 1, "click_rule": "drilldown"},
        {"kpi_key": "avg_payment_days", "label": "Avg Payment Days", "format": "days", "section": "operational_kpis", "order": 2, "click_rule": None},
        {"kpi_key": "retention_money", "label": "Retention Money", "format": "money", "section": "adhoc_summary", "order": 1, "click_rule": "drilldown"},
        {"kpi_key": "bg_amount", "label": "Bank Guarantee Amount", "format": "money", "section": "adhoc_summary", "order": 2, "click_rule": None},
        {"kpi_key": "interest_accrued", "label": "Interest Accrued", "format": "money", "section": "adhoc_kpis", "order": 1, "click_rule": None},
    ],
}

# ── Change Policy ─────────────────────────────────────────────────────────────
_CHANGE_POLICY = {
    "ui_only_changes_allowed": True,
    "kpi_add_delete_rename_regroup_allowed_via_registry": True,
    "formula_change_requires_new_version": True,
    "proof_gates": [
        "flag_off_by_default",
        "rollback",
        "parity",
        "golden_diff",
        "staged_rollout",
    ],
    "v1_contract_stable": True,
}


def _spec_hash(obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "sha256:" + hashlib.sha256(raw).hexdigest()


# ── Placeholder section builders ──────────────────────────────────────────────
def _placeholder_kpis(kpi_keys):
    """Return placeholder KPI list (null values, 0 DB queries)."""
    return [{"kpi_key": k, "value": None, "unit": "INR", "meta": {"source": "placeholder", "db_queries": 0}} for k in kpi_keys]


def _placeholder_section(key, tab, title, kpi_keys):
    return {"key": key, "tab": tab, "title": title, "status": "placeholder", "kpis": _placeholder_kpis(kpi_keys)}


# ══════════════════════════════════════════════════════════════════════════════
# CS8-S2: Financial Summary compute via canonical wrapper
# ══════════════════════════════════════════════════════════════════════════════

async def _compute_financial_summary(company_id: str, from_date: str, to_date: str):
    """
    Compute financial_summary KPIs by wrapping compute_partb_site_table().
    No formula duplication — reuses canonical Part-B computation.

    Mapping:
      total_revenue     = gross_received + income_from_source
      total_expenditure = total_expense (bills + non_supplier_cost + other_cost)
      net_position      = status_value (canonical net of inflows - outflows)

    Returns: (kpis_list, db_queries)
    """
    from routers.dashboard_widgets import compute_partb_site_table

    _sites, company_totals, db_queries = await compute_partb_site_table(
        company_id=company_id,
        from_date=from_date,
        to_date=to_date,
        site_ids=None,
    )

    total_revenue = round(company_totals.get("gross_received", 0) + company_totals.get("income_from_source", 0), 2)
    total_expenditure = round(company_totals.get("total_expense", 0), 2)
    net_position = round(company_totals.get("status_value", 0), 2)

    kpis = [
        {"kpi_key": "total_revenue", "value": total_revenue, "unit": "INR", "meta": {"source": "compute_partb_site_table", "db_queries": db_queries}},
        {"kpi_key": "total_expenditure", "value": total_expenditure, "unit": "INR", "meta": {"source": "compute_partb_site_table", "db_queries": 0}},
        {"kpi_key": "net_position", "value": net_position, "unit": "INR", "meta": {"source": "compute_partb_site_table", "db_queries": 0}},
    ]

    return kpis, db_queries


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
            "hashes": {
                "base_spec_sha256": _spec_hash(_BASE_SPEC),
                "change_policy_sha256": _spec_hash(_CHANGE_POLICY),
            },
            "change_policy": _CHANGE_POLICY,
            "meta": {"db_queries": 0, "computed_at": datetime.now(timezone.utc).isoformat()},
        },
        headers=_SECURITY_HEADERS,
    )


@router.get("/insights_v1")
async def insights_v1(user: dict = Depends(get_current_user)):
    """
    Company Insights v1 — Born-Versioned Sectioned Response.
    CS8-S1: Skeleton. CS8-S2: financial_summary real data (sub-flagged).
    """
    if not flag_enabled("FF_DASH_INSIGHTS_V1"):
        return JSONResponse(
            content={"error": "FF_DASH_INSIGHTS_V1 is DISABLED", "version": "insights_v1"},
            headers=_SECURITY_HEADERS,
        )

    t0 = time.time()
    total_db_queries = 0
    realdata_on = flag_enabled("FF_DASH_INSIGHTS_V1_REALDATA_S1")

    # ── financial_summary: real or placeholder ────────────────────────────
    if realdata_on:
        company = user.get("company", {})
        company_id = company.get("id") or company.get("company_id", "")
        now = datetime.now(timezone.utc)
        fy_start = f"{now.year - 1}-04-01" if now.month < 4 else f"{now.year}-04-01"
        to_date = now.strftime("%Y-%m-%d")

        fin_kpis, fin_dbq = await _compute_financial_summary(company_id, fy_start, to_date)
        total_db_queries += fin_dbq
        financial_summary = {
            "key": "financial_summary", "tab": "financial",
            "title": "Financial Summary", "status": "ready", "kpis": fin_kpis,
        }
    else:
        financial_summary = _placeholder_section(
            "financial_summary", "financial", "Financial Summary",
            ["total_revenue", "total_expenditure", "net_position"],
        )

    # ── Other sections: always placeholders in CS8-S2 ─────────────────────
    sections = [
        financial_summary,
        _placeholder_section("financial_kpis", "financial", "Financial KPIs",
                             ["outstanding_payables", "outstanding_receivables", "cash_in_hand"]),
        _placeholder_section("operational_summary", "operational", "Operational Summary",
                             ["active_sites", "active_parties"]),
        _placeholder_section("operational_kpis", "operational", "Operational KPIs",
                             ["pending_challans", "avg_payment_days"]),
        _placeholder_section("adhoc_summary", "adhoc", "Ad-Hoc Insights",
                             ["retention_money", "bg_amount"]),
        _placeholder_section("adhoc_kpis", "adhoc", "Ad-Hoc KPIs",
                             ["interest_accrued"]),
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
                    "FF_DASH_INSIGHTS_V1_REALDATA_S1": realdata_on,
                },
                "computed_at": datetime.now(timezone.utc).isoformat(),
            },
        },
        headers=_SECURITY_HEADERS,
    )
