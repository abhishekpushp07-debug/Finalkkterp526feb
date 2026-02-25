# NIGHTLY CI REPORT — 2026-02-25 22:49 IST
**Status: PASS** | Total: 62 | Passed: 62 | Failed: 0 | Duration: 24.5s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | PERF GUARD (COLLSCAN check) | PASS | - | 10 queries IXSCAN, ratio 1:1 |
| 2 | REPORT PARITY (R2 baseline) | PASS | - | 12 match, 0 mismatch |
| 3 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 4 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 5 | SMOKE /api/health | PASS | 0.163s | 200 in 0.163s |
| 6 | SMOKE /api/sites | PASS | 0.129s | 200 in 0.129s |
| 7 | SMOKE /api/dashboard/stats | PASS | 0.132s | 200 in 0.132s |
| 8 | SMOKE /api/simple-reports/catalog | PASS | 0.357s | 200 in 0.357s |
| 9 | SMOKE /api/detailed-reports/catalog | PASS | 0.156s | 200 in 0.156s |
| 10 | SMOKE /api/expense-reports/catalog | PASS | 0.134s | 200 in 0.134s |
| 11 | SMOKE /api/inventory-reports/catalog | PASS | 0.145s | 200 in 0.145s |
| 12 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.12s | 200 in 0.12s |
| 13 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.125s | 200 in 0.125s |
| 14 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.114s | 200 in 0.114s |
| 15 | SMOKE /api/p2-reports/catalog | PASS | 0.198s | 200 in 0.198s |
| 16 | SMOKE /api/reports/catalog | PASS | 0.184s | 200 in 0.184s |
| 17 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.152s | 200 in 0.152s |
| 18 | SMOKE /api/wp-reports/catalog | PASS | 0.238s | 200 in 0.238s |
| 19 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.176s | 200 in 0.176s |
| 20 | SMOKE /api/budget/categories | PASS | 0.124s | 200 in 0.124s |
| 21 | SMOKE /api/admin/backups | PASS | 0.141s | 200 in 0.141s |
| 22 | REGR detailed-analysis-default | PASS | 0.148s | 200 in 0.148s |
| 23 | REGR detailed-analysis-no-office | PASS | 0.185s | 200 in 0.185s |
| 24 | REGR detailed-analysis-supplier | PASS | 0.186s | 200 in 0.186s |
| 25 | REGR detailed-analysis-q1 | PASS | 0.275s | 200 in 0.275s |
| 26 | REGR money-snapshot | PASS | 0.19s | 200 in 0.19s |
| 27 | REGR net-profit-debug | PASS | 0.133s | 200 in 0.133s |
| 28 | REGR supplier-due-all | PASS | 0.287s | 200 in 0.287s |
| 29 | REGR supplier-due-checked | PASS | 0.25s | 200 in 0.25s |
| 30 | REGR payments-summary | PASS | 0.115s | 200 in 0.115s |
| 31 | REGR cashflow | PASS | 0.184s | 200 in 0.184s |
| 32 | REGR fin-summary-fy | PASS | 0.148s | 200 in 0.148s |
| 33 | REGR fin-summary-month | PASS | 0.138s | 200 in 0.138s |
| 34 | REGR profitability-fy | PASS | 0.136s | 200 in 0.136s |
| 35 | REGR stock-summary | PASS | 0.17s | 200 in 0.17s |
| 36 | REGR expense-summary | PASS | 0.273s | 200 in 0.273s |
| 37 | REGR expense-by-site | PASS | 0.149s | 200 in 0.149s |
| 38 | REGR inv-valuation | PASS | 0.164s | 200 in 0.164s |
| 39 | REGR inv-movement | PASS | 0.184s | 200 in 0.184s |
| 40 | REGR fd-summary | PASS | 0.109s | 200 in 0.109s |
| 41 | REGR wallet-balances | PASS | 0.137s | 200 in 0.137s |
| 42 | REGR st-summary | PASS | 0.216s | 200 in 0.216s |
| 43 | REGR p2-summary | PASS | 0.107s | 200 in 0.107s |
| 44 | REGR detailed-bills | PASS | 0.186s | 200 in 0.186s |
| 45 | REGR detailed-payments | PASS | 0.21s | 200 in 0.21s |
| 46 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.196s | Version 2.0.0, diff=0.0 |
| 47 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 48 | BUDGET categories GET | PASS | 0.216s | 200 in 0.216s |
| 49 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 50 | BUDGET monthly GET | PASS | 0.228s | 200 in 0.228s |
| 51 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 52 | PERF bills?page=1&limit=25 | PASS | 0.267s | 0.267s (base: 0.219s, delta: +21.9%) |
| 53 | PERF fd-summary | PASS | 0.243s | 0.243s (base: 0.155s, delta: +56.8%) |
| 54 | PERF summary | PASS | 0.201s | 0.201s (base: 0.167s, delta: +20.4%) |
| 55 | PERF valuation | PASS | 0.175s | 0.175s (base: 0.205s, delta: -14.6%) |
| 56 | PERF detailed-analysis | PASS | 0.174s | 0.174s (base: 0.165s, delta: +5.5%) |
| 57 | PERF money-snapshot | PASS | 0.155s | 0.155s (base: 0.134s, delta: +15.7%) |
| 58 | PERF net-profit?debug=1 | PASS | 0.145s | 0.145s (base: 0.115s, delta: +26.1%) |
| 59 | PERF summary | PASS | 0.141s | 0.141s (base: 0.164s, delta: -14.0%) |
| 60 | PERF due-summary | PASS | 0.137s | 0.137s (base: 0.138s, delta: -0.7%) |
| 61 | PERF summary?period=fy | PASS | 0.123s | 0.123s (base: 0.124s, delta: -0.8%) |
| 62 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/detailed-reports/bills?page=1&limit=25 | 0.267s | 0.219s | +21.9% |
| /api/fd-bg-reports/fd-summary | 0.243s | 0.155s | +56.8% |
| /api/site-transfer-reports/summary | 0.201s | 0.167s | +20.4% |
| /api/inventory-reports/valuation | 0.175s | 0.205s | -14.6% |
| /api/simple-reports/company/detailed-analysis | 0.174s | 0.165s | +5.5% |
| /api/simple-reports/sites/money-snapshot | 0.155s | 0.134s | +15.7% |
| /api/simple-reports/company/net-profit?debug=1 | 0.145s | 0.115s | +26.1% |
| /api/expense-reports/summary | 0.141s | 0.164s | -14.0% |
| /api/simple-reports/suppliers/due-summary | 0.137s | 0.138s | -0.7% |
| /api/reports/financial/summary?period=fy | 0.123s | 0.124s | -0.8% |

## Gate: `canonical_integrity_gate.py` — Included in results above
