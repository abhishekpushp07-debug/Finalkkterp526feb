# NIGHTLY CI REPORT — 2026-02-25 20:32 IST
**Status: PASS** | Total: 61 | Passed: 61 | Failed: 0 | Duration: 18.0s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | PERF GUARD (COLLSCAN check) | PASS | - | 10 queries IXSCAN, ratio 1:1 |
| 2 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 3 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 4 | SMOKE /api/health | PASS | 0.147s | 200 in 0.147s |
| 5 | SMOKE /api/sites | PASS | 0.122s | 200 in 0.122s |
| 6 | SMOKE /api/dashboard/stats | PASS | 0.124s | 200 in 0.124s |
| 7 | SMOKE /api/simple-reports/catalog | PASS | 0.189s | 200 in 0.189s |
| 8 | SMOKE /api/detailed-reports/catalog | PASS | 0.124s | 200 in 0.124s |
| 9 | SMOKE /api/expense-reports/catalog | PASS | 0.138s | 200 in 0.138s |
| 10 | SMOKE /api/inventory-reports/catalog | PASS | 0.131s | 200 in 0.131s |
| 11 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.13s | 200 in 0.13s |
| 12 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.417s | 200 in 0.417s |
| 13 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.139s | 200 in 0.139s |
| 14 | SMOKE /api/p2-reports/catalog | PASS | 0.16s | 200 in 0.16s |
| 15 | SMOKE /api/reports/catalog | PASS | 0.139s | 200 in 0.139s |
| 16 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.177s | 200 in 0.177s |
| 17 | SMOKE /api/wp-reports/catalog | PASS | 0.2s | 200 in 0.2s |
| 18 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.197s | 200 in 0.197s |
| 19 | SMOKE /api/budget/categories | PASS | 0.115s | 200 in 0.115s |
| 20 | SMOKE /api/admin/backups | PASS | 0.225s | 200 in 0.225s |
| 21 | REGR detailed-analysis-default | PASS | 0.174s | 200 in 0.174s |
| 22 | REGR detailed-analysis-no-office | PASS | 0.141s | 200 in 0.141s |
| 23 | REGR detailed-analysis-supplier | PASS | 0.199s | 200 in 0.199s |
| 24 | REGR detailed-analysis-q1 | PASS | 0.127s | 200 in 0.127s |
| 25 | REGR money-snapshot | PASS | 0.144s | 200 in 0.144s |
| 26 | REGR net-profit-debug | PASS | 0.121s | 200 in 0.121s |
| 27 | REGR supplier-due-all | PASS | 0.191s | 200 in 0.191s |
| 28 | REGR supplier-due-checked | PASS | 0.151s | 200 in 0.151s |
| 29 | REGR payments-summary | PASS | 0.116s | 200 in 0.116s |
| 30 | REGR cashflow | PASS | 0.22s | 200 in 0.22s |
| 31 | REGR fin-summary-fy | PASS | 0.139s | 200 in 0.139s |
| 32 | REGR fin-summary-month | PASS | 0.136s | 200 in 0.136s |
| 33 | REGR profitability-fy | PASS | 0.135s | 200 in 0.135s |
| 34 | REGR stock-summary | PASS | 0.149s | 200 in 0.149s |
| 35 | REGR expense-summary | PASS | 0.117s | 200 in 0.117s |
| 36 | REGR expense-by-site | PASS | 0.164s | 200 in 0.164s |
| 37 | REGR inv-valuation | PASS | 0.127s | 200 in 0.127s |
| 38 | REGR inv-movement | PASS | 0.133s | 200 in 0.133s |
| 39 | REGR fd-summary | PASS | 0.221s | 200 in 0.221s |
| 40 | REGR wallet-balances | PASS | 0.18s | 200 in 0.18s |
| 41 | REGR st-summary | PASS | 0.117s | 200 in 0.117s |
| 42 | REGR p2-summary | PASS | 0.14s | 200 in 0.14s |
| 43 | REGR detailed-bills | PASS | 0.132s | 200 in 0.132s |
| 44 | REGR detailed-payments | PASS | 0.139s | 200 in 0.139s |
| 45 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.16s | Version 2.0.0, diff=0.0 |
| 46 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 47 | BUDGET categories GET | PASS | 0.125s | 200 in 0.125s |
| 48 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 49 | BUDGET monthly GET | PASS | 0.13s | 200 in 0.13s |
| 50 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 51 | PERF bills?page=1&limit=25 | PASS | 0.188s | 0.188s (base: 0.147s, delta: +27.9%) |
| 52 | PERF money-snapshot | PASS | 0.181s | 0.181s (base: 0.173s, delta: +4.6%) |
| 53 | PERF net-profit?debug=1 | PASS | 0.168s | 0.168s (base: 0.162s, delta: +3.7%) |
| 54 | PERF due-summary | PASS | 0.162s | 0.162s (base: 0.141s, delta: +14.9%) |
| 55 | PERF summary?period=fy | PASS | 0.154s | 0.154s (base: 0.135s, delta: +14.1%) |
| 56 | PERF summary | PASS | 0.153s | 0.153s (base: 0.136s, delta: +12.5%) |
| 57 | PERF fd-summary | PASS | 0.136s | 0.136s (base: 0.124s, delta: +9.7%) |
| 58 | PERF detailed-analysis | PASS | 0.135s | 0.135s (base: 0.178s, delta: -24.2%) |
| 59 | PERF summary | PASS | 0.132s | 0.132s (base: 0.149s, delta: -11.4%) |
| 60 | PERF valuation | PASS | 0.127s | 0.127s (base: 0.215s, delta: -40.9%) |
| 61 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/detailed-reports/bills?page=1&limit=25 | 0.188s | 0.147s | +27.9% |
| /api/simple-reports/sites/money-snapshot | 0.181s | 0.173s | +4.6% |
| /api/simple-reports/company/net-profit?debug=1 | 0.168s | 0.162s | +3.7% |
| /api/simple-reports/suppliers/due-summary | 0.162s | 0.141s | +14.9% |
| /api/reports/financial/summary?period=fy | 0.154s | 0.135s | +14.1% |
| /api/expense-reports/summary | 0.153s | 0.136s | +12.5% |
| /api/fd-bg-reports/fd-summary | 0.136s | 0.124s | +9.7% |
| /api/simple-reports/company/detailed-analysis | 0.135s | 0.178s | -24.2% |
| /api/site-transfer-reports/summary | 0.132s | 0.149s | -11.4% |
| /api/inventory-reports/valuation | 0.127s | 0.215s | -40.9% |

## Gate: `canonical_integrity_gate.py` — Included in results above
