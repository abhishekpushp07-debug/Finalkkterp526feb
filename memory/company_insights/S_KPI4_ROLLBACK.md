# S-KPI4 Rollback Plan

## Rollback: 1-step
Set `FF_DASH_INSIGHTS_V1_SCHEMA_KPIS_V1` to `DISABLED` in `backend/feature_flags.py`.

## Effect
- 4 KPIs (#31, #34, #35, #37) revert to `null` with `schema_pending` source
- 0 extra DB queries when flag is OFF
- All other KPIs unaffected
- No data migration needed (fields remain in DB, just not queried)

## Verified
Rollback tested as G7: flag OFF -> 4 KPIs null, schema_pending source confirmed.
