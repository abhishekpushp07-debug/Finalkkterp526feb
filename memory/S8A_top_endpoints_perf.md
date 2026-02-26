# S8A — Top Endpoints Perf Table (Golden Dataset)

**Generated:** 2026-02-26  |  **Data points:** 329  |  **Unique endpoints:** 46
**Service:** erp-api  |  **Dataset:** GOLDEN_A (code 0001)

| # | Endpoint | N | p50 ms | p95 ms | Avg Bytes | Class |
|---|----------|---|--------|--------|-----------|-------|
| 1 | `GET /api/web6p/burst` | 61 | 402 | 2002 | 48 | UNKNOWN |
| 2 | `GET /api/checking/pending` | 5 | 44 | 236 | 26,468 | HEAVY |
| 3 | `GET /api/dashboard/analytics` | 3 | 159 | 192 | 1,978 | HEAVY |
| 4 | `GET /api/dashboard/recent-activity` | 3 | 59 | 189 | 1,560 | HEAVY |
| 5 | `GET /api/parties` | 4 | 84 | 188 | 45,650 | MEDIUM |
| 6 | `GET /api/outstanding/receivables` | 3 | 85 | 167 | 246 | HEAVY |
| 7 | `GET /api/kpi/pack` | 18 | 24 | 164 | 3,224 | HEAVY |
| 8 | `GET /api/reports/dues-summary` | 3 | 131 | 144 | 806 | HEAVY |
| 9 | `GET /api/payments` | 6 | 17 | 126 | 3,521 | MEDIUM |
| 10 | `GET /api/reports/checking-summary` | 3 | 98 | 114 | 393 | HEAVY |
| 11 | `GET /api/reports/bill-register` | 3 | 58 | 113 | 11,395 | LIGHT |
| 12 | `GET /api/dashboard/stats` | 3 | 24 | 108 | 384 | HEAVY |
| 13 | `GET /api/items` | 4 | 96 | 107 | 40,863 | MEDIUM |
| 14 | `GET /api/masters/units` | 3 | 51 | 107 | 12 | LIGHT |
| 15 | `GET /api/masters/expense-categories` | 3 | 45 | 105 | 17 | LIGHT |
| 16 | `GET /api/challans` | 6 | 40 | 104 | 5,051 | MEDIUM |
| 17 | `GET /api/inventory/dashboard` | 5 | 36 | 98 | 365 | HEAVY |
| 18 | `GET /api/inventory/stock` | 3 | 47 | 98 | 2,108 | MEDIUM |
| 19 | `GET /api/masters/item-categories` | 3 | 95 | 98 | 17 | LIGHT |
| 20 | `GET /api/expenses` | 3 | 49 | 97 | 10,685 | MEDIUM |
| 21 | `GET /api/bills` | 8 | 10 | 94 | 9,424 | MEDIUM |
| 22 | `GET /api/outstanding/payables` | 3 | 65 | 93 | 649 | HEAVY |
| 23 | `GET /api/salary/entries` | 3 | 51 | 88 | 43 | LIGHT |
| 24 | `GET /api/designations` | 3 | 44 | 83 | 1,196 | LIGHT |
| 25 | `GET /api/reports/expense-register` | 3 | 67 | 83 | 10,940 | LIGHT |
| 26 | `GET /api/reports/payment-register` | 3 | 56 | 82 | 3,462 | LIGHT |
| 27 | `GET /api/site-transfers` | 3 | 42 | 81 | 1,684 | LIGHT |
| 28 | `GET /api/site-transfer-reports/summary` | 3 | 26 | 63 | 227 | LIGHT |
| 29 | `GET /api/loans-v2` | 3 | 51 | 59 | 12 | MEDIUM |
| 30 | `GET /api/bank-accounts` | 4 | 41 | 44 | 15 | LIGHT |
| 31 | `GET /api/users` | 3 | 42 | 44 | 12 | LIGHT |
| 32 | `GET /api/ledgers/GOLDEN_SUPPLIER_001` | 3 | 21 | 42 | 28 | UNKNOWN |
| 33 | `GET /api/user/widget-settings` | 15 | 4 | 40 | 147 | LIGHT |
| 34 | `POST /api/auth/login` | 16 | 5 | 31 | 1,358 | AUTH |
| 35 | `GET /api/masters/smart/parties` | 16 | 9 | 28 | 15,609 | MEDIUM |
| 36 | `GET /api/health` | 1 | 13 | 13 | 78 | LIGHT |
| 37 | `GET /api/salary-v2/home-kpis` | 2 | 13 | 13 | 83 | HEAVY |
| 38 | `GET /api/sites` | 25 | 4 | 10 | 1,497 | LIGHT |
| 39 | `GET /api/auth/me` | 25 | 2 | 8 | 1,304 | AUTH |
| 40 | `GET /api/projects` | 25 | 2 | 8 | 450 | LIGHT |
| 41 | `GET /api/saved-filters` | 11 | 2 | 7 | 14 | LIGHT |
| 42 | `GET /api/reports/catalog` | 1 | 6 | 6 | 8,217 | LIGHT |
| 43 | `GET /api/payment-types` | 1 | 5 | 5 | 20 | LIGHT |
| 44 | `GET /api/expense-reports/catalog` | 1 | 1 | 1 | 1,211 | HEAVY |
| 45 | `GET /api/inventory-reports/catalog` | 1 | 1 | 1 | 1,200 | HEAVY |
| 46 | `GET /api/simple-reports/catalog` | 2 | 1 | 1 | 2,637 | HEAVY |

## Legend
- **p50/p95**: 50th/95th percentile of total request time (includes network + serialization)
- **Class**: From CANONICAL_ENDPOINTS.json — LIGHT (<50ms), MEDIUM (50-200ms), HEAVY (>200ms)
- **N**: Number of observations in this test run
