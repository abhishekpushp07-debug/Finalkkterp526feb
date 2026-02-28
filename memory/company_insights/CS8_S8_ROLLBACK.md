# CS8-S8 Rollback Plan

## 1-Step Rollback
Flip `FF_DASH_INSIGHTS_V1_REALDATA_A2` to `DISABLED` in `/app/backend/feature_flags.py`.

## Effect
- adhoc_kpis section returns to placeholder (6 KPIs, all None, 0 extra DB queries)
- All other sections unaffected (including adhoc_summary from CS8-S7)
- Total DB queries drop from ~34 to ~31
- No code changes needed, no deployment required (hot reload)

## Verified
- Rollback tested: G7 gate PASS
- DB queries: 34 (A2 ON) → 31 (A2 OFF)
- Prior sections remain stable after rollback
