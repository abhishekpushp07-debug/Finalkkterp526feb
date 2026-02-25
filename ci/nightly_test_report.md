# NIGHTLY CI REPORT — 2026-02-25 18:57 IST
**Status: PASS** | Total: 60 | Passed: 60 | Failed: 0 | Duration: 12.2s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 2 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 3 | SMOKE /api/health | PASS | 0.108s | 200 in 0.108s |
| 4 | SMOKE /api/sites | PASS | 0.124s | 200 in 0.124s |
| 5 | SMOKE /api/dashboard/stats | PASS | 0.141s | 200 in 0.141s |
| 6 | SMOKE /api/simple-reports/catalog | PASS | 0.134s | 200 in 0.134s |
| 7 | SMOKE /api/detailed-reports/catalog | PASS | 0.109s | 200 in 0.109s |
| 8 | SMOKE /api/expense-reports/catalog | PASS | 0.131s | 200 in 0.131s |
| 9 | SMOKE /api/inventory-reports/catalog | PASS | 0.121s | 200 in 0.121s |
| 10 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.131s | 200 in 0.131s |
| 11 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.11s | 200 in 0.11s |
| 12 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.118s | 200 in 0.118s |
| 13 | SMOKE /api/p2-reports/catalog | PASS | 0.118s | 200 in 0.118s |
| 14 | SMOKE /api/reports/catalog | PASS | 0.113s | 200 in 0.113s |
| 15 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.12s | 200 in 0.12s |
| 16 | SMOKE /api/wp-reports/catalog | PASS | 0.113s | 200 in 0.113s |
| 17 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.113s | 200 in 0.113s |
| 18 | SMOKE /api/budget/categories | PASS | 0.113s | 200 in 0.113s |
| 19 | SMOKE /api/admin/backups | PASS | 0.13s | 200 in 0.13s |
| 20 | REGR detailed-analysis-default | PASS | 0.123s | 200 in 0.123s |
| 21 | REGR detailed-analysis-no-office | PASS | 0.148s | 200 in 0.148s |
| 22 | REGR detailed-analysis-supplier | PASS | 0.126s | 200 in 0.126s |
| 23 | REGR detailed-analysis-q1 | PASS | 0.133s | 200 in 0.133s |
| 24 | REGR money-snapshot | PASS | 0.13s | 200 in 0.13s |
| 25 | REGR net-profit-debug | PASS | 0.15s | 200 in 0.15s |
| 26 | REGR supplier-due-all | PASS | 0.216s | 200 in 0.216s |
| 27 | REGR supplier-due-checked | PASS | 0.118s | 200 in 0.118s |
| 28 | REGR payments-summary | PASS | 0.112s | 200 in 0.112s |
| 29 | REGR cashflow | PASS | 0.165s | 200 in 0.165s |
| 30 | REGR fin-summary-fy | PASS | 0.122s | 200 in 0.122s |
| 31 | REGR fin-summary-month | PASS | 0.123s | 200 in 0.123s |
| 32 | REGR profitability-fy | PASS | 0.161s | 200 in 0.161s |
| 33 | REGR stock-summary | PASS | 0.116s | 200 in 0.116s |
| 34 | REGR expense-summary | PASS | 0.121s | 200 in 0.121s |
| 35 | REGR expense-by-site | PASS | 0.161s | 200 in 0.161s |
| 36 | REGR inv-valuation | PASS | 0.146s | 200 in 0.146s |
| 37 | REGR inv-movement | PASS | 0.111s | 200 in 0.111s |
| 38 | REGR fd-summary | PASS | 0.112s | 200 in 0.112s |
| 39 | REGR wallet-balances | PASS | 0.124s | 200 in 0.124s |
| 40 | REGR st-summary | PASS | 0.11s | 200 in 0.11s |
| 41 | REGR p2-summary | PASS | 0.117s | 200 in 0.117s |
| 42 | REGR detailed-bills | PASS | 0.119s | 200 in 0.119s |
| 43 | REGR detailed-payments | PASS | 0.107s | 200 in 0.107s |
| 44 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.139s | Version 2.0.0, diff=0.0 |
| 45 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 46 | BUDGET categories GET | PASS | 0.14s | 200 in 0.14s |
| 47 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 48 | BUDGET monthly GET | PASS | 0.123s | 200 in 0.123s |
| 49 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 50 | PERF valuation | PASS | 0.139s | 0.139s (base: 0.215s, delta: -35.3%) |
| 51 | PERF net-profit?debug=1 | PASS | 0.135s | 0.135s (base: 0.162s, delta: -16.7%) |
| 52 | PERF due-summary | PASS | 0.13s | 0.13s (base: 0.141s, delta: -7.8%) |
| 53 | PERF detailed-analysis | PASS | 0.125s | 0.125s (base: 0.178s, delta: -29.8%) |
| 54 | PERF money-snapshot | PASS | 0.123s | 0.123s (base: 0.173s, delta: -28.9%) |
| 55 | PERF summary | PASS | 0.111s | 0.111s (base: 0.136s, delta: -18.4%) |
| 56 | PERF summary?period=fy | PASS | 0.109s | 0.109s (base: 0.135s, delta: -19.3%) |
| 57 | PERF bills?page=1&limit=25 | PASS | 0.109s | 0.109s (base: 0.147s, delta: -25.9%) |
| 58 | PERF fd-summary | PASS | 0.109s | 0.109s (base: 0.124s, delta: -12.1%) |
| 59 | PERF summary | PASS | 0.107s | 0.107s (base: 0.149s, delta: -28.2%) |
| 60 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/inventory-reports/valuation | 0.139s | 0.215s | -35.3% |
| /api/simple-reports/company/net-profit?debug=1 | 0.135s | 0.162s | -16.7% |
| /api/simple-reports/suppliers/due-summary | 0.13s | 0.141s | -7.8% |
| /api/simple-reports/company/detailed-analysis | 0.125s | 0.178s | -29.8% |
| /api/simple-reports/sites/money-snapshot | 0.123s | 0.173s | -28.9% |
| /api/expense-reports/summary | 0.111s | 0.136s | -18.4% |
| /api/reports/financial/summary?period=fy | 0.109s | 0.135s | -19.3% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.109s | 0.147s | -25.9% |
| /api/fd-bg-reports/fd-summary | 0.109s | 0.124s | -12.1% |
| /api/site-transfer-reports/summary | 0.107s | 0.149s | -28.2% |

## Gate: `canonical_integrity_gate.py` — Included in results above
