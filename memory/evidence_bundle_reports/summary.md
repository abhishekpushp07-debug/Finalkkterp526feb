# P1-A EVIDENCE BUNDLE — SUMMARY
# Date: 2026-02-22

## Test Results: 31/31 PASS (0 FAIL)

## Filter Effect Comparisons (Proven Different Results)

### Test A: include_office filter
- include_office=true → site_count=2
- include_office=false → site_count=1
- **PROVEN: Filter correctly excludes office site**

### Test B: period filter (comprehensive reports)
- period=fy → date range: 2025-04-01 to 2026-02-24
- period=month → date range: 2026-02-01 to 2026-02-24
- **PROVEN: Period filter correctly maps to different date ranges**

### Test C: Canonical Net Profit Debug
- canonical_version: 2.0.0
- reconciliation.diff: 0.0
- canonical_used: profit_engine=True
- **PROVEN: Canonical logic intact, reconciliation passes**

## Catalogs Verified (All 200 OK)
- /api/simple-reports/catalog → 200
- /api/detailed-reports/catalog → 200
- /api/expense-reports/catalog → 200
- /api/inventory-reports/catalog → 200
- /api/fd-bg-reports/catalog → 200
- /api/roznamcha-reports/catalog → 200
- /api/site-transfer-reports/catalog → 200
- /api/p2-reports/catalog → 200
- /api/salary-v2/ctc-reports/catalog → 200
- /api/wp-reports/catalog → 200
- /api/reports/catalog → 200

## Full test results: /app/memory/evidence_bundle_reports/test_results.json
