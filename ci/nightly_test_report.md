# NIGHTLY CI REPORT — 2026-02-25 21:30 IST
**Status: FAIL** | Total: 62 | Passed: 60 | Failed: 2 | Duration: 25.3s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | PERF GUARD (COLLSCAN check) | PASS | - | 10 queries IXSCAN, ratio 1:1 |
| 2 | REPORT PARITY (R2 baseline) | PASS | - | 12 match, 0 mismatch |
| 3 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 4 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 5 | SMOKE /api/health | PASS | 0.15s | 200 in 0.15s |
| 6 | SMOKE /api/sites | PASS | 0.193s | 200 in 0.193s |
| 7 | SMOKE /api/dashboard/stats | PASS | 0.256s | 200 in 0.256s |
| 8 | SMOKE /api/simple-reports/catalog | PASS | 0.205s | 200 in 0.205s |
| 9 | SMOKE /api/detailed-reports/catalog | PASS | 0.219s | 200 in 0.219s |
| 10 | SMOKE /api/expense-reports/catalog | PASS | 0.197s | 200 in 0.197s |
| 11 | SMOKE /api/inventory-reports/catalog | PASS | 0.205s | 200 in 0.205s |
| 12 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.159s | 200 in 0.159s |
| 13 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.122s | 200 in 0.122s |
| 14 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.173s | 200 in 0.173s |
| 15 | SMOKE /api/p2-reports/catalog | PASS | 0.361s | 200 in 0.361s |
| 16 | SMOKE /api/reports/catalog | PASS | 0.177s | 200 in 0.177s |
| 17 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.352s | 200 in 0.352s |
| 18 | SMOKE /api/wp-reports/catalog | PASS | 0.196s | 200 in 0.196s |
| 19 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.172s | 200 in 0.172s |
| 20 | SMOKE /api/budget/categories | PASS | 0.193s | 200 in 0.193s |
| 21 | SMOKE /api/admin/backups | PASS | 0.128s | 200 in 0.128s |
| 22 | REGR detailed-analysis-default | PASS | 0.163s | 200 in 0.163s |
| 23 | REGR detailed-analysis-no-office | PASS | 0.267s | 200 in 0.267s |
| 24 | REGR detailed-analysis-supplier | PASS | 0.167s | 200 in 0.167s |
| 25 | REGR detailed-analysis-q1 | PASS | 0.207s | 200 in 0.207s |
| 26 | REGR money-snapshot | PASS | 0.466s | 200 in 0.466s |
| 27 | REGR net-profit-debug | PASS | 0.16s | 200 in 0.16s |
| 28 | REGR supplier-due-all | PASS | 0.14s | 200 in 0.14s |
| 29 | REGR supplier-due-checked | PASS | 0.284s | 200 in 0.284s |
| 30 | REGR payments-summary | PASS | 0.46s | 200 in 0.46s |
| 31 | REGR cashflow | PASS | 0.133s | 200 in 0.133s |
| 32 | REGR fin-summary-fy | PASS | 0.182s | 200 in 0.182s |
| 33 | REGR fin-summary-month | PASS | 0.51s | 200 in 0.51s |
| 34 | REGR profitability-fy | PASS | 0.174s | 200 in 0.174s |
| 35 | REGR stock-summary | PASS | 0.111s | 200 in 0.111s |
| 36 | REGR expense-summary | PASS | 0.213s | 200 in 0.213s |
| 37 | REGR expense-by-site | PASS | 0.298s | 200 in 0.298s |
| 38 | REGR inv-valuation | PASS | 0.193s | 200 in 0.193s |
| 39 | REGR inv-movement | PASS | 0.114s | 200 in 0.114s |
| 40 | REGR fd-summary | PASS | 0.127s | 200 in 0.127s |
| 41 | REGR wallet-balances | PASS | 0.147s | 200 in 0.147s |
| 42 | REGR st-summary | PASS | 0.142s | 200 in 0.142s |
| 43 | REGR p2-summary | PASS | 0.138s | 200 in 0.138s |
| 44 | REGR detailed-bills | PASS | 0.445s | 200 in 0.445s |
| 45 | REGR detailed-payments | PASS | 0.159s | 200 in 0.159s |
| 46 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.175s | Version 2.0.0, diff=0.0 |
| 47 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 48 | BUDGET categories GET | PASS | 0.17s | 200 in 0.17s |
| 49 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 50 | BUDGET monthly GET | PASS | 0.168s | 200 in 0.168s |
| 51 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 52 | PERF detailed-analysis | FAIL | 0.511s | 0.511s (base: 0.178s, delta: +187.1%) REGRESSION! |
| 53 | PERF net-profit?debug=1 | FAIL | 0.41s | 0.41s (base: 0.162s, delta: +153.1%) REGRESSION! |
| 54 | PERF due-summary | PASS | 0.239s | 0.239s (base: 0.141s, delta: +69.5%) |
| 55 | PERF valuation | PASS | 0.221s | 0.221s (base: 0.215s, delta: +2.8%) |
| 56 | PERF bills?page=1&limit=25 | PASS | 0.204s | 0.204s (base: 0.147s, delta: +38.8%) |
| 57 | PERF money-snapshot | PASS | 0.192s | 0.192s (base: 0.173s, delta: +11.0%) |
| 58 | PERF summary?period=fy | PASS | 0.185s | 0.185s (base: 0.135s, delta: +37.0%) |
| 59 | PERF summary | PASS | 0.156s | 0.156s (base: 0.136s, delta: +14.7%) |
| 60 | PERF fd-summary | PASS | 0.154s | 0.154s (base: 0.124s, delta: +24.2%) |
| 61 | PERF summary | PASS | 0.154s | 0.154s (base: 0.149s, delta: +3.4%) |
| 62 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/simple-reports/company/detailed-analysis | 0.511s | 0.178s | +187.1% |
| /api/simple-reports/company/net-profit?debug=1 | 0.41s | 0.162s | +153.1% |
| /api/simple-reports/suppliers/due-summary | 0.239s | 0.141s | +69.5% |
| /api/inventory-reports/valuation | 0.221s | 0.215s | +2.8% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.204s | 0.147s | +38.8% |
| /api/simple-reports/sites/money-snapshot | 0.192s | 0.173s | +11.0% |
| /api/reports/financial/summary?period=fy | 0.185s | 0.135s | +37.0% |
| /api/expense-reports/summary | 0.156s | 0.136s | +14.7% |
| /api/fd-bg-reports/fd-summary | 0.154s | 0.124s | +24.2% |
| /api/site-transfer-reports/summary | 0.154s | 0.149s | +3.4% |

## Gate: `canonical_integrity_gate.py` — Included in results above
