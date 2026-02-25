# NIGHTLY CI REPORT — 2026-02-25 19:39 IST
**Status: FAIL** | Total: 60 | Passed: 59 | Failed: 1 | Duration: 14.4s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 2 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 3 | SMOKE /api/health | PASS | 0.153s | 200 in 0.153s |
| 4 | SMOKE /api/sites | PASS | 0.128s | 200 in 0.128s |
| 5 | SMOKE /api/dashboard/stats | PASS | 0.115s | 200 in 0.115s |
| 6 | SMOKE /api/simple-reports/catalog | PASS | 0.16s | 200 in 0.16s |
| 7 | SMOKE /api/detailed-reports/catalog | PASS | 0.119s | 200 in 0.119s |
| 8 | SMOKE /api/expense-reports/catalog | PASS | 0.117s | 200 in 0.117s |
| 9 | SMOKE /api/inventory-reports/catalog | PASS | 0.218s | 200 in 0.218s |
| 10 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.112s | 200 in 0.112s |
| 11 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.143s | 200 in 0.143s |
| 12 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.177s | 200 in 0.177s |
| 13 | SMOKE /api/p2-reports/catalog | PASS | 0.159s | 200 in 0.159s |
| 14 | SMOKE /api/reports/catalog | PASS | 0.162s | 200 in 0.162s |
| 15 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.11s | 200 in 0.11s |
| 16 | SMOKE /api/wp-reports/catalog | PASS | 0.129s | 200 in 0.129s |
| 17 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.146s | 200 in 0.146s |
| 18 | SMOKE /api/budget/categories | PASS | 0.124s | 200 in 0.124s |
| 19 | SMOKE /api/admin/backups | PASS | 0.149s | 200 in 0.149s |
| 20 | REGR detailed-analysis-default | PASS | 0.158s | 200 in 0.158s |
| 21 | REGR detailed-analysis-no-office | PASS | 0.184s | 200 in 0.184s |
| 22 | REGR detailed-analysis-supplier | PASS | 0.136s | 200 in 0.136s |
| 23 | REGR detailed-analysis-q1 | PASS | 0.142s | 200 in 0.142s |
| 24 | REGR money-snapshot | PASS | 0.122s | 200 in 0.122s |
| 25 | REGR net-profit-debug | PASS | 0.12s | 200 in 0.12s |
| 26 | REGR supplier-due-all | PASS | 0.166s | 200 in 0.166s |
| 27 | REGR supplier-due-checked | PASS | 0.13s | 200 in 0.13s |
| 28 | REGR payments-summary | PASS | 0.155s | 200 in 0.155s |
| 29 | REGR cashflow | PASS | 0.168s | 200 in 0.168s |
| 30 | REGR fin-summary-fy | PASS | 0.203s | 200 in 0.203s |
| 31 | REGR fin-summary-month | PASS | 0.181s | 200 in 0.181s |
| 32 | REGR profitability-fy | PASS | 0.138s | 200 in 0.138s |
| 33 | REGR stock-summary | PASS | 0.174s | 200 in 0.174s |
| 34 | REGR expense-summary | PASS | 0.132s | 200 in 0.132s |
| 35 | REGR expense-by-site | PASS | 0.152s | 200 in 0.152s |
| 36 | REGR inv-valuation | PASS | 0.129s | 200 in 0.129s |
| 37 | REGR inv-movement | PASS | 0.163s | 200 in 0.163s |
| 38 | REGR fd-summary | PASS | 0.136s | 200 in 0.136s |
| 39 | REGR wallet-balances | PASS | 0.115s | 200 in 0.115s |
| 40 | REGR st-summary | PASS | 0.11s | 200 in 0.11s |
| 41 | REGR p2-summary | PASS | 0.111s | 200 in 0.111s |
| 42 | REGR detailed-bills | PASS | 0.123s | 200 in 0.123s |
| 43 | REGR detailed-payments | PASS | 0.118s | 200 in 0.118s |
| 44 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.121s | Version 2.0.0, diff=0.0 |
| 45 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 46 | BUDGET categories GET | PASS | 0.116s | 200 in 0.116s |
| 47 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 48 | BUDGET monthly GET | PASS | 0.172s | 200 in 0.172s |
| 49 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 50 | PERF bills?page=1&limit=25 | PASS | 0.171s | 0.171s (base: 0.147s, delta: +16.3%) |
| 51 | PERF detailed-analysis | PASS | 0.157s | 0.157s (base: 0.178s, delta: -11.8%) |
| 52 | PERF summary | PASS | 0.147s | 0.147s (base: 0.136s, delta: +8.1%) |
| 53 | PERF due-summary | PASS | 0.139s | 0.139s (base: 0.141s, delta: -1.4%) |
| 54 | PERF net-profit?debug=1 | PASS | 0.133s | 0.133s (base: 0.162s, delta: -17.9%) |
| 55 | PERF summary?period=fy | PASS | 0.124s | 0.124s (base: 0.135s, delta: -8.1%) |
| 56 | PERF summary | PASS | 0.124s | 0.124s (base: 0.149s, delta: -16.8%) |
| 57 | PERF fd-summary | PASS | 0.122s | 0.122s (base: 0.124s, delta: -1.6%) |
| 58 | PERF money-snapshot | PASS | 0.121s | 0.121s (base: 0.173s, delta: -30.1%) |
| 59 | PERF valuation | PASS | 0.12s | 0.12s (base: 0.215s, delta: -44.2%) |
| 60 | CANONICAL INTEGRITY GATE (43/44) | FAIL | - | 43/44 PASS, 1 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/detailed-reports/bills?page=1&limit=25 | 0.171s | 0.147s | +16.3% |
| /api/simple-reports/company/detailed-analysis | 0.157s | 0.178s | -11.8% |
| /api/expense-reports/summary | 0.147s | 0.136s | +8.1% |
| /api/simple-reports/suppliers/due-summary | 0.139s | 0.141s | -1.4% |
| /api/simple-reports/company/net-profit?debug=1 | 0.133s | 0.162s | -17.9% |
| /api/reports/financial/summary?period=fy | 0.124s | 0.135s | -8.1% |
| /api/site-transfer-reports/summary | 0.124s | 0.149s | -16.8% |
| /api/fd-bg-reports/fd-summary | 0.122s | 0.124s | -1.6% |
| /api/simple-reports/sites/money-snapshot | 0.121s | 0.173s | -30.1% |
| /api/inventory-reports/valuation | 0.12s | 0.215s | -44.2% |

## Gate: `canonical_integrity_gate.py` — Included in results above
