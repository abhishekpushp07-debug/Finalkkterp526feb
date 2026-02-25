# NIGHTLY CI REPORT — 2026-02-26 01:24 IST
**Status: PASS** | Total: 62 | Passed: 62 | Failed: 0 | Duration: 19.3s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | PERF GUARD (COLLSCAN check) | PASS | - | 10 queries IXSCAN, ratio 1:1 |
| 2 | REPORT PARITY (R2 baseline) | PASS | - | 12 match, 0 mismatch |
| 3 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 4 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 5 | SMOKE /api/health | PASS | 0.135s | 200 in 0.135s |
| 6 | SMOKE /api/sites | PASS | 0.174s | 200 in 0.174s |
| 7 | SMOKE /api/dashboard/stats | PASS | 0.172s | 200 in 0.172s |
| 8 | SMOKE /api/simple-reports/catalog | PASS | 0.177s | 200 in 0.177s |
| 9 | SMOKE /api/detailed-reports/catalog | PASS | 0.124s | 200 in 0.124s |
| 10 | SMOKE /api/expense-reports/catalog | PASS | 0.13s | 200 in 0.13s |
| 11 | SMOKE /api/inventory-reports/catalog | PASS | 0.112s | 200 in 0.112s |
| 12 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.115s | 200 in 0.115s |
| 13 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.113s | 200 in 0.113s |
| 14 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.104s | 200 in 0.104s |
| 15 | SMOKE /api/p2-reports/catalog | PASS | 0.319s | 200 in 0.319s |
| 16 | SMOKE /api/reports/catalog | PASS | 0.162s | 200 in 0.162s |
| 17 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.132s | 200 in 0.132s |
| 18 | SMOKE /api/wp-reports/catalog | PASS | 0.126s | 200 in 0.126s |
| 19 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.13s | 200 in 0.13s |
| 20 | SMOKE /api/budget/categories | PASS | 0.131s | 200 in 0.131s |
| 21 | SMOKE /api/admin/backups | PASS | 0.176s | 200 in 0.176s |
| 22 | REGR detailed-analysis-default | PASS | 0.168s | 200 in 0.168s |
| 23 | REGR detailed-analysis-no-office | PASS | 0.179s | 200 in 0.179s |
| 24 | REGR detailed-analysis-supplier | PASS | 0.463s | 200 in 0.463s |
| 25 | REGR detailed-analysis-q1 | PASS | 0.181s | 200 in 0.181s |
| 26 | REGR money-snapshot | PASS | 0.112s | 200 in 0.112s |
| 27 | REGR net-profit-debug | PASS | 0.202s | 200 in 0.202s |
| 28 | REGR supplier-due-all | PASS | 0.155s | 200 in 0.155s |
| 29 | REGR supplier-due-checked | PASS | 0.15s | 200 in 0.15s |
| 30 | REGR payments-summary | PASS | 0.119s | 200 in 0.119s |
| 31 | REGR cashflow | PASS | 0.139s | 200 in 0.139s |
| 32 | REGR fin-summary-fy | PASS | 0.105s | 200 in 0.105s |
| 33 | REGR fin-summary-month | PASS | 0.133s | 200 in 0.133s |
| 34 | REGR profitability-fy | PASS | 0.184s | 200 in 0.184s |
| 35 | REGR stock-summary | PASS | 0.127s | 200 in 0.127s |
| 36 | REGR expense-summary | PASS | 0.17s | 200 in 0.17s |
| 37 | REGR expense-by-site | PASS | 0.146s | 200 in 0.146s |
| 38 | REGR inv-valuation | PASS | 0.122s | 200 in 0.122s |
| 39 | REGR inv-movement | PASS | 0.122s | 200 in 0.122s |
| 40 | REGR fd-summary | PASS | 0.145s | 200 in 0.145s |
| 41 | REGR wallet-balances | PASS | 0.119s | 200 in 0.119s |
| 42 | REGR st-summary | PASS | 0.156s | 200 in 0.156s |
| 43 | REGR p2-summary | PASS | 0.12s | 200 in 0.12s |
| 44 | REGR detailed-bills | PASS | 0.122s | 200 in 0.122s |
| 45 | REGR detailed-payments | PASS | 0.461s | 200 in 0.461s |
| 46 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.129s | Version 2.0.0, diff=0.0 |
| 47 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 48 | BUDGET categories GET | PASS | 0.149s | 200 in 0.149s |
| 49 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 50 | BUDGET monthly GET | PASS | 0.156s | 200 in 0.156s |
| 51 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 52 | PERF bills?page=1&limit=25 | PASS | 0.223s | 0.223s (base: 0.219s, delta: +1.8%) |
| 53 | PERF summary?period=fy | PASS | 0.201s | 0.201s (base: 0.124s, delta: +62.1%) |
| 54 | PERF fd-summary | PASS | 0.155s | 0.155s (base: 0.155s, delta: +0.0%) |
| 55 | PERF detailed-analysis | PASS | 0.145s | 0.145s (base: 0.165s, delta: -12.1%) |
| 56 | PERF summary | PASS | 0.143s | 0.143s (base: 0.167s, delta: -14.4%) |
| 57 | PERF money-snapshot | PASS | 0.139s | 0.139s (base: 0.134s, delta: +3.7%) |
| 58 | PERF valuation | PASS | 0.129s | 0.129s (base: 0.205s, delta: -37.1%) |
| 59 | PERF net-profit?debug=1 | PASS | 0.125s | 0.125s (base: 0.115s, delta: +8.7%) |
| 60 | PERF due-summary | PASS | 0.125s | 0.125s (base: 0.138s, delta: -9.4%) |
| 61 | PERF summary | PASS | 0.125s | 0.125s (base: 0.164s, delta: -23.8%) |
| 62 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/detailed-reports/bills?page=1&limit=25 | 0.223s | 0.219s | +1.8% |
| /api/reports/financial/summary?period=fy | 0.201s | 0.124s | +62.1% |
| /api/fd-bg-reports/fd-summary | 0.155s | 0.155s | +0.0% |
| /api/simple-reports/company/detailed-analysis | 0.145s | 0.165s | -12.1% |
| /api/site-transfer-reports/summary | 0.143s | 0.167s | -14.4% |
| /api/simple-reports/sites/money-snapshot | 0.139s | 0.134s | +3.7% |
| /api/inventory-reports/valuation | 0.129s | 0.205s | -37.1% |
| /api/simple-reports/company/net-profit?debug=1 | 0.125s | 0.115s | +8.7% |
| /api/simple-reports/suppliers/due-summary | 0.125s | 0.138s | -9.4% |
| /api/expense-reports/summary | 0.125s | 0.164s | -23.8% |

## Gate: `canonical_integrity_gate.py` — Included in results above
