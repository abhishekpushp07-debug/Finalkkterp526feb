# NIGHTLY CI REPORT — 2026-02-26 01:48 IST
**Status: PASS** | Total: 62 | Passed: 62 | Failed: 0 | Duration: 19.8s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | PERF GUARD (COLLSCAN check) | PASS | - | 10 queries IXSCAN, ratio 1:1 |
| 2 | REPORT PARITY (R2 baseline) | PASS | - | 12 match, 0 mismatch |
| 3 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 4 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 5 | SMOKE /api/health | PASS | 0.182s | 200 in 0.182s |
| 6 | SMOKE /api/sites | PASS | 0.126s | 200 in 0.126s |
| 7 | SMOKE /api/dashboard/stats | PASS | 0.156s | 200 in 0.156s |
| 8 | SMOKE /api/simple-reports/catalog | PASS | 0.145s | 200 in 0.145s |
| 9 | SMOKE /api/detailed-reports/catalog | PASS | 0.164s | 200 in 0.164s |
| 10 | SMOKE /api/expense-reports/catalog | PASS | 0.326s | 200 in 0.326s |
| 11 | SMOKE /api/inventory-reports/catalog | PASS | 0.171s | 200 in 0.171s |
| 12 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.14s | 200 in 0.14s |
| 13 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.153s | 200 in 0.153s |
| 14 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.191s | 200 in 0.191s |
| 15 | SMOKE /api/p2-reports/catalog | PASS | 0.143s | 200 in 0.143s |
| 16 | SMOKE /api/reports/catalog | PASS | 0.197s | 200 in 0.197s |
| 17 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.156s | 200 in 0.156s |
| 18 | SMOKE /api/wp-reports/catalog | PASS | 0.168s | 200 in 0.168s |
| 19 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.221s | 200 in 0.221s |
| 20 | SMOKE /api/budget/categories | PASS | 0.187s | 200 in 0.187s |
| 21 | SMOKE /api/admin/backups | PASS | 0.184s | 200 in 0.184s |
| 22 | REGR detailed-analysis-default | PASS | 0.178s | 200 in 0.178s |
| 23 | REGR detailed-analysis-no-office | PASS | 0.153s | 200 in 0.153s |
| 24 | REGR detailed-analysis-supplier | PASS | 0.291s | 200 in 0.291s |
| 25 | REGR detailed-analysis-q1 | PASS | 0.249s | 200 in 0.249s |
| 26 | REGR money-snapshot | PASS | 0.142s | 200 in 0.142s |
| 27 | REGR net-profit-debug | PASS | 0.18s | 200 in 0.18s |
| 28 | REGR supplier-due-all | PASS | 0.161s | 200 in 0.161s |
| 29 | REGR supplier-due-checked | PASS | 0.134s | 200 in 0.134s |
| 30 | REGR payments-summary | PASS | 0.134s | 200 in 0.134s |
| 31 | REGR cashflow | PASS | 0.146s | 200 in 0.146s |
| 32 | REGR fin-summary-fy | PASS | 0.141s | 200 in 0.141s |
| 33 | REGR fin-summary-month | PASS | 0.237s | 200 in 0.237s |
| 34 | REGR profitability-fy | PASS | 0.165s | 200 in 0.165s |
| 35 | REGR stock-summary | PASS | 0.114s | 200 in 0.114s |
| 36 | REGR expense-summary | PASS | 0.107s | 200 in 0.107s |
| 37 | REGR expense-by-site | PASS | 0.138s | 200 in 0.138s |
| 38 | REGR inv-valuation | PASS | 0.111s | 200 in 0.111s |
| 39 | REGR inv-movement | PASS | 0.151s | 200 in 0.151s |
| 40 | REGR fd-summary | PASS | 0.226s | 200 in 0.226s |
| 41 | REGR wallet-balances | PASS | 0.147s | 200 in 0.147s |
| 42 | REGR st-summary | PASS | 0.135s | 200 in 0.135s |
| 43 | REGR p2-summary | PASS | 0.115s | 200 in 0.115s |
| 44 | REGR detailed-bills | PASS | 0.133s | 200 in 0.133s |
| 45 | REGR detailed-payments | PASS | 0.121s | 200 in 0.121s |
| 46 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.131s | Version 2.0.0, diff=0.0 |
| 47 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 48 | BUDGET categories GET | PASS | 0.147s | 200 in 0.147s |
| 49 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 50 | BUDGET monthly GET | PASS | 0.153s | 200 in 0.153s |
| 51 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 52 | PERF bills?page=1&limit=25 | PASS | 0.195s | 0.195s (base: 0.219s, delta: -11.0%) |
| 53 | PERF summary?period=fy | PASS | 0.181s | 0.181s (base: 0.124s, delta: +46.0%) |
| 54 | PERF summary | PASS | 0.181s | 0.181s (base: 0.167s, delta: +8.4%) |
| 55 | PERF money-snapshot | PASS | 0.174s | 0.174s (base: 0.134s, delta: +29.9%) |
| 56 | PERF summary | PASS | 0.146s | 0.146s (base: 0.164s, delta: -11.0%) |
| 57 | PERF detailed-analysis | PASS | 0.145s | 0.145s (base: 0.165s, delta: -12.1%) |
| 58 | PERF due-summary | PASS | 0.143s | 0.143s (base: 0.138s, delta: +3.6%) |
| 59 | PERF valuation | PASS | 0.127s | 0.127s (base: 0.205s, delta: -38.0%) |
| 60 | PERF fd-summary | PASS | 0.124s | 0.124s (base: 0.155s, delta: -20.0%) |
| 61 | PERF net-profit?debug=1 | PASS | 0.116s | 0.116s (base: 0.115s, delta: +0.9%) |
| 62 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/detailed-reports/bills?page=1&limit=25 | 0.195s | 0.219s | -11.0% |
| /api/reports/financial/summary?period=fy | 0.181s | 0.124s | +46.0% |
| /api/site-transfer-reports/summary | 0.181s | 0.167s | +8.4% |
| /api/simple-reports/sites/money-snapshot | 0.174s | 0.134s | +29.9% |
| /api/expense-reports/summary | 0.146s | 0.164s | -11.0% |
| /api/simple-reports/company/detailed-analysis | 0.145s | 0.165s | -12.1% |
| /api/simple-reports/suppliers/due-summary | 0.143s | 0.138s | +3.6% |
| /api/inventory-reports/valuation | 0.127s | 0.205s | -38.0% |
| /api/fd-bg-reports/fd-summary | 0.124s | 0.155s | -20.0% |
| /api/simple-reports/company/net-profit?debug=1 | 0.116s | 0.115s | +0.9% |

## Gate: `canonical_integrity_gate.py` — Included in results above
