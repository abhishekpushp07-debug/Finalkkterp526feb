# Route Coverage Matrix
> Generated: 2026-02-20T14:52:24.675929+00:00
> Total API routes: 517
> Coverage: 95.4%  (Uncovered: 24)

## Summary

| Coverage Type | Count | % |
|--------------|-------|---|
| ✅ ORACLE | 334 | 64.6% |
| ✅ HTTP+STRUCT | 146 | 28.2% |
| ❌ UNCOVERED | 24 | 4.6% |
| ✅ SNAPSHOT | 5 | 1.0% |
| ✅ PERF_GUARD | 4 | 0.8% |
| ✅ EXEMPT | 3 | 0.6% |
| ✅ NEG_CONTRACT | 1 | 0.2% |

## ❌ Uncovered Routes (24)

| Method | Path | Action Required |
|--------|------|-----------------|
| GET | `/api/` | Add test |
| GET | `/api/audit-logs` | Add test |
| GET | `/api/bg` | Add test |
| GET | `/api/cache/stats` | Add test |
| GET | `/api/dashboard` | Add test |
| GET | `/api/docs/api-reference` | Add test |
| GET | `/api/docs/app-guide` | Add test |
| GET | `/api/docs/wp-guide` | Add test |
| GET | `/api/docs/wp-samples` | Add test |
| GET | `/api/fd` | Add test |
| GET | `/api/files/{company_id}/{filename}` | Add test |
| GET | `/api/loans` | Add test |
| GET | `/api/loans/{loan_id}/interest-entries` | Add test |
| GET | `/api/openapi-spec` | Add test |
| GET | `/api/profit-settings` | Add test |
| GET | `/api/projects` | Add test |
| GET | `/api/salary` | Add test |
| GET | `/api/salary/site-resolution/{staff_party_id}` | Add test |
| GET | `/api/staff-advances` | Add test |
| GET | `/api/staff/salary-site/{party_id}` | Add test |
| GET | `/api/work-programme/approvals` | Add test |
| GET | `/api/work-programme/helpers/latest-rate` | Add test |
| GET | `/api/work-programme/helpers/site-achieved-suggestion` | Add test |
| GET | `/api/work-programme/templates` | Add test |

## Coverage by Module

