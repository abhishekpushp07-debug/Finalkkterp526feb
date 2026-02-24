# NIGHTLY CI REPORT — 2026-02-25 01:46 IST
**Status: PASS** | Total: 53 | Passed: 53 | Failed: 0 | Duration: 9.1s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 2 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 3 | SMOKE /api/health | PASS | 0.111s | 200 in 0.111s |
| 4 | SMOKE /api/sites | PASS | 0.126s | 200 in 0.126s |
| 5 | SMOKE /api/dashboard/stats | PASS | 0.131s | 200 in 0.131s |
| 6 | SMOKE /api/simple-reports/catalog | PASS | 0.115s | 200 in 0.115s |
| 7 | SMOKE /api/detailed-reports/catalog | PASS | 0.142s | 200 in 0.142s |
| 8 | SMOKE /api/expense-reports/catalog | PASS | 0.146s | 200 in 0.146s |
| 9 | SMOKE /api/inventory-reports/catalog | PASS | 0.114s | 200 in 0.114s |
| 10 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.196s | 200 in 0.196s |
| 11 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.132s | 200 in 0.132s |
| 12 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.113s | 200 in 0.113s |
| 13 | SMOKE /api/p2-reports/catalog | PASS | 0.406s | 200 in 0.406s |
| 14 | SMOKE /api/reports/catalog | PASS | 0.116s | 200 in 0.116s |
| 15 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.112s | 200 in 0.112s |
| 16 | SMOKE /api/wp-reports/catalog | PASS | 0.128s | 200 in 0.128s |
| 17 | REGR detailed-analysis-default | PASS | 0.296s | 200 in 0.296s |
| 18 | REGR detailed-analysis-no-office | PASS | 0.147s | 200 in 0.147s |
| 19 | REGR detailed-analysis-supplier | PASS | 0.15s | 200 in 0.15s |
| 20 | REGR detailed-analysis-q1 | PASS | 0.139s | 200 in 0.139s |
| 21 | REGR money-snapshot | PASS | 0.118s | 200 in 0.118s |
| 22 | REGR net-profit-debug | PASS | 0.302s | 200 in 0.302s |
| 23 | REGR supplier-due-all | PASS | 0.154s | 200 in 0.154s |
| 24 | REGR supplier-due-checked | PASS | 0.13s | 200 in 0.13s |
| 25 | REGR payments-summary | PASS | 0.151s | 200 in 0.151s |
| 26 | REGR cashflow | PASS | 0.148s | 200 in 0.148s |
| 27 | REGR fin-summary-fy | PASS | 0.118s | 200 in 0.118s |
| 28 | REGR fin-summary-month | PASS | 0.191s | 200 in 0.191s |
| 29 | REGR profitability-fy | PASS | 0.143s | 200 in 0.143s |
| 30 | REGR stock-summary | PASS | 0.155s | 200 in 0.155s |
| 31 | REGR expense-summary | PASS | 0.137s | 200 in 0.137s |
| 32 | REGR expense-by-site | PASS | 0.139s | 200 in 0.139s |
| 33 | REGR inv-valuation | PASS | 0.142s | 200 in 0.142s |
| 34 | REGR inv-movement | PASS | 0.147s | 200 in 0.147s |
| 35 | REGR fd-summary | PASS | 0.123s | 200 in 0.123s |
| 36 | REGR wallet-balances | PASS | 0.101s | 200 in 0.101s |
| 37 | REGR st-summary | PASS | 0.116s | 200 in 0.116s |
| 38 | REGR p2-summary | PASS | 0.116s | 200 in 0.116s |
| 39 | REGR detailed-bills | PASS | 0.151s | 200 in 0.151s |
| 40 | REGR detailed-payments | PASS | 0.133s | 200 in 0.133s |
| 41 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.116s | Version 2.0.0, diff=0.0 |
| 42 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 43 | PERF detailed-analysis | PASS | 0.175s | 0.175s (base: 0.129s, delta: +35.7%) |
| 44 | PERF summary | PASS | 0.166s | 0.166s (base: 0.162s, delta: +2.5%) |
| 45 | PERF fd-summary | PASS | 0.154s | 0.154s (base: 0.126s, delta: +22.2%) |
| 46 | PERF summary | PASS | 0.147s | 0.147s (base: 0.123s, delta: +19.5%) |
| 47 | PERF net-profit?debug=1 | PASS | 0.137s | 0.137s (base: 0.152s, delta: -9.9%) |
| 48 | PERF valuation | PASS | 0.134s | 0.134s (base: 0.224s, delta: -40.2%) |
| 49 | PERF due-summary | PASS | 0.13s | 0.13s (base: 0.115s, delta: +13.0%) |
| 50 | PERF bills?page=1&limit=25 | PASS | 0.129s | 0.129s (base: 0.174s, delta: -25.9%) |
| 51 | PERF money-snapshot | PASS | 0.123s | 0.123s (base: 0.189s, delta: -34.9%) |
| 52 | PERF summary?period=fy | PASS | 0.12s | 0.12s (base: 0.109s, delta: +10.1%) |
| 53 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/simple-reports/company/detailed-analysis | 0.175s | 0.175s | +0.0% |
| /api/site-transfer-reports/summary | 0.166s | 0.166s | +0.0% |
| /api/fd-bg-reports/fd-summary | 0.154s | 0.154s | +0.0% |
| /api/expense-reports/summary | 0.147s | 0.147s | +0.0% |
| /api/simple-reports/company/net-profit?debug=1 | 0.137s | 0.137s | +0.0% |
| /api/inventory-reports/valuation | 0.134s | 0.134s | +0.0% |
| /api/simple-reports/suppliers/due-summary | 0.13s | 0.13s | +0.0% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.129s | 0.129s | +0.0% |
| /api/simple-reports/sites/money-snapshot | 0.123s | 0.123s | +0.0% |
| /api/reports/financial/summary?period=fy | 0.12s | 0.12s | +0.0% |

## Gate: `canonical_integrity_gate.py` — Included in results above
