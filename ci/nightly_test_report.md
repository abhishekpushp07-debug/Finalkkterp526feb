# NIGHTLY CI REPORT — 2026-02-25 10:39 IST
**Status: FAIL** | Total: 60 | Passed: 58 | Failed: 2 | Duration: 11.7s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 2 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 3 | SMOKE /api/health | PASS | 0.114s | 200 in 0.114s |
| 4 | SMOKE /api/sites | PASS | 0.151s | 200 in 0.151s |
| 5 | SMOKE /api/dashboard/stats | PASS | 0.102s | 200 in 0.102s |
| 6 | SMOKE /api/simple-reports/catalog | PASS | 0.114s | 200 in 0.114s |
| 7 | SMOKE /api/detailed-reports/catalog | PASS | 0.11s | 200 in 0.11s |
| 8 | SMOKE /api/expense-reports/catalog | PASS | 0.133s | 200 in 0.133s |
| 9 | SMOKE /api/inventory-reports/catalog | PASS | 0.1s | 200 in 0.1s |
| 10 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.118s | 200 in 0.118s |
| 11 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.13s | 200 in 0.13s |
| 12 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.116s | 200 in 0.116s |
| 13 | SMOKE /api/p2-reports/catalog | PASS | 0.113s | 200 in 0.113s |
| 14 | SMOKE /api/reports/catalog | PASS | 0.125s | 200 in 0.125s |
| 15 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.109s | 200 in 0.109s |
| 16 | SMOKE /api/wp-reports/catalog | PASS | 0.107s | 200 in 0.107s |
| 17 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.113s | 200 in 0.113s |
| 18 | SMOKE /api/budget/categories | PASS | 0.112s | 200 in 0.112s |
| 19 | SMOKE /api/admin/backups | PASS | 0.112s | 200 in 0.112s |
| 20 | REGR detailed-analysis-default | PASS | 0.141s | 200 in 0.141s |
| 21 | REGR detailed-analysis-no-office | PASS | 0.185s | 200 in 0.185s |
| 22 | REGR detailed-analysis-supplier | PASS | 0.141s | 200 in 0.141s |
| 23 | REGR detailed-analysis-q1 | PASS | 0.14s | 200 in 0.14s |
| 24 | REGR money-snapshot | PASS | 0.114s | 200 in 0.114s |
| 25 | REGR net-profit-debug | PASS | 0.118s | 200 in 0.118s |
| 26 | REGR supplier-due-all | PASS | 0.109s | 200 in 0.109s |
| 27 | REGR supplier-due-checked | PASS | 0.112s | 200 in 0.112s |
| 28 | REGR payments-summary | PASS | 0.106s | 200 in 0.106s |
| 29 | REGR cashflow | PASS | 0.112s | 200 in 0.112s |
| 30 | REGR fin-summary-fy | PASS | 0.138s | 200 in 0.138s |
| 31 | REGR fin-summary-month | PASS | 0.124s | 200 in 0.124s |
| 32 | REGR profitability-fy | PASS | 0.116s | 200 in 0.116s |
| 33 | REGR stock-summary | PASS | 0.12s | 200 in 0.12s |
| 34 | REGR expense-summary | PASS | 0.125s | 200 in 0.125s |
| 35 | REGR expense-by-site | PASS | 0.134s | 200 in 0.134s |
| 36 | REGR inv-valuation | PASS | 0.149s | 200 in 0.149s |
| 37 | REGR inv-movement | PASS | 0.134s | 200 in 0.134s |
| 38 | REGR fd-summary | PASS | 0.153s | 200 in 0.153s |
| 39 | REGR wallet-balances | PASS | 0.224s | 200 in 0.224s |
| 40 | REGR st-summary | PASS | 0.13s | 200 in 0.13s |
| 41 | REGR p2-summary | PASS | 0.116s | 200 in 0.116s |
| 42 | REGR detailed-bills | PASS | 0.15s | 200 in 0.15s |
| 43 | REGR detailed-payments | PASS | 0.117s | 200 in 0.117s |
| 44 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.137s | Version 2.0.0, diff=0.0 |
| 45 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 46 | BUDGET categories GET | PASS | 0.142s | 200 in 0.142s |
| 47 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 48 | BUDGET monthly GET | PASS | 0.149s | 200 in 0.149s |
| 49 | BUDGET monthly PATCH + revert | FAIL | - | SKIP — no budget rows found for this month (run recalculate first) |
| 50 | PERF net-profit?debug=1 | PASS | 0.153s | 0.153s (base: 0.162s, delta: -5.6%) |
| 51 | PERF money-snapshot | PASS | 0.142s | 0.142s (base: 0.173s, delta: -17.9%) |
| 52 | PERF detailed-analysis | PASS | 0.136s | 0.136s (base: 0.178s, delta: -23.6%) |
| 53 | PERF summary?period=fy | PASS | 0.134s | 0.134s (base: 0.135s, delta: -0.7%) |
| 54 | PERF due-summary | PASS | 0.131s | 0.131s (base: 0.141s, delta: -7.1%) |
| 55 | PERF bills?page=1&limit=25 | PASS | 0.118s | 0.118s (base: 0.147s, delta: -19.7%) |
| 56 | PERF valuation | PASS | 0.114s | 0.114s (base: 0.215s, delta: -47.0%) |
| 57 | PERF summary | PASS | 0.11s | 0.11s (base: 0.136s, delta: -19.1%) |
| 58 | PERF fd-summary | PASS | 0.11s | 0.11s (base: 0.124s, delta: -11.3%) |
| 59 | PERF summary | PASS | 0.11s | 0.11s (base: 0.149s, delta: -26.2%) |
| 60 | CANONICAL INTEGRITY GATE (43/44) | FAIL | - | 43/44 PASS, 1 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/simple-reports/company/net-profit?debug=1 | 0.153s | 0.162s | -5.6% |
| /api/simple-reports/sites/money-snapshot | 0.142s | 0.173s | -17.9% |
| /api/simple-reports/company/detailed-analysis | 0.136s | 0.178s | -23.6% |
| /api/reports/financial/summary?period=fy | 0.134s | 0.135s | -0.7% |
| /api/simple-reports/suppliers/due-summary | 0.131s | 0.141s | -7.1% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.118s | 0.147s | -19.7% |
| /api/inventory-reports/valuation | 0.114s | 0.215s | -47.0% |
| /api/expense-reports/summary | 0.11s | 0.136s | -19.1% |
| /api/fd-bg-reports/fd-summary | 0.11s | 0.124s | -11.3% |
| /api/site-transfer-reports/summary | 0.11s | 0.149s | -26.2% |

## Gate: `canonical_integrity_gate.py` — Included in results above
