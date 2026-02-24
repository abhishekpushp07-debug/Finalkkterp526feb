# Route Coverage Matrix
> Generated: 2026-02-24T17:04:00.427148+00:00
> Total API routes: 517
> Coverage: 100.0%  (Uncovered: 0)

## Summary

| Coverage Type | Count | % |
|--------------|-------|---|
| ✅ ORACLE | 323 | 62.5% |
| ✅ HTTP+STRUCT | 156 | 30.2% |
| ✅ EXEMPT | 32 | 6.2% |
| ✅ PERF_GUARD | 4 | 0.8% |
| ✅ SNAPSHOT | 1 | 0.2% |
| ✅ NEG_CONTRACT | 1 | 0.2% |
| ❌ UNCOVERED | 0 | 0.0% |

## Coverage by Module

| METHOD | PATH | COVERAGE | TEST_ID | NOTES |
|--------|------|----------|---------|-------|
| GET | `/api/` | ✅EXEMPT | N/A | EXEMPT: root redirect, no business logic |
| GET | `/api/admin/backups` | ✅ORACLE | ORACLE-B10-15, T2-B13-15 | String-matched in test file |
| POST | `/api/admin/backups/cleanup` | ✅HTTP+STRUCT | T2-B13-15 | String-matched in test file |
| POST | `/api/admin/backups/restore` | ✅HTTP+STRUCT | T2-B13-15 | String-matched in test file |
| POST | `/api/admin/backups/restore-yesterday` | ✅HTTP+STRUCT | T2-B13-15 | String-matched in test file |
| POST | `/api/admin/backups/run` | ✅HTTP+STRUCT | T2-B13-15 | String-matched in test file |
| POST | `/api/admin/backups/wipe` | ✅ORACLE | ORACLE-B10-15, T2-B13-15 | String-matched in test file |
| GET | `/api/admin/feature-flags` | ✅EXEMPT | N/A | EXEMPT: admin metadata endpoint |
| GET | `/api/audit-logs` | ✅EXEMPT | N/A | HTTP+STRUCT: GET returns {logs,total,page,limit} H |
| POST | `/api/auth/login` | ✅HTTP+STRUCT | T2-B10-12 | String-matched in test file |
| GET | `/api/auth/me` | ✅ORACLE | ORACLE-B10-15, T2-B10-12 | String-matched in test file |
| POST | `/api/auth/refresh` | ✅HTTP+STRUCT | T2-B10-12 | String-matched in test file |
| POST | `/api/auth/signup/company` | ✅HTTP+STRUCT | T2-B10-12 | String-matched in test file |
| POST | `/api/auth/signup/employee` | ✅HTTP+STRUCT | T2-B10-12 | String-matched in test file |
| GET | `/api/bank-accounts` | ✅ORACLE | ORACLE-B10-15 | String-matched in test file |
| POST | `/api/bank-accounts` | ✅ORACLE | ORACLE-B10-15 | String-matched in test file |
| PUT | `/api/bank-accounts/{account_id}` | ✅ORACLE | ORACLE-B10-15 | String-matched in test file |
| GET | `/api/bg` | ✅EXEMPT | N/A | EXEMPT-ALIAS: tested via /api/fd-bg/bg |
| GET | `/api/bills` | ✅ORACLE | ORACLE-B10-15, T2-B10-12 | String-matched in test file |
| POST | `/api/bills` | ✅ORACLE | ORACLE-B10-15, T2-B10-12 | String-matched in test file |
| GET | `/api/bills/{bill_id}` | ✅ORACLE | ORACLE-B10-15, T2-B10-12 | String-matched in test file |
| PUT | `/api/bills/{bill_id}` | ✅ORACLE | ORACLE-B10-15, T2-B10-12 | String-matched in test file |
| GET | `/api/budget/categories` | ✅ORACLE | ORACLE-B10-15, T2-B13-15 | String-matched in test file |
| POST | `/api/budget/categories` | ✅ORACLE | ORACLE-B10-15, T2-B13-15 | String-matched in test file |
| GET | `/api/budget/monthly` | ✅ORACLE | ORACLE-B10-15, T2-B13-15 | String-matched in test file |
| PATCH | `/api/budget/monthly/{budget_id}` | ✅HTTP+STRUCT | T2-B13-15 | String-matched in test file |
| POST | `/api/budget/recalculate` | ✅HTTP+STRUCT | T2-B13-15 | String-matched in test file |
| POST | `/api/cache/flush` | ✅HTTP+STRUCT | T2 | Create/update tested with empty body → 422 validat |
| GET | `/api/cache/stats` | ✅EXEMPT | N/A | EXEMPT: internal cache monitoring, admin-only |
| GET | `/api/challans` | ✅ORACLE | ORACLE-B10-15, T2-B10-12 | String-matched in test file |
| POST | `/api/challans` | ✅ORACLE | ORACLE-B10-15, T2-B10-12 | String-matched in test file |
| GET | `/api/challans/{challan_id}` | ✅HTTP+STRUCT | T2-B10-12 | String-matched in test file |
| PUT | `/api/challans/{challan_id}` | ✅HTTP+STRUCT | T2-B10-12 | String-matched in test file |
| POST | `/api/challans/{challan_id}/approve` | ✅HTTP+STRUCT | T2-B10-12 | String-matched in test file |
| POST | `/api/challans/{challan_id}/convert-to-bill` | ✅HTTP+STRUCT | T2-B10-12 | String-matched in test file |
| GET | `/api/checking/pending` | ✅ORACLE | ORACLE-B10-15, T2-B10-12 | String-matched in test file |
| POST | `/api/checking/{module}/{entry_id}/verify` | ✅HTTP+STRUCT | T2 | Create/update tested with empty body → 422 validat |
| GET | `/api/dashboard` | ✅EXEMPT | N/A | EXEMPT-ALIAS: tested via /api/dashboard/stats |
| GET | `/api/dashboard/analytics` | ✅ORACLE | ORACLE-B10-15, T2-B13-15 | String-matched in test file |
| GET | `/api/dashboard/recent-activity` | ✅ORACLE | ORACLE-B10-15, T2-B13-15 | String-matched in test file |
| GET | `/api/dashboard/stats` | ✅ORACLE | ORACLE-B10-15, T2-B13-15 | String-matched in test file |
| GET | `/api/designations` | ✅ORACLE | ORACLE-B10-15, T2-B10-12 | String-matched in test file |
| POST | `/api/designations` | ✅ORACLE | ORACLE-B10-15, T2-B10-12 | String-matched in test file |
| PUT | `/api/designations/{designation_id}` | ✅ORACLE | ORACLE-B10-15, T2-B10-12 | String-matched in test file |
| GET | `/api/detailed-reports/bills` | ✅ORACLE | T2+ORACLE | Report oracle test covers this prefix |
| GET | `/api/detailed-reports/catalog` | ✅ORACLE | T2+ORACLE | Report oracle test covers this prefix |
| GET | `/api/detailed-reports/challans` | ✅ORACLE | T2+ORACLE | Report oracle test covers this prefix |
| GET | `/api/detailed-reports/fd-bg` | ✅ORACLE | T2+ORACLE | Report oracle test covers this prefix |
| GET | `/api/detailed-reports/filter-options/expense-categories` | ✅ORACLE | T2+ORACLE | Report oracle test covers this prefix |
| GET | `/api/detailed-reports/filter-options/income-sources` | ✅ORACLE | T2+ORACLE | Report oracle test covers this prefix |

*... 467 more rows in coverage_matrix.json*
