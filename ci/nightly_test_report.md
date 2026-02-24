# NIGHTLY CI REPORT — 2026-02-25 02:04 IST
**Status: PASS** | Total: 53 | Passed: 53 | Failed: 0 | Duration: 12.3s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 2 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 3 | SMOKE /api/health | PASS | 0.12s | 200 in 0.12s |
| 4 | SMOKE /api/sites | PASS | 0.126s | 200 in 0.126s |
| 5 | SMOKE /api/dashboard/stats | PASS | 0.139s | 200 in 0.139s |
| 6 | SMOKE /api/simple-reports/catalog | PASS | 0.179s | 200 in 0.179s |
| 7 | SMOKE /api/detailed-reports/catalog | PASS | 0.128s | 200 in 0.128s |
| 8 | SMOKE /api/expense-reports/catalog | PASS | 0.146s | 200 in 0.146s |
| 9 | SMOKE /api/inventory-reports/catalog | PASS | 0.133s | 200 in 0.133s |
| 10 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.115s | 200 in 0.115s |
| 11 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.127s | 200 in 0.127s |
| 12 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.161s | 200 in 0.161s |
| 13 | SMOKE /api/p2-reports/catalog | PASS | 0.114s | 200 in 0.114s |
| 14 | SMOKE /api/reports/catalog | PASS | 0.202s | 200 in 0.202s |
| 15 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.125s | 200 in 0.125s |
| 16 | SMOKE /api/wp-reports/catalog | PASS | 0.127s | 200 in 0.127s |
| 17 | REGR detailed-analysis-default | PASS | 0.147s | 200 in 0.147s |
| 18 | REGR detailed-analysis-no-office | PASS | 0.183s | 200 in 0.183s |
| 19 | REGR detailed-analysis-supplier | PASS | 0.149s | 200 in 0.149s |
| 20 | REGR detailed-analysis-q1 | PASS | 0.157s | 200 in 0.157s |
| 21 | REGR money-snapshot | PASS | 0.129s | 200 in 0.129s |
| 22 | REGR net-profit-debug | PASS | 0.233s | 200 in 0.233s |
| 23 | REGR supplier-due-all | PASS | 0.128s | 200 in 0.128s |
| 24 | REGR supplier-due-checked | PASS | 0.165s | 200 in 0.165s |
| 25 | REGR payments-summary | PASS | 0.189s | 200 in 0.189s |
| 26 | REGR cashflow | PASS | 0.169s | 200 in 0.169s |
| 27 | REGR fin-summary-fy | PASS | 0.192s | 200 in 0.192s |
| 28 | REGR fin-summary-month | PASS | 0.147s | 200 in 0.147s |
| 29 | REGR profitability-fy | PASS | 0.12s | 200 in 0.12s |
| 30 | REGR stock-summary | PASS | 0.126s | 200 in 0.126s |
| 31 | REGR expense-summary | PASS | 0.116s | 200 in 0.116s |
| 32 | REGR expense-by-site | PASS | 0.166s | 200 in 0.166s |
| 33 | REGR inv-valuation | PASS | 0.142s | 200 in 0.142s |
| 34 | REGR inv-movement | PASS | 0.183s | 200 in 0.183s |
| 35 | REGR fd-summary | PASS | 0.121s | 200 in 0.121s |
| 36 | REGR wallet-balances | PASS | 0.137s | 200 in 0.137s |
| 37 | REGR st-summary | PASS | 0.119s | 200 in 0.119s |
| 38 | REGR p2-summary | PASS | 0.15s | 200 in 0.15s |
| 39 | REGR detailed-bills | PASS | 0.125s | 200 in 0.125s |
| 40 | REGR detailed-payments | PASS | 0.109s | 200 in 0.109s |
| 41 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.133s | Version 2.0.0, diff=0.0 |
| 42 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 43 | PERF bills?page=1&limit=25 | PASS | 0.173s | 0.173s (base: 0.147s, delta: +17.7%) |
| 44 | PERF summary | PASS | 0.152s | 0.152s (base: 0.149s, delta: +2.0%) |
| 45 | PERF money-snapshot | PASS | 0.148s | 0.148s (base: 0.173s, delta: -14.5%) |
| 46 | PERF due-summary | PASS | 0.148s | 0.148s (base: 0.141s, delta: +5.0%) |
| 47 | PERF net-profit?debug=1 | PASS | 0.146s | 0.146s (base: 0.162s, delta: -9.9%) |
| 48 | PERF summary?period=fy | PASS | 0.136s | 0.136s (base: 0.135s, delta: +0.7%) |
| 49 | PERF detailed-analysis | PASS | 0.13s | 0.13s (base: 0.178s, delta: -27.0%) |
| 50 | PERF summary | PASS | 0.125s | 0.125s (base: 0.136s, delta: -8.1%) |
| 51 | PERF valuation | PASS | 0.119s | 0.119s (base: 0.215s, delta: -44.7%) |
| 52 | PERF fd-summary | PASS | 0.114s | 0.114s (base: 0.124s, delta: -8.1%) |
| 53 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/detailed-reports/bills?page=1&limit=25 | 0.173s | 0.147s | +17.7% |
| /api/site-transfer-reports/summary | 0.152s | 0.149s | +2.0% |
| /api/simple-reports/sites/money-snapshot | 0.148s | 0.173s | -14.5% |
| /api/simple-reports/suppliers/due-summary | 0.148s | 0.141s | +5.0% |
| /api/simple-reports/company/net-profit?debug=1 | 0.146s | 0.162s | -9.9% |
| /api/reports/financial/summary?period=fy | 0.136s | 0.135s | +0.7% |
| /api/simple-reports/company/detailed-analysis | 0.13s | 0.178s | -27.0% |
| /api/expense-reports/summary | 0.125s | 0.136s | -8.1% |
| /api/inventory-reports/valuation | 0.119s | 0.215s | -44.7% |
| /api/fd-bg-reports/fd-summary | 0.114s | 0.124s | -8.1% |

## Gate: `canonical_integrity_gate.py` — Included in results above