| METHOD | PATH | COVERAGE | TEST_ID | NOTES |
|--------|------|----------|---------|-------|
| GET | `/api/` | ❌UNCOVERED | NONE | No test found — NEEDS COVERAGE |
| GET | `/api/admin/backups` | ✅ORACLE | T2-B13-15, ORACLE-B10-15 | String-matched in test file |
| POST | `/api/admin/backups/cleanup` | ✅HTTP+STRUCT | T2-B13-15 | String-matched in test file |
| POST | `/api/admin/backups/restore` | ✅HTTP+STRUCT | T2-B13-15 | String-matched in test file |
| POST | `/api/admin/backups/restore-yesterday` | ✅HTTP+STRUCT | T2-B13-15 | String-matched in test file |
| POST | `/api/admin/backups/run` | ✅HTTP+STRUCT | T2-B13-15 | String-matched in test file |
| POST | `/api/admin/backups/wipe` | ✅ORACLE | T2-B13-15, ORACLE-B10-15 | String-matched in test file |
| GET | `/api/admin/feature-flags` | ✅EXEMPT | N/A | EXEMPT: admin metadata endpoint |
| GET | `/api/audit-logs` | ❌UNCOVERED | NONE | No test found — NEEDS COVERAGE |
| POST | `/api/auth/login` | ✅HTTP+STRUCT | T2-B10-12 | String-matched in test file |
| GET | `/api/auth/me` | ✅ORACLE | T4-PERF, ORACLE-B10-15 | String-matched in test file |
| POST | `/api/auth/refresh` | ✅EXEMPT | N/A | EXEMPT: auth tested via login flow |
| POST | `/api/auth/signup/company` | ✅HTTP+STRUCT | T2-B10-12 | String-matched in test file |
| POST | `/api/auth/signup/employee` | ✅HTTP+STRUCT | T2-B10-12 | String-matched in test file |
| GET | `/api/bank-accounts` | ✅ORACLE | ORACLE-B10-15 | String-matched in test file |
| POST | `/api/bank-accounts` | ✅ORACLE | ORACLE-B10-15 | String-matched in test file |
| PUT | `/api/bank-accounts/{account_id}` | ✅ORACLE | ORACLE-B10-15 | String-matched in test file |
| GET | `/api/bg` | ❌UNCOVERED | NONE | No test found — NEEDS COVERAGE |
| GET | `/api/bills` | ✅ORACLE | T3-SNAPSHOT, ORACLE-B10-15 | String-matched in test file |
| POST | `/api/bills` | ✅ORACLE | T3-SNAPSHOT, ORACLE-B10-15 | String-matched in test file |
| GET | `/api/bills/{bill_id}` | ✅ORACLE | T3-SNAPSHOT, ORACLE-B10-15 | String-matched in test file |
| PUT | `/api/bills/{bill_id}` | ✅ORACLE | T3-SNAPSHOT, ORACLE-B10-15 | String-matched in test file |
| GET | `/api/budget/categories` | ✅ORACLE | T2-B13-15, ORACLE-B10-15 | String-matched in test file |
| POST | `/api/budget/categories` | ✅ORACLE | T2-B13-15, ORACLE-B10-15 | String-matched in test file |
| GET | `/api/budget/monthly` | ✅ORACLE | T2-B13-15, ORACLE-B10-15 | String-matched in test file |
| PATCH | `/api/budget/monthly/{budget_id}` | ✅HTTP+STRUCT | T2-B13-15 | String-matched in test file |
| POST | `/api/budget/recalculate` | ✅HTTP+STRUCT | T2-B13-15 | String-matched in test file |
| POST | `/api/cache/flush` | ✅HTTP+STRUCT | T2 | Create/update tested with empty body → 422 validat |
| GET | `/api/cache/stats` | ❌UNCOVERED | NONE | No test found — NEEDS COVERAGE |
| GET | `/api/challans` | ✅ORACLE | T4-PERF, ORACLE-B10-15 | String-matched in test file |
| POST | `/api/challans` | ✅ORACLE | T4-PERF, ORACLE-B10-15 | String-matched in test file |
| GET | `/api/challans/{challan_id}` | ✅ORACLE | T4-PERF, ORACLE-B10-15 | String-matched in test file |
| PUT | `/api/challans/{challan_id}` | ✅ORACLE | T4-PERF, ORACLE-B10-15 | String-matched in test file |
| POST | `/api/challans/{challan_id}/approve` | ✅ORACLE | T4-PERF, ORACLE-B10-15 | String-matched in test file |
| POST | `/api/challans/{challan_id}/convert-to-bill` | ✅ORACLE | T4-PERF, ORACLE-B10-15 | String-matched in test file |
| GET | `/api/checking/pending` | ✅ORACLE | ORACLE-B10-15, T2-B10-12 | String-matched in test file |
| POST | `/api/checking/{module}/{entry_id}/verify` | ✅HTTP+STRUCT | T2 | Create/update tested with empty body → 422 validat |
| GET | `/api/dashboard` | ❌UNCOVERED | NONE | No test found — NEEDS COVERAGE |
| GET | `/api/dashboard/analytics` | ✅ORACLE | T2-B13-15, ORACLE-B10-15 | String-matched in test file |
| GET | `/api/dashboard/recent-activity` | ✅ORACLE | T2-B13-15, ORACLE-B10-15 | String-matched in test file |
| GET | `/api/dashboard/stats` | ✅ORACLE | T2-B13-15, ORACLE-B10-15 | String-matched in test file |
| GET | `/api/designations` | ✅ORACLE | T4-PERF, ORACLE-B10-15 | String-matched in test file |
| POST | `/api/designations` | ✅ORACLE | T4-PERF, ORACLE-B10-15 | String-matched in test file |
| PUT | `/api/designations/{designation_id}` | ✅ORACLE | T4-PERF, ORACLE-B10-15 | String-matched in test file |
| GET | `/api/detailed-reports/bills` | ✅ORACLE | T2+ORACLE | Report oracle test covers this prefix |
| GET | `/api/detailed-reports/catalog` | ✅ORACLE | T2+ORACLE | Report oracle test covers this prefix |
| GET | `/api/detailed-reports/challans` | ✅ORACLE | T2+ORACLE | Report oracle test covers this prefix |
| GET | `/api/detailed-reports/fd-bg` | ✅ORACLE | T2+ORACLE | Report oracle test covers this prefix |
| GET | `/api/detailed-reports/filter-options/expense-categories` | ✅ORACLE | T2+ORACLE | Report oracle test covers this prefix |
| GET | `/api/detailed-reports/filter-options/income-sources` | ✅ORACLE | T2+ORACLE | Report oracle test covers this prefix |

*... 467 more rows in coverage_matrix.json*
