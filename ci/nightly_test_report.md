# NIGHTLY CI REPORT — 2026-02-25 18:49 IST
**Status: PASS** | Total: 60 | Passed: 60 | Failed: 0 | Duration: 12.6s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 2 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 3 | SMOKE /api/health | PASS | 0.105s | 200 in 0.105s |
| 4 | SMOKE /api/sites | PASS | 0.168s | 200 in 0.168s |
| 5 | SMOKE /api/dashboard/stats | PASS | 0.171s | 200 in 0.171s |
| 6 | SMOKE /api/simple-reports/catalog | PASS | 0.119s | 200 in 0.119s |
| 7 | SMOKE /api/detailed-reports/catalog | PASS | 0.112s | 200 in 0.112s |
| 8 | SMOKE /api/expense-reports/catalog | PASS | 0.11s | 200 in 0.11s |
| 9 | SMOKE /api/inventory-reports/catalog | PASS | 0.12s | 200 in 0.12s |
| 10 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.165s | 200 in 0.165s |
| 11 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.149s | 200 in 0.149s |
| 12 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.152s | 200 in 0.152s |
| 13 | SMOKE /api/p2-reports/catalog | PASS | 0.113s | 200 in 0.113s |
| 14 | SMOKE /api/reports/catalog | PASS | 0.109s | 200 in 0.109s |
| 15 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.146s | 200 in 0.146s |
| 16 | SMOKE /api/wp-reports/catalog | PASS | 0.115s | 200 in 0.115s |
| 17 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.127s | 200 in 0.127s |
| 18 | SMOKE /api/budget/categories | PASS | 0.151s | 200 in 0.151s |
| 19 | SMOKE /api/admin/backups | PASS | 0.137s | 200 in 0.137s |
| 20 | REGR detailed-analysis-default | PASS | 0.129s | 200 in 0.129s |
| 21 | REGR detailed-analysis-no-office | PASS | 0.139s | 200 in 0.139s |
| 22 | REGR detailed-analysis-supplier | PASS | 0.128s | 200 in 0.128s |
| 23 | REGR detailed-analysis-q1 | PASS | 0.136s | 200 in 0.136s |
| 24 | REGR money-snapshot | PASS | 0.174s | 200 in 0.174s |
| 25 | REGR net-profit-debug | PASS | 0.126s | 200 in 0.126s |
| 26 | REGR supplier-due-all | PASS | 0.123s | 200 in 0.123s |
| 27 | REGR supplier-due-checked | PASS | 0.16s | 200 in 0.16s |
| 28 | REGR payments-summary | PASS | 0.15s | 200 in 0.15s |
| 29 | REGR cashflow | PASS | 0.115s | 200 in 0.115s |
| 30 | REGR fin-summary-fy | PASS | 0.13s | 200 in 0.13s |
| 31 | REGR fin-summary-month | PASS | 0.164s | 200 in 0.164s |
| 32 | REGR profitability-fy | PASS | 0.137s | 200 in 0.137s |
| 33 | REGR stock-summary | PASS | 0.11s | 200 in 0.11s |
| 34 | REGR expense-summary | PASS | 0.158s | 200 in 0.158s |
| 35 | REGR expense-by-site | PASS | 0.134s | 200 in 0.134s |
| 36 | REGR inv-valuation | PASS | 0.112s | 200 in 0.112s |
| 37 | REGR inv-movement | PASS | 0.137s | 200 in 0.137s |
| 38 | REGR fd-summary | PASS | 0.287s | 200 in 0.287s |
| 39 | REGR wallet-balances | PASS | 0.125s | 200 in 0.125s |
| 40 | REGR st-summary | PASS | 0.117s | 200 in 0.117s |
| 41 | REGR p2-summary | PASS | 0.132s | 200 in 0.132s |
| 42 | REGR detailed-bills | PASS | 0.114s | 200 in 0.114s |
| 43 | REGR detailed-payments | PASS | 0.109s | 200 in 0.109s |
| 44 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.118s | Version 2.0.0, diff=0.0 |
| 45 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 46 | BUDGET categories GET | PASS | 0.115s | 200 in 0.115s |
| 47 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 48 | BUDGET monthly GET | PASS | 0.14s | 200 in 0.14s |
| 49 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 50 | PERF money-snapshot | PASS | 0.134s | 0.134s (base: 0.173s, delta: -22.5%) |
| 51 | PERF detailed-analysis | PASS | 0.126s | 0.126s (base: 0.178s, delta: -29.2%) |
| 52 | PERF summary | PASS | 0.126s | 0.126s (base: 0.149s, delta: -15.4%) |
| 53 | PERF valuation | PASS | 0.125s | 0.125s (base: 0.215s, delta: -41.9%) |
| 54 | PERF summary?period=fy | PASS | 0.123s | 0.123s (base: 0.135s, delta: -8.9%) |
| 55 | PERF bills?page=1&limit=25 | PASS | 0.123s | 0.123s (base: 0.147s, delta: -16.3%) |
| 56 | PERF net-profit?debug=1 | PASS | 0.116s | 0.116s (base: 0.162s, delta: -28.4%) |
| 57 | PERF summary | PASS | 0.114s | 0.114s (base: 0.136s, delta: -16.2%) |
| 58 | PERF due-summary | PASS | 0.108s | 0.108s (base: 0.141s, delta: -23.4%) |
| 59 | PERF fd-summary | PASS | 0.103s | 0.103s (base: 0.124s, delta: -16.9%) |
| 60 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/simple-reports/sites/money-snapshot | 0.134s | 0.173s | -22.5% |
| /api/simple-reports/company/detailed-analysis | 0.126s | 0.178s | -29.2% |
| /api/site-transfer-reports/summary | 0.126s | 0.149s | -15.4% |
| /api/inventory-reports/valuation | 0.125s | 0.215s | -41.9% |
| /api/reports/financial/summary?period=fy | 0.123s | 0.135s | -8.9% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.123s | 0.147s | -16.3% |
| /api/simple-reports/company/net-profit?debug=1 | 0.116s | 0.162s | -28.4% |
| /api/expense-reports/summary | 0.114s | 0.136s | -16.2% |
| /api/simple-reports/suppliers/due-summary | 0.108s | 0.141s | -23.4% |
| /api/fd-bg-reports/fd-summary | 0.103s | 0.124s | -16.9% |

## Gate: `canonical_integrity_gate.py` — Included in results above
