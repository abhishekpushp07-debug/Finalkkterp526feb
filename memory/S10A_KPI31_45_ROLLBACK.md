# S10A-KPI31-45 Rollback Plan
# Date: 2026-02-28

## 1-Step Rollback
Set `FF_REPORT_SECTIONS_V1` to `DISABLED` in `/app/backend/feature_flags.py`.

## Effect
- All 4 section builders revert to legacy behavior
- Response shapes revert to old keys (months/billed/paid vs rows/month_billed/month_paid)
- P0 locks (site_transfer_bill exclusion, party_type semantics, converted challan exclusion) are bypassed
- 0 extra DB queries from party_type handling

## Files Changed
| File | Rollback Action |
|---|---|
| `backend/feature_flags.py` | Flip flag to DISABLED (single line) |
| `backend/routers/company_report_v1.py` | No action needed — legacy builders preserved as *_legacy() functions |

## Files NOT Changed
- server.py — ZERO
- Frontend — ZERO
- Dependencies — ZERO
- Database — ZERO
