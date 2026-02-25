# NIGHTLY CI REPORT — 2026-02-25 21:32 IST
**Status: PASS** | Total: 62 | Passed: 62 | Failed: 0 | Duration: 47.8s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | PERF GUARD (COLLSCAN check) | PASS | - | 10 queries IXSCAN, ratio 1:1 |
| 2 | REPORT PARITY (R2 baseline) | PASS | - | 12 match, 0 mismatch |
| 3 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 4 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 5 | SMOKE /api/health | PASS | 11.359s | 200 in 11.359s |
| 6 | SMOKE /api/sites | PASS | 0.21s | 200 in 0.21s |
| 7 | SMOKE /api/dashboard/stats | PASS | 0.129s | 200 in 0.129s |
| 8 | SMOKE /api/simple-reports/catalog | PASS | 0.489s | 200 in 0.489s |
| 9 | SMOKE /api/detailed-reports/catalog | PASS | 0.138s | 200 in 0.138s |
| 10 | SMOKE /api/expense-reports/catalog | PASS | 0.144s | 200 in 0.144s |
| 11 | SMOKE /api/inventory-reports/catalog | PASS | 0.162s | 200 in 0.162s |
| 12 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.12s | 200 in 0.12s |
| 13 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.124s | 200 in 0.124s |
| 14 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.152s | 200 in 0.152s |
| 15 | SMOKE /api/p2-reports/catalog | PASS | 0.147s | 200 in 0.147s |
| 16 | SMOKE /api/reports/catalog | PASS | 0.17s | 200 in 0.17s |
| 17 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.226s | 200 in 0.226s |
| 18 | SMOKE /api/wp-reports/catalog | PASS | 0.29s | 200 in 0.29s |
| 19 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.374s | 200 in 0.374s |
| 20 | SMOKE /api/budget/categories | PASS | 11.342s | 200 in 11.342s |
| 21 | SMOKE /api/admin/backups | PASS | 0.209s | 200 in 0.209s |
| 22 | REGR detailed-analysis-default | PASS | 0.196s | 200 in 0.196s |
| 23 | REGR detailed-analysis-no-office | PASS | 0.25s | 200 in 0.25s |
| 24 | REGR detailed-analysis-supplier | PASS | 0.242s | 200 in 0.242s |
| 25 | REGR detailed-analysis-q1 | PASS | 0.134s | 200 in 0.134s |
| 26 | REGR money-snapshot | PASS | 0.127s | 200 in 0.127s |
| 27 | REGR net-profit-debug | PASS | 0.187s | 200 in 0.187s |
| 28 | REGR supplier-due-all | PASS | 0.247s | 200 in 0.247s |
| 29 | REGR supplier-due-checked | PASS | 0.185s | 200 in 0.185s |
| 30 | REGR payments-summary | PASS | 0.138s | 200 in 0.138s |
| 31 | REGR cashflow | PASS | 0.153s | 200 in 0.153s |
| 32 | REGR fin-summary-fy | PASS | 0.183s | 200 in 0.183s |
| 33 | REGR fin-summary-month | PASS | 0.206s | 200 in 0.206s |
| 34 | REGR profitability-fy | PASS | 0.246s | 200 in 0.246s |
| 35 | REGR stock-summary | PASS | 0.194s | 200 in 0.194s |
| 36 | REGR expense-summary | PASS | 0.16s | 200 in 0.16s |
| 37 | REGR expense-by-site | PASS | 0.176s | 200 in 0.176s |
| 38 | REGR inv-valuation | PASS | 0.15s | 200 in 0.15s |
| 39 | REGR inv-movement | PASS | 0.148s | 200 in 0.148s |
| 40 | REGR fd-summary | PASS | 0.37s | 200 in 0.37s |
| 41 | REGR wallet-balances | PASS | 0.146s | 200 in 0.146s |
| 42 | REGR st-summary | PASS | 0.132s | 200 in 0.132s |
| 43 | REGR p2-summary | PASS | 0.168s | 200 in 0.168s |
| 44 | REGR detailed-bills | PASS | 0.148s | 200 in 0.148s |
| 45 | REGR detailed-payments | PASS | 0.131s | 200 in 0.131s |
| 46 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.198s | Version 2.0.0, diff=0.0 |
| 47 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 48 | BUDGET categories GET | PASS | 0.23s | 200 in 0.23s |
| 49 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 50 | BUDGET monthly GET | PASS | 0.171s | 200 in 0.171s |
| 51 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 52 | PERF bills?page=1&limit=25 | PASS | 0.219s | 0.219s (base: 0.147s, delta: +49.0%) |
| 53 | PERF valuation | PASS | 0.205s | 0.205s (base: 0.215s, delta: -4.7%) |
| 54 | PERF net-profit?debug=1 | PASS | 0.196s | 0.196s (base: 0.162s, delta: +21.0%) |
| 55 | PERF summary | PASS | 0.167s | 0.167s (base: 0.149s, delta: +12.1%) |
| 56 | PERF money-snapshot | PASS | 0.164s | 0.164s (base: 0.173s, delta: -5.2%) |
| 57 | PERF summary | PASS | 0.164s | 0.164s (base: 0.136s, delta: +20.6%) |
| 58 | PERF detailed-analysis | PASS | 0.163s | 0.163s (base: 0.178s, delta: -8.4%) |
| 59 | PERF fd-summary | PASS | 0.155s | 0.155s (base: 0.124s, delta: +25.0%) |
| 60 | PERF summary?period=fy | PASS | 0.138s | 0.138s (base: 0.135s, delta: +2.2%) |
| 61 | PERF due-summary | PASS | 0.123s | 0.123s (base: 0.141s, delta: -12.8%) |
| 62 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/detailed-reports/bills?page=1&limit=25 | 0.219s | 0.219s | +0.0% |
| /api/inventory-reports/valuation | 0.205s | 0.205s | +0.0% |
| /api/simple-reports/company/net-profit?debug=1 | 0.196s | 0.196s | +0.0% |
| /api/site-transfer-reports/summary | 0.167s | 0.167s | +0.0% |
| /api/simple-reports/sites/money-snapshot | 0.164s | 0.164s | +0.0% |
| /api/expense-reports/summary | 0.164s | 0.164s | +0.0% |
| /api/simple-reports/company/detailed-analysis | 0.163s | 0.163s | +0.0% |
| /api/fd-bg-reports/fd-summary | 0.155s | 0.155s | +0.0% |
| /api/reports/financial/summary?period=fy | 0.138s | 0.138s | +0.0% |
| /api/simple-reports/suppliers/due-summary | 0.123s | 0.123s | +0.0% |

## Gate: `canonical_integrity_gate.py` — Included in results above
