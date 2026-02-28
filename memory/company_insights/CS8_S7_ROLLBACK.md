# CS8-S7 Rollback Plan

## 1-Step Rollback
Flip `FF_DASH_INSIGHTS_V1_REALDATA_A1` to `DISABLED` in `/app/backend/feature_flags.py`.

## Effect
- adhoc_summary section returns to placeholder (5 KPIs, all None, 0 extra DB queries)
- All other sections unaffected
- Total DB queries drop from ~31 to ~29
- No code changes needed, no deployment required (hot reload)

## Verified
- Rollback tested: G7 gate PASS
- DB queries: 31 (A1 ON) → 29 (A1 OFF)
- Prior sections remain stable after rollback
