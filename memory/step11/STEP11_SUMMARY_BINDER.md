# STEP11 — Summary Binder (D1–D7 Proofs)

## D1: What Changed (Files + Summary)

| File | Change | Lines |
|------|--------|-------|
| backend/routers/dashboard_widgets.py | REWRITTEN — extracted canonical compute_partb_site_table(), added summary_v1, refactored widget1 to call canonical | ~310 |
| backend/feature_flags.py | ADD FF_DASH_SUMMARY_V1 (default DISABLED) | +1 |
| backend/routers/reports_simple.py | ADD drilldown field enum validation (strict reject) | +9 |

## D2: Parity Proof (Old Part-B vs summary_v1)

### 30/30 fields match across all 3 sites

| Site | Field | OLD | NEW | Match |
|------|-------|-----|-----|-------|
| SITE_A1 (Civil) | total_bill_value | 73404.0 | 73404.0 | Y |
| SITE_A1 (Civil) | non_supplier_cost | 0.0 | 0.0 | Y |
| SITE_A1 (Civil) | other_cost | 46287.5 | 46287.5 | Y |
| SITE_A1 (Civil) | transfer_net_effect | 6000.0 | 6000.0 | Y |
| SITE_A1 (Civil) | total_cost | 46287.5 | 46287.5 | Y |
| SITE_A1 (Civil) | total_expense | 119691.5 | 119691.5 | Y |
| SITE_A1 (Civil) | gross_received | 0.0 | 0.0 | Y |
| SITE_A1 (Civil) | cheque_received | 0.0 | 0.0 | Y |
| SITE_A1 (Civil) | income_from_source | 0.0 | 0.0 | Y |
| SITE_A1 (Civil) | status_value | -113691.5 | -113691.5 | Y |
| SITE_A2 (Finishing) | total_bill_value | 15080.0 | 15080.0 | Y |
| SITE_A2 (Finishing) | non_supplier_cost | 0.0 | 0.0 | Y |
| SITE_A2 (Finishing) | other_cost | 30875.0 | 30875.0 | Y |
| SITE_A2 (Finishing) | transfer_net_effect | -6000.0 | -6000.0 | Y |
| SITE_A2 (Finishing) | total_cost | 30875.0 | 30875.0 | Y |
| SITE_A2 (Finishing) | total_expense | 45955.0 | 45955.0 | Y |
| SITE_A2 (Finishing) | gross_received | 0.0 | 0.0 | Y |
| SITE_A2 (Finishing) | cheque_received | 0.0 | 0.0 | Y |
| SITE_A2 (Finishing) | income_from_source | 0.0 | 0.0 | Y |
| SITE_A2 (Finishing) | status_value | -51955.0 | -51955.0 | Y |
| OFFICE | total_bill_value | 0.0 | 0.0 | Y |
| OFFICE | non_supplier_cost | 0.0 | 0.0 | Y |
| OFFICE | other_cost | 0.0 | 0.0 | Y |
| OFFICE | transfer_net_effect | 0.0 | 0.0 | Y |
| OFFICE | total_cost | 0.0 | 0.0 | Y |
| OFFICE | total_expense | 0.0 | 0.0 | Y |
| OFFICE | gross_received | 0.0 | 0.0 | Y |
| OFFICE | cheque_received | 0.0 | 0.0 | Y |
| OFFICE | income_from_source | 0.0 | 0.0 | Y |
| OFFICE | status_value | 0.0 | 0.0 | Y |

Edge cases covered:
- SITE_A1: transfer_net = +6000 (positive), other_cost = 46287.5 (> 0)
- SITE_A2: transfer_net = -6000 (negative), other_cost = 30875.0 (> 0)
- OFFICE: all zeros

## D3: Performance

10 consecutive runs (summary_v1):
| Run | time_ms | db_queries |
|-----|---------|------------|
| 1 | 6.6 | 12 |
| 2 | 6.5 | 12 |
| 3 | 6.7 | 12 |
| 4 | 6.4 | 12 |
| 5 | 6.6 | 12 |
| 6 | 9.2 | 12 |
| 7 | 6.8 | 12 |
| 8 | 8.3 | 12 |
| 9 | 6.9 | 12 |
| 10 | 6.5 | 12 |

p50: 6.65ms | p95: 9.2ms | p95 < 50ms: YES
DB queries: 12 fixed (no N+1)

## D4: Security

| Test | Result |
|------|--------|
| Unauth (no token) | 401 "Not authenticated" |
| Invalid site_id (FAKE) | 0.0 totals, 0 sites, no data leak |
| Cross-tenant (company 5524 token) | Returns only company 5524 data |
| Invalid drilldown field | Rejected with allowed list |

## D5: Drilldown Enum

Invalid field → rejected:
```json
{"error": "Invalid drilldown field: 'HACKED_FIELD'. Allowed: ['bg_amount', ...]", "rows": [], "count": 0}
```

Valid field → works:
```
field=bill_value | count=4 | total=88484.0
```

## D6: Rollback

| Endpoint | Flag | Default | Rollback |
|----------|------|---------|----------|
| summary_v1 | FF_DASH_SUMMARY_V1 | DISABLED | Set DISABLED |
| widget1_v2 | FF_DASH_WIDGET1_V2 | DISABLED | Set DISABLED |

Flag OFF → returns {"error": "... is DISABLED"} immediately (no DB queries).
Old endpoints completely untouched and working.

## D7: Acceptance Gates

| Gate | Status |
|------|--------|
| G1 Parity (30/30 fields) | PASS |
| G2 No Breaking Changes (old endpoint 200) | PASS |
| G3 Feature Flags (default OFF, rollback works) | PASS |
| G4 Tenant Isolation (company_id from auth) | PASS |
| G5 No N+1 (12 fixed queries) | PASS |
| G6 Performance p95 <50ms (9.2ms) | PASS |
| G7 Response Shape (contract match) | PASS |
| G8 Drilldown Enum (strict reject) | PASS |
| G9 Type Stability (0.0 not None) | PASS |
| G10 Single Source of Truth (canonical function) | PASS |

RESULT: ALL GATES PASS
