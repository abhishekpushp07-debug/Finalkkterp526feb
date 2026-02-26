# S9M — Data Retention Policy

## High-Growth Collections

| Collection | Current Docs | Retention | Archive Strategy |
|---|---|---|---|
| audit_logs | 972 | 90 days active, archive older | Move to audit_logs_archive; TTL index on created_at |
| budget_audit | 82 | No policy needed | N/A |
| ceo_audit_logs | 17 | 180 days active | Archive to ceo_audit_archive |
| daily_summary | 110 | 365 days active | Archive yearly summaries; keep rolling 12 months |
| export_jobs | 26 | 30 days active | Delete completed jobs > 30d; keep failed for 90d |
| items | 2026 | No policy needed | N/A |
| parties | 520 | No policy needed | N/A |
| permissions | 108 | No policy needed | N/A |
| report_jobs_v1 | 1 | 30 days active | Delete completed jobs > 30d |
| report_snapshots_daily_v1 | 3 | 90 days active | Archive monthly aggregates; keep daily for 90d |
| verification_audit | 5 | 90 days active | Archive to cold storage after 90d |

## Low-Growth Collections (no action needed)
- backup_logs: 6 docs
- bg_expenses: 0 docs
- bills: 11 docs
- budget_categories: 12 docs
- ceo_broadcasts: 2 docs
- ceo_support_tickets: 6 docs
- challans: 6 docs
- companies: 15 docs
- designations: 8 docs
- expenses: 14 docs
- govt_receipts: 1 docs
- inventory_stock: 5 docs
- item_supplier_mappings: 25 docs
- item_unit_mappings: 1 docs
- loan_schedule_v2: 0 docs
- loans_v2: 0 docs
- monthly_budgets: 12 docs
- number_series: 6 docs
- other_income: 0 docs
- p2_deals: 0 docs
- payment_types: 17 docs
- payments: 5 docs
- projects: 2 docs
- roznamcha_expenses: 0 docs
- salary_payments: 4 docs
- salary_slips: 5 docs
- salary_staff: 5 docs
- salary_templates: 0 docs
- site_transfers: 2 docs
- site_transfers_v2: 2 docs
- sites: 45 docs
- stock_transactions: 3 docs
- system.profile: 4 docs
- units: 1 docs
- user_settings: 1 docs
- users: 3 docs
- wp_stage: 4 docs