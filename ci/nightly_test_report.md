# NIGHTLY CI REPORT — 2026-02-25 21:07 IST
**Status: PASS** | Total: 62 | Passed: 62 | Failed: 0 | Duration: 22.8s

## Results
| # | Test | Status | Duration | Detail |
|---|------|--------|----------|--------|
| 1 | PERF GUARD (COLLSCAN check) | PASS | - | 10 queries IXSCAN, ratio 1:1 |
| 2 | REPORT PARITY (R2 baseline) | PASS | - | 12 match, 0 mismatch |
| 3 | Python syntax check (py_compile critical files) | PASS | - | Clean |
| 4 | Frontend JSX syntax check | PASS | - | No fatal parse errors |
| 5 | SMOKE /api/health | PASS | 0.238s | 200 in 0.238s |
| 6 | SMOKE /api/sites | PASS | 0.645s | 200 in 0.645s |
| 7 | SMOKE /api/dashboard/stats | PASS | 0.128s | 200 in 0.128s |
| 8 | SMOKE /api/simple-reports/catalog | PASS | 0.143s | 200 in 0.143s |
| 9 | SMOKE /api/detailed-reports/catalog | PASS | 0.183s | 200 in 0.183s |
| 10 | SMOKE /api/expense-reports/catalog | PASS | 0.127s | 200 in 0.127s |
| 11 | SMOKE /api/inventory-reports/catalog | PASS | 0.153s | 200 in 0.153s |
| 12 | SMOKE /api/fd-bg-reports/catalog | PASS | 0.16s | 200 in 0.16s |
| 13 | SMOKE /api/roznamcha-reports/catalog | PASS | 0.147s | 200 in 0.147s |
| 14 | SMOKE /api/site-transfer-reports/catalog | PASS | 0.24s | 200 in 0.24s |
| 15 | SMOKE /api/p2-reports/catalog | PASS | 0.126s | 200 in 0.126s |
| 16 | SMOKE /api/reports/catalog | PASS | 0.149s | 200 in 0.149s |
| 17 | SMOKE /api/salary-v2/ctc-reports/catalog | PASS | 0.199s | 200 in 0.199s |
| 18 | SMOKE /api/wp-reports/catalog | PASS | 0.349s | 200 in 0.349s |
| 19 | SMOKE /api/budget/monthly?month=2026-02-01 | PASS | 0.185s | 200 in 0.185s |
| 20 | SMOKE /api/budget/categories | PASS | 0.231s | 200 in 0.231s |
| 21 | SMOKE /api/admin/backups | PASS | 0.174s | 200 in 0.174s |
| 22 | REGR detailed-analysis-default | PASS | 0.165s | 200 in 0.165s |
| 23 | REGR detailed-analysis-no-office | PASS | 0.19s | 200 in 0.19s |
| 24 | REGR detailed-analysis-supplier | PASS | 0.147s | 200 in 0.147s |
| 25 | REGR detailed-analysis-q1 | PASS | 0.19s | 200 in 0.19s |
| 26 | REGR money-snapshot | PASS | 0.172s | 200 in 0.172s |
| 27 | REGR net-profit-debug | PASS | 0.136s | 200 in 0.136s |
| 28 | REGR supplier-due-all | PASS | 0.173s | 200 in 0.173s |
| 29 | REGR supplier-due-checked | PASS | 0.159s | 200 in 0.159s |
| 30 | REGR payments-summary | PASS | 0.217s | 200 in 0.217s |
| 31 | REGR cashflow | PASS | 0.145s | 200 in 0.145s |
| 32 | REGR fin-summary-fy | PASS | 0.155s | 200 in 0.155s |
| 33 | REGR fin-summary-month | PASS | 0.157s | 200 in 0.157s |
| 34 | REGR profitability-fy | PASS | 0.188s | 200 in 0.188s |
| 35 | REGR stock-summary | PASS | 0.145s | 200 in 0.145s |
| 36 | REGR expense-summary | PASS | 0.161s | 200 in 0.161s |
| 37 | REGR expense-by-site | PASS | 0.18s | 200 in 0.18s |
| 38 | REGR inv-valuation | PASS | 0.207s | 200 in 0.207s |
| 39 | REGR inv-movement | PASS | 0.164s | 200 in 0.164s |
| 40 | REGR fd-summary | PASS | 0.201s | 200 in 0.201s |
| 41 | REGR wallet-balances | PASS | 0.137s | 200 in 0.137s |
| 42 | REGR st-summary | PASS | 0.162s | 200 in 0.162s |
| 43 | REGR p2-summary | PASS | 0.2s | 200 in 0.2s |
| 44 | REGR detailed-bills | PASS | 0.136s | 200 in 0.136s |
| 45 | REGR detailed-payments | PASS | 0.167s | 200 in 0.167s |
| 46 | CANONICAL net-profit v2.0.0 + reconciliation=0 | PASS | 0.144s | Version 2.0.0, diff=0.0 |
| 47 | FILTER include_office effect verified | PASS | - | true=2, false=1 |
| 48 | BUDGET categories GET | PASS | 0.244s | 200 in 0.244s |
| 49 | BUDGET recalculate POST | PASS | - | 200 — updates auto values only, canonical data untouched |
| 50 | BUDGET monthly GET | PASS | 0.169s | 200 in 0.169s |
| 51 | BUDGET monthly PATCH + revert | PASS | - | PATCH→200 REVERT→200 | row=0f0a43ae… | budget_amount 0.0→1.0→0.0 | canonical data NOT touched |
| 52 | PERF summary?period=fy | PASS | 0.202s | 0.202s (base: 0.135s, delta: +49.6%) |
| 53 | PERF detailed-analysis | PASS | 0.197s | 0.197s (base: 0.178s, delta: +10.7%) |
| 54 | PERF valuation | PASS | 0.194s | 0.194s (base: 0.215s, delta: -9.8%) |
| 55 | PERF money-snapshot | PASS | 0.186s | 0.186s (base: 0.173s, delta: +7.5%) |
| 56 | PERF summary | PASS | 0.177s | 0.177s (base: 0.136s, delta: +30.1%) |
| 57 | PERF summary | PASS | 0.163s | 0.163s (base: 0.149s, delta: +9.4%) |
| 58 | PERF bills?page=1&limit=25 | PASS | 0.157s | 0.157s (base: 0.147s, delta: +6.8%) |
| 59 | PERF due-summary | PASS | 0.149s | 0.149s (base: 0.141s, delta: +5.7%) |
| 60 | PERF net-profit?debug=1 | PASS | 0.143s | 0.143s (base: 0.162s, delta: -11.7%) |
| 61 | PERF fd-summary | PASS | 0.133s | 0.133s (base: 0.124s, delta: +7.3%) |
| 62 | CANONICAL INTEGRITY GATE (44/44) | PASS | - | 44/44 PASS, 0 FAIL |

## Performance (Top 10 Slowest)
| Endpoint | Current | Baseline | Delta |
|----------|---------|----------|-------|
| /api/reports/financial/summary?period=fy | 0.202s | 0.135s | +49.6% |
| /api/simple-reports/company/detailed-analysis | 0.197s | 0.178s | +10.7% |
| /api/inventory-reports/valuation | 0.194s | 0.215s | -9.8% |
| /api/simple-reports/sites/money-snapshot | 0.186s | 0.173s | +7.5% |
| /api/expense-reports/summary | 0.177s | 0.136s | +30.1% |
| /api/site-transfer-reports/summary | 0.163s | 0.149s | +9.4% |
| /api/detailed-reports/bills?page=1&limit=25 | 0.157s | 0.147s | +6.8% |
| /api/simple-reports/suppliers/due-summary | 0.149s | 0.141s | +5.7% |
| /api/simple-reports/company/net-profit?debug=1 | 0.143s | 0.162s | -11.7% |
| /api/fd-bg-reports/fd-summary | 0.133s | 0.124s | +7.3% |

## Gate: `canonical_integrity_gate.py` — Included in results above
