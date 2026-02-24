# NIGHTLY CI REPORT — 2026-02-25 02:01 IST
**Status: FAIL** | Total: 53 | Passed: 49 | Failed: 4 | Duration: 11.5s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 2 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 3 | SMOKE /api/health | PASS | 0.345s | 200 in 0.345s |
| 4 | SMOKE /api/sites | PASS | 0.305s | 200 in 0.305s |
| 5 | SMOKE /api/dashboard/stats | PASS | 0.133s | 200 in 0.133s |
| 6 | SMOKE /api/simple-reports/catalog | PASS | 0.163s | 200 in 0.163s |
| 7 | SMOKE /api/detailed-reports/catalog | PASS | 0.169s | 200 in 0.169s |
| 8 | SMOKE /api/expense-reports/catalog | PASS | 0.347s | 200 in 0.347s |
| 9 | SMOKE /api/inventory-reports/catalog | PASS | 0.163s | 200 in 0.163s |
| 10 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.129s | 200 in 0.129s |
| 11 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.122s | 200 in 0.122s |
| 12 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.13s | 200 in 0.13s |
| 13 | SMOKE /api/p2-reports/catalog | PASS | 0.272s | 200 in 0.272s |
| 14 | SMOKE /api/reports/catalog | PASS | 0.115s | 200 in 0.115s |
| 15 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.155s | 200 in 0.155s |
| 16 | SMOKE /api/wp-reports/catalog | PASS | 0.167s | 200 in 0.167s |
| 17 | REGR detailed-analysis-default | PASS | 0.13s | 200 in 0.13s |
| 18 | REGR detailed-analysis-no-office | PASS | 1.657s | 200 in 1.657s |
| 19 | REGR detailed-analysis-supplier | PASS | 0.173s | 200 in 0.173s |
| 20 | REGR detailed-analysis-q1 | PASS | 0.14s | 200 in 0.14s |
| 21 | REGR money-snapshot | PASS | 0.131s | 200 in 0.131s |
| 22 | REGR net-profit-debug | PASS | 0.127s | 200 in 0.127s |
| 23 | REGR supplier-due-all | PASS | 0.13s | 200 in 0.13s |
| 24 | REGR supplier-due-checked | PASS | 0.157s | 200 in 0.157s |
| 25 | REGR payments-summary | PASS | 0.189s | 200 in 0.189s |
| 26 | REGR cashflow | PASS | 0.124s | 200 in 0.124s |
| 27 | REGR fin-summary-fy | PASS | 0.146s | 200 in 0.146s |
| 28 | REGR fin-summary-month | PASS | 0.148s | 200 in 0.148s |
| 29 | REGR profitability-fy | PASS | 0.144s | 200 in 0.144s |
| 30 | REGR stock-summary | PASS | 0.152s | 200 in 0.152s |
| 31 | REGR expense-summary | PASS | 0.13s | 200 in 0.13s |
| 32 | REGR expense-by-site | PASS | 0.179s | 200 in 0.179s |
| 33 | REGR inv-valuation | PASS | 0.126s | 200 in 0.126s |
| 34 | REGR inv-movement | PASS | 0.196s | 200 in 0.196s |
| 35 | REGR fd-summary | PASS | 0.127s | 200 in 0.127s |
| 36 | REGR wallet-balances | PASS | 0.124s | 200 in 0.124s |
| 37 | REGR st-summary | PASS | 0.113s | 200 in 0.113s |
| 38 | REGR p2-summary | PASS | 0.123s | 200 in 0.123s |
| 39 | REGR detailed-bills | PASS | 0.145s | 200 in 0.145s |
| 40 | REGR detailed-payments | PASS | 0.153s | 200 in 0.153s |
| 41 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.134s | Version 2.0.0, diff=0.0 |
| 42 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 43 | PERF detailed-analysis | FAIL | 0.284s | 0.284s (base: 0.175s, delta: +62.3%) REGRESSION! |
| 44 | PERF bills?page=1&limit=25 | FAIL | 0.255s | 0.255s (base: 0.129s, delta: +97.7%) REGRESSION! |
| 45 | PERF money-snapshot | FAIL | 0.223s | 0.223s (base: 0.123s, delta: +81.3%) REGRESSION! |
| 46 | PERF valuation | FAIL | 0.209s | 0.209s (base: 0.134s, delta: +56.0%) REGRESSION! |
| 47 | PERF net-profit?debug=1 | PASS | 0.203s | 0.203s (base: 0.137s, delta: +48.2%) |
| 48 | PERF summary | PASS | 0.137s | 0.137s (base: 0.166s, delta: -17.5%) |
| 49 | PERF summary | PASS | 0.134s | 0.134s (base: 0.147s, delta: -8.8%) |
| 50 | PERF due-summary | PASS | 0.123s | 0.123s (base: 0.13s, delta: -5.4%) |
| 51 | PERF fd-summary | PASS | 0.123s | 0.123s (base: 0.154s, delta: -20.1%) |
| 52 | PERF summary?period=fy | PASS | 0.114s | 0.114s (base: 0.12s, delta: -5.0%) |
| 53 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/simple-reports/company/detailed-analysis | 0.284s | 0.175s | +62.3% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.255s | 0.129s | +97.7% |
| /api/simple-reports/sites/money-snapshot | 0.223s | 0.123s | +81.3% |
| /api/inventory-reports/valuation | 0.209s | 0.134s | +56.0% |
| /api/simple-reports/company/net-profit?debug=1 | 0.203s | 0.137s | +48.2% |
| /api/site-transfer-reports/summary | 0.137s | 0.166s | -17.5% |
| /api/expense-reports/summary | 0.134s | 0.147s | -8.8% |
| /api/simple-reports/suppliers/due-summary | 0.123s | 0.13s | -5.4% |
| /api/fd-bg-reports/fd-summary | 0.123s | 0.154s | -20.1% |
| /api/reports/financial/summary?period=fy | 0.114s | 0.12s | -5.0% |

## Gate: `canonical_integrity_gate.py` — Included in results above
