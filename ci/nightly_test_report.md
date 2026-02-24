# NIGHTLY CI REPORT — 2026-02-25 02:03 IST
**Status: PASS** | Total: 53 | Passed: 53 | Failed: 0 | Duration: 45.1s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 2 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 3 | SMOKE /api/health | PASS | 4.223s | 200 in 4.223s |
| 4 | SMOKE /api/sites | PASS | 16.208s | 200 in 16.208s |
| 5 | SMOKE /api/dashboard/stats | PASS | 0.145s | 200 in 0.145s |
| 6 | SMOKE /api/simple-reports/catalog | PASS | 0.153s | 200 in 0.153s |
| 7 | SMOKE /api/detailed-reports/catalog | PASS | 0.13s | 200 in 0.13s |
| 8 | SMOKE /api/expense-reports/catalog | PASS | 0.149s | 200 in 0.149s |
| 9 | SMOKE /api/inventory-reports/catalog | PASS | 0.17s | 200 in 0.17s |
| 10 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.112s | 200 in 0.112s |
| 11 | SMOKE /api/roznamcha-reports/catalog | PASS | 3.337s | 200 in 3.337s |
| 12 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.123s | 200 in 0.123s |
| 13 | SMOKE /api/p2-reports/catalog | PASS | 0.164s | 200 in 0.164s |
| 14 | SMOKE /api/reports/catalog | PASS | 0.133s | 200 in 0.133s |
| 15 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.245s | 200 in 0.245s |
| 16 | SMOKE /api/wp-reports/catalog | PASS | 0.186s | 200 in 0.186s |
| 17 | REGR detailed-analysis-default | PASS | 0.197s | 200 in 0.197s |
| 18 | REGR detailed-analysis-no-office | PASS | 0.155s | 200 in 0.155s |
| 19 | REGR detailed-analysis-supplier | PASS | 0.205s | 200 in 0.205s |
| 20 | REGR detailed-analysis-q1 | PASS | 0.135s | 200 in 0.135s |
| 21 | REGR money-snapshot | PASS | 0.136s | 200 in 0.136s |
| 22 | REGR net-profit-debug | PASS | 0.13s | 200 in 0.13s |
| 23 | REGR supplier-due-all | PASS | 0.113s | 200 in 0.113s |
| 24 | REGR supplier-due-checked | PASS | 0.134s | 200 in 0.134s |
| 25 | REGR payments-summary | PASS | 0.174s | 200 in 0.174s |
| 26 | REGR cashflow | PASS | 0.14s | 200 in 0.14s |
| 27 | REGR fin-summary-fy | PASS | 0.155s | 200 in 0.155s |
| 28 | REGR fin-summary-month | PASS | 0.153s | 200 in 0.153s |
| 29 | REGR profitability-fy | PASS | 0.159s | 200 in 0.159s |
| 30 | REGR stock-summary | PASS | 0.171s | 200 in 0.171s |
| 31 | REGR expense-summary | PASS | 0.14s | 200 in 0.14s |
| 32 | REGR expense-by-site | PASS | 0.154s | 200 in 0.154s |
| 33 | REGR inv-valuation | PASS | 0.122s | 200 in 0.122s |
| 34 | REGR inv-movement | PASS | 0.142s | 200 in 0.142s |
| 35 | REGR fd-summary | PASS | 0.122s | 200 in 0.122s |
| 36 | REGR wallet-balances | PASS | 0.183s | 200 in 0.183s |
| 37 | REGR st-summary | PASS | 0.124s | 200 in 0.124s |
| 38 | REGR p2-summary | PASS | 0.124s | 200 in 0.124s |
| 39 | REGR detailed-bills | PASS | 0.629s | 200 in 0.629s |
| 40 | REGR detailed-payments | PASS | 0.178s | 200 in 0.178s |
| 41 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.299s | Version 2.0.0, diff=0.0 |
| 42 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 43 | PERF valuation | PASS | 0.215s | 0.215s (base: 0.27s, delta: -20.4%) |
| 44 | PERF detailed-analysis | PASS | 0.178s | 0.178s (base: 0.14s, delta: +27.1%) |
| 45 | PERF money-snapshot | PASS | 0.173s | 0.173s (base: 0.199s, delta: -13.1%) |
| 46 | PERF net-profit?debug=1 | PASS | 0.162s | 0.162s (base: 0.121s, delta: +33.9%) |
| 47 | PERF summary | PASS | 0.149s | 0.149s (base: 0.127s, delta: +17.3%) |
| 48 | PERF bills?page=1&limit=25 | PASS | 0.147s | 0.147s (base: 0.132s, delta: +11.4%) |
| 49 | PERF due-summary | PASS | 0.141s | 0.141s (base: 0.176s, delta: -19.9%) |
| 50 | PERF summary | PASS | 0.136s | 0.136s (base: 0.4s, delta: -66.0%) |
| 51 | PERF summary?period=fy | PASS | 0.135s | 0.135s (base: 0.114s, delta: +18.4%) |
| 52 | PERF fd-summary | PASS | 0.124s | 0.124s (base: 0.119s, delta: +4.2%) |
| 53 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/inventory-reports/valuation | 0.215s | 0.215s | +0.0% |
| /api/simple-reports/company/detailed-analysis | 0.178s | 0.178s | +0.0% |
| /api/simple-reports/sites/money-snapshot | 0.173s | 0.173s | +0.0% |
| /api/simple-reports/company/net-profit?debug=1 | 0.162s | 0.162s | +0.0% |
| /api/site-transfer-reports/summary | 0.149s | 0.149s | +0.0% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.147s | 0.147s | +0.0% |
| /api/simple-reports/suppliers/due-summary | 0.141s | 0.141s | +0.0% |
| /api/expense-reports/summary | 0.136s | 0.136s | +0.0% |
| /api/reports/financial/summary?period=fy | 0.135s | 0.135s | +0.0% |
| /api/fd-bg-reports/fd-summary | 0.124s | 0.124s | +0.0% |

## Gate: `canonical_integrity_gate.py` — Included in results above
