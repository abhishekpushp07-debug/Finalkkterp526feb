"""
Company Insights — Born-Versioned KPI Module (CS8-S1)
Separate from Current Status. 3-tab progressive response.
Feature-flagged. Tenant-isolated. Zero N+1.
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
        # Financial tab — sample KPIs
        {"kpi_key": "total_revenue", "label": "Total Revenue", "format": "money", "section": "financial_summary", "order": 1, "click_rule": None},
        {"kpi_key": "total_expenditure", "label": "Total Expenditure", "format": "money", "section": "financial_summary", "order": 2, "click_rule": None},
        {"kpi_key": "net_position", "label": "Net Position", "format": "money", "section": "financial_summary", "order": 3, "click_rule": None},
        {"kpi_key": "outstanding_payables", "label": "Outstanding Payables", "format": "money", "section": "financial_kpis", "order": 1, "click_rule": "drilldown"},
        {"kpi_key": "outstanding_receivables", "label": "Outstanding Receivables", "format": "money", "section": "financial_kpis", "order": 2, "click_rule": "drilldown"},
        {"kpi_key": "cash_in_hand", "label": "Cash in Hand", "format": "money", "section": "financial_kpis", "order": 3, "click_rule": None},
        # Operational tab — sample KPIs
        {"kpi_key": "active_sites", "label": "Active Sites", "format": "count", "section": "operational_summary", "order": 1, "click_rule": None},
        {"kpi_key": "active_parties", "label": "Active Parties", "format": "count", "section": "operational_summary", "order": 2, "click_rule": None},
        {"kpi_key": "pending_challans", "label": "Pending Challans", "format": "count", "section": "operational_kpis", "order": 1, "click_rule": "drilldown"},
        {"kpi_key": "avg_payment_days", "label": "Avg Payment Days", "format": "days", "section": "operational_kpis", "order": 2, "click_rule": None},
        # Ad-hoc tab — sample KPIs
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
            "meta": {
                "db_queries": 0,
                "computed_at": datetime.now(timezone.utc).isoformat(),
            },
        },
        headers=_SECURITY_HEADERS,
    )


@router.get("/insights_v1")
async def insights_v1(user: dict = Depends(get_current_user)):
    """
    Company Insights v1 — Born-Versioned Sectioned Response.
    CS8-S1: Skeleton with sample KPIs (placeholder values). Schema is final.
    """
    if not flag_enabled("FF_DASH_INSIGHTS_V1"):
        return JSONResponse(
            content={"error": "FF_DASH_INSIGHTS_V1 is DISABLED", "version": "insights_v1"},
            headers=_SECURITY_HEADERS,
        )

    t0 = time.time()

    # CS8-S1: Skeleton sections with placeholder KPI values
    sections = [
        {
            "key": "financial_summary",
            "tab": "financial",
            "title": "Financial Summary",
            "status": "ready",
            "kpis": [
                {"kpi_key": "total_revenue", "value": None, "unit": "INR", "meta": {"source": "skeleton", "db_queries": 0}},
                {"kpi_key": "total_expenditure", "value": None, "unit": "INR", "meta": {"source": "skeleton", "db_queries": 0}},
                {"kpi_key": "net_position", "value": None, "unit": "INR", "meta": {"source": "skeleton", "db_queries": 0}},
            ],
        },
        {
            "key": "financial_kpis",
            "tab": "financial",
            "title": "Financial KPIs",
            "status": "ready",
            "kpis": [
                {"kpi_key": "outstanding_payables", "value": None, "unit": "INR", "meta": {"source": "skeleton", "db_queries": 0}},
                {"kpi_key": "outstanding_receivables", "value": None, "unit": "INR", "meta": {"source": "skeleton", "db_queries": 0}},
                {"kpi_key": "cash_in_hand", "value": None, "unit": "INR", "meta": {"source": "skeleton", "db_queries": 0}},
            ],
        },
        {
            "key": "operational_summary",
            "tab": "operational",
            "title": "Operational Summary",
            "status": "ready",
            "kpis": [
                {"kpi_key": "active_sites", "value": None, "unit": "count", "meta": {"source": "skeleton", "db_queries": 0}},
                {"kpi_key": "active_parties", "value": None, "unit": "count", "meta": {"source": "skeleton", "db_queries": 0}},
            ],
        },
        {
            "key": "operational_kpis",
            "tab": "operational",
            "title": "Operational KPIs",
            "status": "ready",
            "kpis": [
                {"kpi_key": "pending_challans", "value": None, "unit": "count", "meta": {"source": "skeleton", "db_queries": 0}},
                {"kpi_key": "avg_payment_days", "value": None, "unit": "days", "meta": {"source": "skeleton", "db_queries": 0}},
            ],
        },
        {
            "key": "adhoc_summary",
            "tab": "adhoc",
            "title": "Ad-Hoc Insights",
            "status": "ready",
            "kpis": [
                {"kpi_key": "retention_money", "value": None, "unit": "INR", "meta": {"source": "skeleton", "db_queries": 0}},
                {"kpi_key": "bg_amount", "value": None, "unit": "INR", "meta": {"source": "skeleton", "db_queries": 0}},
            ],
        },
        {
            "key": "adhoc_kpis",
            "tab": "adhoc",
            "title": "Ad-Hoc KPIs",
            "status": "ready",
            "kpis": [
                {"kpi_key": "interest_accrued", "value": None, "unit": "INR", "meta": {"source": "skeleton", "db_queries": 0}},
            ],
        },
    ]

    perf_ms = round((time.time() - t0) * 1000, 1)

    return JSONResponse(
        content={
            "version": "v1",
            "tabs": ["financial", "operational", "adhoc"],
            "sections": sections,
            "meta": {
                "perf_ms": perf_ms,
                "db_queries": 0,
                "source": "insights_v1",
                "flags": {"FF_DASH_INSIGHTS_V1": True},
                "computed_at": datetime.now(timezone.utc).isoformat(),
            },
        },
        headers=_SECURITY_HEADERS,
    )
