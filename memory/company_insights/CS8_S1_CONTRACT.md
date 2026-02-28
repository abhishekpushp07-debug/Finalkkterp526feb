# CS8-S1 Contract: Company Insights v1 (Born-Versioned Governance Skeleton)

**Stage:** CS8-S1
**Date:** 2026-02-28
**Scope:** Backend skeleton for Company Insights KPI module (3 tabs, 13 sample KPIs)
**Separate from:** Current Status (no mixing of formulas/endpoints)

---

## Endpoints

### 1. GET /api/dashboard/company-insights/insights_v1
- **Flag:** FF_DASH_INSIGHTS_V1 (default: DISABLED)
- **Auth:** Required (401 without token)
- **Headers:** Cache-Control: no-store | Vary: Authorization, Cookie, X-Client
- **DB Queries:** 0 (skeleton stage, placeholder values)

#### Response Shape (flag ON):
```json
{
  "version": "v1",
  "tabs": ["financial", "operational", "adhoc"],
  "sections": [
    {
      "key": "<section_key>",
      "tab": "<tab_name>",
      "title": "<display_title>",
      "status": "ready",
      "kpis": [
        {"kpi_key": "...", "value": <number|null>, "unit": "INR|count|%|days", "meta": {"source": "...", "db_queries": <n>}}
      ]
    }
  ],
  "meta": {
    "perf_ms": <number>,
    "db_queries": <number>,
    "source": "insights_v1",
    "flags": {"FF_DASH_INSIGHTS_V1": true},
    "computed_at": "<ISO 8601>"
  }
}
```

### 2. GET /api/dashboard/company-insights/insights_registry_v1
- **Flag:** FF_DASH_INSIGHTS_REGISTRY_V1 (default: DISABLED)
- **Auth:** Required (401 without token)
- **Headers:** Cache-Control: no-store | Vary: Authorization, Cookie, X-Client
- **DB Queries:** 0 (pure static JSON)

#### Response: base_spec + hashes + change_policy + meta

---

## KPI Catalog (13 sample KPIs across 3 tabs)

| Tab | Section | KPI Key | Label | Format | Click Rule |
|-----|---------|---------|-------|--------|------------|
| financial | financial_summary | total_revenue | Total Revenue | money | - |
| financial | financial_summary | total_expenditure | Total Expenditure | money | - |
| financial | financial_summary | net_position | Net Position | money | - |
| financial | financial_kpis | outstanding_payables | Outstanding Payables | money | drilldown |
| financial | financial_kpis | outstanding_receivables | Outstanding Receivables | money | drilldown |
| financial | financial_kpis | cash_in_hand | Cash in Hand | money | - |
| operational | operational_summary | active_sites | Active Sites | count | - |
| operational | operational_summary | active_parties | Active Parties | count | - |
| operational | operational_kpis | pending_challans | Pending Challans | count | drilldown |
| operational | operational_kpis | avg_payment_days | Avg Payment Days | days | - |
| adhoc | adhoc_summary | retention_money | Retention Money | money | drilldown |
| adhoc | adhoc_summary | bg_amount | Bank Guarantee Amount | money | - |
| adhoc | adhoc_kpis | interest_accrued | Interest Accrued | money | - |

---

## Change Policy
- UI-only changes (add/delete/rename/reorder/regroup/icons): Allowed via registry
- Formula changes: Requires new version + flag + rollback + parity + golden diff
- v1 contract is stable
