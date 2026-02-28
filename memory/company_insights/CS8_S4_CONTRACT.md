# CS8-S4 Contract: Insights v1 — Operational Summary (8 Real KPIs)

**Stage:** CS8-S4
**Date:** 2026-02-28
**Scope:** Populate real values for `operational_summary` section (8 KPIs)
**Unchanged:** financial_summary, financial_kpis, adhoc sections

---

## Sub-Flag: FF_DASH_INSIGHTS_V1_REALDATA_O1

| FF_INSIGHTS_V1 | REALDATA_O1 | operational_summary | Extra DBQ |
|---|---|---|---|
| OFF | any | disabled response | 0 |
| ON | OFF | placeholder | 0 |
| ON | ON | real (8 KPIs) | 7 |

---

## KPI Definitions (operational_summary)

| # | kpi_key | Label | Format | Source | New Query? | Notes |
|---|---------|-------|--------|--------|------------|-------|
| 1 | active_sites | Active Sites | count | Part-B company_totals.active_sites | No | Parity with summary_v1 |
| 2 | inactive_sites | Inactive Sites | count | sites $group by status | Yes (1 query) | Does NOT filter out historical sites |
| 3 | total_parties | Total Parties | count | parties.count_documents | Yes (1 query) | All parties for company |
| 4 | total_challans | Total Challans | count | challans $group by status | Yes (1 query, shared with #5) | In FY period |
| 5 | pending_challans | Pending Challans | count | total_challans - converted | No (shared with #4) | Non-converted = pending |
| 6 | unchecked_bills | Unchecked Bills | count | bills.count_documents | Yes (1 query) | checked_status != "checked" |
| 7 | unchecked_expenses | Unchecked Expenses | count | expenses.count_documents | Yes (1 query) | checked_status != "checked" |
| 8 | last_activity_days | Days Since Last Activity | days | max(latest bill_date, latest payment_date) vs today | Yes (2 queries) | Days since last transaction |

---

## Query Budget (all flags ON)

| Component | Queries | Notes |
|---|---|---|
| compute_partb_site_table (shared) | 12 | Shared with S1+S2 |
| Financial KPIs (S2) | 3 | bills+bank+payments |
| sites $group (inactive) | 1 | Single aggregate |
| parties count | 1 | Single count |
| challans $group | 1 | Single aggregate |
| bills unchecked count | 1 | Single count |
| expenses unchecked count | 1 | Single count |
| latest bill_date | 1 | find_one sort desc |
| latest payment_date | 1 | find_one sort desc |
| **Total** | **22** | **Gate: <= 50 ✓** |

## No N+1 Proof
- All operational queries are single aggregates or count_documents
- No per-site or per-party loops
- Part-B call shared across all financial + operational sections (called ONCE)

---

## P0 Filter Parity Note (party_type + site_id)

### party_type
- Operational Summary KPIs currently do NOT accept party_type filter (no filter params on insights_v1 endpoint).
- When filters are added to Insights in the future:
  - KPIs sourced from Part-B (active_sites) will **ignore** party_type (Part-B behavior, by design).
  - KPIs with own queries (inactive_sites, total_parties, challans, unchecked_bills, unchecked_expenses, last_activity_days) MUST use **allowed_party_ids** method per S10A canonical rule.
- See `CS8_S1_CONTRACT.md > Global Filter Governance (party_type)` for full rule.

### site_id
- Operational Summary KPIs currently do NOT accept site_id filter.
- When filters are added:
  - KPIs sourced from Part-B (active_sites) → site_id **APPLIES** (Part-B accepts site_ids param).
  - KPIs with own queries (sites aggregate, parties count, challans, unchecked bills/expenses, last_activity) → site_id **MUST be applied uniformly** per S10A canonical rule.
  - `is_office` is site classification only; filtering is purely by `site_id`, never by `is_office` boolean.
- See `CS8_S1_CONTRACT.md > Global Filter Governance (site_id)` for full rule.

### Status/Exclusion Parity
- Operational Summary already excludes `converted` challans correctly (pending_challans = total - converted).
- `unchecked_bills` / `unchecked_expenses`: uses `checked_status != "checked"` — includes all non-checked (flagged, unchecked).
- If Insights adds bill-value KPIs with own queries, MUST exclude `bill_type = "site_transfer_bill"` per S10A rule.
- See `CS8_S1_CONTRACT.md > Global Governance: Document Status / Exclusion Rules` for full rule.

---

## P0 Micro-Notes (User Review — 2026-02-28)

### MN-1: last_activity_days — Timezone Consistency
- Current impl uses `date.today()` which resolves to **server timezone** (UTC in K8s).
- Production IST offset = UTC+5:30. Edge case: bill_date "2026-02-28" vs server date "2026-02-27" (UTC) near midnight IST could show +1 day off.
- **Action when IST-strict mode is needed:** Replace `date.today()` with `datetime.now(ZoneInfo("Asia/Kolkata")).date()`. Gated behind a future flag if timezone policy changes.
- **Current status:** Acceptable for v1 (server UTC). Contract notes the risk.

### MN-2: inactive_sites — Site Lifecycle Enum Stability
- Current impl matches `status == "inactive"` from `sites` collection `$group by status`.
- When Site Lifecycle policy is implemented (active/inactive/archived/closed), the enum values used here **must remain stable** in the registry.
- **Action:** Any future Site Lifecycle feature must update `_BASE_SPEC.kpi_catalog` entry for `inactive_sites` to document the exact enum set it counts. New statuses (e.g., "archived") require a registry amendment + new proof artifact before inclusion.
- **Current status:** v1 counts only `"inactive"`. Future enums are out-of-scope until lifecycle feature lands.
