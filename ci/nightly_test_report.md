# NIGHTLY CI REPORT — 2026-02-25 20:16 IST
**Status: PASS** | Total: 61 | Passed: 61 | Failed: 0 | Duration: 18.3s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | PERF GUARD (COLLSCAN check) | PASS | - | 10 queries IXSCAN, ratio 1:1 |
| 2 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 3 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 4 | SMOKE /api/health | PASS | 0.142s | 200 in 0.142s |
| 5 | SMOKE /api/sites | PASS | 0.142s | 200 in 0.142s |
| 6 | SMOKE /api/dashboard/stats | PASS | 0.123s | 200 in 0.123s |
| 7 | SMOKE /api/simple-reports/catalog | PASS | 0.113s | 200 in 0.113s |
| 8 | SMOKE /api/detailed-reports/catalog | PASS | 0.121s | 200 in 0.121s |
| 9 | SMOKE /api/expense-reports/catalog | PASS | 0.136s | 200 in 0.136s |
| 10 | SMOKE /api/inventory-reports/catalog | PASS | 0.119s | 200 in 0.119s |
| 11 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.311s | 200 in 0.311s |
| 12 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.174s | 200 in 0.174s |
| 13 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.22s | 200 in 0.22s |
| 14 | SMOKE /api/p2-reports/catalog | PASS | 0.114s | 200 in 0.114s |
| 15 | SMOKE /api/reports/catalog | PASS | 0.113s | 200 in 0.113s |
| 16 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.174s | 200 in 0.174s |
| 17 | SMOKE /api/wp-reports/catalog | PASS | 0.133s | 200 in 0.133s |
| 18 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.139s | 200 in 0.139s |
| 19 | SMOKE /api/budget/categories | PASS | 0.136s | 200 in 0.136s |
| 20 | SMOKE /api/admin/backups | PASS | 0.113s | 200 in 0.113s |
| 21 | REGR detailed-analysis-default | PASS | 0.237s | 200 in 0.237s |
| 22 | REGR detailed-analysis-no-office | PASS | 0.132s | 200 in 0.132s |
| 23 | REGR detailed-analysis-supplier | PASS | 0.178s | 200 in 0.178s |
| 24 | REGR detailed-analysis-q1 | PASS | 0.187s | 200 in 0.187s |
| 25 | REGR money-snapshot | PASS | 0.134s | 200 in 0.134s |
| 26 | REGR net-profit-debug | PASS | 0.131s | 200 in 0.131s |
| 27 | REGR supplier-due-all | PASS | 0.125s | 200 in 0.125s |
| 28 | REGR supplier-due-checked | PASS | 0.239s | 200 in 0.239s |
| 29 | REGR payments-summary | PASS | 0.14s | 200 in 0.14s |
| 30 | REGR cashflow | PASS | 0.119s | 200 in 0.119s |
| 31 | REGR fin-summary-fy | PASS | 0.152s | 200 in 0.152s |
| 32 | REGR fin-summary-month | PASS | 0.129s | 200 in 0.129s |
| 33 | REGR profitability-fy | PASS | 0.145s | 200 in 0.145s |
| 34 | REGR stock-summary | PASS | 0.209s | 200 in 0.209s |
| 35 | REGR expense-summary | PASS | 0.148s | 200 in 0.148s |
| 36 | REGR expense-by-site | PASS | 0.127s | 200 in 0.127s |
| 37 | REGR inv-valuation | PASS | 0.121s | 200 in 0.121s |
| 38 | REGR inv-movement | PASS | 0.158s | 200 in 0.158s |
| 39 | REGR fd-summary | PASS | 0.107s | 200 in 0.107s |
| 40 | REGR wallet-balances | PASS | 0.116s | 200 in 0.116s |
| 41 | REGR st-summary | PASS | 0.11s | 200 in 0.11s |
| 42 | REGR p2-summary | PASS | 0.113s | 200 in 0.113s |
| 43 | REGR detailed-bills | PASS | 0.133s | 200 in 0.133s |
| 44 | REGR detailed-payments | PASS | 0.13s | 200 in 0.13s |
| 45 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.137s | Version 2.0.0, diff=0.0 |
| 46 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 47 | BUDGET categories GET | PASS | 0.152s | 200 in 0.152s |
| 48 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 49 | BUDGET monthly GET | PASS | 0.156s | 200 in 0.156s |
| 50 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 51 | PERF summary | PASS | 0.156s | 0.156s (base: 0.149s, delta: +4.7%) |
| 52 | PERF net-profit?debug=1 | PASS | 0.154s | 0.154s (base: 0.162s, delta: -4.9%) |
| 53 | PERF summary | PASS | 0.143s | 0.143s (base: 0.136s, delta: +5.1%) |
| 54 | PERF detailed-analysis | PASS | 0.136s | 0.136s (base: 0.178s, delta: -23.6%) |
| 55 | PERF money-snapshot | PASS | 0.133s | 0.133s (base: 0.173s, delta: -23.1%) |
| 56 | PERF due-summary | PASS | 0.131s | 0.131s (base: 0.141s, delta: -7.1%) |
| 57 | PERF bills?page=1&limit=25 | PASS | 0.13s | 0.13s (base: 0.147s, delta: -11.6%) |
| 58 | PERF summary?period=fy | PASS | 0.121s | 0.121s (base: 0.135s, delta: -10.4%) |
| 59 | PERF valuation | PASS | 0.117s | 0.117s (base: 0.215s, delta: -45.6%) |
| 60 | PERF fd-summary | PASS | 0.112s | 0.112s (base: 0.124s, delta: -9.7%) |
| 61 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/site-transfer-reports/summary | 0.156s | 0.149s | +4.7% |
| /api/simple-reports/company/net-profit?debug=1 | 0.154s | 0.162s | -4.9% |
| /api/expense-reports/summary | 0.143s | 0.136s | +5.1% |
| /api/simple-reports/company/detailed-analysis | 0.136s | 0.178s | -23.6% |
| /api/simple-reports/sites/money-snapshot | 0.133s | 0.173s | -23.1% |
| /api/simple-reports/suppliers/due-summary | 0.131s | 0.141s | -7.1% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.13s | 0.147s | -11.6% |
| /api/reports/financial/summary?period=fy | 0.121s | 0.135s | -10.4% |
| /api/inventory-reports/valuation | 0.117s | 0.215s | -45.6% |
| /api/fd-bg-reports/fd-summary | 0.112s | 0.124s | -9.7% |

## Gate: `canonical_integrity_gate.py` — Included in results above
