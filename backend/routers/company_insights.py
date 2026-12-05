"""
Company Insights — Born-Versioned KPI Module (CS8)
Separate from Current Status. 3-tab progressive response.
Feature-flagged. Tenant-isolated. Zero N+1.

CS8-S1: Skeleton with placeholder values.
CS8-S2: Real data for financial_summary via compute_partb_site_table wrapper.
CS8-S3: Real data for financial_kpis (10 KPIs). Shares Part-B call with S2.
CS8-S4: Real data for operational_summary (8 KPIs). Shares Part-B + 7 own queries.
CS8-S6: Real data for operational_kpis (9 KPIs #22-30). 7-8 own queries + derived.
CS8-S7: Real data for adhoc_summary (5 KPIs #31-35). 2 own queries + 3 schema-pending.
CS8-S8: Real data for adhoc_kpis (6 KPIs #36-41). 3 own queries + 1 schema-pending.
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from deps import get_current_user, db
from feature_flags import flag_enabled
from datetime import datetime, timezone
import time
import json
import hashlib
from rejected_rule import counted, counting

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
        {"kpi_key": "total_revenue", "label": "Total Revenue", "format": "money", "section": "financial_summary", "order": 1, "click_rule": None},
        {"kpi_key": "total_expenditure", "label": "Total Expenditure", "format": "money", "section": "financial_summary", "order": 2, "click_rule": None},
        {"kpi_key": "net_position", "label": "Net Position", "format": "money", "section": "financial_summary", "order": 3, "click_rule": None},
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
        {"kpi_key": "active_sites", "label": "Active Sites", "format": "count", "section": "operational_summary", "order": 1, "click_rule": None},
        {"kpi_key": "inactive_sites", "label": "Inactive Sites", "format": "count", "section": "operational_summary", "order": 2, "click_rule": None},
        {"kpi_key": "total_parties", "label": "Total Parties", "format": "count", "section": "operational_summary", "order": 3, "click_rule": None},
        {"kpi_key": "total_challans", "label": "Total Challans", "format": "count", "section": "operational_summary", "order": 4, "click_rule": None},
        {"kpi_key": "pending_challans", "label": "Pending Challans", "format": "count", "section": "operational_summary", "order": 5, "click_rule": "drilldown"},
        {"kpi_key": "unchecked_bills", "label": "Unchecked Bills", "format": "count", "section": "operational_summary", "order": 6, "click_rule": "drilldown"},
        {"kpi_key": "unchecked_expenses", "label": "Unchecked Expenses", "format": "count", "section": "operational_summary", "order": 7, "click_rule": "drilldown"},
        {"kpi_key": "last_activity_days", "label": "Days Since Last Activity", "format": "days", "section": "operational_summary", "order": 8, "click_rule": None},
        {"kpi_key": "avg_payment_days", "label": "Avg Payment Days", "format": "days", "section": "operational_kpis", "order": 1, "click_rule": None},
        {"kpi_key": "bills_per_month_avg", "label": "Bills per Month (avg)", "format": "count", "section": "operational_kpis", "order": 2, "click_rule": None},
        {"kpi_key": "payments_per_month_avg", "label": "Payments per Month (avg)", "format": "count", "section": "operational_kpis", "order": 3, "click_rule": None},
        {"kpi_key": "expenses_per_month_avg", "label": "Expenses per Month (avg)", "format": "money", "section": "operational_kpis", "order": 4, "click_rule": None},
        {"kpi_key": "top_party_outstanding", "label": "Top Party Outstanding", "format": "money", "section": "operational_kpis", "order": 5, "click_rule": "drilldown"},
        {"kpi_key": "top_site_expenditure", "label": "Top Site Expenditure", "format": "money", "section": "operational_kpis", "order": 6, "click_rule": "drilldown"},
        {"kpi_key": "stock_items_count", "label": "Stock Items Tracked", "format": "count", "section": "operational_kpis", "order": 7, "click_rule": None},
        {"kpi_key": "low_stock_alerts", "label": "Low Stock Alerts", "format": "count", "section": "operational_kpis", "order": 8, "click_rule": "drilldown"},
        {"kpi_key": "challan_conversion_rate", "label": "Challan Conversion Rate", "format": "percent", "section": "operational_kpis", "order": 9, "click_rule": None},
        {"kpi_key": "retention_money", "label": "Retention Money", "format": "money", "section": "adhoc_summary", "order": 1, "click_rule": "drilldown"},
        {"kpi_key": "bg_amount", "label": "Bank Guarantee Amount", "format": "money", "section": "adhoc_summary", "order": 2, "click_rule": None},
        {"kpi_key": "advance_balance", "label": "Advance Balance", "format": "money", "section": "adhoc_summary", "order": 3, "click_rule": None},
        {"kpi_key": "security_deposit", "label": "Security Deposit", "format": "money", "section": "adhoc_summary", "order": 4, "click_rule": None},
        {"kpi_key": "overdue_bills_count", "label": "Overdue Bills", "format": "count", "section": "adhoc_summary", "order": 5, "click_rule": "drilldown"},
        {"kpi_key": "interest_accrued", "label": "Interest Accrued", "format": "money", "section": "adhoc_kpis", "order": 1, "click_rule": None},
        {"kpi_key": "overdue_amount", "label": "Overdue Amount", "format": "money", "section": "adhoc_kpis", "order": 2, "click_rule": "drilldown"},
        {"kpi_key": "cash_burn_rate", "label": "Cash Burn Rate", "format": "money", "section": "adhoc_kpis", "order": 3, "click_rule": None},
        {"kpi_key": "highest_expense_category", "label": "Highest Expense Category", "format": "text", "section": "adhoc_kpis", "order": 4, "click_rule": None},
        {"kpi_key": "expense_category_count", "label": "Expense Categories Used", "format": "count", "section": "adhoc_kpis", "order": 5, "click_rule": None},
        {"kpi_key": "month_on_month_change", "label": "MoM Revenue Change", "format": "percent", "section": "adhoc_kpis", "order": 6, "click_rule": None},
    ],
}

# ══════════════════════════════════════════════════════════════════════════════
# CATALOG V1 — Frozen 41-KPI metadata for insights_registry_v1 (0 DB)
# Source: /app/memory/INSIGHTS_41_FORMULA_BOOK.md (canonical)
# ══════════════════════════════════════════════════════════════════════════════

_CATALOG_V1 = [
    # ── Financial Summary (3 KPIs) — CS8-S2 DONE ──
    {
        "id": 1, "kpi_key": "total_revenue", "label": "Total Revenue",
        "tab": "financial", "section": "financial_summary", "format": "money", "unit": "INR", "card_order": 1,
        "definition": "Total amount received by the company including gross payments received and other income sources.",
        "formula_text": "round(company_totals.gross_received + company_totals.income_from_source, 2)",
        "compute_source": "partb_wrapper",
        "filter_matrix": {"from_to": "apply", "site_id": "apply", "party_type": "ignore"},
        "status_semantics": "bills: excl site_transfer_bill (Part-B canonical). payments/expenses: include all.",
        "parity_map": {"target": "~S10A KPI#1 + income", "rule": "SHOULD", "note": "Insights includes income_from_source; S10A #1 is bills-only"},
        "theme": {"theme_key": "green", "category_label": "REVENUE", "category_icon": "trending-up", "badge_color": "#059669", "accent_color": "#10B981"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 2, "kpi_key": "total_expenditure", "label": "Total Expenditure",
        "tab": "financial", "section": "financial_summary", "format": "money", "unit": "INR", "card_order": 2,
        "definition": "Total cost incurred by the company, including bills, daily expenses, salary, and other costs.",
        "formula_text": "round(company_totals.total_expense, 2) where total_expense = total_cost + total_daily_kharch",
        "compute_source": "partb_wrapper",
        "filter_matrix": {"from_to": "apply", "site_id": "apply", "party_type": "ignore"},
        "status_semantics": "Same as #1 (Part-B canonical).",
        "parity_map": {"target": "~S10A KPI#1+#5 combined", "rule": "SHOULD", "note": "Insights = Part-B total_expense; S10A = separate sums"},
        "theme": {"theme_key": "red", "category_label": "EXPENSE", "category_icon": "trending-down", "badge_color": "#DC2626", "accent_color": "#EF4444"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 3, "kpi_key": "net_position", "label": "Net Position",
        "tab": "financial", "section": "financial_summary", "format": "money", "unit": "INR", "card_order": 3,
        "definition": "Net financial position of the company: revenue minus expenditure. Positive = surplus, negative = deficit.",
        "formula_text": "round(company_totals.status_value, 2) where status_value = -(total_expense - gross_received - income_from_source)",
        "compute_source": "partb_wrapper",
        "filter_matrix": {"from_to": "apply", "site_id": "apply", "party_type": "ignore"},
        "status_semantics": "Same as #1.",
        "parity_map": {"target": "~S10A KPI#9 variant", "rule": "SHOULD", "note": "Different formula basis"},
        "theme": {"theme_key": "blue", "category_label": "NET", "category_icon": "scale", "badge_color": "#2563EB", "accent_color": "#3B82F6"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    # ── Financial KPIs (10 KPIs) — CS8-S3 DONE ──
    {
        "id": 4, "kpi_key": "outstanding_payables", "label": "Outstanding Payables",
        "tab": "financial", "section": "financial_kpis", "format": "money", "unit": "INR", "card_order": 1,
        "definition": "Total amount owed to suppliers/parties that hasn't been paid yet. Bills total minus paid amount.",
        "formula_text": "round(SUM(bills.grand_total) - SUM(bills.paid_amount), 2)",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "apply", "site_id": "tbd", "party_type": "tbd"},
        "status_semantics": "bills: no exclusion currently. TODO: exclude site_transfer_bill.",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No direct S10A equivalent"},
        "theme": {"theme_key": "amber", "category_label": "PAYABLES", "category_icon": "alert-circle", "badge_color": "#D97706", "accent_color": "#F59E0B"},
        "drilldown": {"type": "drilldown", "source": "bills_aggregate"}, "tap_label": "Tap for details",
    },
    {
        "id": 5, "kpi_key": "outstanding_receivables", "label": "Outstanding Receivables",
        "tab": "financial", "section": "financial_kpis", "format": "money", "unit": "INR", "card_order": 2,
        "definition": "Amount billed but not yet received. Reflects pending collections from clients.",
        "formula_text": "round(total_bill_value - gross_received, 2)",
        "compute_source": "partb_wrapper",
        "filter_matrix": {"from_to": "apply", "site_id": "apply", "party_type": "ignore"},
        "status_semantics": "Part-B canonical.",
        "parity_map": {"target": "S10A KPI#9 net_outstanding", "rule": "SHOULD", "note": "Insights = billed-received; S10A = billed-paid"},
        "theme": {"theme_key": "purple", "category_label": "RECEIVABLES", "category_icon": "inbox", "badge_color": "#7C3AED", "accent_color": "#8B5CF6"},
        "drilldown": {"type": "drilldown", "source": "partb_drilldown"}, "tap_label": "Tap for details",
    },
    {
        "id": 6, "kpi_key": "cash_in_hand", "label": "Cash in Hand",
        "tab": "financial", "section": "financial_kpis", "format": "money", "unit": "INR", "card_order": 3,
        "definition": "Total current balance across all bank accounts. Point-in-time snapshot.",
        "formula_text": "round(SUM(bank_accounts.balance), 2)",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "na", "site_id": "na", "party_type": "na"},
        "status_semantics": "bank_accounts: include all. No date/site/party filter (company-level, point-in-time).",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "teal", "category_label": "CASH", "category_icon": "wallet", "badge_color": "#0D9488", "accent_color": "#14B8A6"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 7, "kpi_key": "total_bills_count", "label": "Total Bills",
        "tab": "financial", "section": "financial_kpis", "format": "count", "unit": "#", "card_order": 4,
        "definition": "Total number of bills created in the selected date range.",
        "formula_text": "int(count) from bills aggregate shared with #4",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "apply", "site_id": "tbd", "party_type": "tbd"},
        "status_semantics": "Shared with #4 pipeline.",
        "parity_map": {"target": "S10A KPI#2 bills_count", "rule": "MUST", "note": "Must match for same date range"},
        "theme": {"theme_key": "sky", "category_label": "BILLS", "category_icon": "file-text", "badge_color": "#0284C7", "accent_color": "#0EA5E9"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 8, "kpi_key": "total_payments_count", "label": "Total Payments",
        "tab": "financial", "section": "financial_kpis", "format": "count", "unit": "#", "card_order": 5,
        "definition": "Total number of payments made in the selected date range.",
        "formula_text": "db.payments.count_documents({company_id, payment_date in [from, to]})",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "apply", "site_id": "tbd", "party_type": "tbd"},
        "status_semantics": "payments: include all.",
        "parity_map": {"target": "S10A KPI#4 payments_count", "rule": "MUST", "note": "Must match"},
        "theme": {"theme_key": "indigo", "category_label": "PAYMENTS", "category_icon": "credit-card", "badge_color": "#4F46E5", "accent_color": "#6366F1"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 9, "kpi_key": "avg_bill_value", "label": "Avg Bill Value",
        "tab": "financial", "section": "financial_kpis", "format": "money", "unit": "INR", "card_order": 6,
        "definition": "Average value per bill. Total billed value divided by number of bills.",
        "formula_text": "round(total_bill_value / bills_count, 2) if bills_count > 0 else 0.0",
        "compute_source": "derived_only",
        "filter_matrix": {"from_to": "derived", "site_id": "derived", "party_type": "derived"},
        "status_semantics": "Derived from Part-B + #4. Divide-by-zero guard: 0.0.",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "mint", "category_label": "AVG BILL", "category_icon": "calculator", "badge_color": "#059669", "accent_color": "#34D399"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 10, "kpi_key": "collection_efficiency_pct", "label": "Collection Efficiency",
        "tab": "financial", "section": "financial_kpis", "format": "percent", "unit": "%", "card_order": 7,
        "definition": "Percentage of billed amount actually collected. Higher = better cash recovery.",
        "formula_text": "round((gross_received / total_bill_value) * 100, 2) if total_bill_value > 0 else 0.0",
        "compute_source": "derived_only",
        "filter_matrix": {"from_to": "derived", "site_id": "derived", "party_type": "derived"},
        "status_semantics": "Derived. Divide-by-zero: 0.0.",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "emerald", "category_label": "EFFICIENCY", "category_icon": "percent", "badge_color": "#047857", "accent_color": "#10B981"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 11, "kpi_key": "cost_ratio_pct", "label": "Cost to Revenue Ratio",
        "tab": "financial", "section": "financial_kpis", "format": "percent", "unit": "%", "card_order": 8,
        "definition": "Total expenditure as a percentage of total revenue. Lower = more efficient.",
        "formula_text": "round((total_expense / total_revenue) * 100, 2) if total_revenue > 0 else 0.0",
        "compute_source": "derived_only",
        "filter_matrix": {"from_to": "derived", "site_id": "derived", "party_type": "derived"},
        "status_semantics": "Derived. Divide-by-zero: 0.0.",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "rose", "category_label": "COST RATIO", "category_icon": "pie-chart", "badge_color": "#BE123C", "accent_color": "#F43F5E"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 12, "kpi_key": "transfer_net_effect", "label": "Transfer Net Effect",
        "tab": "financial", "section": "financial_kpis", "format": "money", "unit": "INR", "card_order": 9,
        "definition": "Net financial effect of inter-site transfers. Positive = net inflow, negative = net outflow.",
        "formula_text": "round(company_totals.transfer_net_effect, 2)",
        "compute_source": "partb_wrapper",
        "filter_matrix": {"from_to": "apply", "site_id": "apply", "party_type": "ignore"},
        "status_semantics": "Part-B canonical.",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "slate", "category_label": "TRANSFERS", "category_icon": "repeat", "badge_color": "#475569", "accent_color": "#64748B"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 13, "kpi_key": "other_cost_total", "label": "Other Costs",
        "tab": "financial", "section": "financial_kpis", "format": "money", "unit": "INR", "card_order": 10,
        "definition": "Sum of miscellaneous costs (labour charge, transport charge, other charges on bills).",
        "formula_text": "round(company_totals.other_cost, 2)",
        "compute_source": "partb_wrapper",
        "filter_matrix": {"from_to": "apply", "site_id": "apply", "party_type": "ignore"},
        "status_semantics": "Part-B canonical. Parity note: Part-B 'other_cost' may differ from S10A #13 SUM(bills.other_charge).",
        "parity_map": {"target": "S10A KPI#13 other_total", "rule": "SHOULD", "note": "Verify: Part-B other_cost vs S10A SUM(bills.other_charge)"},
        "theme": {"theme_key": "orange", "category_label": "OTHER COST", "category_icon": "plus-circle", "badge_color": "#C2410C", "accent_color": "#F97316"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    # ── Operational Summary (8 KPIs) — CS8-S4 DONE ──
    {
        "id": 14, "kpi_key": "active_sites", "label": "Active Sites",
        "tab": "operational", "section": "operational_summary", "format": "count", "unit": "#", "card_order": 1,
        "definition": "Number of sites with status 'active'. Excludes inactive, archived, or office sites.",
        "formula_text": "company_totals.active_sites (from Part-B)",
        "compute_source": "partb_wrapper",
        "filter_matrix": {"from_to": "na", "site_id": "apply", "party_type": "ignore"},
        "status_semantics": "Part-B canonical. Counts sites with status=active.",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "green", "category_label": "SITES", "category_icon": "map-pin", "badge_color": "#059669", "accent_color": "#10B981"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 15, "kpi_key": "inactive_sites", "label": "Inactive Sites",
        "tab": "operational", "section": "operational_summary", "format": "count", "unit": "#", "card_order": 2,
        "definition": "Number of sites with status 'inactive'. MN-2 Lock: only counts 'inactive' status.",
        "formula_text": "status_map.get('inactive', 0) from db.sites GROUP BY status",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "na", "site_id": "na", "party_type": "na"},
        "status_semantics": "Sites: include all statuses in count. No date filter (current state).",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "gray", "category_label": "SITES", "category_icon": "map-pin-off", "badge_color": "#6B7280", "accent_color": "#9CA3AF"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 16, "kpi_key": "total_parties", "label": "Total Parties",
        "tab": "operational", "section": "operational_summary", "format": "count", "unit": "#", "card_order": 3,
        "definition": "Total number of parties (suppliers, subcontractors, lenders, staff) in the company.",
        "formula_text": "db.parties.count_documents({company_id})",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "na", "site_id": "na", "party_type": "na"},
        "status_semantics": "parties: include all. No filters (company-level, current state).",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "blue", "category_label": "PARTIES", "category_icon": "users", "badge_color": "#2563EB", "accent_color": "#3B82F6"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 17, "kpi_key": "total_challans", "label": "Total Challans",
        "tab": "operational", "section": "operational_summary", "format": "count", "unit": "#", "card_order": 4,
        "definition": "Total number of challans (submitted + office_edited + converted) in the date range.",
        "formula_text": "SUM(all status counts) from db.challans GROUP BY status, challan_date in [from, to]",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "apply", "site_id": "tbd", "party_type": "na"},
        "status_semantics": "challans: include submitted, office_edited, converted in total count.",
        "parity_map": {"target": "S10A KPI#8 challans_count", "rule": "SHOULD", "note": "Insights = by status; S10A = by date range. Both exclude converted per P0 lock for pending."},
        "theme": {"theme_key": "amber", "category_label": "CHALLANS", "category_icon": "clipboard", "badge_color": "#D97706", "accent_color": "#F59E0B"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 18, "kpi_key": "pending_challans", "label": "Pending Challans",
        "tab": "operational", "section": "operational_summary", "format": "count", "unit": "#", "card_order": 5,
        "definition": "Challans not yet converted to bills. Includes submitted and office_edited status only.",
        "formula_text": "total_challans - ch_map.get('converted', 0)",
        "compute_source": "derived_only",
        "filter_matrix": {"from_to": "derived", "site_id": "derived", "party_type": "na"},
        "status_semantics": "Derived from #17. Pending = submitted + office_edited (all except converted).",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "orange", "category_label": "CHALLANS", "category_icon": "clock", "badge_color": "#C2410C", "accent_color": "#F97316"},
        "drilldown": {"type": "drilldown", "source": "challans_list"}, "tap_label": "Tap for details",
    },
    {
        "id": 19, "kpi_key": "unchecked_bills", "label": "Unchecked Bills",
        "tab": "operational", "section": "operational_summary", "format": "count", "unit": "#", "card_order": 6,
        "definition": "Bills with checked_status not equal to 'checked'. Requires verification action.",
        "formula_text": "db.bills.count_documents({company_id, checked_status: {$ne: 'checked'}})",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "na", "site_id": "tbd", "party_type": "na"},
        "status_semantics": "bills: all-time count of unchecked. No date filter.",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "red", "category_label": "UNCHECKED", "category_icon": "alert-triangle", "badge_color": "#DC2626", "accent_color": "#EF4444"},
        "drilldown": {"type": "drilldown", "source": "checking_list"}, "tap_label": "Tap for details",
    },
    {
        "id": 20, "kpi_key": "unchecked_expenses", "label": "Unchecked Expenses",
        "tab": "operational", "section": "operational_summary", "format": "count", "unit": "#", "card_order": 7,
        "definition": "Expenses with checked_status not equal to 'checked'. Requires verification action.",
        "formula_text": "db.expenses.count_documents({company_id, checked_status: {$ne: 'checked'}})",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "na", "site_id": "tbd", "party_type": "na"},
        "status_semantics": "expenses: all-time count of unchecked. party_id is NULL for 100% of records currently.",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "rose", "category_label": "UNCHECKED", "category_icon": "alert-triangle", "badge_color": "#BE123C", "accent_color": "#F43F5E"},
        "drilldown": {"type": "drilldown", "source": "checking_list"}, "tap_label": "Tap for details",
    },
    {
        "id": 21, "kpi_key": "last_activity_days", "label": "Days Since Last Activity",
        "tab": "operational", "section": "operational_summary", "format": "days", "unit": "days", "card_order": 8,
        "definition": "Days since the most recent bill or payment was recorded. MN-1: Uses server date.",
        "formula_text": "(today - max(latest_bill_date, latest_payment_date)).days",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "na", "site_id": "na", "party_type": "na"},
        "status_semantics": "Queries latest bill + latest payment. 2 DB queries.",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "purple", "category_label": "ACTIVITY", "category_icon": "activity", "badge_color": "#7C3AED", "accent_color": "#8B5CF6"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    # ── Operational KPIs (9 KPIs) — CS8-S5 TODO ──
    {
        "id": 22, "kpi_key": "avg_payment_days", "label": "Avg Payment Days",
        "tab": "operational", "section": "operational_kpis", "format": "days", "unit": "days", "card_order": 1,
        "definition": "Average number of days between bill creation and payment for linked bill-payment pairs.",
        "formula_text": "AVG(payment_date - bill.bill_date) for payments with bill_references",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "apply", "site_id": "tbd", "party_type": "tbd"},
        "status_semantics": "payments with $lookup to bills via bill_references.bill_id. Divide-by-zero: null if no matched pairs.",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "teal", "category_label": "PAYMENTS", "category_icon": "hourglass", "badge_color": "#0D9488", "accent_color": "#14B8A6"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 23, "kpi_key": "bills_per_month_avg", "label": "Bills per Month (avg)",
        "tab": "operational", "section": "operational_kpis", "format": "count", "unit": "#", "card_order": 2,
        "definition": "Average number of bills created per month over the selected date range.",
        "formula_text": "round(total_bills_count / months_in_range, 1) where months_in_range = max(1, (to - from).days / 30)",
        "compute_source": "derived_only",
        "filter_matrix": {"from_to": "derived", "site_id": "derived", "party_type": "derived"},
        "status_semantics": "Derived from #7. Divide-by-zero: uses max(1, months).",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "sky", "category_label": "VOLUME", "category_icon": "bar-chart-2", "badge_color": "#0284C7", "accent_color": "#0EA5E9"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 24, "kpi_key": "payments_per_month_avg", "label": "Payments per Month (avg)",
        "tab": "operational", "section": "operational_kpis", "format": "count", "unit": "#", "card_order": 3,
        "definition": "Average number of payments made per month over the selected date range.",
        "formula_text": "round(total_payments_count / months_in_range, 1)",
        "compute_source": "derived_only",
        "filter_matrix": {"from_to": "derived", "site_id": "derived", "party_type": "derived"},
        "status_semantics": "Derived from #8.",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "indigo", "category_label": "VOLUME", "category_icon": "bar-chart-2", "badge_color": "#4F46E5", "accent_color": "#6366F1"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 25, "kpi_key": "expenses_per_month_avg", "label": "Expenses per Month (avg)",
        "tab": "operational", "section": "operational_kpis", "format": "money", "unit": "INR", "card_order": 4,
        "definition": "Average monthly expenditure over the selected date range.",
        "formula_text": "round(total_expenditure / months_in_range, 2)",
        "compute_source": "derived_only",
        "filter_matrix": {"from_to": "derived", "site_id": "derived", "party_type": "derived"},
        "status_semantics": "Derived from #2 total_expenditure. Uses total_expenditure which includes all expenses.",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "mint", "category_label": "VOLUME", "category_icon": "bar-chart-2", "badge_color": "#059669", "accent_color": "#34D399"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 26, "kpi_key": "top_party_outstanding", "label": "Top Party Outstanding",
        "tab": "operational", "section": "operational_kpis", "format": "money", "unit": "INR", "card_order": 5,
        "definition": "The party with the highest outstanding balance (billed minus paid). Shows party name and amount.",
        "formula_text": "bills GROUP BY party_id SUM(grand_total) - payments GROUP BY party_id SUM(amount), TOP 1",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "apply", "site_id": "tbd", "party_type": "apply"},
        "status_semantics": "bills: excl site_transfer_bill. 2 DB queries.",
        "parity_map": {"target": "~S10A KPI#22 party_outstanding", "rule": "SHOULD", "note": "Same logic, Insights takes TOP 1"},
        "theme": {"theme_key": "red", "category_label": "OUTSTANDING", "category_icon": "alert-circle", "badge_color": "#DC2626", "accent_color": "#EF4444"},
        "drilldown": {"type": "drilldown", "source": "party_outstanding"}, "tap_label": "Tap for details",
    },
    {
        "id": 27, "kpi_key": "top_site_expenditure", "label": "Top Site Expenditure",
        "tab": "operational", "section": "operational_kpis", "format": "money", "unit": "INR", "card_order": 6,
        "definition": "The site with the highest total spend (bills + expenses combined). Shows site name and amount.",
        "formula_text": "bills GROUP BY site_id SUM(grand_total) + expenses GROUP BY site_id SUM(amount), TOP 1",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "apply", "site_id": "apply", "party_type": "na"},
        "status_semantics": "bills: excl site_transfer_bill. 2 DB queries.",
        "parity_map": {"target": "~S10A KPI#25+#27", "rule": "SHOULD", "note": "Similar but merged across bills+expenses"},
        "theme": {"theme_key": "amber", "category_label": "SITES", "category_icon": "building", "badge_color": "#D97706", "accent_color": "#F59E0B"},
        "drilldown": {"type": "drilldown", "source": "site_expenditure"}, "tap_label": "Tap for details",
    },
    {
        "id": 28, "kpi_key": "stock_items_count", "label": "Stock Items Tracked",
        "tab": "operational", "section": "operational_kpis", "format": "count", "unit": "#", "card_order": 7,
        "definition": "Number of unique items being tracked in inventory across all sites.",
        "formula_text": "len(db.inventory_stock.distinct('item_id', {company_id}))",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "na", "site_id": "apply", "party_type": "na"},
        "status_semantics": "inventory_stock: include all rows. Point-in-time, no date filter.",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "blue", "category_label": "STOCK", "category_icon": "package", "badge_color": "#2563EB", "accent_color": "#3B82F6"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 29, "kpi_key": "low_stock_alerts", "label": "Low Stock Alerts",
        "tab": "operational", "section": "operational_kpis", "format": "count", "unit": "#", "card_order": 8,
        "definition": "Number of items where current quantity is below the minimum stock threshold.",
        "formula_text": "db.inventory_stock.count_documents({company_id, $expr: {$lt: ['$quantity', '$min_stock']}})",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "na", "site_id": "apply", "party_type": "na"},
        "status_semantics": "inventory_stock: min_stock=0 or missing excluded from alert count.",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "red", "category_label": "STOCK ALERT", "category_icon": "alert-octagon", "badge_color": "#DC2626", "accent_color": "#EF4444"},
        "drilldown": {"type": "drilldown", "source": "low_stock_list"}, "tap_label": "Tap for details",
    },
    {
        "id": 30, "kpi_key": "challan_conversion_rate", "label": "Challan Conversion Rate",
        "tab": "operational", "section": "operational_kpis", "format": "percent", "unit": "%", "card_order": 9,
        "definition": "Percentage of challans that have been converted to bills. Higher = better procurement flow.",
        "formula_text": "round((converted_count / total_challans) * 100, 2) if total > 0 else 0.0",
        "compute_source": "derived_only",
        "filter_matrix": {"from_to": "derived", "site_id": "derived", "party_type": "na"},
        "status_semantics": "Derived from #17 pipeline. Divide-by-zero: 0.0.",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "emerald", "category_label": "CONVERSION", "category_icon": "check-circle", "badge_color": "#047857", "accent_color": "#10B981"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    # ── Ad-Hoc Summary (5 KPIs) — CS8-S6 TODO ──
    {
        "id": 31, "kpi_key": "retention_money", "label": "Retention Money",
        "tab": "adhoc", "section": "adhoc_summary", "format": "money", "unit": "INR", "card_order": 1,
        "definition": "Sum of retention amounts held back from bills. Excludes site_transfer_bill.",
        "formula_text": "round(SUM(bills.retention_amount), 2) WHERE bill_type != site_transfer_bill AND bill_date in [from, to]",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "apply", "site_id": "tbd", "party_type": "ignore"},
        "status_semantics": "bills: excl site_transfer_bill. Uses bills.retention_amount (backfilled S-KPI3).",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "purple", "category_label": "RETENTION", "category_icon": "lock", "badge_color": "#7C3AED", "accent_color": "#8B5CF6"},
        "drilldown": {"type": "drilldown", "source": "retention_list"}, "tap_label": "Tap for details",
    },
    {
        "id": 32, "kpi_key": "bg_amount", "label": "Bank Guarantee Amount",
        "tab": "adhoc", "section": "adhoc_summary", "format": "money", "unit": "INR", "card_order": 2,
        "definition": "Sum of bank guarantee amounts across active sites. TBD: depends on bg_documents collection or site-level field.",
        "formula_text": "TBD — requires bg_documents collection or site-level bg_amount field",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "tbd", "site_id": "tbd", "party_type": "na"},
        "status_semantics": "TBD. May require schema investigation.",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "teal", "category_label": "GUARANTEE", "category_icon": "shield", "badge_color": "#0D9488", "accent_color": "#14B8A6"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 33, "kpi_key": "advance_balance", "label": "Advance Balance",
        "tab": "adhoc", "section": "adhoc_summary", "format": "money", "unit": "INR", "card_order": 3,
        "definition": "Total advance/opening balance across parties with positive opening_balance.",
        "formula_text": "SUM(parties.opening_balance) WHERE opening_balance > 0",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "na", "site_id": "na", "party_type": "apply"},
        "status_semantics": "parties: include all with opening_balance > 0.",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "blue", "category_label": "ADVANCE", "category_icon": "arrow-up-circle", "badge_color": "#2563EB", "accent_color": "#3B82F6"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 34, "kpi_key": "security_deposit", "label": "Security Deposit",
        "tab": "adhoc", "section": "adhoc_summary", "format": "money", "unit": "INR", "card_order": 4,
        "definition": "Sum of security deposit amounts across all parties. Parties are not site-scoped; site_id filter ignored.",
        "formula_text": "round(SUM(parties.security_deposit_amount), 2)",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "na", "site_id": "ignored", "party_type": "apply"},
        "status_semantics": "parties: include all. site_id ignored (parties not site-scoped). Uses parties.security_deposit_amount (backfilled S-KPI3).",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "indigo", "category_label": "DEPOSIT", "category_icon": "key", "badge_color": "#4F46E5", "accent_color": "#6366F1"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 35, "kpi_key": "overdue_bills_count", "label": "Overdue Bills",
        "tab": "adhoc", "section": "adhoc_summary", "format": "count", "unit": "#", "card_order": 5,
        "definition": "Count of bills past due date with outstanding balance > 0. Excludes site_transfer_bill and fully paid bills.",
        "formula_text": "COUNT(bills WHERE due_date < as_of AND (grand_total - paid_amount) > 0 AND bill_type != site_transfer_bill)",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "as_of_date", "site_id": "tbd", "party_type": "ignore"},
        "status_semantics": "bills: excl site_transfer_bill. as_of = to_date or today. $facet shared with #37.",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "orange", "category_label": "OVERDUE", "category_icon": "clock", "badge_color": "#C2410C", "accent_color": "#F97316"},
        "drilldown": {"type": "drilldown", "source": "overdue_bills_list"}, "tap_label": "Tap for details",
    },
    # ── Ad-Hoc KPIs (6 KPIs) — CS8-S6 TODO ──
    {
        "id": 36, "kpi_key": "interest_accrued", "label": "Interest Accrued",
        "tab": "adhoc", "section": "adhoc_kpis", "format": "money", "unit": "INR", "card_order": 1,
        "definition": "Total interest accrued on loans, from loan_schedule collection. Gated by PARTY_LENDER flag.",
        "formula_text": "SUM(loan_schedule.interest) via PARTY_LENDER_INTEREST_CANONICAL_V2",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "tbd", "site_id": "na", "party_type": "na"},
        "status_semantics": "Uses loan_schedule collection. Gated by PARTY_LENDER_INTEREST_CANONICAL_V2 (ENABLED).",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "amber", "category_label": "INTEREST", "category_icon": "percent", "badge_color": "#D97706", "accent_color": "#F59E0B"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 37, "kpi_key": "overdue_amount", "label": "Overdue Amount",
        "tab": "adhoc", "section": "adhoc_kpis", "format": "money", "unit": "INR", "card_order": 2,
        "definition": "Sum of outstanding amounts on overdue bills. Shared $facet with #35 overdue_bills_count.",
        "formula_text": "round(SUM(grand_total - paid_amount), 2) for overdue bills (shared $facet with #35)",
        "compute_source": "derived_only",
        "filter_matrix": {"from_to": "derived", "site_id": "derived", "party_type": "derived"},
        "status_semantics": "Derived from #35 $facet. 0 extra DB queries (shared pipeline).",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "red", "category_label": "OVERDUE", "category_icon": "alert-circle", "badge_color": "#DC2626", "accent_color": "#EF4444"},
        "drilldown": {"type": "drilldown", "source": "overdue_bills_list"}, "tap_label": "Tap for details",
    },
    {
        "id": 38, "kpi_key": "cash_burn_rate", "label": "Cash Burn Rate",
        "tab": "adhoc", "section": "adhoc_kpis", "format": "money", "unit": "INR/mo", "card_order": 3,
        "definition": "Average monthly cash outflow. Total expenditure divided by months of company activity.",
        "formula_text": "round(total_expenditure / months_active, 2) where months_active = company age in months",
        "compute_source": "derived_only",
        "filter_matrix": {"from_to": "derived", "site_id": "derived", "party_type": "derived"},
        "status_semantics": "Derived from #2. Divide-by-zero: if months=0, use total_expenditure (assume 1 month).",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "rose", "category_label": "BURN RATE", "category_icon": "flame", "badge_color": "#BE123C", "accent_color": "#F43F5E"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 39, "kpi_key": "highest_expense_category", "label": "Highest Expense Category",
        "tab": "adhoc", "section": "adhoc_kpis", "format": "text", "unit": "text", "card_order": 4,
        "definition": "The expense category with the highest total spend in the date range.",
        "formula_text": "db.expenses GROUP BY category, SUM(amount), SORT desc, LIMIT 1 -> category name",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "apply", "site_id": "apply", "party_type": "na"},
        "status_semantics": "expenses: include all. party_id is NULL (allowed_party_ids -> 0).",
        "parity_map": {"target": "S10A KPI#38 exp_category", "rule": "SHOULD", "note": "Same pipeline, Insights takes TOP 1"},
        "theme": {"theme_key": "green", "category_label": "EXPENSE CAT", "category_icon": "folder", "badge_color": "#059669", "accent_color": "#10B981"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 40, "kpi_key": "expense_category_count", "label": "Expense Categories Used",
        "tab": "adhoc", "section": "adhoc_kpis", "format": "count", "unit": "#", "card_order": 5,
        "definition": "Number of distinct expense categories in use by the company.",
        "formula_text": "len(db.expenses.distinct('category', {company_id}))",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "na", "site_id": "na", "party_type": "na"},
        "status_semantics": "expenses: include all. Company-level, no filters.",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "sky", "category_label": "CATEGORIES", "category_icon": "grid", "badge_color": "#0284C7", "accent_color": "#0EA5E9"},
        "drilldown": None, "tap_label": "Tap for details",
    },
    {
        "id": 41, "kpi_key": "month_on_month_change", "label": "MoM Revenue Change",
        "tab": "adhoc", "section": "adhoc_kpis", "format": "percent", "unit": "%", "card_order": 6,
        "definition": "Month-over-month change in billed revenue. Compares current month to previous month.",
        "formula_text": "round(((this_month_billed - last_month_billed) / last_month_billed) * 100, 2) if last_month > 0 else 0.0",
        "compute_source": "insights_own_query",
        "filter_matrix": {"from_to": "apply", "site_id": "tbd", "party_type": "tbd"},
        "status_semantics": "bills: excl site_transfer_bill. 1 DB query (GROUP BY month, last 2). Divide-by-zero: 0.0.",
        "parity_map": {"target": None, "rule": "INSIGHTS_ONLY", "note": "No S10A equivalent"},
        "theme": {"theme_key": "emerald", "category_label": "MOM CHANGE", "category_icon": "trending-up", "badge_color": "#047857", "accent_color": "#10B981"},
        "drilldown": None, "tap_label": "Tap for details",
    },
]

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

async def _get_partb_data(company_id: str, from_date: str, to_date: str, user=None):
    """Call compute_partb_site_table once, return (sites, company_totals, db_queries)."""
    from routers.dashboard_widgets import compute_partb_site_table
    return await compute_partb_site_table(
        company_id=company_id, from_date=from_date, to_date=to_date, site_ids=None, user=user,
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
    3 NEW queries: bills $facet (payables + receivables numerator) + receipts (receivables denominator) + cash_in_hand.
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

    total_revenue = gross_received + income_from_source

    # collection_efficiency: % of billed amount actually received
    collection_eff = round((gross_received / total_bill_value * 100), 2) if total_bill_value > 0 else 0.0
    # cost_ratio: expenditure as % of revenue
    cost_ratio = round((total_expense / total_revenue * 100), 2) if total_revenue > 0 else 0.0

    # ── KPI: outstanding_payables + receivables (2 queries) ───────────────
    # FIX: Use $facet to get both all-bills totals AND non-transfer totals
    # in a single query. This ensures avg_bill_value and outstanding_receivables
    # use the same data scope as outstanding_payables and total_bills_count.
    bills_total = 0
    bills_count = 0
    all_billed_excl_transfers = 0
    try:
        pipeline = [
            {"$match": {"company_id": company_id, "bill_date": {"$gte": from_date, "$lte": to_date}}},
            {"$facet": {
                "all_bills": [
                    {"$group": {"_id": None,
                                "total_grand": {"$sum": "$grand_total"},
                                "total_paid": {"$sum": {"$ifNull": ["$paid_amount", 0]}},
                                "count": {"$sum": 1}}},
                ],
                "excl_transfers": [
                    {"$match": {"bill_type": {"$ne": "site_transfer_bill"}}},
                    {"$group": {"_id": None,
                                "total_billed": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}},
                ],
            }},
        ]
        agg_result = await db.bills.aggregate(counted(pipeline)).to_list(1)
        extra_dbq += 1
        if agg_result:
            all_data = agg_result[0].get("all_bills", [])
            if all_data:
                bills_total = all_data[0].get("total_grand", 0) or 0
                bills_paid = all_data[0].get("total_paid", 0) or 0
                bills_count = all_data[0].get("count", 0)
                outstanding_payables = round(bills_total - bills_paid, 2)
            else:
                outstanding_payables = 0.0
            excl_data = agg_result[0].get("excl_transfers", [])
            if excl_data:
                all_billed_excl_transfers = excl_data[0].get("total_billed", 0) or 0
        else:
            outstanding_payables = 0.0
    except Exception:
        outstanding_payables = None

    # FIX BUG 2: outstanding_receivables — query ALL receipts (same scope as bills)
    # Previously used Part-B gross_received (active sites only) which created
    # a paradox with outstanding_payables (ALL sites).
    try:
        rec_agg = await db.govt_receipts.aggregate(counted([
            {"$match": {"company_id": company_id, "receipt_date": {"$gte": from_date, "$lte": to_date}}},
            {"$group": {"_id": None, "total_gross": {"$sum": "$gross_amount"}}},
        ])).to_list(1)
        extra_dbq += 1
        all_gross_received = rec_agg[0]["total_gross"] if rec_agg else 0
    except Exception:
        all_gross_received = 0
    outstanding_receivables = round(all_billed_excl_transfers - all_gross_received, 2)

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
            counting({"company_id": company_id, "payment_date": {"$gte": from_date, "$lte": to_date}})
        )
        extra_dbq += 1
    except Exception:
        payments_count = 0

    # ── KPI: avg_bill_value (derived, 0 extra queries) ──────────────────
    # FIX BUG 1: Use bills_total (from same query as bills_count) instead of
    # Part-B total_bill_value. Previously mixed Part-B (active sites, excl transfers)
    # with own-query count (ALL sites, ALL types) producing nonsensical results.
    avg_bill = round(bills_total / bills_count, 2) if bills_count > 0 else 0.0

    kpis = [
        {"kpi_key": "outstanding_payables", "value": outstanding_payables, "unit": "INR", "meta": {"source": "bills_aggregate", "db_queries": 1}},
        {"kpi_key": "outstanding_receivables", "value": outstanding_receivables, "unit": "INR", "meta": {"source": "bills_facet+receipts_aggregate", "db_queries": 0}},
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
            {"$match": counting({"company_id": company_id, "challan_date": {"$gte": from_date, "$lte": to_date}})},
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
# CS8-S6: Operational KPIs (9 KPIs #22-30) — 7-8 own queries
# ══════════════════════════════════════════════════════════════════════════════

async def _build_operational_kpis(company_id, company_totals, from_date, to_date, shared_data=None):
    """
    Build 9 operational KPIs (#22-30).
    CS8-S6: Real data for operational_kpis section.
    Uses $facet to minimize query count.

    shared_data keys (optional, from prior sections):
    - bills_count: int (from financial_kpis #7)
    - payments_count: int (from financial_kpis #8)
    - total_challans: int (from operational_summary #17)
    - pending_challans: int (from operational_summary #18)
    """
    from datetime import date

    extra_dbq = 0
    sd = shared_data or {}

    # ── Common: months_in_range for derived KPIs ──────────────────────────
    try:
        d_from = date.fromisoformat(from_date)
        d_to = date.fromisoformat(to_date)
        months_in_range = max(1, (d_to - d_from).days / 30)
    except (ValueError, TypeError):
        months_in_range = 1

    # ── KPI #22: avg_payment_days (1-2 queries) ──────────────────────────
    avg_payment_days = None
    try:
        payments_with_refs = await db.payments.find(
            {
                "company_id": company_id,
                "payment_date": {"$gte": from_date, "$lte": to_date},
                "bill_references": {"$exists": True, "$ne": []},
            },
            {"_id": 0, "payment_date": 1, "bill_references": 1}
        ).to_list(None)
        extra_dbq += 1

        bill_ids = set()
        for p in payments_with_refs:
            for ref in p.get("bill_references", []):
                if isinstance(ref, str) and ref:
                    bill_ids.add(ref)
                elif isinstance(ref, dict) and ref.get("bill_id"):
                    bill_ids.add(ref["bill_id"])

        bills_date_map = {}
        if bill_ids:
            bills_docs = await db.bills.find(
                {"id": {"$in": list(bill_ids)}, "company_id": company_id},
                {"_id": 0, "id": 1, "bill_date": 1}
            ).to_list(len(bill_ids))
            extra_dbq += 1
            bills_date_map = {b["id"]: b.get("bill_date") for b in bills_docs}

        days_diffs = []
        for p in payments_with_refs:
            try:
                pay_date = date.fromisoformat(p["payment_date"])
                for ref in p.get("bill_references", []):
                    bid = ref if isinstance(ref, str) else ref.get("bill_id", "")
                    bill_date_str = bills_date_map.get(bid)
                    if bill_date_str:
                        bill_dt = date.fromisoformat(bill_date_str)
                        diff = (pay_date - bill_dt).days
                        if diff >= 0:
                            days_diffs.append(diff)
            except (ValueError, TypeError):
                continue

        avg_payment_days = round(sum(days_diffs) / len(days_diffs), 1) if days_diffs else None
    except Exception:
        avg_payment_days = None

    # ── KPI #23: bills_per_month_avg (derived from #7) ────────────────────
    bills_count = sd.get("bills_count")
    if bills_count is not None:
        bills_per_month = round(bills_count / months_in_range, 1)
    else:
        bills_per_month = None

    # ── KPI #24: payments_per_month_avg (derived from #8) ─────────────────
    payments_count = sd.get("payments_count")
    if payments_count is not None:
        payments_per_month = round(payments_count / months_in_range, 1)
    else:
        payments_per_month = None

    # ── KPI #25: expenses_per_month_avg (derived from Part-B #2) ──────────
    total_expenditure = round(company_totals.get("total_expense", 0), 2) if company_totals else None
    if total_expenditure is not None:
        expenses_per_month = round(total_expenditure / months_in_range, 2)
    else:
        expenses_per_month = None

    # ── KPI #26 + #27: shared bills $facet (1 query) ─────────────────────
    top_party_name = None
    top_party_id = None
    top_party_outstanding = None
    top_site_name = None
    top_site_id = None
    top_site_expenditure = None

    try:
        # Single $facet query for bills grouped by party AND by site
        bills_facet = await db.bills.aggregate(counted([
            {"$match": {
                "company_id": company_id,
                "bill_type": {"$ne": "site_transfer_bill"},
                "bill_date": {"$gte": from_date, "$lte": to_date},
            }},
            {"$facet": {
                "by_party": [
                    {"$group": {
                        "_id": "$party_id",
                        "billed": {"$sum": "$grand_total"},
                    }},
                    {"$sort": {"billed": -1}},
                ],
                "by_site": [
                    {"$group": {
                        "_id": "$site_id",
                        "billed": {"$sum": "$grand_total"},
                    }},
                    {"$sort": {"billed": -1}},
                ],
            }},
        ])).to_list(1)
        extra_dbq += 1

        bills_by_party = bills_facet[0]["by_party"] if bills_facet else []
        bills_by_site = bills_facet[0]["by_site"] if bills_facet else []

        # ── KPI #26: top_party_outstanding ────────────────────────────────
        payments_by_party = await db.payments.aggregate(counted([
            {"$match": {"company_id": company_id, "payment_date": {"$gte": from_date, "$lte": to_date}}},
            {"$group": {"_id": "$party_id", "paid": {"$sum": "$amount"}}},
        ])).to_list(1000)
        extra_dbq += 1

        paid_map = {r["_id"]: r["paid"] for r in payments_by_party}
        party_outstanding = []
        for bp in bills_by_party:
            pid = bp["_id"]
            outstanding = bp["billed"] - paid_map.get(pid, 0)
            party_outstanding.append((pid, outstanding))
        party_outstanding.sort(key=lambda x: x[1], reverse=True)

        if party_outstanding:
            top_party_id = party_outstanding[0][0]
            top_party_outstanding = round(party_outstanding[0][1], 2)
            # Lookup party name
            if top_party_id:
                party_doc = await db.parties.find_one(
                    {"id": top_party_id, "company_id": company_id},
                    {"_id": 0, "name": 1},
                )
                extra_dbq += 1
                top_party_name = party_doc.get("name", "Unknown") if party_doc else "Unknown"
        else:
            top_party_outstanding = 0.0

        # ── KPI #27: top_site_expenditure ─────────────────────────────────
        expenses_by_site = await db.expenses.aggregate(counted([
            {"$match": {"company_id": company_id, "expense_date": {"$gte": from_date, "$lte": to_date}}},
            {"$group": {"_id": "$site_id", "expenses": {"$sum": "$amount"}}},
        ])).to_list(1000)
        extra_dbq += 1

        expense_map = {r["_id"]: r["expenses"] for r in expenses_by_site}
        site_spend = {}
        for bs in bills_by_site:
            sid = bs["_id"]
            site_spend[sid] = bs["billed"] + expense_map.pop(sid, 0)
        for sid, exp in expense_map.items():
            site_spend[sid] = site_spend.get(sid, 0) + exp

        if site_spend:
            sites_docs = await db.sites.find(
                {"company_id": company_id}, {"_id": 0, "id": 1, "name": 1}
            ).to_list(200)
            extra_dbq += 1
            sites_name_map = {s["id"]: s.get("name", "Unknown") for s in sites_docs}

            top_site_id = max(site_spend, key=site_spend.get)
            top_site_expenditure = round(site_spend[top_site_id], 2)
            top_site_name = sites_name_map.get(top_site_id, "Unknown")
        else:
            top_site_expenditure = 0.0
    except Exception:
        top_party_outstanding = None
        top_site_expenditure = None

    # ── KPI #28 + #29: inventory $facet (1 query) ─────────────────────────
    stock_items_count = None
    low_stock_alerts = None
    try:
        inv_result = await db.inventory_stock.aggregate([
            {"$match": {"company_id": company_id}},
            {"$facet": {
                "distinct_items": [
                    {"$group": {"_id": "$item_id"}},
                    {"$count": "total"},
                ],
                "low_stock": [
                    {"$match": {"min_stock": {"$gt": 0}, "$expr": {"$lt": ["$quantity", "$min_stock"]}}},
                    {"$count": "total"},
                ],
            }},
        ]).to_list(1)
        extra_dbq += 1

        if inv_result:
            distinct_data = inv_result[0].get("distinct_items", [])
            stock_items_count = distinct_data[0]["total"] if distinct_data else 0
            low_data = inv_result[0].get("low_stock", [])
            low_stock_alerts = low_data[0]["total"] if low_data else 0
        else:
            stock_items_count = 0
            low_stock_alerts = 0
    except Exception:
        stock_items_count = None
        low_stock_alerts = None

    # ── KPI #30: challan_conversion_rate (derived from #17) ───────────────
    total_challans = sd.get("total_challans")
    pending_challans = sd.get("pending_challans")
    if total_challans is not None and pending_challans is not None:
        converted = total_challans - pending_challans
        challan_conversion = round((converted / total_challans) * 100, 2) if total_challans > 0 else 0.0
    else:
        challan_conversion = None

    # ── Build section ─────────────────────────────────────────────────────
    kpis = [
        {"kpi_key": "avg_payment_days", "value": avg_payment_days, "unit": "days",
         "meta": {"source": "payments+bills_lookup", "db_queries": 2}},
        {"kpi_key": "bills_per_month_avg", "value": bills_per_month, "unit": "count",
         "meta": {"source": "derived_from_#7", "db_queries": 0}},
        {"kpi_key": "payments_per_month_avg", "value": payments_per_month, "unit": "count",
         "meta": {"source": "derived_from_#8", "db_queries": 0}},
        {"kpi_key": "expenses_per_month_avg", "value": expenses_per_month, "unit": "INR",
         "meta": {"source": "derived_from_partb", "db_queries": 0}},
        {"kpi_key": "top_party_outstanding", "value": top_party_outstanding, "unit": "INR",
         "meta": {"source": "bills+payments_aggregate", "db_queries": 2,
                  "party_name": top_party_name, "party_id": top_party_id}},
        {"kpi_key": "top_site_expenditure", "value": top_site_expenditure, "unit": "INR",
         "meta": {"source": "bills+expenses_aggregate", "db_queries": 3,
                  "site_name": top_site_name, "site_id": top_site_id}},
        {"kpi_key": "stock_items_count", "value": stock_items_count, "unit": "count",
         "meta": {"source": "inventory_stock_facet", "db_queries": 1}},
        {"kpi_key": "low_stock_alerts", "value": low_stock_alerts, "unit": "count",
         "meta": {"source": "inventory_stock_facet", "db_queries": 0}},
        {"kpi_key": "challan_conversion_rate", "value": challan_conversion, "unit": "%",
         "meta": {"source": "derived_from_#17", "db_queries": 0}},
    ]

    return {
        "key": "operational_kpis", "tab": "operational", "title": "Operational KPIs",
        "status": "ready", "kpis": kpis,
    }, extra_dbq


# ══════════════════════════════════════════════════════════════════════════════
# CS8-S7: Adhoc Summary (5 KPIs #31-35) — 2 own queries
# ══════════════════════════════════════════════════════════════════════════════

async def _build_adhoc_summary(company_id, from_date, to_date):
    """
    Build 5 adhoc summary KPIs (#31-35).
    CS8-S7: Real data for adhoc_summary section.
    S-KPI4: #31 retention_money, #34 security_deposit, #35 overdue_bills_count
            become real when FF_DASH_INSIGHTS_V1_SCHEMA_KPIS_V1 is ON.
    Returns (section_dict, extra_dbq, schema_kpi_shared).
    """
    extra_dbq = 0
    schema_kpi_shared = {}
    schema_on = flag_enabled("FF_DASH_INSIGHTS_V1_SCHEMA_KPIS_V1")

    # ── KPI #31: retention_money ──────────────────────────────────────────
    retention_money = None
    ret_meta = {"source": "schema_pending", "db_queries": 0, "note": "bills lack retention_amount field"}
    if schema_on:
        try:
            ret_result = await db.bills.aggregate(counted([
                {"$match": {
                    "company_id": company_id,
                    "bill_date": {"$gte": from_date, "$lte": to_date},
                    "bill_type": {"$ne": "site_transfer_bill"},
                }},
                {"$group": {"_id": None, "total": {"$sum": {"$ifNull": ["$retention_amount", 0]}}}},
            ])).to_list(1)
            extra_dbq += 1
            retention_money = round(ret_result[0]["total"], 2) if ret_result and ret_result[0].get("total") else 0.0
            ret_meta = {"source": "bills_aggregate", "db_queries": 1}
        except Exception:
            retention_money = None

    # ── KPI #32: bg_amount (1 query) ──────────────────────────────────────
    bg_amount = None
    try:
        bg_result = await db.bg_expenses.aggregate([
            {"$match": counting({"company_id": company_id})},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}},
        ]).to_list(1)
        extra_dbq += 1
        bg_amount = round(bg_result[0]["total"], 2) if bg_result and bg_result[0].get("total") else 0.0
    except Exception:
        bg_amount = None

    # ── KPI #33: advance_balance (1 query) ────────────────────────────────
    advance_balance = None
    try:
        adv_result = await db.parties.aggregate([
            {"$match": {"company_id": company_id, "opening_balance": {"$gt": 0}}},
            {"$group": {"_id": None, "total": {"$sum": "$opening_balance"}}},
        ]).to_list(1)
        extra_dbq += 1
        advance_balance = round(adv_result[0]["total"], 2) if adv_result and adv_result[0].get("total") else 0.0
    except Exception:
        advance_balance = None

    # ── KPI #34: security_deposit ─────────────────────────────────────────
    security_deposit = None
    dep_meta = {"source": "schema_pending", "db_queries": 0, "note": "no security_deposit field on sites"}
    if schema_on:
        try:
            dep_result = await db.parties.aggregate([
                {"$match": {"company_id": company_id}},
                {"$group": {"_id": None, "total": {"$sum": {"$ifNull": ["$security_deposit_amount", 0]}}}},
            ]).to_list(1)
            extra_dbq += 1
            security_deposit = round(dep_result[0]["total"], 2) if dep_result and dep_result[0].get("total") else 0.0
            dep_meta = {"source": "parties_aggregate", "db_queries": 1}
        except Exception:
            security_deposit = None

    # ── KPI #35 + #37 shared: overdue $facet ──────────────────────────────
    overdue_bills_count = None
    overdue_meta = {"source": "schema_pending", "db_queries": 0, "note": "bills lack due_date field"}
    if schema_on:
        try:
            as_of = to_date
            overdue_result = await db.bills.aggregate(counted([
                {"$match": {
                    "company_id": company_id,
                    "bill_type": {"$ne": "site_transfer_bill"},
                    "due_date": {"$exists": True, "$nin": [None, ""], "$lt": as_of},
                }},
                {"$addFields": {
                    "_outstanding": {"$subtract": [
                        {"$ifNull": ["$grand_total", 0]},
                        {"$ifNull": ["$paid_amount", 0]},
                    ]},
                }},
                {"$match": {"_outstanding": {"$gt": 0}}},
                {"$facet": {
                    "count_result": [{"$count": "n"}],
                    "sum_result": [{"$group": {"_id": None, "amount": {"$sum": "$_outstanding"}}}],
                }},
            ])).to_list(1)
            extra_dbq += 1

            if overdue_result:
                cnt = overdue_result[0].get("count_result", [])
                sums = overdue_result[0].get("sum_result", [])
                overdue_bills_count = cnt[0]["n"] if cnt else 0
                overdue_amount_val = round(sums[0]["amount"], 2) if sums else 0.0
            else:
                overdue_bills_count = 0
                overdue_amount_val = 0.0
            schema_kpi_shared["overdue_amount"] = overdue_amount_val
            overdue_meta = {"source": "bills_overdue_facet", "db_queries": 1}
        except Exception:
            overdue_bills_count = None

    # ── Build section ─────────────────────────────────────────────────────
    kpis = [
        {"kpi_key": "retention_money", "value": retention_money, "unit": "INR", "meta": ret_meta},
        {"kpi_key": "bg_amount", "value": bg_amount, "unit": "INR",
         "meta": {"source": "bg_expenses_aggregate", "db_queries": 1}},
        {"kpi_key": "advance_balance", "value": advance_balance, "unit": "INR",
         "meta": {"source": "parties_aggregate", "db_queries": 1}},
        {"kpi_key": "security_deposit", "value": security_deposit, "unit": "INR", "meta": dep_meta},
        {"kpi_key": "overdue_bills_count", "value": overdue_bills_count, "unit": "count", "meta": overdue_meta},
    ]

    return {
        "key": "adhoc_summary", "tab": "adhoc", "title": "Ad-Hoc Insights",
        "status": "ready", "kpis": kpis,
    }, extra_dbq, schema_kpi_shared


# ══════════════════════════════════════════════════════════════════════════════
# CS8-S8: Adhoc KPIs (6 KPIs #36-41) — 3 own queries
# ══════════════════════════════════════════════════════════════════════════════

async def _build_adhoc_kpis(company_id, company_totals, from_date, to_date, schema_kpi_shared=None):
    """
    Build 6 adhoc KPIs (#36-41).
    CS8-S8: Real data for adhoc_kpis section.
    S-KPI4: #37 overdue_amount becomes real via schema_kpi_shared from _build_adhoc_summary.
    """
    from datetime import date
    extra_dbq = 0
    _shared = schema_kpi_shared or {}

    # ── Common: months_in_range for #38 ───────────────────────────────────
    try:
        d_from = date.fromisoformat(from_date)
        d_to = date.fromisoformat(to_date)
        months_in_range = max(1, (d_to - d_from).days / 30)
    except (ValueError, TypeError):
        months_in_range = 1

    # ── KPI #36: interest_accrued (1 query) ───────────────────────────────
    interest_accrued = None
    try:
        int_result = await db.loan_schedule_v2.aggregate([
            {"$match": {"company_id": company_id}},
            {"$group": {"_id": None, "total_interest": {"$sum": "$interest"}}},
        ]).to_list(1)
        extra_dbq += 1
        interest_accrued = round(int_result[0]["total_interest"], 2) if int_result and int_result[0].get("total_interest") else 0.0
    except Exception:
        interest_accrued = None

    # ── KPI #37: overdue_amount ───────────────────────────────────────────
    # S-KPI4: use shared $facet result from _build_adhoc_summary (#35)
    overdue_amount = None
    overdue_amt_meta = {"source": "schema_pending", "db_queries": 0, "note": "bills lack paid_amount and due_date fields"}
    if flag_enabled("FF_DASH_INSIGHTS_V1_SCHEMA_KPIS_V1") and "overdue_amount" in _shared:
        overdue_amount = _shared["overdue_amount"]
        overdue_amt_meta = {"source": "bills_overdue_facet", "db_queries": 0, "note": "shared with #35"}

    # ── KPI #38: cash_burn_rate (derived from Part-B) ─────────────────────
    total_expenditure = round(company_totals.get("total_expense", 0), 2) if company_totals else None
    if total_expenditure is not None:
        cash_burn_rate = round(total_expenditure / months_in_range, 2)
    else:
        cash_burn_rate = None

    # ── KPI #39 + #40: expense category $facet (1 query) ─────────────────
    highest_expense_category = None
    highest_expense_amount = None
    expense_category_count = None
    try:
        exp_facet = await db.expenses.aggregate(counted([
            {"$match": {
                "company_id": company_id,
                "expense_date": {"$gte": from_date, "$lte": to_date},
                "category": {"$exists": True, "$ne": None},
            }},
            {"$facet": {
                "top_category": [
                    {"$group": {"_id": "$category", "total": {"$sum": "$amount"}}},
                    {"$sort": {"total": -1}},
                    {"$limit": 1},
                ],
                "distinct_count": [
                    {"$group": {"_id": "$category"}},
                    {"$count": "total"},
                ],
            }},
        ])).to_list(1)
        extra_dbq += 1

        if exp_facet:
            top = exp_facet[0].get("top_category", [])
            if top:
                highest_expense_category = top[0]["_id"]
                highest_expense_amount = round(top[0]["total"], 2)
            else:
                highest_expense_category = "None"
                highest_expense_amount = 0.0

            dc = exp_facet[0].get("distinct_count", [])
            expense_category_count = dc[0]["total"] if dc else 0
    except Exception:
        highest_expense_category = None
        expense_category_count = None

    # ── KPI #41: month_on_month_change (1 query) ─────────────────────────
    mom_change = None
    try:
        d_to_date = date.fromisoformat(to_date)
        this_month_start = d_to_date.replace(day=1).isoformat()
        prev_month_end = (d_to_date.replace(day=1) - __import__('datetime').timedelta(days=1)).isoformat()
        prev_month_start = date.fromisoformat(prev_month_end).replace(day=1).isoformat()

        mom_result = await db.bills.aggregate(counted([
            {"$match": {
                "company_id": company_id,
                "bill_type": {"$ne": "site_transfer_bill"},
                "bill_date": {"$gte": prev_month_start, "$lte": to_date},
            }},
            {"$facet": {
                "this_month": [
                    {"$match": {"bill_date": {"$gte": this_month_start}}},
                    {"$group": {"_id": None, "total": {"$sum": "$grand_total"}}},
                ],
                "last_month": [
                    {"$match": {"bill_date": {"$gte": prev_month_start, "$lte": prev_month_end}}},
                    {"$group": {"_id": None, "total": {"$sum": "$grand_total"}}},
                ],
            }},
        ])).to_list(1)
        extra_dbq += 1

        if mom_result:
            this_m = mom_result[0].get("this_month", [])
            last_m = mom_result[0].get("last_month", [])
            this_total = this_m[0]["total"] if this_m else 0
            last_total = last_m[0]["total"] if last_m else 0

            if last_total > 0:
                mom_change = round(((this_total - last_total) / last_total) * 100, 2)
            elif this_total > 0:
                mom_change = 100.0  # From 0 to positive = 100% increase
            else:
                mom_change = 0.0
    except Exception:
        mom_change = None

    # ── Build section ─────────────────────────────────────────────────────
    kpis = [
        {"kpi_key": "interest_accrued", "value": interest_accrued, "unit": "INR",
         "meta": {"source": "loan_schedule_v2_aggregate", "db_queries": 1}},
        {"kpi_key": "overdue_amount", "value": overdue_amount, "unit": "INR",
         "meta": overdue_amt_meta},
        {"kpi_key": "cash_burn_rate", "value": cash_burn_rate, "unit": "INR",
         "meta": {"source": "derived_from_partb", "db_queries": 0}},
        {"kpi_key": "highest_expense_category", "value": highest_expense_category, "unit": "text",
         "meta": {"source": "expenses_facet", "db_queries": 1,
                  "top_amount": highest_expense_amount}},
        {"kpi_key": "expense_category_count", "value": expense_category_count, "unit": "count",
         "meta": {"source": "expenses_facet", "db_queries": 0}},
        {"kpi_key": "month_on_month_change", "value": mom_change, "unit": "%",
         "meta": {"source": "bills_facet_mom", "db_queries": 1}},
    ]

    return {
        "key": "adhoc_kpis", "tab": "adhoc", "title": "Ad-Hoc KPIs",
        "status": "ready", "kpis": kpis,
    }, extra_dbq


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/insights_registry_v1")
async def insights_registry_v1(user: dict = Depends(get_current_user)):
    """Company Insights Registry v1 — Frozen 41-KPI catalog. Pure static JSON, zero DB queries."""
    if not flag_enabled("FF_DASH_INSIGHTS_REGISTRY_V1"):
        return JSONResponse(
            content={"error": "FF_DASH_INSIGHTS_REGISTRY_V1 is DISABLED", "version": "insights_registry_v1"},
            headers=_SECURITY_HEADERS,
        )
    catalog_hash = _spec_hash(_CATALOG_V1)
    return JSONResponse(
        content={
            "version": "v1",
            "base_spec": _BASE_SPEC,
            "catalog_v1": _CATALOG_V1,
            "catalog_stats": {
                "total_kpis": len(_CATALOG_V1),
                "ids": [k["id"] for k in _CATALOG_V1],
                "tabs": sorted(set(k["tab"] for k in _CATALOG_V1)),
                "sections": sorted(set(k["section"] for k in _CATALOG_V1)),
                "compute_sources": sorted(set(k["compute_source"] for k in _CATALOG_V1)),
                "by_tab": {t: sum(1 for k in _CATALOG_V1 if k["tab"] == t) for t in ["financial", "operational", "adhoc"]},
                "by_section": {s["key"]: sum(1 for k in _CATALOG_V1 if k["section"] == s["key"]) for s in _BASE_SPEC["sections"]},
            },
            "hashes": {
                "base_spec_sha256": _spec_hash(_BASE_SPEC),
                "catalog_v1_sha256": catalog_hash,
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
    CS8-S2: financial_summary real data (REALDATA_S1).
    CS8-S3: financial_kpis real data (REALDATA_S2).
    CS8-S4: operational_summary real data (REALDATA_O1).
    CS8-S6: operational_kpis real data (REALDATA_O2).
    CS8-S7: adhoc_summary real data (REALDATA_A1).
    CS8-S8: adhoc_kpis real data (REALDATA_A2).
    Shared Part-B call avoids duplicate queries.
    """
    if user.get("assigned_site_ids") and not (user.get("is_owner") or user.get("is_admin")):
        # Same rule as Company detailed analysis: company-wide figures are not for a site-limited person.
        raise HTTPException(403, "Company Insights needs company-wide access; use the site reports for your sites")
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
    o2_on = flag_enabled("FF_DASH_INSIGHTS_V1_REALDATA_O2")
    a1_on = flag_enabled("FF_DASH_INSIGHTS_V1_REALDATA_A1")
    a2_on = flag_enabled("FF_DASH_INSIGHTS_V1_REALDATA_A2")
    schema_kpis_on = flag_enabled("FF_DASH_INSIGHTS_V1_SCHEMA_KPIS_V1")

    # ── Shared Part-B call (if any financial or operational section needs it) ─
    company_totals = None
    partb_dbq = 0
    company_id = ""
    fy_start = ""
    to_date = ""
    if s1_on or s2_on or o1_on or o2_on or a1_on or a2_on:
        company_id = user.get("company_id", "")
        now = datetime.now(timezone.utc)
        fy_start = f"{now.year if now.month >= 4 else now.year - 1}-04-01"
        to_date = now.strftime("%Y-%m-%d")
        try:
            _sites, company_totals, partb_dbq = await _get_partb_data(company_id, fy_start, to_date, user=user)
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

    # ── operational_kpis ─────────────────────────────────────────────────
    _ok_placeholder_defs = [
        ("avg_payment_days", "days"), ("bills_per_month_avg", "count"),
        ("payments_per_month_avg", "count"), ("expenses_per_month_avg", "INR"),
        ("top_party_outstanding", "INR"), ("top_site_expenditure", "INR"),
        ("stock_items_count", "count"), ("low_stock_alerts", "count"),
        ("challan_conversion_rate", "%"),
    ]
    if o2_on and company_totals is not None:
        try:
            # Collect shared data from prior sections for derived KPIs
            shared_data = {}
            if financial_kpis.get("status") == "ready":
                for kpi in financial_kpis.get("kpis", []):
                    if kpi["kpi_key"] == "total_bills_count":
                        shared_data["bills_count"] = kpi["value"]
                    elif kpi["kpi_key"] == "total_payments_count":
                        shared_data["payments_count"] = kpi["value"]
            if operational_summary.get("status") == "ready":
                for kpi in operational_summary.get("kpis", []):
                    if kpi["kpi_key"] == "total_challans":
                        shared_data["total_challans"] = kpi["value"]
                    elif kpi["kpi_key"] == "pending_challans":
                        shared_data["pending_challans"] = kpi["value"]

            operational_kpis, ok_extra_dbq = await _build_operational_kpis(
                company_id, company_totals, fy_start, to_date, shared_data,
            )
            total_db_queries += ok_extra_dbq
        except Exception:
            operational_kpis = _placeholder_section(
                "operational_kpis", "operational", "Operational KPIs", _ok_placeholder_defs,
            )
            operational_kpis["status"] = "degraded"
    else:
        operational_kpis = _placeholder_section(
            "operational_kpis", "operational", "Operational KPIs", _ok_placeholder_defs,
        )

    # ── adhoc_summary ───────────────────────────────────────────────────
    _as_placeholder_defs = [
        ("retention_money", "INR"), ("bg_amount", "INR"),
        ("advance_balance", "INR"), ("security_deposit", "INR"),
        ("overdue_bills_count", "count"),
    ]
    schema_kpi_shared = {}
    if a1_on and company_id:
        try:
            adhoc_summary, as_extra_dbq, schema_kpi_shared = await _build_adhoc_summary(
                company_id, fy_start, to_date,
            )
            total_db_queries += as_extra_dbq
        except Exception:
            adhoc_summary = _placeholder_section(
                "adhoc_summary", "adhoc", "Ad-Hoc Insights", _as_placeholder_defs,
            )
            adhoc_summary["status"] = "degraded"
    else:
        adhoc_summary = _placeholder_section(
            "adhoc_summary", "adhoc", "Ad-Hoc Insights", _as_placeholder_defs,
        )

    # ── adhoc_kpis ─────────────────────────────────────────────────────
    _ak_placeholder_defs = [
        ("interest_accrued", "INR"), ("overdue_amount", "INR"),
        ("cash_burn_rate", "INR"), ("highest_expense_category", "text"),
        ("expense_category_count", "count"), ("month_on_month_change", "%"),
    ]
    if a2_on and company_id:
        try:
            adhoc_kpis, ak_extra_dbq = await _build_adhoc_kpis(
                company_id, company_totals, fy_start, to_date, schema_kpi_shared,
            )
            total_db_queries += ak_extra_dbq
        except Exception:
            adhoc_kpis = _placeholder_section(
                "adhoc_kpis", "adhoc", "Ad-Hoc KPIs", _ak_placeholder_defs,
            )
            adhoc_kpis["status"] = "degraded"
    else:
        adhoc_kpis = _placeholder_section(
            "adhoc_kpis", "adhoc", "Ad-Hoc KPIs", _ak_placeholder_defs,
        )

    # ── Build final sections list ─────────────────────────────────────────
    sections = [
        financial_summary,
        financial_kpis,
        operational_summary,
        operational_kpis,
        adhoc_summary,
        adhoc_kpis,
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
                    "FF_DASH_INSIGHTS_V1_REALDATA_O2": o2_on,
                    "FF_DASH_INSIGHTS_V1_REALDATA_A1": a1_on,
                    "FF_DASH_INSIGHTS_V1_REALDATA_A2": a2_on,
                    "FF_DASH_INSIGHTS_V1_SCHEMA_KPIS_V1": schema_kpis_on,
                },
                "computed_at": datetime.now(timezone.utc).isoformat(),
            },
        },
        headers=_SECURITY_HEADERS,
    )
