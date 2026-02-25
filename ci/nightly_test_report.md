# NIGHTLY CI REPORT — 2026-02-25 20:32 IST
**Status: FAIL** | Total: 61 | Passed: 60 | Failed: 1 | Duration: 19.3s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | PERF GUARD (COLLSCAN check) | PASS | - | 10 queries IXSCAN, ratio 1:1 |
| 2 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 3 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 4 | SMOKE /api/health | PASS | 0.395s | 200 in 0.395s |
| 5 | SMOKE /api/sites | PASS | 0.113s | 200 in 0.113s |
| 6 | SMOKE /api/dashboard/stats | PASS | 0.154s | 200 in 0.154s |
| 7 | SMOKE /api/simple-reports/catalog | PASS | 0.254s | 200 in 0.254s |
| 8 | SMOKE /api/detailed-reports/catalog | PASS | 0.209s | 200 in 0.209s |
| 9 | SMOKE /api/expense-reports/catalog | PASS | 0.128s | 200 in 0.128s |
| 10 | SMOKE /api/inventory-reports/catalog | PASS | 0.211s | 200 in 0.211s |
| 11 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.202s | 200 in 0.202s |
| 12 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.189s | 200 in 0.189s |
| 13 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.115s | 200 in 0.115s |
| 14 | SMOKE /api/p2-reports/catalog | PASS | 0.168s | 200 in 0.168s |
| 15 | SMOKE /api/reports/catalog | PASS | 0.146s | 200 in 0.146s |
| 16 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.169s | 200 in 0.169s |
| 17 | SMOKE /api/wp-reports/catalog | PASS | 0.129s | 200 in 0.129s |
| 18 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.189s | 200 in 0.189s |
| 19 | SMOKE /api/budget/categories | PASS | 0.198s | 200 in 0.198s |
| 20 | SMOKE /api/admin/backups | PASS | 0.183s | 200 in 0.183s |
| 21 | REGR detailed-analysis-default | PASS | 0.287s | 200 in 0.287s |
| 22 | REGR detailed-analysis-no-office | PASS | 0.47s | 200 in 0.47s |
| 23 | REGR detailed-analysis-supplier | PASS | 0.151s | 200 in 0.151s |
| 24 | REGR detailed-analysis-q1 | PASS | 0.364s | 200 in 0.364s |
| 25 | REGR money-snapshot | PASS | 0.133s | 200 in 0.133s |
| 26 | REGR net-profit-debug | PASS | 0.265s | 200 in 0.265s |
| 27 | REGR supplier-due-all | PASS | 0.128s | 200 in 0.128s |
| 28 | REGR supplier-due-checked | PASS | 0.139s | 200 in 0.139s |
| 29 | REGR payments-summary | PASS | 0.161s | 200 in 0.161s |
| 30 | REGR cashflow | PASS | 0.14s | 200 in 0.14s |
| 31 | REGR fin-summary-fy | PASS | 0.256s | 200 in 0.256s |
| 32 | REGR fin-summary-month | PASS | 0.134s | 200 in 0.134s |
| 33 | REGR profitability-fy | PASS | 0.201s | 200 in 0.201s |
| 34 | REGR stock-summary | PASS | 0.113s | 200 in 0.113s |
| 35 | REGR expense-summary | PASS | 0.123s | 200 in 0.123s |
| 36 | REGR expense-by-site | PASS | 0.171s | 200 in 0.171s |
| 37 | REGR inv-valuation | PASS | 0.159s | 200 in 0.159s |
| 38 | REGR inv-movement | PASS | 0.204s | 200 in 0.204s |
| 39 | REGR fd-summary | PASS | 0.118s | 200 in 0.118s |
| 40 | REGR wallet-balances | PASS | 0.149s | 200 in 0.149s |
| 41 | REGR st-summary | PASS | 0.238s | 200 in 0.238s |
| 42 | REGR p2-summary | PASS | 0.208s | 200 in 0.208s |
| 43 | REGR detailed-bills | PASS | 0.149s | 200 in 0.149s |
| 44 | REGR detailed-payments | PASS | 0.195s | 200 in 0.195s |
| 45 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.152s | Version 2.0.0, diff=0.0 |
| 46 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 47 | BUDGET categories GET | PASS | 0.162s | 200 in 0.162s |
| 48 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 49 | BUDGET monthly GET | PASS | 0.176s | 200 in 0.176s |
| 50 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 51 | PERF money-snapshot | PASS | 0.235s | 0.235s (base: 0.173s, delta: +35.8%) |
| 52 | PERF bills?page=1&limit=25 | PASS | 0.206s | 0.206s (base: 0.147s, delta: +40.1%) |
| 53 | PERF net-profit?debug=1 | PASS | 0.156s | 0.156s (base: 0.162s, delta: -3.7%) |
| 54 | PERF valuation | PASS | 0.146s | 0.146s (base: 0.215s, delta: -32.1%) |
| 55 | PERF detailed-analysis | PASS | 0.142s | 0.142s (base: 0.178s, delta: -20.2%) |
| 56 | PERF due-summary | PASS | 0.141s | 0.141s (base: 0.141s, delta: +0.0%) |
| 57 | PERF summary?period=fy | PASS | 0.129s | 0.129s (base: 0.135s, delta: -4.4%) |
| 58 | PERF summary | PASS | 0.129s | 0.129s (base: 0.149s, delta: -13.4%) |
| 59 | PERF summary | PASS | 0.125s | 0.125s (base: 0.136s, delta: -8.1%) |
| 60 | PERF fd-summary | PASS | 0.124s | 0.124s (base: 0.124s, delta: +0.0%) |
| 61 | CANONICAL INTEGRITY GATE (43/44) | FAIL | - | 43/44 PASS, 1 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/simple-reports/sites/money-snapshot | 0.235s | 0.173s | +35.8% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.206s | 0.147s | +40.1% |
| /api/simple-reports/company/net-profit?debug=1 | 0.156s | 0.162s | -3.7% |
| /api/inventory-reports/valuation | 0.146s | 0.215s | -32.1% |
| /api/simple-reports/company/detailed-analysis | 0.142s | 0.178s | -20.2% |
| /api/simple-reports/suppliers/due-summary | 0.141s | 0.141s | +0.0% |
| /api/reports/financial/summary?period=fy | 0.129s | 0.135s | -4.4% |
| /api/site-transfer-reports/summary | 0.129s | 0.149s | -13.4% |
| /api/expense-reports/summary | 0.125s | 0.136s | -8.1% |
| /api/fd-bg-reports/fd-summary | 0.124s | 0.124s | +0.0% |

## Gate: `canonical_integrity_gate.py` — Included in results above
