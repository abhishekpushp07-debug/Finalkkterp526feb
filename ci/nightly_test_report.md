# NIGHTLY CI REPORT — 2026-02-25 14:41 IST
**Status: FAIL** | Total: 60 | Passed: 59 | Failed: 1 | Duration: 53.9s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 2 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 3 | SMOKE /api/health | PASS | 0.111s | 200 in 0.111s |
| 4 | SMOKE /api/sites | PASS | 0.106s | 200 in 0.106s |
| 5 | SMOKE /api/dashboard/stats | PASS | 0.114s | 200 in 0.114s |
| 6 | SMOKE /api/simple-reports/catalog | PASS | 0.097s | 200 in 0.097s |
| 7 | SMOKE /api/detailed-reports/catalog | PASS | 0.103s | 200 in 0.103s |
| 8 | SMOKE /api/expense-reports/catalog | PASS | 0.105s | 200 in 0.105s |
| 9 | SMOKE /api/inventory-reports/catalog | PASS | 0.095s | 200 in 0.095s |
| 10 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.106s | 200 in 0.106s |
| 11 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.11s | 200 in 0.11s |
| 12 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.098s | 200 in 0.098s |
| 13 | SMOKE /api/p2-reports/catalog | PASS | 0.096s | 200 in 0.096s |
| 14 | SMOKE /api/reports/catalog | PASS | 0.118s | 200 in 0.118s |
| 15 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.101s | 200 in 0.101s |
| 16 | SMOKE /api/wp-reports/catalog | PASS | 0.106s | 200 in 0.106s |
| 17 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.115s | 200 in 0.115s |
| 18 | SMOKE /api/budget/categories | PASS | 0.109s | 200 in 0.109s |
| 19 | SMOKE /api/admin/backups | PASS | 0.11s | 200 in 0.11s |
| 20 | REGR detailed-analysis-default | PASS | 0.189s | 200 in 0.189s |
| 21 | REGR detailed-analysis-no-office | PASS | 0.129s | 200 in 0.129s |
| 22 | REGR detailed-analysis-supplier | PASS | 0.12s | 200 in 0.12s |
| 23 | REGR detailed-analysis-q1 | PASS | 0.128s | 200 in 0.128s |
| 24 | REGR money-snapshot | PASS | 0.102s | 200 in 0.102s |
| 25 | REGR net-profit-debug | PASS | 0.11s | 200 in 0.11s |
| 26 | REGR supplier-due-all | PASS | 0.104s | 200 in 0.104s |
| 27 | REGR supplier-due-checked | PASS | 0.102s | 200 in 0.102s |
| 28 | REGR payments-summary | PASS | 0.104s | 200 in 0.104s |
| 29 | REGR cashflow | PASS | 0.112s | 200 in 0.112s |
| 30 | REGR fin-summary-fy | PASS | 0.101s | 200 in 0.101s |
| 31 | REGR fin-summary-month | PASS | 0.102s | 200 in 0.102s |
| 32 | REGR profitability-fy | PASS | 0.114s | 200 in 0.114s |
| 33 | REGR stock-summary | PASS | 0.107s | 200 in 0.107s |
| 34 | REGR expense-summary | PASS | 0.098s | 200 in 0.098s |
| 35 | REGR expense-by-site | PASS | 0.115s | 200 in 0.115s |
| 36 | REGR inv-valuation | PASS | 0.102s | 200 in 0.102s |
| 37 | REGR inv-movement | PASS | 0.1s | 200 in 0.1s |
| 38 | REGR fd-summary | PASS | 0.143s | 200 in 0.143s |
| 39 | REGR wallet-balances | PASS | 0.101s | 200 in 0.101s |
| 40 | REGR st-summary | PASS | 20.231s | 200 in 20.231s |
| 41 | REGR p2-summary | PASS | 11.336s | 200 in 11.336s |
| 42 | REGR detailed-bills | PASS | 0.127s | 200 in 0.127s |
| 43 | REGR detailed-payments | PASS | 0.127s | 200 in 0.127s |
| 44 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.158s | Version 2.0.0, diff=0.0 |
| 45 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 46 | BUDGET categories GET | PASS | 0.134s | 200 in 0.134s |
| 47 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 48 | BUDGET monthly GET | PASS | 0.155s | 200 in 0.155s |
| 49 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 50 | PERF detailed-analysis | PASS | 0.153s | 0.153s (base: 0.178s, delta: -14.0%) |
| 51 | PERF money-snapshot | PASS | 0.119s | 0.119s (base: 0.173s, delta: -31.2%) |
| 52 | PERF bills?page=1&limit=25 | PASS | 0.119s | 0.119s (base: 0.147s, delta: -19.0%) |
| 53 | PERF summary | PASS | 0.113s | 0.113s (base: 0.136s, delta: -16.9%) |
| 54 | PERF valuation | PASS | 0.11s | 0.11s (base: 0.215s, delta: -48.8%) |
| 55 | PERF fd-summary | PASS | 0.108s | 0.108s (base: 0.124s, delta: -12.9%) |
| 56 | PERF summary | PASS | 0.106s | 0.106s (base: 0.149s, delta: -28.9%) |
| 57 | PERF net-profit?debug=1 | PASS | 0.105s | 0.105s (base: 0.162s, delta: -35.2%) |
| 58 | PERF summary?period=fy | PASS | 0.101s | 0.101s (base: 0.135s, delta: -25.2%) |
| 59 | PERF due-summary | PASS | 0.1s | 0.1s (base: 0.141s, delta: -29.1%) |
| 60 | CANONICAL INTEGRITY GATE (43/44) | FAIL | - | 43/44 PASS, 1 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/simple-reports/company/detailed-analysis | 0.153s | 0.178s | -14.0% |
| /api/simple-reports/sites/money-snapshot | 0.119s | 0.173s | -31.2% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.119s | 0.147s | -19.0% |
| /api/expense-reports/summary | 0.113s | 0.136s | -16.9% |
| /api/inventory-reports/valuation | 0.11s | 0.215s | -48.8% |
| /api/fd-bg-reports/fd-summary | 0.108s | 0.124s | -12.9% |
| /api/site-transfer-reports/summary | 0.106s | 0.149s | -28.9% |
| /api/simple-reports/company/net-profit?debug=1 | 0.105s | 0.162s | -35.2% |
| /api/reports/financial/summary?period=fy | 0.101s | 0.135s | -25.2% |
| /api/simple-reports/suppliers/due-summary | 0.1s | 0.141s | -29.1% |

## Gate: `canonical_integrity_gate.py` — Included in results above
