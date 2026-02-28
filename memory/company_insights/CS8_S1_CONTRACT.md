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

---

## Global Filter Governance (party_type)

### Rule: Insights filters must match S10A v1 filter semantics when a KPI overlaps.
For `party_type`, Insights MUST use the same **allowed_party_ids** method (precompute from `parties` collection); never direct-match only some collections.

### Source Declaration Requirement
Each Insights KPI must declare its data source. Filter behavior follows the source:
| KPI Source | party_type behavior |
|---|---|
| **Part-B wrapper** (compute_partb_site_table) | party_type **IGNORED** — Part-B ignores it by design |
| **Own query** (direct DB aggregate/count) | party_type **MUST follow S10A canonical rule** — uniform allowed_party_ids |
| **Derived** (from other KPIs) | Inherits parent KPI's filter behavior |

### Implication
If Insights wants party_type to apply on a Part-B-derived KPI, it must implement party_type filtering independently (new version + flag), NOT modify Part-B.

---

## Global Filter Governance (site_id)

### Rule: Insights must follow the same site_id filter semantics as S10A for any overlapping KPIs.
`is_office` is a site classification only; filtering is purely by `site_id`.

### Site Data Model
- Each company has exactly 1 site with `is_office=true` (HQ/Office).
- All transactions have a non-null `site_id` (UUID string). Office transactions use `site_id = OFFICE_SITE_UUID`.
- `site_id` must always be non-null; any legacy nulls (if ever found) must be migrated to OFFICE site.

### Source Declaration (site_id)
| KPI Source | site_id filter behavior |
|---|---|
| **Part-B wrapper** (compute_partb_site_table) | site_id **APPLIES** — Part-B accepts site_ids param |
| **Own query** (direct DB aggregate/count) | site_id **MUST be applied uniformly** to bills, payments, challans, expenses |
| **Derived** (from other KPIs) | Inherits parent KPI's filter behavior |

---

## Global Governance: Document Status / Exclusion Rules

Insights must follow the same status/exclusion semantics as S10A when a KPI overlaps:
- **Bills:** exclude `bill_type = "site_transfer_bill"` (internal transfers, not real expenditure)
- **Challans:** exclude `status = "converted"` (already counted as bills, prevents double-count)
- **Payments/Expenses:** include all, no status exclusions currently
- If future statuses (draft/cancelled/void) are introduced in any collection, Insights must adopt the same exclusion rules as S10A. New version + flag + proof required.

## Global Governance: Ranking + Zero-fill

- **Party Summary:** if Insights builds party-level KPIs, use `party_billed DESC` + `party_id ASC` tie-break, max 50 rows (match S10A)
- **Site Comparison:** sort `(site_billed + site_expenses) DESC` + `site_id ASC` tie-break
- **Monthly Trend:** backend returns present months only; frontend zero-fills missing IST FY months for chart continuity
