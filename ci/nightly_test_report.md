# NIGHTLY CI REPORT — 2026-02-26 00:40 IST
**Status: PASS** | Total: 62 | Passed: 62 | Failed: 0 | Duration: 18.5s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | PERF GUARD (COLLSCAN check) | PASS | - | 10 queries IXSCAN, ratio 1:1 |
| 2 | REPORT PARITY (R2 baseline) | PASS | - | 12 match, 0 mismatch |
| 3 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 4 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 5 | SMOKE /api/health | PASS | 0.194s | 200 in 0.194s |
| 6 | SMOKE /api/sites | PASS | 0.181s | 200 in 0.181s |
| 7 | SMOKE /api/dashboard/stats | PASS | 0.145s | 200 in 0.145s |
| 8 | SMOKE /api/simple-reports/catalog | PASS | 0.213s | 200 in 0.213s |
| 9 | SMOKE /api/detailed-reports/catalog | PASS | 0.17s | 200 in 0.17s |
| 10 | SMOKE /api/expense-reports/catalog | PASS | 0.113s | 200 in 0.113s |
| 11 | SMOKE /api/inventory-reports/catalog | PASS | 0.115s | 200 in 0.115s |
| 12 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.153s | 200 in 0.153s |
| 13 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.11s | 200 in 0.11s |
| 14 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.127s | 200 in 0.127s |
| 15 | SMOKE /api/p2-reports/catalog | PASS | 0.113s | 200 in 0.113s |
| 16 | SMOKE /api/reports/catalog | PASS | 0.111s | 200 in 0.111s |
| 17 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.12s | 200 in 0.12s |
| 18 | SMOKE /api/wp-reports/catalog | PASS | 0.128s | 200 in 0.128s |
| 19 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.176s | 200 in 0.176s |
| 20 | SMOKE /api/budget/categories | PASS | 0.133s | 200 in 0.133s |
| 21 | SMOKE /api/admin/backups | PASS | 0.15s | 200 in 0.15s |
| 22 | REGR detailed-analysis-default | PASS | 0.186s | 200 in 0.186s |
| 23 | REGR detailed-analysis-no-office | PASS | 0.174s | 200 in 0.174s |
| 24 | REGR detailed-analysis-supplier | PASS | 0.152s | 200 in 0.152s |
| 25 | REGR detailed-analysis-q1 | PASS | 0.153s | 200 in 0.153s |
| 26 | REGR money-snapshot | PASS | 0.181s | 200 in 0.181s |
| 27 | REGR net-profit-debug | PASS | 0.127s | 200 in 0.127s |
| 28 | REGR supplier-due-all | PASS | 0.149s | 200 in 0.149s |
| 29 | REGR supplier-due-checked | PASS | 0.112s | 200 in 0.112s |
| 30 | REGR payments-summary | PASS | 0.157s | 200 in 0.157s |
| 31 | REGR cashflow | PASS | 0.12s | 200 in 0.12s |
| 32 | REGR fin-summary-fy | PASS | 0.126s | 200 in 0.126s |
| 33 | REGR fin-summary-month | PASS | 0.156s | 200 in 0.156s |
| 34 | REGR profitability-fy | PASS | 0.145s | 200 in 0.145s |
| 35 | REGR stock-summary | PASS | 0.117s | 200 in 0.117s |
| 36 | REGR expense-summary | PASS | 0.16s | 200 in 0.16s |
| 37 | REGR expense-by-site | PASS | 0.14s | 200 in 0.14s |
| 38 | REGR inv-valuation | PASS | 0.175s | 200 in 0.175s |
| 39 | REGR inv-movement | PASS | 0.195s | 200 in 0.195s |
| 40 | REGR fd-summary | PASS | 0.163s | 200 in 0.163s |
| 41 | REGR wallet-balances | PASS | 0.172s | 200 in 0.172s |
| 42 | REGR st-summary | PASS | 0.138s | 200 in 0.138s |
| 43 | REGR p2-summary | PASS | 0.125s | 200 in 0.125s |
| 44 | REGR detailed-bills | PASS | 0.119s | 200 in 0.119s |
| 45 | REGR detailed-payments | PASS | 0.128s | 200 in 0.128s |
| 46 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.12s | Version 2.0.0, diff=0.0 |
| 47 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 48 | BUDGET categories GET | PASS | 0.245s | 200 in 0.245s |
| 49 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 50 | BUDGET monthly GET | PASS | 0.171s | 200 in 0.171s |
| 51 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 52 | PERF summary | PASS | 0.162s | 0.162s (base: 0.167s, delta: -3.0%) |
| 53 | PERF detailed-analysis | PASS | 0.16s | 0.16s (base: 0.165s, delta: -3.0%) |
| 54 | PERF fd-summary | PASS | 0.148s | 0.148s (base: 0.155s, delta: -4.5%) |
| 55 | PERF summary?period=fy | PASS | 0.147s | 0.147s (base: 0.124s, delta: +18.5%) |
| 56 | PERF summary | PASS | 0.135s | 0.135s (base: 0.164s, delta: -17.7%) |
| 57 | PERF money-snapshot | PASS | 0.134s | 0.134s (base: 0.134s, delta: +0.0%) |
| 58 | PERF bills?page=1&limit=25 | PASS | 0.134s | 0.134s (base: 0.219s, delta: -38.8%) |
| 59 | PERF net-profit?debug=1 | PASS | 0.122s | 0.122s (base: 0.115s, delta: +6.1%) |
| 60 | PERF valuation | PASS | 0.122s | 0.122s (base: 0.205s, delta: -40.5%) |
| 61 | PERF due-summary | PASS | 0.12s | 0.12s (base: 0.138s, delta: -13.0%) |
| 62 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/site-transfer-reports/summary | 0.162s | 0.167s | -3.0% |
| /api/simple-reports/company/detailed-analysis | 0.16s | 0.165s | -3.0% |
| /api/fd-bg-reports/fd-summary | 0.148s | 0.155s | -4.5% |
| /api/reports/financial/summary?period=fy | 0.147s | 0.124s | +18.5% |
| /api/expense-reports/summary | 0.135s | 0.164s | -17.7% |
| /api/simple-reports/sites/money-snapshot | 0.134s | 0.134s | +0.0% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.134s | 0.219s | -38.8% |
| /api/simple-reports/company/net-profit?debug=1 | 0.122s | 0.115s | +6.1% |
| /api/inventory-reports/valuation | 0.122s | 0.205s | -40.5% |
| /api/simple-reports/suppliers/due-summary | 0.12s | 0.138s | -13.0% |

## Gate: `canonical_integrity_gate.py` — Included in results above
