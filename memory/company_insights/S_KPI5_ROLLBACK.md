# S-KPI5 Rollback Plan

## Stage Type
Verification-only. No code or formula changes were made in S-KPI5.

## Rollback
Not applicable — this stage only ran tests and generated proofs.
If schema KPIs need to be disabled, set `FF_DASH_INSIGHTS_V1_SCHEMA_KPIS_V1` to `DISABLED`.
All flags are already `DISABLED` at end of this stage.

## Current Flag State (post-regression)
All 10 insight-related flags: DISABLED
- FF_DASH_INSIGHTS_V1
- FF_DASH_INSIGHTS_REGISTRY_V1
- FF_DASH_INSIGHTS_V1_REALDATA_S1 through A2
- FF_KPI_SCHEMA_BACKFILL_V1
- FF_DASH_INSIGHTS_V1_SCHEMA_KPIS_V1
