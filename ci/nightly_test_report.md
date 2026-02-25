# NIGHTLY CI REPORT — 2026-02-25 19:55 IST
**Status: PASS** | Total: 61 | Passed: 61 | Failed: 0 | Duration: 14.8s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | PERF GUARD (COLLSCAN check) | PASS | - | 10 queries IXSCAN, ratio 1:1 |
| 2 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 3 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 4 | SMOKE /api/health | PASS | 0.103s | 200 in 0.103s |
| 5 | SMOKE /api/sites | PASS | 0.173s | 200 in 0.173s |
| 6 | SMOKE /api/dashboard/stats | PASS | 0.165s | 200 in 0.165s |
| 7 | SMOKE /api/simple-reports/catalog | PASS | 0.111s | 200 in 0.111s |
| 8 | SMOKE /api/detailed-reports/catalog | PASS | 0.154s | 200 in 0.154s |
| 9 | SMOKE /api/expense-reports/catalog | PASS | 0.563s | 200 in 0.563s |
| 10 | SMOKE /api/inventory-reports/catalog | PASS | 0.121s | 200 in 0.121s |
| 11 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.111s | 200 in 0.111s |
| 12 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.125s | 200 in 0.125s |
| 13 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.129s | 200 in 0.129s |
| 14 | SMOKE /api/p2-reports/catalog | PASS | 0.124s | 200 in 0.124s |
| 15 | SMOKE /api/reports/catalog | PASS | 0.116s | 200 in 0.116s |
| 16 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.126s | 200 in 0.126s |
| 17 | SMOKE /api/wp-reports/catalog | PASS | 0.144s | 200 in 0.144s |
| 18 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.139s | 200 in 0.139s |
| 19 | SMOKE /api/budget/categories | PASS | 0.124s | 200 in 0.124s |
| 20 | SMOKE /api/admin/backups | PASS | 0.115s | 200 in 0.115s |
| 21 | REGR detailed-analysis-default | PASS | 0.137s | 200 in 0.137s |
| 22 | REGR detailed-analysis-no-office | PASS | 0.149s | 200 in 0.149s |
| 23 | REGR detailed-analysis-supplier | PASS | 0.145s | 200 in 0.145s |
| 24 | REGR detailed-analysis-q1 | PASS | 0.151s | 200 in 0.151s |
| 25 | REGR money-snapshot | PASS | 0.14s | 200 in 0.14s |
| 26 | REGR net-profit-debug | PASS | 0.121s | 200 in 0.121s |
| 27 | REGR supplier-due-all | PASS | 0.115s | 200 in 0.115s |
| 28 | REGR supplier-due-checked | PASS | 0.145s | 200 in 0.145s |
| 29 | REGR payments-summary | PASS | 0.15s | 200 in 0.15s |
| 30 | REGR cashflow | PASS | 0.132s | 200 in 0.132s |
| 31 | REGR fin-summary-fy | PASS | 0.126s | 200 in 0.126s |
| 32 | REGR fin-summary-month | PASS | 0.137s | 200 in 0.137s |
| 33 | REGR profitability-fy | PASS | 0.122s | 200 in 0.122s |
| 34 | REGR stock-summary | PASS | 0.123s | 200 in 0.123s |
| 35 | REGR expense-summary | PASS | 0.13s | 200 in 0.13s |
| 36 | REGR expense-by-site | PASS | 0.136s | 200 in 0.136s |
| 37 | REGR inv-valuation | PASS | 0.165s | 200 in 0.165s |
| 38 | REGR inv-movement | PASS | 0.115s | 200 in 0.115s |
| 39 | REGR fd-summary | PASS | 0.125s | 200 in 0.125s |
| 40 | REGR wallet-balances | PASS | 0.135s | 200 in 0.135s |
| 41 | REGR st-summary | PASS | 0.15s | 200 in 0.15s |
| 42 | REGR p2-summary | PASS | 0.124s | 200 in 0.124s |
| 43 | REGR detailed-bills | PASS | 0.142s | 200 in 0.142s |
| 44 | REGR detailed-payments | PASS | 0.132s | 200 in 0.132s |
| 45 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.16s | Version 2.0.0, diff=0.0 |
| 46 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 47 | BUDGET categories GET | PASS | 0.131s | 200 in 0.131s |
| 48 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 49 | BUDGET monthly GET | PASS | 0.126s | 200 in 0.126s |
| 50 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 51 | PERF detailed-analysis | PASS | 0.173s | 0.173s (base: 0.178s, delta: -2.8%) |
| 52 | PERF valuation | PASS | 0.148s | 0.148s (base: 0.215s, delta: -31.2%) |
| 53 | PERF net-profit?debug=1 | PASS | 0.135s | 0.135s (base: 0.162s, delta: -16.7%) |
| 54 | PERF money-snapshot | PASS | 0.132s | 0.132s (base: 0.173s, delta: -23.7%) |
| 55 | PERF bills?page=1&limit=25 | PASS | 0.13s | 0.13s (base: 0.147s, delta: -11.6%) |
| 56 | PERF summary | PASS | 0.129s | 0.129s (base: 0.136s, delta: -5.1%) |
| 57 | PERF summary | PASS | 0.128s | 0.128s (base: 0.149s, delta: -14.1%) |
| 58 | PERF summary?period=fy | PASS | 0.124s | 0.124s (base: 0.135s, delta: -8.1%) |
| 59 | PERF fd-summary | PASS | 0.116s | 0.116s (base: 0.124s, delta: -6.5%) |
| 60 | PERF due-summary | PASS | 0.113s | 0.113s (base: 0.141s, delta: -19.9%) |
| 61 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/simple-reports/company/detailed-analysis | 0.173s | 0.178s | -2.8% |
| /api/inventory-reports/valuation | 0.148s | 0.215s | -31.2% |
| /api/simple-reports/company/net-profit?debug=1 | 0.135s | 0.162s | -16.7% |
| /api/simple-reports/sites/money-snapshot | 0.132s | 0.173s | -23.7% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.13s | 0.147s | -11.6% |
| /api/expense-reports/summary | 0.129s | 0.136s | -5.1% |
| /api/site-transfer-reports/summary | 0.128s | 0.149s | -14.1% |
| /api/reports/financial/summary?period=fy | 0.124s | 0.135s | -8.1% |
| /api/fd-bg-reports/fd-summary | 0.116s | 0.124s | -6.5% |
| /api/simple-reports/suppliers/due-summary | 0.113s | 0.141s | -19.9% |

## Gate: `canonical_integrity_gate.py` — Included in results above
