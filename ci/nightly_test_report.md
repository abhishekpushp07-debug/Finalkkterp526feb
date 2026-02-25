# NIGHTLY CI REPORT — 2026-02-25 14:42 IST
**Status: PASS** | Total: 60 | Passed: 60 | Failed: 0 | Duration: 10.9s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 2 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 3 | SMOKE /api/health | PASS | 0.094s | 200 in 0.094s |
| 4 | SMOKE /api/sites | PASS | 0.106s | 200 in 0.106s |
| 5 | SMOKE /api/dashboard/stats | PASS | 0.115s | 200 in 0.115s |
| 6 | SMOKE /api/simple-reports/catalog | PASS | 0.094s | 200 in 0.094s |
| 7 | SMOKE /api/detailed-reports/catalog | PASS | 0.106s | 200 in 0.106s |
| 8 | SMOKE /api/expense-reports/catalog | PASS | 0.095s | 200 in 0.095s |
| 9 | SMOKE /api/inventory-reports/catalog | PASS | 0.102s | 200 in 0.102s |
| 10 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.114s | 200 in 0.114s |
| 11 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.114s | 200 in 0.114s |
| 12 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.103s | 200 in 0.103s |
| 13 | SMOKE /api/p2-reports/catalog | PASS | 0.112s | 200 in 0.112s |
| 14 | SMOKE /api/reports/catalog | PASS | 0.097s | 200 in 0.097s |
| 15 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.108s | 200 in 0.108s |
| 16 | SMOKE /api/wp-reports/catalog | PASS | 0.107s | 200 in 0.107s |
| 17 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.108s | 200 in 0.108s |
| 18 | SMOKE /api/budget/categories | PASS | 0.112s | 200 in 0.112s |
| 19 | SMOKE /api/admin/backups | PASS | 0.102s | 200 in 0.102s |
| 20 | REGR detailed-analysis-default | PASS | 0.121s | 200 in 0.121s |
| 21 | REGR detailed-analysis-no-office | PASS | 0.124s | 200 in 0.124s |
| 22 | REGR detailed-analysis-supplier | PASS | 0.117s | 200 in 0.117s |
| 23 | REGR detailed-analysis-q1 | PASS | 0.124s | 200 in 0.124s |
| 24 | REGR money-snapshot | PASS | 0.108s | 200 in 0.108s |
| 25 | REGR net-profit-debug | PASS | 0.117s | 200 in 0.117s |
| 26 | REGR supplier-due-all | PASS | 0.102s | 200 in 0.102s |
| 27 | REGR supplier-due-checked | PASS | 0.101s | 200 in 0.101s |
| 28 | REGR payments-summary | PASS | 0.106s | 200 in 0.106s |
| 29 | REGR cashflow | PASS | 0.107s | 200 in 0.107s |
| 30 | REGR fin-summary-fy | PASS | 0.105s | 200 in 0.105s |
| 31 | REGR fin-summary-month | PASS | 0.117s | 200 in 0.117s |
| 32 | REGR profitability-fy | PASS | 0.112s | 200 in 0.112s |
| 33 | REGR stock-summary | PASS | 0.112s | 200 in 0.112s |
| 34 | REGR expense-summary | PASS | 0.121s | 200 in 0.121s |
| 35 | REGR expense-by-site | PASS | 0.109s | 200 in 0.109s |
| 36 | REGR inv-valuation | PASS | 0.101s | 200 in 0.101s |
| 37 | REGR inv-movement | PASS | 0.11s | 200 in 0.11s |
| 38 | REGR fd-summary | PASS | 0.183s | 200 in 0.183s |
| 39 | REGR wallet-balances | PASS | 0.108s | 200 in 0.108s |
| 40 | REGR st-summary | PASS | 0.105s | 200 in 0.105s |
| 41 | REGR p2-summary | PASS | 0.114s | 200 in 0.114s |
| 42 | REGR detailed-bills | PASS | 0.137s | 200 in 0.137s |
| 43 | REGR detailed-payments | PASS | 0.108s | 200 in 0.108s |
| 44 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.109s | Version 2.0.0, diff=0.0 |
| 45 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 46 | BUDGET categories GET | PASS | 0.102s | 200 in 0.102s |
| 47 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 48 | BUDGET monthly GET | PASS | 0.114s | 200 in 0.114s |
| 49 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 50 | PERF detailed-analysis | PASS | 0.118s | 0.118s (base: 0.178s, delta: -33.7%) |
| 51 | PERF net-profit?debug=1 | PASS | 0.11s | 0.11s (base: 0.162s, delta: -32.1%) |
| 52 | PERF money-snapshot | PASS | 0.108s | 0.108s (base: 0.173s, delta: -37.6%) |
| 53 | PERF bills?page=1&limit=25 | PASS | 0.107s | 0.107s (base: 0.147s, delta: -27.2%) |
| 54 | PERF summary | PASS | 0.107s | 0.107s (base: 0.149s, delta: -28.2%) |
| 55 | PERF fd-summary | PASS | 0.105s | 0.105s (base: 0.124s, delta: -15.3%) |
| 56 | PERF due-summary | PASS | 0.104s | 0.104s (base: 0.141s, delta: -26.2%) |
| 57 | PERF valuation | PASS | 0.104s | 0.104s (base: 0.215s, delta: -51.6%) |
| 58 | PERF summary?period=fy | PASS | 0.101s | 0.101s (base: 0.135s, delta: -25.2%) |
| 59 | PERF summary | PASS | 0.099s | 0.099s (base: 0.136s, delta: -27.2%) |
| 60 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/simple-reports/company/detailed-analysis | 0.118s | 0.178s | -33.7% |
| /api/simple-reports/company/net-profit?debug=1 | 0.11s | 0.162s | -32.1% |
| /api/simple-reports/sites/money-snapshot | 0.108s | 0.173s | -37.6% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.107s | 0.147s | -27.2% |
| /api/site-transfer-reports/summary | 0.107s | 0.149s | -28.2% |
| /api/fd-bg-reports/fd-summary | 0.105s | 0.124s | -15.3% |
| /api/simple-reports/suppliers/due-summary | 0.104s | 0.141s | -26.2% |
| /api/inventory-reports/valuation | 0.104s | 0.215s | -51.6% |
| /api/reports/financial/summary?period=fy | 0.101s | 0.135s | -25.2% |
| /api/expense-reports/summary | 0.099s | 0.136s | -27.2% |

## Gate: `canonical_integrity_gate.py` — Included in results above
