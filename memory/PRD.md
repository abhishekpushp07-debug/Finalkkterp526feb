# Site Pe ERP — Product Requirements Document

## Original Problem Statement
Build an "Instagram-grade" performance ERP application. Multi-stage optimization plan with customer-ready gates.

## Architecture
- **Frontend:** React + Shadcn UI + Tailwind CSS (port 3000)
- **Backend:** FastAPI + Motor (async MongoDB) (port 8001)
- **Database:** MongoDB (test_database)
- **Services:** erp-api (port 8001) + app-api (port 8002), isolated pools

## What's Been Implemented

### Stage 0–7: Performance, Isolation, Polish ALL DONE
### STEP 8: DB Perf + Scalability COMPLETE (G1-G4 PASS)
### STEP 9: Post-Deploy Speed + Stability COMPLETE (G1-G5 PASS)
### STEP 9+ (9A-9F): World-Best Stability COMPLETE (G1-G10 PASS)
### STEP 9G-9N: DB Foundations for Reports COMPLETE (G1-G8 PASS)

### STEP 10A: Company Report v1 Backend COMPLETE (2026-02-27)
- **Contract:** `/api/report/company/v1/{summary|section/{id}|export}`
- **Summary:** Canonical totals + 7 section list, snapshot-first logic
- **Sections:** Progressive (cost_breakup, party_summary, site_comparison, monthly_trend, outstanding, expense_analysis, stock_overview)
- **Export:** Async job via 9K foundation, dedup within 5min TTL
- **Snapshot-first:** 80% latency reduction when snapshot_v1=ENABLED (3.5ms → 0.7ms)
- **Parity:** Identical filters_hash + totals on erp-api and app-api
- **Security:** private + Vary headers on all report endpoints
- **Stage-6:** erp-api 29/29 PASS, app-api 29/29 PASS

### Test Gates
| Gate | Status |
|------|--------|
| T1 Correctness parity (Golden dataset) | PASS |
| T2 Cross-service parity (erp-api vs app-api) | PASS |
| T3 Snapshot proof (snapshot_used=true, speedup) | PASS |
| T4 Job proof (export + dedup) | PASS |
| T5 Security (private + Vary headers) | PASS |
| T6 Stage-6 regression (29/29 both services) | PASS |

### Dashboard Widgets — Widget-1 Site Summary v2 COMPLETE (2026-02-27)
- **Endpoint:** `GET /api/dashboard/company-report/widget1_site_summary_v2`
- **Feature Flag:** `FF_DASH_WIDGET1_V2` (default DISABLED)
- **Parity:** Exact match with old Part-B (all fields, all sites, all filters)
- **Performance:** ~5-9ms (vs old 90-150ms), 12 fixed DB queries (no N+1)
- **Filters:** site_id, from_date, to_date, party_type
- **Proofs:** `/app/memory/WIDGET1_SITE_SUMMARY_V2_CONTRACT.md`, `/app/memory/WIDGET1_SITE_SUMMARY_V2_PROOFS.md`

## Prioritized Backlog
### P5 — Growth
- [ ] Dashboard Widget-2/3/4 (waiting for user instructions)
- [ ] STEP 11: Company Report world-best performance
- [ ] CEO Performance Dashboard
- [ ] Verification Leaderboard (backlog)
- [ ] Fix Dashboard KPI `total_amount` → `grand_total` inconsistency (pending user decision)
- [ ] Delete unused `company_report_v1.py` (pending user decision)

### Known Issues
- lucide-react + react-window crash: "Safe Mode" workaround in place
- Dashboard KPI (`kpi.py`) uses `total_amount` instead of `grand_total` for bills — inconsistent with reports
