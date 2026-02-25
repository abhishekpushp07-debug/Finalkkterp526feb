# NIGHTLY CI REPORT — 2026-02-25 19:19 IST
**Status: PASS** | Total: 60 | Passed: 60 | Failed: 0 | Duration: 13.5s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 2 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 3 | SMOKE /api/health | PASS | 0.121s | 200 in 0.121s |
| 4 | SMOKE /api/sites | PASS | 0.117s | 200 in 0.117s |
| 5 | SMOKE /api/dashboard/stats | PASS | 0.165s | 200 in 0.165s |
| 6 | SMOKE /api/simple-reports/catalog | PASS | 0.108s | 200 in 0.108s |
| 7 | SMOKE /api/detailed-reports/catalog | PASS | 0.196s | 200 in 0.196s |
| 8 | SMOKE /api/expense-reports/catalog | PASS | 0.146s | 200 in 0.146s |
| 9 | SMOKE /api/inventory-reports/catalog | PASS | 0.116s | 200 in 0.116s |
| 10 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.114s | 200 in 0.114s |
| 11 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.177s | 200 in 0.177s |
| 12 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.119s | 200 in 0.119s |
| 13 | SMOKE /api/p2-reports/catalog | PASS | 0.11s | 200 in 0.11s |
| 14 | SMOKE /api/reports/catalog | PASS | 0.129s | 200 in 0.129s |
| 15 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.163s | 200 in 0.163s |
| 16 | SMOKE /api/wp-reports/catalog | PASS | 0.112s | 200 in 0.112s |
| 17 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.13s | 200 in 0.13s |
| 18 | SMOKE /api/budget/categories | PASS | 0.113s | 200 in 0.113s |
| 19 | SMOKE /api/admin/backups | PASS | 0.11s | 200 in 0.11s |
| 20 | REGR detailed-analysis-default | PASS | 0.143s | 200 in 0.143s |
| 21 | REGR detailed-analysis-no-office | PASS | 0.135s | 200 in 0.135s |
| 22 | REGR detailed-analysis-supplier | PASS | 0.179s | 200 in 0.179s |
| 23 | REGR detailed-analysis-q1 | PASS | 0.163s | 200 in 0.163s |
| 24 | REGR money-snapshot | PASS | 0.107s | 200 in 0.107s |
| 25 | REGR net-profit-debug | PASS | 0.139s | 200 in 0.139s |
| 26 | REGR supplier-due-all | PASS | 0.157s | 200 in 0.157s |
| 27 | REGR supplier-due-checked | PASS | 0.119s | 200 in 0.119s |
| 28 | REGR payments-summary | PASS | 0.127s | 200 in 0.127s |
| 29 | REGR cashflow | PASS | 0.137s | 200 in 0.137s |
| 30 | REGR fin-summary-fy | PASS | 0.15s | 200 in 0.15s |
| 31 | REGR fin-summary-month | PASS | 0.189s | 200 in 0.189s |
| 32 | REGR profitability-fy | PASS | 0.147s | 200 in 0.147s |
| 33 | REGR stock-summary | PASS | 0.115s | 200 in 0.115s |
| 34 | REGR expense-summary | PASS | 0.135s | 200 in 0.135s |
| 35 | REGR expense-by-site | PASS | 0.111s | 200 in 0.111s |
| 36 | REGR inv-valuation | PASS | 0.146s | 200 in 0.146s |
| 37 | REGR inv-movement | PASS | 0.106s | 200 in 0.106s |
| 38 | REGR fd-summary | PASS | 0.11s | 200 in 0.11s |
| 39 | REGR wallet-balances | PASS | 0.122s | 200 in 0.122s |
| 40 | REGR st-summary | PASS | 0.185s | 200 in 0.185s |
| 41 | REGR p2-summary | PASS | 0.269s | 200 in 0.269s |
| 42 | REGR detailed-bills | PASS | 0.21s | 200 in 0.21s |
| 43 | REGR detailed-payments | PASS | 0.126s | 200 in 0.126s |
| 44 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.139s | Version 2.0.0, diff=0.0 |
| 45 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 46 | BUDGET categories GET | PASS | 0.183s | 200 in 0.183s |
| 47 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 48 | BUDGET monthly GET | PASS | 0.124s | 200 in 0.124s |
| 49 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 50 | PERF money-snapshot | PASS | 0.15s | 0.15s (base: 0.173s, delta: -13.3%) |
| 51 | PERF detailed-analysis | PASS | 0.133s | 0.133s (base: 0.178s, delta: -25.3%) |
| 52 | PERF summary | PASS | 0.13s | 0.13s (base: 0.136s, delta: -4.4%) |
| 53 | PERF bills?page=1&limit=25 | PASS | 0.13s | 0.13s (base: 0.147s, delta: -11.6%) |
| 54 | PERF summary?period=fy | PASS | 0.127s | 0.127s (base: 0.135s, delta: -5.9%) |
| 55 | PERF fd-summary | PASS | 0.125s | 0.125s (base: 0.124s, delta: +0.8%) |
| 56 | PERF due-summary | PASS | 0.12s | 0.12s (base: 0.141s, delta: -14.9%) |
| 57 | PERF valuation | PASS | 0.12s | 0.12s (base: 0.215s, delta: -44.2%) |
| 58 | PERF net-profit?debug=1 | PASS | 0.117s | 0.117s (base: 0.162s, delta: -27.8%) |
| 59 | PERF summary | PASS | 0.109s | 0.109s (base: 0.149s, delta: -26.8%) |
| 60 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/simple-reports/sites/money-snapshot | 0.15s | 0.173s | -13.3% |
| /api/simple-reports/company/detailed-analysis | 0.133s | 0.178s | -25.3% |
| /api/expense-reports/summary | 0.13s | 0.136s | -4.4% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.13s | 0.147s | -11.6% |
| /api/reports/financial/summary?period=fy | 0.127s | 0.135s | -5.9% |
| /api/fd-bg-reports/fd-summary | 0.125s | 0.124s | +0.8% |
| /api/simple-reports/suppliers/due-summary | 0.12s | 0.141s | -14.9% |
| /api/inventory-reports/valuation | 0.12s | 0.215s | -44.2% |
| /api/simple-reports/company/net-profit?debug=1 | 0.117s | 0.162s | -27.8% |
| /api/site-transfer-reports/summary | 0.109s | 0.149s | -26.8% |

## Gate: `canonical_integrity_gate.py` — Included in results above
