# S9N — Restore Drill Proof
Date: 2026-02-26T22:04:10.847987+00:00

## Backup
- Tool: mongodump
- Source DB: test_database
- Backup path: /app/backups/local/9n_drill/test_database
- BSON files: 48
- Status: SUCCESS

## Restore (into sandbox)
- Target DB: test_database_9n_sandbox
- Status: SUCCESS

## Verification (collection counts)
| Collection | Original | Restored | Match |
|---|---|---|---|
| audit_logs | 972 | 972 | ✅ |
| backup_logs | 6 | 6 | ✅ |
| bg_expenses | 0 | 0 | ✅ |
| bills | 11 | 11 | ✅ |
| budget_audit | 82 | 82 | ✅ |
| budget_categories | 12 | 12 | ✅ |
| ceo_audit_logs | 17 | 17 | ✅ |
| ceo_broadcasts | 2 | 2 | ✅ |
| ceo_support_tickets | 6 | 6 | ✅ |
| challans | 6 | 6 | ✅ |
| companies | 15 | 15 | ✅ |
| daily_summary | 110 | 110 | ✅ |
| designations | 8 | 8 | ✅ |
| expenses | 14 | 14 | ✅ |
| export_jobs | 26 | 26 | ✅ |
| govt_receipts | 1 | 1 | ✅ |
| inventory_stock | 5 | 5 | ✅ |
| item_supplier_mappings | 25 | 25 | ✅ |
| item_unit_mappings | 1 | 1 | ✅ |
| items | 2026 | 2026 | ✅ |
| loan_schedule_v2 | 0 | 0 | ✅ |
| loans_v2 | 0 | 0 | ✅ |
| monthly_budgets | 12 | 12 | ✅ |
| number_series | 6 | 6 | ✅ |
| other_income | 0 | 0 | ✅ |
| p2_deals | 0 | 0 | ✅ |
| parties | 520 | 520 | ✅ |
| payment_types | 17 | 17 | ✅ |
| payments | 5 | 5 | ✅ |
| permissions | 108 | 108 | ✅ |
| projects | 2 | 2 | ✅ |
| report_jobs_v1 | 1 | 1 | ✅ |
| report_snapshots_daily_v1 | 3 | 3 | ✅ |
| report_snapshots_monthly_v1 | 2 | 2 | ✅ |
| roznamcha_expenses | 0 | 0 | ✅ |
| salary_payments | 4 | 4 | ✅ |
| salary_slips | 5 | 5 | ✅ |
| salary_staff | 5 | 5 | ✅ |
| salary_templates | 0 | 0 | ✅ |
| site_transfers | 2 | 2 | ✅ |
| site_transfers_v2 | 2 | 2 | ✅ |
| sites | 45 | 45 | ✅ |
| stock_transactions | 3 | 3 | ✅ |
| units | 1 | 1 | ✅ |
| user_settings | 1 | 1 | ✅ |
| users | 3 | 3 | ✅ |
| verification_audit | 5 | 5 | ✅ |
| wp_stage | 4 | 4 | ✅ |

**Overall: PASS**

Sandbox DB dropped after verification: ✅