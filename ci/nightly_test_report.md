# NIGHTLY CI REPORT — 2026-02-25 19:40 IST
**Status: FAIL** | Total: 60 | Passed: 59 | Failed: 1 | Duration: 74.2s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 2 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 3 | SMOKE /api/health | PASS | 0.139s | 200 in 0.139s |
| 4 | SMOKE /api/sites | PASS | 0.111s | 200 in 0.111s |
| 5 | SMOKE /api/dashboard/stats | PASS | 0.112s | 200 in 0.112s |
| 6 | SMOKE /api/simple-reports/catalog | PASS | 0.109s | 200 in 0.109s |
| 7 | SMOKE /api/detailed-reports/catalog | PASS | 0.112s | 200 in 0.112s |
| 8 | SMOKE /api/expense-reports/catalog | PASS | 0.131s | 200 in 0.131s |
| 9 | SMOKE /api/inventory-reports/catalog | PASS | 0.11s | 200 in 0.11s |
| 10 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.142s | 200 in 0.142s |
| 11 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.109s | 200 in 0.109s |
| 12 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.343s | 200 in 0.343s |
| 13 | SMOKE /api/p2-reports/catalog | PASS | 0.122s | 200 in 0.122s |
| 14 | SMOKE /api/reports/catalog | PASS | 0.139s | 200 in 0.139s |
| 15 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.129s | 200 in 0.129s |
| 16 | SMOKE /api/wp-reports/catalog | PASS | 0.123s | 200 in 0.123s |
| 17 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.146s | 200 in 0.146s |
| 18 | SMOKE /api/budget/categories | PASS | 0.144s | 200 in 0.144s |
| 19 | SMOKE /api/admin/backups | PASS | 0.113s | 200 in 0.113s |
| 20 | REGR detailed-analysis-default | PASS | 0.143s | 200 in 0.143s |
| 21 | REGR detailed-analysis-no-office | PASS | 0.146s | 200 in 0.146s |
| 22 | REGR detailed-analysis-supplier | PASS | 0.133s | 200 in 0.133s |
| 23 | REGR detailed-analysis-q1 | PASS | 0.243s | 200 in 0.243s |
| 24 | REGR money-snapshot | PASS | 0.151s | 200 in 0.151s |
| 25 | REGR net-profit-debug | PASS | 0.151s | 200 in 0.151s |
| 26 | REGR supplier-due-all | PASS | 0.128s | 200 in 0.128s |
| 27 | REGR supplier-due-checked | PASS | 0.218s | 200 in 0.218s |
| 28 | REGR payments-summary | PASS | 0.113s | 200 in 0.113s |
| 29 | REGR cashflow | PASS | 0.125s | 200 in 0.125s |
| 30 | REGR fin-summary-fy | PASS | 0.117s | 200 in 0.117s |
| 31 | REGR fin-summary-month | PASS | 0.138s | 200 in 0.138s |
| 32 | REGR profitability-fy | PASS | 0.164s | 200 in 0.164s |
| 33 | REGR stock-summary | PASS | 0.138s | 200 in 0.138s |
| 34 | REGR expense-summary | PASS | 0.148s | 200 in 0.148s |
| 35 | REGR expense-by-site | PASS | 0.135s | 200 in 0.135s |
| 36 | REGR inv-valuation | PASS | 0.114s | 200 in 0.114s |
| 37 | REGR inv-movement | PASS | 0.129s | 200 in 0.129s |
| 38 | REGR fd-summary | PASS | 0.126s | 200 in 0.126s |
| 39 | REGR wallet-balances | PASS | 0.113s | 200 in 0.113s |
| 40 | REGR st-summary | PASS | 0.13s | 200 in 0.13s |
| 41 | REGR p2-summary | PASS | 0.156s | 200 in 0.156s |
| 42 | REGR detailed-bills | PASS | 0.128s | 200 in 0.128s |
| 43 | REGR detailed-payments | PASS | 0.129s | 200 in 0.129s |
| 44 | CANONICAL net-profit v2.0.0 + reconciliation=0 | FAIL | 30.013s | FAIL: curl failed:  |
| 45 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 46 | BUDGET categories GET | PASS | 0.181s | 200 in 0.181s |
| 47 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 48 | BUDGET monthly GET | PASS | 0.151s | 200 in 0.151s |
| 49 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 50 | PERF detailed-analysis | PASS | 0.255s | 0.255s (base: 0.178s, delta: +43.3%) |
| 51 | PERF valuation | PASS | 0.158s | 0.158s (base: 0.215s, delta: -26.5%) |
| 52 | PERF due-summary | PASS | 0.134s | 0.134s (base: 0.141s, delta: -5.0%) |
| 53 | PERF net-profit?debug=1 | PASS | 0.133s | 0.133s (base: 0.162s, delta: -17.9%) |
| 54 | PERF money-snapshot | PASS | 0.133s | 0.133s (base: 0.173s, delta: -23.1%) |
| 55 | PERF bills?page=1&limit=25 | PASS | 0.132s | 0.132s (base: 0.147s, delta: -10.2%) |
| 56 | PERF summary | PASS | 0.128s | 0.128s (base: 0.149s, delta: -14.1%) |
| 57 | PERF summary?period=fy | PASS | 0.122s | 0.122s (base: 0.135s, delta: -9.6%) |
| 58 | PERF fd-summary | PASS | 0.118s | 0.118s (base: 0.124s, delta: -4.8%) |
| 59 | PERF summary | PASS | 0.113s | 0.113s (base: 0.136s, delta: -16.9%) |
| 60 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/simple-reports/company/detailed-analysis | 0.255s | 0.178s | +43.3% |
| /api/inventory-reports/valuation | 0.158s | 0.215s | -26.5% |
| /api/simple-reports/suppliers/due-summary | 0.134s | 0.141s | -5.0% |
| /api/simple-reports/company/net-profit?debug=1 | 0.133s | 0.162s | -17.9% |
| /api/simple-reports/sites/money-snapshot | 0.133s | 0.173s | -23.1% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.132s | 0.147s | -10.2% |
| /api/site-transfer-reports/summary | 0.128s | 0.149s | -14.1% |
| /api/reports/financial/summary?period=fy | 0.122s | 0.135s | -9.6% |
| /api/fd-bg-reports/fd-summary | 0.118s | 0.124s | -4.8% |
| /api/expense-reports/summary | 0.113s | 0.136s | -16.9% |

## Gate: `canonical_integrity_gate.py` — Included in results above
