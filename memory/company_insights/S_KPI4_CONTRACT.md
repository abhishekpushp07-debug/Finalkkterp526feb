# S-KPI4 Contract — Insights v1: Enable 4 Schema KPIs (null -> real)

## Scope
Enable 4 previously schema-pending KPIs in the Company Insights module using newly populated DB fields from S-KPI2/S-KPI3.

## Target KPIs
| # | kpi_key | Section | Format | Source |
|---|---------|---------|--------|--------|
| 31 | retention_money | adhoc_summary | money | bills.retention_amount |
| 34 | security_deposit | adhoc_summary | money | parties.security_deposit_amount |
| 35 | overdue_bills_count | adhoc_summary | count | bills.due_date + outstanding |
| 37 | overdue_amount | adhoc_kpis | money | shared $facet with #35 |

## Changes
| File | Change |
|------|--------|
| `backend/feature_flags.py` | New flag: `FF_DASH_INSIGHTS_V1_SCHEMA_KPIS_V1` (default OFF) |
| `backend/routers/company_insights.py` | Updated `_build_adhoc_summary` (3 new queries), `_build_adhoc_kpis` (shared data), catalog entries (#31,#34,#35,#37), meta flags |

## Canonical Definitions (locked)
| KPI | Formula | Queries |
|-----|---------|---------|
| retention_money | `round(SUM(bills.retention_amount), 2)` WHERE bill_type != site_transfer_bill AND bill_date in [from,to] | 1 |
| security_deposit | `round(SUM(parties.security_deposit_amount), 2)` WHERE company_id match. site_id ignored (parties not site-scoped) | 1 |
| overdue_bills_count | COUNT bills WHERE due_date < as_of AND outstanding > 0 AND bill_type != site_transfer_bill | 1 ($facet) |
| overdue_amount | SUM outstanding for overdue bills (shared $facet with #35) | 0 (shared) |

## Performance
- New queries added: 3 (retention=1, security=1, overdue_facet=1)
- Total db_queries with all sections ON: 37 (under 50 budget)
- Uses $facet for #35+#37 combined (count + sum in 1 query)
- No per-bill loops; pure aggregation pipelines

## Flag Behavior
| Flag State | Behavior |
|-----------|----------|
| OFF (default) | 4 KPIs return null with "schema_pending" source |
| ON | 4 KPIs compute real values using backfilled fields |

## Acceptance Gates
| Gate | Result |
|------|--------|
| G1 | PASS -- Flag FF_DASH_INSIGHTS_V1_SCHEMA_KPIS_V1 exists, default OFF |
| G2 | PASS -- Flag OFF: 4 KPIs return null, source=schema_pending |
| G3 | PASS -- Flag ON: retention=250.0, security=15000.0, overdue_count=5, overdue_amt=88484 |
| G4 | PASS -- Overdue logic verified: 5 bills with due_date < 2026-02-28 and outstanding > 0 |
| G5 | PASS -- db_queries=37 with all sections enabled (under 50 budget) |
| G6 | PASS -- All 37 non-target KPIs unchanged (only 4 target KPIs changed) |
| G7 | PASS -- Rollback: flip flag OFF, 4 KPIs revert to null |

## Proof Artifacts
All stored in `/app/memory/company_insights/proofs/`:
1. `S_KPI4_FLAGS_OFF.txt`
2. `S_KPI4_OFF_NULL_PROOF.json`
3. `S_KPI4_ON_REAL_PROOF.json`
4. `S_KPI4_OVERDUE_SAMPLES.txt`
5. `S_KPI4_DBQ_PERF.txt`
6. `S_KPI4_SCHEMA_STABILITY.txt`
