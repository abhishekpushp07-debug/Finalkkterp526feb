# CS8-S6 Rollback Plan

## 1-Step Rollback
Flip `FF_DASH_INSIGHTS_V1_REALDATA_O2` to `DISABLED` in `/app/backend/feature_flags.py`.

## Effect
- operational_kpis section returns to placeholder (9 KPIs, all None, 0 extra DB queries)
- All other sections (financial_summary, financial_kpis, operational_summary) unaffected
- Total DB queries drop from ~29 to ~22
- No code changes needed, no deployment required (hot reload)

## Verified
- Rollback tested: G7 gate PASS
- DB queries: 29 (O2 ON) → 22 (O2 OFF)
- Prior sections remain stable after rollback
