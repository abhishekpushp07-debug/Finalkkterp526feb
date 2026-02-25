# NIGHTLY CI REPORT — 2026-02-25 23:41 IST
**Status: PASS** | Total: 62 | Passed: 62 | Failed: 0 | Duration: 17.4s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | PERF GUARD (COLLSCAN check) | PASS | - | 10 queries IXSCAN, ratio 1:1 |
| 2 | REPORT PARITY (R2 baseline) | PASS | - | 0 match, 0 mismatch |
| 3 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 4 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 5 | SMOKE /api/health | PASS | 0.354s | 200 in 0.354s |
| 6 | SMOKE /api/sites | PASS | 0.203s | 200 in 0.203s |
| 7 | SMOKE /api/dashboard/stats | PASS | 0.11s | 200 in 0.11s |
| 8 | SMOKE /api/simple-reports/catalog | PASS | 0.125s | 200 in 0.125s |
| 9 | SMOKE /api/detailed-reports/catalog | PASS | 0.121s | 200 in 0.121s |
| 10 | SMOKE /api/expense-reports/catalog | PASS | 0.183s | 200 in 0.183s |
| 11 | SMOKE /api/inventory-reports/catalog | PASS | 0.165s | 200 in 0.165s |
| 12 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.14s | 200 in 0.14s |
| 13 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.163s | 200 in 0.163s |
| 14 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.208s | 200 in 0.208s |
| 15 | SMOKE /api/p2-reports/catalog | PASS | 0.123s | 200 in 0.123s |
| 16 | SMOKE /api/reports/catalog | PASS | 0.126s | 200 in 0.126s |
| 17 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.112s | 200 in 0.112s |
| 18 | SMOKE /api/wp-reports/catalog | PASS | 0.165s | 200 in 0.165s |
| 19 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.134s | 200 in 0.134s |
| 20 | SMOKE /api/budget/categories | PASS | 0.188s | 200 in 0.188s |
| 21 | SMOKE /api/admin/backups | PASS | 0.13s | 200 in 0.13s |
| 22 | REGR detailed-analysis-default | PASS | 0.154s | 200 in 0.154s |
| 23 | REGR detailed-analysis-no-office | PASS | 0.173s | 200 in 0.173s |
| 24 | REGR detailed-analysis-supplier | PASS | 0.168s | 200 in 0.168s |
| 25 | REGR detailed-analysis-q1 | PASS | 0.137s | 200 in 0.137s |
| 26 | REGR money-snapshot | PASS | 0.157s | 200 in 0.157s |
| 27 | REGR net-profit-debug | PASS | 0.16s | 200 in 0.16s |
| 28 | REGR supplier-due-all | PASS | 0.195s | 200 in 0.195s |
| 29 | REGR supplier-due-checked | PASS | 0.199s | 200 in 0.199s |
| 30 | REGR payments-summary | PASS | 0.179s | 200 in 0.179s |
| 31 | REGR cashflow | PASS | 0.15s | 200 in 0.15s |
| 32 | REGR fin-summary-fy | PASS | 0.148s | 200 in 0.148s |
| 33 | REGR fin-summary-month | PASS | 0.115s | 200 in 0.115s |
| 34 | REGR profitability-fy | PASS | 0.157s | 200 in 0.157s |
| 35 | REGR stock-summary | PASS | 0.113s | 200 in 0.113s |
| 36 | REGR expense-summary | PASS | 0.139s | 200 in 0.139s |
| 37 | REGR expense-by-site | PASS | 0.142s | 200 in 0.142s |
| 38 | REGR inv-valuation | PASS | 0.127s | 200 in 0.127s |
| 39 | REGR inv-movement | PASS | 0.167s | 200 in 0.167s |
| 40 | REGR fd-summary | PASS | 0.219s | 200 in 0.219s |
| 41 | REGR wallet-balances | PASS | 0.171s | 200 in 0.171s |
| 42 | REGR st-summary | PASS | 0.135s | 200 in 0.135s |
| 43 | REGR p2-summary | PASS | 0.149s | 200 in 0.149s |
| 44 | REGR detailed-bills | PASS | 0.153s | 200 in 0.153s |
| 45 | REGR detailed-payments | PASS | 0.203s | 200 in 0.203s |
| 46 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.22s | Version 2.0.0, diff=0.0 |
| 47 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 48 | BUDGET categories GET | PASS | 0.143s | 200 in 0.143s |
| 49 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 50 | BUDGET monthly GET | PASS | 0.174s | 200 in 0.174s |
| 51 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 52 | PERF summary?period=fy | PASS | 0.194s | 0.194s (base: 0.124s, delta: +56.5%) |
| 53 | PERF detailed-analysis | PASS | 0.158s | 0.158s (base: 0.165s, delta: -4.2%) |
| 54 | PERF money-snapshot | PASS | 0.156s | 0.156s (base: 0.134s, delta: +16.4%) |
| 55 | PERF summary | PASS | 0.153s | 0.153s (base: 0.164s, delta: -6.7%) |
| 56 | PERF due-summary | PASS | 0.15s | 0.15s (base: 0.138s, delta: +8.7%) |
| 57 | PERF bills?page=1&limit=25 | PASS | 0.149s | 0.149s (base: 0.219s, delta: -32.0%) |
| 58 | PERF valuation | PASS | 0.135s | 0.135s (base: 0.205s, delta: -34.1%) |
| 59 | PERF net-profit?debug=1 | PASS | 0.133s | 0.133s (base: 0.115s, delta: +15.7%) |
| 60 | PERF summary | PASS | 0.129s | 0.129s (base: 0.167s, delta: -22.8%) |
| 61 | PERF fd-summary | PASS | 0.128s | 0.128s (base: 0.155s, delta: -17.4%) |
| 62 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/reports/financial/summary?period=fy | 0.194s | 0.124s | +56.5% |
| /api/simple-reports/company/detailed-analysis | 0.158s | 0.165s | -4.2% |
| /api/simple-reports/sites/money-snapshot | 0.156s | 0.134s | +16.4% |
| /api/expense-reports/summary | 0.153s | 0.164s | -6.7% |
| /api/simple-reports/suppliers/due-summary | 0.15s | 0.138s | +8.7% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.149s | 0.219s | -32.0% |
| /api/inventory-reports/valuation | 0.135s | 0.205s | -34.1% |
| /api/simple-reports/company/net-profit?debug=1 | 0.133s | 0.115s | +15.7% |
| /api/site-transfer-reports/summary | 0.129s | 0.167s | -22.8% |
| /api/fd-bg-reports/fd-summary | 0.128s | 0.155s | -17.4% |

## Gate: `canonical_integrity_gate.py` — Included in results above
