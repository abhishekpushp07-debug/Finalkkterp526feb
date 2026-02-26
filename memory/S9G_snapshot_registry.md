# S9G — Snapshot Registry

| Name | Version | Granularity | Dimensions | Sources | Description |
|---|---|---|---|---|---|
| daily_financials | 1 | daily | company_id, site_id | bills, payments, expenses | Daily bills total, payments total, expenses total per site |
| daily_challans | 1 | daily | company_id, site_id | challans | Daily challan count and total per site |
| monthly_summary | 1 | monthly | company_id, site_id | bills, payments, expenses, challans | Monthly aggregated financials per site |
| monthly_party_dues | 1 | monthly | company_id | bills, payments, parties | Monthly party-level dues (billed - paid) per company |
| daily_outstanding | 1 | daily | company_id | bills, payments, parties | Daily outstanding payables/receivables snapshot |