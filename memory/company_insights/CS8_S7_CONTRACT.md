# CS8-S7 Contract — Adhoc Summary Real Data (5 KPIs #31-35)

## What Changed

### 1. New Feature Flag
- `FF_DASH_INSIGHTS_V1_REALDATA_A1` added to `feature_flags.py` (default: DISABLED)

### 2. New Function: `_build_adhoc_summary()`
Added to `company_insights.py`. Computes 5 KPIs matching catalog ids #31-35:

| # | kpi_key | Source | DB Queries | Status |
|---|---------|--------|------------|--------|
| 31 | retention_money | schema_pending | 0 | null (bills lack retention_amount field) |
| 32 | bg_amount | bg_expenses aggregate | 1 | Real value (0.0 if no BG docs) |
| 33 | advance_balance | parties aggregate | 1 | Real value (₹60,000 in test data) |
| 34 | security_deposit | schema_pending | 0 | null (no field on sites/contracts) |
| 35 | overdue_bills_count | schema_pending | 0 | null (bills lack due_date field) |

### 3. Schema Notes
- 3/5 KPIs are schema-pending: the required fields don't exist in the current DB schema
- These KPIs return `null` with `source: "schema_pending"` and an explanatory `note`
- When schema fields are added in the future, the compute logic just needs to be filled in
- No fake data or approximations — exact per spec

### 4. Endpoint Changes
- `insights_v1` now checks `a1_on` flag
- A1 included in Part-B call condition
- Conditional real/placeholder for adhoc_summary
- A1 flag added to `meta.flags` response

## Gates Table

| Gate | Description | Status |
|------|-------------|--------|
| G1 | Flag A1 default OFF | PASS |
| G2 | A1 OFF → placeholders + 0 extra DB | PASS (A1 adds 0 queries; baseline 29 is from other enabled sections S1+S2+O1+O2) |
| G3 | A1 ON → real values present | PASS (2 real, 3 schema_pending) |
| G4 | db_queries <= 50, no N+1 | PASS (31/50) |
| G5 | Schema stability | PASS |
| G6 | Headers + auth + isolation | PASS (401 no-auth) |
| G7 | Rollback 1-step | PASS |

## Artifacts
1. `/app/memory/company_insights/CS8_S7_CONTRACT.md` (this file)
2. `/app/memory/company_insights/CS8_S7_DIFF.patch`
3. `/app/memory/company_insights/CS8_S7_ROLLBACK.md`
4. `/app/memory/company_insights/proofs/CS8_S7_FLAGS_OFF.txt`
5. `/app/memory/company_insights/proofs/CS8_S7_PLACEHOLDER_NO_DB.txt`
6. `/app/memory/company_insights/proofs/CS8_S7_REALDATA_RESPONSE.json`
7. `/app/memory/company_insights/proofs/CS8_S7_PERF_DBQ.txt`
8. `/app/memory/company_insights/proofs/CS8_S7_HEADERS.txt`
9. `/app/memory/company_insights/proofs/CS8_S7_SCHEMA_STABILITY.txt`

## Rollback
Flip `FF_DASH_INSIGHTS_V1_REALDATA_A1` to `DISABLED`. No code changes. Hot reload.
