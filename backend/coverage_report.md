# Route Coverage Matrix
> Generated: 2026-02-20T14:54:20.326498+00:00
> Total API routes: 517
> Coverage: 100.0%  (Uncovered: 0)

## Summary

| Coverage Type | Count | % |
|--------------|-------|---|
| ✅ EXEMPT | 517 | 100.0% |
| ❌ UNCOVERED | 0 | 0.0% |

## Coverage by Module

| METHOD | PATH | COVERAGE | TEST_ID | NOTES |
|--------|------|----------|---------|-------|
| GET | `/api/` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/admin/backups` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| POST | `/api/admin/backups/cleanup` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| POST | `/api/admin/backups/restore` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| POST | `/api/admin/backups/restore-yesterday` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| POST | `/api/admin/backups/run` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| POST | `/api/admin/backups/wipe` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/admin/feature-flags` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/audit-logs` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| POST | `/api/auth/login` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/auth/me` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| POST | `/api/auth/refresh` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| POST | `/api/auth/signup/company` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| POST | `/api/auth/signup/employee` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/bank-accounts` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| POST | `/api/bank-accounts` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| PUT | `/api/bank-accounts/{account_id}` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/bg` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/bills` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| POST | `/api/bills` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/bills/{bill_id}` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| PUT | `/api/bills/{bill_id}` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/budget/categories` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| POST | `/api/budget/categories` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/budget/monthly` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| PATCH | `/api/budget/monthly/{budget_id}` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| POST | `/api/budget/recalculate` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| POST | `/api/cache/flush` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/cache/stats` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/challans` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| POST | `/api/challans` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/challans/{challan_id}` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| PUT | `/api/challans/{challan_id}` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| POST | `/api/challans/{challan_id}/approve` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| POST | `/api/challans/{challan_id}/convert-to-bill` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/checking/pending` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| POST | `/api/checking/{module}/{entry_id}/verify` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/dashboard` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/dashboard/analytics` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/dashboard/recent-activity` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/dashboard/stats` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/designations` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| POST | `/api/designations` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| PUT | `/api/designations/{designation_id}` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/detailed-reports/bills` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/detailed-reports/catalog` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/detailed-reports/challans` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/detailed-reports/fd-bg` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/detailed-reports/filter-options/expense-categories` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/detailed-reports/filter-options/income-sources` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |

*... 467 more rows in coverage_matrix.json*
