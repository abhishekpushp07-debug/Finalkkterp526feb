# NIGHTLY CI REPORT — 2026-02-25 01:45 IST
**Status: FAIL** | Total: 53 | Passed: 52 | Failed: 1 | Duration: 10.6s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | Python syntax check (ruff E9/F63/F7/F82) | FAIL | - |  |
| 2 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 3 | SMOKE /api/health | PASS | 0.138s | 200 in 0.138s |
| 4 | SMOKE /api/sites | PASS | 0.165s | 200 in 0.165s |
| 5 | SMOKE /api/dashboard/stats | PASS | 0.127s | 200 in 0.127s |
| 6 | SMOKE /api/simple-reports/catalog | PASS | 0.135s | 200 in 0.135s |
| 7 | SMOKE /api/detailed-reports/catalog | PASS | 0.156s | 200 in 0.156s |
| 8 | SMOKE /api/expense-reports/catalog | PASS | 0.147s | 200 in 0.147s |
| 9 | SMOKE /api/inventory-reports/catalog | PASS | 0.119s | 200 in 0.119s |
| 10 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.145s | 200 in 0.145s |
| 11 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.181s | 200 in 0.181s |
| 12 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.13s | 200 in 0.13s |
| 13 | SMOKE /api/p2-reports/catalog | PASS | 0.12s | 200 in 0.12s |
| 14 | SMOKE /api/reports/catalog | PASS | 0.157s | 200 in 0.157s |
| 15 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.123s | 200 in 0.123s |
| 16 | SMOKE /api/wp-reports/catalog | PASS | 0.191s | 200 in 0.191s |
| 17 | REGR detailed-analysis-default | PASS | 0.133s | 200 in 0.133s |
| 18 | REGR detailed-analysis-no-office | PASS | 0.241s | 200 in 0.241s |
| 19 | REGR detailed-analysis-supplier | PASS | 0.145s | 200 in 0.145s |
| 20 | REGR detailed-analysis-q1 | PASS | 0.125s | 200 in 0.125s |
| 21 | REGR money-snapshot | PASS | 0.128s | 200 in 0.128s |
| 22 | REGR net-profit-debug | PASS | 0.156s | 200 in 0.156s |
| 23 | REGR supplier-due-all | PASS | 0.132s | 200 in 0.132s |
| 24 | REGR supplier-due-checked | PASS | 0.306s | 200 in 0.306s |
| 25 | REGR payments-summary | PASS | 0.116s | 200 in 0.116s |
| 26 | REGR cashflow | PASS | 0.152s | 200 in 0.152s |
| 27 | REGR fin-summary-fy | PASS | 0.13s | 200 in 0.13s |
| 28 | REGR fin-summary-month | PASS | 0.2s | 200 in 0.2s |
| 29 | REGR profitability-fy | PASS | 0.134s | 200 in 0.134s |
| 30 | REGR stock-summary | PASS | 0.154s | 200 in 0.154s |
| 31 | REGR expense-summary | PASS | 0.14s | 200 in 0.14s |
| 32 | REGR expense-by-site | PASS | 0.125s | 200 in 0.125s |
| 33 | REGR inv-valuation | PASS | 0.127s | 200 in 0.127s |
| 34 | REGR inv-movement | PASS | 0.151s | 200 in 0.151s |
| 35 | REGR fd-summary | PASS | 0.151s | 200 in 0.151s |
| 36 | REGR wallet-balances | PASS | 0.184s | 200 in 0.184s |
| 37 | REGR st-summary | PASS | 0.25s | 200 in 0.25s |
| 38 | REGR p2-summary | PASS | 0.116s | 200 in 0.116s |
| 39 | REGR detailed-bills | PASS | 0.228s | 200 in 0.228s |
| 40 | REGR detailed-payments | PASS | 0.101s | 200 in 0.101s |
| 41 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.161s | Version 2.0.0, diff=0.0 |
| 42 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 43 | PERF valuation | PASS | 0.224s | 0.224s (base: 0.224s, delta: +0.0%) |
| 44 | PERF money-snapshot | PASS | 0.189s | 0.189s (base: 0.189s, delta: +0.0%) |
| 45 | PERF bills?page=1&limit=25 | PASS | 0.174s | 0.174s (base: 0.174s, delta: +0.0%) |
| 46 | PERF summary | PASS | 0.162s | 0.162s (base: 0.162s, delta: +0.0%) |
| 47 | PERF net-profit?debug=1 | PASS | 0.152s | 0.152s (base: 0.152s, delta: +0.0%) |
| 48 | PERF detailed-analysis | PASS | 0.129s | 0.129s (base: 0.129s, delta: +0.0%) |
| 49 | PERF fd-summary | PASS | 0.126s | 0.126s (base: 0.126s, delta: +0.0%) |
| 50 | PERF summary | PASS | 0.123s | 0.123s (base: 0.123s, delta: +0.0%) |
| 51 | PERF due-summary | PASS | 0.115s | 0.115s (base: 0.115s, delta: +0.0%) |
| 52 | PERF summary?period=fy | PASS | 0.109s | 0.109s (base: 0.109s, delta: +0.0%) |
| 53 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/inventory-reports/valuation | 0.224s | 0.224s | +0.0% |
| /api/simple-reports/sites/money-snapshot | 0.189s | 0.189s | +0.0% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.174s | 0.174s | +0.0% |
| /api/site-transfer-reports/summary | 0.162s | 0.162s | +0.0% |
| /api/simple-reports/company/net-profit?debug=1 | 0.152s | 0.152s | +0.0% |
| /api/simple-reports/company/detailed-analysis | 0.129s | 0.129s | +0.0% |
| /api/fd-bg-reports/fd-summary | 0.126s | 0.126s | +0.0% |
| /api/expense-reports/summary | 0.123s | 0.123s | +0.0% |
| /api/simple-reports/suppliers/due-summary | 0.115s | 0.115s | +0.0% |
| /api/reports/financial/summary?period=fy | 0.109s | 0.109s | +0.0% |

## Gate: `canonical_integrity_gate.py` — Included in results above
