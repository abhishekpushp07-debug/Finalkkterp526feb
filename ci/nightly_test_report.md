# NIGHTLY CI REPORT — 2026-02-25 02:02 IST
**Status: FAIL** | Total: 53 | Passed: 51 | Failed: 2 | Duration: 10.4s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 2 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 3 | SMOKE /api/health | PASS | 0.167s | 200 in 0.167s |
| 4 | SMOKE /api/sites | PASS | 0.459s | 200 in 0.459s |
| 5 | SMOKE /api/dashboard/stats | PASS | 0.157s | 200 in 0.157s |
| 6 | SMOKE /api/simple-reports/catalog | PASS | 0.14s | 200 in 0.14s |
| 7 | SMOKE /api/detailed-reports/catalog | PASS | 0.132s | 200 in 0.132s |
| 8 | SMOKE /api/expense-reports/catalog | PASS | 0.161s | 200 in 0.161s |
| 9 | SMOKE /api/inventory-reports/catalog | PASS | 0.151s | 200 in 0.151s |
| 10 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.164s | 200 in 0.164s |
| 11 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.125s | 200 in 0.125s |
| 12 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.177s | 200 in 0.177s |
| 13 | SMOKE /api/p2-reports/catalog | PASS | 0.153s | 200 in 0.153s |
| 14 | SMOKE /api/reports/catalog | PASS | 0.11s | 200 in 0.11s |
| 15 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.137s | 200 in 0.137s |
| 16 | SMOKE /api/wp-reports/catalog | PASS | 0.152s | 200 in 0.152s |
| 17 | REGR detailed-analysis-default | PASS | 0.14s | 200 in 0.14s |
| 18 | REGR detailed-analysis-no-office | PASS | 0.133s | 200 in 0.133s |
| 19 | REGR detailed-analysis-supplier | PASS | 0.155s | 200 in 0.155s |
| 20 | REGR detailed-analysis-q1 | PASS | 0.165s | 200 in 0.165s |
| 21 | REGR money-snapshot | PASS | 0.15s | 200 in 0.15s |
| 22 | REGR net-profit-debug | PASS | 0.152s | 200 in 0.152s |
| 23 | REGR supplier-due-all | PASS | 0.108s | 200 in 0.108s |
| 24 | REGR supplier-due-checked | PASS | 0.158s | 200 in 0.158s |
| 25 | REGR payments-summary | PASS | 0.115s | 200 in 0.115s |
| 26 | REGR cashflow | PASS | 0.197s | 200 in 0.197s |
| 27 | REGR fin-summary-fy | PASS | 0.187s | 200 in 0.187s |
| 28 | REGR fin-summary-month | PASS | 0.118s | 200 in 0.118s |
| 29 | REGR profitability-fy | PASS | 0.224s | 200 in 0.224s |
| 30 | REGR stock-summary | PASS | 0.177s | 200 in 0.177s |
| 31 | REGR expense-summary | PASS | 0.355s | 200 in 0.355s |
| 32 | REGR expense-by-site | PASS | 0.208s | 200 in 0.208s |
| 33 | REGR inv-valuation | PASS | 0.188s | 200 in 0.188s |
| 34 | REGR inv-movement | PASS | 0.14s | 200 in 0.14s |
| 35 | REGR fd-summary | PASS | 0.128s | 200 in 0.128s |
| 36 | REGR wallet-balances | PASS | 0.158s | 200 in 0.158s |
| 37 | REGR st-summary | PASS | 0.256s | 200 in 0.256s |
| 38 | REGR p2-summary | PASS | 0.221s | 200 in 0.221s |
| 39 | REGR detailed-bills | PASS | 0.152s | 200 in 0.152s |
| 40 | REGR detailed-payments | PASS | 0.28s | 200 in 0.28s |
| 41 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.129s | Version 2.0.0, diff=0.0 |
| 42 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 43 | PERF summary | FAIL | 0.4s | 0.4s (base: 0.147s, delta: +172.1%) REGRESSION! |
| 44 | PERF valuation | FAIL | 0.27s | 0.27s (base: 0.134s, delta: +101.5%) REGRESSION! |
| 45 | PERF money-snapshot | PASS | 0.199s | 0.199s (base: 0.123s, delta: +61.8%) |
| 46 | PERF due-summary | PASS | 0.176s | 0.176s (base: 0.13s, delta: +35.4%) |
| 47 | PERF detailed-analysis | PASS | 0.14s | 0.14s (base: 0.175s, delta: -20.0%) |
| 48 | PERF bills?page=1&limit=25 | PASS | 0.132s | 0.132s (base: 0.129s, delta: +2.3%) |
| 49 | PERF summary | PASS | 0.127s | 0.127s (base: 0.166s, delta: -23.5%) |
| 50 | PERF net-profit?debug=1 | PASS | 0.121s | 0.121s (base: 0.137s, delta: -11.7%) |
| 51 | PERF fd-summary | PASS | 0.119s | 0.119s (base: 0.154s, delta: -22.7%) |
| 52 | PERF summary?period=fy | PASS | 0.114s | 0.114s (base: 0.12s, delta: -5.0%) |
| 53 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/expense-reports/summary | 0.4s | 0.4s | +0.0% |
| /api/inventory-reports/valuation | 0.27s | 0.27s | +0.0% |
| /api/simple-reports/sites/money-snapshot | 0.199s | 0.199s | +0.0% |
| /api/simple-reports/suppliers/due-summary | 0.176s | 0.176s | +0.0% |
| /api/simple-reports/company/detailed-analysis | 0.14s | 0.14s | +0.0% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.132s | 0.132s | +0.0% |
| /api/site-transfer-reports/summary | 0.127s | 0.127s | +0.0% |
| /api/simple-reports/company/net-profit?debug=1 | 0.121s | 0.121s | +0.0% |
| /api/fd-bg-reports/fd-summary | 0.119s | 0.119s | +0.0% |
| /api/reports/financial/summary?period=fy | 0.114s | 0.114s | +0.0% |

## Gate: `canonical_integrity_gate.py` — Included in results above
