# NIGHTLY CI REPORT — 2026-02-26 00:53 IST
**Status: PASS** | Total: 62 | Passed: 62 | Failed: 0 | Duration: 20.7s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | PERF GUARD (COLLSCAN check) | PASS | - | 10 queries IXSCAN, ratio 1:1 |
| 2 | REPORT PARITY (R2 baseline) | PASS | - | 12 match, 0 mismatch |
| 3 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 4 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 5 | SMOKE /api/health | PASS | 0.176s | 200 in 0.176s |
| 6 | SMOKE /api/sites | PASS | 0.177s | 200 in 0.177s |
| 7 | SMOKE /api/dashboard/stats | PASS | 0.112s | 200 in 0.112s |
| 8 | SMOKE /api/simple-reports/catalog | PASS | 0.144s | 200 in 0.144s |
| 9 | SMOKE /api/detailed-reports/catalog | PASS | 0.157s | 200 in 0.157s |
| 10 | SMOKE /api/expense-reports/catalog | PASS | 0.165s | 200 in 0.165s |
| 11 | SMOKE /api/inventory-reports/catalog | PASS | 0.305s | 200 in 0.305s |
| 12 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.145s | 200 in 0.145s |
| 13 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.236s | 200 in 0.236s |
| 14 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.123s | 200 in 0.123s |
| 15 | SMOKE /api/p2-reports/catalog | PASS | 0.21s | 200 in 0.21s |
| 16 | SMOKE /api/reports/catalog | PASS | 0.363s | 200 in 0.363s |
| 17 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.132s | 200 in 0.132s |
| 18 | SMOKE /api/wp-reports/catalog | PASS | 0.157s | 200 in 0.157s |
| 19 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.125s | 200 in 0.125s |
| 20 | SMOKE /api/budget/categories | PASS | 0.13s | 200 in 0.13s |
| 21 | SMOKE /api/admin/backups | PASS | 0.153s | 200 in 0.153s |
| 22 | REGR detailed-analysis-default | PASS | 0.152s | 200 in 0.152s |
| 23 | REGR detailed-analysis-no-office | PASS | 0.161s | 200 in 0.161s |
| 24 | REGR detailed-analysis-supplier | PASS | 0.135s | 200 in 0.135s |
| 25 | REGR detailed-analysis-q1 | PASS | 0.271s | 200 in 0.271s |
| 26 | REGR money-snapshot | PASS | 0.157s | 200 in 0.157s |
| 27 | REGR net-profit-debug | PASS | 0.147s | 200 in 0.147s |
| 28 | REGR supplier-due-all | PASS | 0.121s | 200 in 0.121s |
| 29 | REGR supplier-due-checked | PASS | 0.388s | 200 in 0.388s |
| 30 | REGR payments-summary | PASS | 0.203s | 200 in 0.203s |
| 31 | REGR cashflow | PASS | 0.159s | 200 in 0.159s |
| 32 | REGR fin-summary-fy | PASS | 0.124s | 200 in 0.124s |
| 33 | REGR fin-summary-month | PASS | 0.213s | 200 in 0.213s |
| 34 | REGR profitability-fy | PASS | 0.127s | 200 in 0.127s |
| 35 | REGR stock-summary | PASS | 0.118s | 200 in 0.118s |
| 36 | REGR expense-summary | PASS | 0.182s | 200 in 0.182s |
| 37 | REGR expense-by-site | PASS | 0.171s | 200 in 0.171s |
| 38 | REGR inv-valuation | PASS | 0.125s | 200 in 0.125s |
| 39 | REGR inv-movement | PASS | 0.114s | 200 in 0.114s |
| 40 | REGR fd-summary | PASS | 0.243s | 200 in 0.243s |
| 41 | REGR wallet-balances | PASS | 0.168s | 200 in 0.168s |
| 42 | REGR st-summary | PASS | 0.154s | 200 in 0.154s |
| 43 | REGR p2-summary | PASS | 0.129s | 200 in 0.129s |
| 44 | REGR detailed-bills | PASS | 0.13s | 200 in 0.13s |
| 45 | REGR detailed-payments | PASS | 0.177s | 200 in 0.177s |
| 46 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.175s | Version 2.0.0, diff=0.0 |
| 47 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 48 | BUDGET categories GET | PASS | 0.182s | 200 in 0.182s |
| 49 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 50 | BUDGET monthly GET | PASS | 0.265s | 200 in 0.265s |
| 51 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 52 | PERF summary | PASS | 0.307s | 0.307s (base: 0.164s, delta: +87.2%) |
| 53 | PERF summary | PASS | 0.209s | 0.209s (base: 0.167s, delta: +25.1%) |
| 54 | PERF money-snapshot | PASS | 0.169s | 0.169s (base: 0.134s, delta: +26.1%) |
| 55 | PERF fd-summary | PASS | 0.164s | 0.164s (base: 0.155s, delta: +5.8%) |
| 56 | PERF due-summary | PASS | 0.147s | 0.147s (base: 0.138s, delta: +6.5%) |
| 57 | PERF detailed-analysis | PASS | 0.146s | 0.146s (base: 0.165s, delta: -11.5%) |
| 58 | PERF bills?page=1&limit=25 | PASS | 0.139s | 0.139s (base: 0.219s, delta: -36.5%) |
| 59 | PERF summary?period=fy | PASS | 0.138s | 0.138s (base: 0.124s, delta: +11.3%) |
| 60 | PERF net-profit?debug=1 | PASS | 0.132s | 0.132s (base: 0.115s, delta: +14.8%) |
| 61 | PERF valuation | PASS | 0.113s | 0.113s (base: 0.205s, delta: -44.9%) |
| 62 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/expense-reports/summary | 0.307s | 0.164s | +87.2% |
| /api/site-transfer-reports/summary | 0.209s | 0.167s | +25.1% |
| /api/simple-reports/sites/money-snapshot | 0.169s | 0.134s | +26.1% |
| /api/fd-bg-reports/fd-summary | 0.164s | 0.155s | +5.8% |
| /api/simple-reports/suppliers/due-summary | 0.147s | 0.138s | +6.5% |
| /api/simple-reports/company/detailed-analysis | 0.146s | 0.165s | -11.5% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.139s | 0.219s | -36.5% |
| /api/reports/financial/summary?period=fy | 0.138s | 0.124s | +11.3% |
| /api/simple-reports/company/net-profit?debug=1 | 0.132s | 0.115s | +14.8% |
| /api/inventory-reports/valuation | 0.113s | 0.205s | -44.9% |

## Gate: `canonical_integrity_gate.py` — Included in results above
