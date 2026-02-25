# NIGHTLY CI REPORT — 2026-02-25 14:40 IST
**Status: FAIL** | Total: 60 | Passed: 59 | Failed: 1 | Duration: 11.2s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 2 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 3 | SMOKE /api/health | PASS | 0.132s | 200 in 0.132s |
| 4 | SMOKE /api/sites | PASS | 0.136s | 200 in 0.136s |
| 5 | SMOKE /api/dashboard/stats | PASS | 0.108s | 200 in 0.108s |
| 6 | SMOKE /api/simple-reports/catalog | PASS | 0.146s | 200 in 0.146s |
| 7 | SMOKE /api/detailed-reports/catalog | PASS | 0.172s | 200 in 0.172s |
| 8 | SMOKE /api/expense-reports/catalog | PASS | 0.109s | 200 in 0.109s |
| 9 | SMOKE /api/inventory-reports/catalog | PASS | 0.097s | 200 in 0.097s |
| 10 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.108s | 200 in 0.108s |
| 11 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.102s | 200 in 0.102s |
| 12 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.11s | 200 in 0.11s |
| 13 | SMOKE /api/p2-reports/catalog | PASS | 0.138s | 200 in 0.138s |
| 14 | SMOKE /api/reports/catalog | PASS | 0.107s | 200 in 0.107s |
| 15 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.111s | 200 in 0.111s |
| 16 | SMOKE /api/wp-reports/catalog | PASS | 0.102s | 200 in 0.102s |
| 17 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.11s | 200 in 0.11s |
| 18 | SMOKE /api/budget/categories | PASS | 0.101s | 200 in 0.101s |
| 19 | SMOKE /api/admin/backups | PASS | 0.144s | 200 in 0.144s |
| 20 | REGR detailed-analysis-default | PASS | 0.126s | 200 in 0.126s |
| 21 | REGR detailed-analysis-no-office | PASS | 0.11s | 200 in 0.11s |
| 22 | REGR detailed-analysis-supplier | PASS | 0.124s | 200 in 0.124s |
| 23 | REGR detailed-analysis-q1 | PASS | 0.119s | 200 in 0.119s |
| 24 | REGR money-snapshot | PASS | 0.112s | 200 in 0.112s |
| 25 | REGR net-profit-debug | PASS | 0.106s | 200 in 0.106s |
| 26 | REGR supplier-due-all | PASS | 0.101s | 200 in 0.101s |
| 27 | REGR supplier-due-checked | PASS | 0.117s | 200 in 0.117s |
| 28 | REGR payments-summary | PASS | 0.105s | 200 in 0.105s |
| 29 | REGR cashflow | PASS | 0.102s | 200 in 0.102s |
| 30 | REGR fin-summary-fy | PASS | 0.178s | 200 in 0.178s |
| 31 | REGR fin-summary-month | PASS | 0.122s | 200 in 0.122s |
| 32 | REGR profitability-fy | PASS | 0.112s | 200 in 0.112s |
| 33 | REGR stock-summary | PASS | 0.099s | 200 in 0.099s |
| 34 | REGR expense-summary | PASS | 0.129s | 200 in 0.129s |
| 35 | REGR expense-by-site | PASS | 0.134s | 200 in 0.134s |
| 36 | REGR inv-valuation | PASS | 0.117s | 200 in 0.117s |
| 37 | REGR inv-movement | PASS | 0.105s | 200 in 0.105s |
| 38 | REGR fd-summary | PASS | 0.103s | 200 in 0.103s |
| 39 | REGR wallet-balances | PASS | 0.103s | 200 in 0.103s |
| 40 | REGR st-summary | PASS | 0.101s | 200 in 0.101s |
| 41 | REGR p2-summary | PASS | 0.102s | 200 in 0.102s |
| 42 | REGR detailed-bills | PASS | 0.106s | 200 in 0.106s |
| 43 | REGR detailed-payments | PASS | 0.103s | 200 in 0.103s |
| 44 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.102s | Version 2.0.0, diff=0.0 |
| 45 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 46 | BUDGET categories GET | PASS | 0.109s | 200 in 0.109s |
| 47 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 48 | BUDGET monthly GET | PASS | 0.113s | 200 in 0.113s |
| 49 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 50 | PERF bills?page=1&limit=25 | PASS | 0.117s | 0.117s (base: 0.147s, delta: -20.4%) |
| 51 | PERF detailed-analysis | PASS | 0.113s | 0.113s (base: 0.178s, delta: -36.5%) |
| 52 | PERF money-snapshot | PASS | 0.107s | 0.107s (base: 0.173s, delta: -38.2%) |
| 53 | PERF summary?period=fy | PASS | 0.107s | 0.107s (base: 0.135s, delta: -20.7%) |
| 54 | PERF fd-summary | PASS | 0.106s | 0.106s (base: 0.124s, delta: -14.5%) |
| 55 | PERF net-profit?debug=1 | PASS | 0.105s | 0.105s (base: 0.162s, delta: -35.2%) |
| 56 | PERF due-summary | PASS | 0.104s | 0.104s (base: 0.141s, delta: -26.2%) |
| 57 | PERF summary | PASS | 0.103s | 0.103s (base: 0.136s, delta: -24.3%) |
| 58 | PERF valuation | PASS | 0.099s | 0.099s (base: 0.215s, delta: -54.0%) |
| 59 | PERF summary | PASS | 0.096s | 0.096s (base: 0.149s, delta: -35.6%) |
| 60 | CANONICAL INTEGRITY GATE (42/44) | FAIL | - | 42/44 PASS, 2 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/detailed-reports/bills?page=1&limit=25 | 0.117s | 0.147s | -20.4% |
| /api/simple-reports/company/detailed-analysis | 0.113s | 0.178s | -36.5% |
| /api/simple-reports/sites/money-snapshot | 0.107s | 0.173s | -38.2% |
| /api/reports/financial/summary?period=fy | 0.107s | 0.135s | -20.7% |
| /api/fd-bg-reports/fd-summary | 0.106s | 0.124s | -14.5% |
| /api/simple-reports/company/net-profit?debug=1 | 0.105s | 0.162s | -35.2% |
| /api/simple-reports/suppliers/due-summary | 0.104s | 0.141s | -26.2% |
| /api/expense-reports/summary | 0.103s | 0.136s | -24.3% |
| /api/inventory-reports/valuation | 0.099s | 0.215s | -54.0% |
| /api/site-transfer-reports/summary | 0.096s | 0.149s | -35.6% |

## Gate: `canonical_integrity_gate.py` — Included in results above
