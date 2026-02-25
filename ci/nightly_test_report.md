# NIGHTLY CI REPORT — 2026-02-26 01:34 IST
**Status: PASS** | Total: 62 | Passed: 62 | Failed: 0 | Duration: 18.5s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | PERF GUARD (COLLSCAN check) | PASS | - | 10 queries IXSCAN, ratio 1:1 |
| 2 | REPORT PARITY (R2 baseline) | PASS | - | 12 match, 0 mismatch |
| 3 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 4 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 5 | SMOKE /api/health | PASS | 0.167s | 200 in 0.167s |
| 6 | SMOKE /api/sites | PASS | 0.143s | 200 in 0.143s |
| 7 | SMOKE /api/dashboard/stats | PASS | 0.144s | 200 in 0.144s |
| 8 | SMOKE /api/simple-reports/catalog | PASS | 0.142s | 200 in 0.142s |
| 9 | SMOKE /api/detailed-reports/catalog | PASS | 0.109s | 200 in 0.109s |
| 10 | SMOKE /api/expense-reports/catalog | PASS | 0.121s | 200 in 0.121s |
| 11 | SMOKE /api/inventory-reports/catalog | PASS | 0.128s | 200 in 0.128s |
| 12 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.126s | 200 in 0.126s |
| 13 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.128s | 200 in 0.128s |
| 14 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.184s | 200 in 0.184s |
| 15 | SMOKE /api/p2-reports/catalog | PASS | 0.236s | 200 in 0.236s |
| 16 | SMOKE /api/reports/catalog | PASS | 0.125s | 200 in 0.125s |
| 17 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.168s | 200 in 0.168s |
| 18 | SMOKE /api/wp-reports/catalog | PASS | 0.114s | 200 in 0.114s |
| 19 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.206s | 200 in 0.206s |
| 20 | SMOKE /api/budget/categories | PASS | 0.134s | 200 in 0.134s |
| 21 | SMOKE /api/admin/backups | PASS | 0.165s | 200 in 0.165s |
| 22 | REGR detailed-analysis-default | PASS | 0.142s | 200 in 0.142s |
| 23 | REGR detailed-analysis-no-office | PASS | 0.137s | 200 in 0.137s |
| 24 | REGR detailed-analysis-supplier | PASS | 0.229s | 200 in 0.229s |
| 25 | REGR detailed-analysis-q1 | PASS | 0.127s | 200 in 0.127s |
| 26 | REGR money-snapshot | PASS | 0.125s | 200 in 0.125s |
| 27 | REGR net-profit-debug | PASS | 0.128s | 200 in 0.128s |
| 28 | REGR supplier-due-all | PASS | 0.133s | 200 in 0.133s |
| 29 | REGR supplier-due-checked | PASS | 0.142s | 200 in 0.142s |
| 30 | REGR payments-summary | PASS | 0.125s | 200 in 0.125s |
| 31 | REGR cashflow | PASS | 0.13s | 200 in 0.13s |
| 32 | REGR fin-summary-fy | PASS | 0.119s | 200 in 0.119s |
| 33 | REGR fin-summary-month | PASS | 0.145s | 200 in 0.145s |
| 34 | REGR profitability-fy | PASS | 0.123s | 200 in 0.123s |
| 35 | REGR stock-summary | PASS | 0.133s | 200 in 0.133s |
| 36 | REGR expense-summary | PASS | 0.183s | 200 in 0.183s |
| 37 | REGR expense-by-site | PASS | 0.17s | 200 in 0.17s |
| 38 | REGR inv-valuation | PASS | 0.114s | 200 in 0.114s |
| 39 | REGR inv-movement | PASS | 0.113s | 200 in 0.113s |
| 40 | REGR fd-summary | PASS | 0.144s | 200 in 0.144s |
| 41 | REGR wallet-balances | PASS | 0.134s | 200 in 0.134s |
| 42 | REGR st-summary | PASS | 0.144s | 200 in 0.144s |
| 43 | REGR p2-summary | PASS | 0.108s | 200 in 0.108s |
| 44 | REGR detailed-bills | PASS | 0.118s | 200 in 0.118s |
| 45 | REGR detailed-payments | PASS | 0.72s | 200 in 0.72s |
| 46 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.148s | Version 2.0.0, diff=0.0 |
| 47 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 48 | BUDGET categories GET | PASS | 0.137s | 200 in 0.137s |
| 49 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 50 | BUDGET monthly GET | PASS | 0.145s | 200 in 0.145s |
| 51 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 52 | PERF due-summary | PASS | 0.164s | 0.164s (base: 0.138s, delta: +18.8%) |
| 53 | PERF fd-summary | PASS | 0.163s | 0.163s (base: 0.155s, delta: +5.2%) |
| 54 | PERF summary?period=fy | PASS | 0.147s | 0.147s (base: 0.124s, delta: +18.5%) |
| 55 | PERF summary | PASS | 0.14s | 0.14s (base: 0.167s, delta: -16.2%) |
| 56 | PERF net-profit?debug=1 | PASS | 0.137s | 0.137s (base: 0.115s, delta: +19.1%) |
| 57 | PERF detailed-analysis | PASS | 0.136s | 0.136s (base: 0.165s, delta: -17.6%) |
| 58 | PERF money-snapshot | PASS | 0.133s | 0.133s (base: 0.134s, delta: -0.7%) |
| 59 | PERF valuation | PASS | 0.129s | 0.129s (base: 0.205s, delta: -37.1%) |
| 60 | PERF summary | PASS | 0.119s | 0.119s (base: 0.164s, delta: -27.4%) |
| 61 | PERF bills?page=1&limit=25 | PASS | 0.115s | 0.115s (base: 0.219s, delta: -47.5%) |
| 62 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/simple-reports/suppliers/due-summary | 0.164s | 0.138s | +18.8% |
| /api/fd-bg-reports/fd-summary | 0.163s | 0.155s | +5.2% |
| /api/reports/financial/summary?period=fy | 0.147s | 0.124s | +18.5% |
| /api/site-transfer-reports/summary | 0.14s | 0.167s | -16.2% |
| /api/simple-reports/company/net-profit?debug=1 | 0.137s | 0.115s | +19.1% |
| /api/simple-reports/company/detailed-analysis | 0.136s | 0.165s | -17.6% |
| /api/simple-reports/sites/money-snapshot | 0.133s | 0.134s | -0.7% |
| /api/inventory-reports/valuation | 0.129s | 0.205s | -37.1% |
| /api/expense-reports/summary | 0.119s | 0.164s | -27.4% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.115s | 0.219s | -47.5% |

## Gate: `canonical_integrity_gate.py` — Included in results above
