# Construction ERP - Product Requirements Document

## Core Accounting Rules (Immutable)
- Supplier = Bill-based (accrual). Non-supplier = Payment-based (cash). Challans = NEVER expense.
- Site-to-site transfers: eliminated at company level by default.
- Roznamcha: Only DEBIT-as-EXPENSE entries count. Wallet transfers != expense.
- P2 commission = Office Site expense -> company P&L overhead.
- FD principal = Asset (NOT expense). FD interest = Income (site or office).
- BG charges = Site expense -> site P&L + company P&L. Unpaid BG charges appear in Outstanding Payables.
- Staff salary site: assigned_site_id on party -> salary posts to that site. Default = Office.

## Modules (10)
1. **Challans/Bills/Payments** - Core transaction engine
2. **Site Transfers** - Inter-site material movement with stock tracking
3. **Outstanding Payables/Receivables** - Universal, includes P2 pending + BG unpaid charges
4. **Roznamcha** - Cash wallet management with double-entry transfers
5. **P2** - GST bill commission tracking with partial receipts
6. **FD** - Fixed Deposit asset tracking (NOT expense)
7. **BG** - Bank Guarantee with charges as site expenses, FD linkage
8. **Inventory** - Stock management with GRN, consumption, transfers
9. **Salary Entry** - Staff salary payments with auto site resolution
10. **Reports** - 161 report endpoints across 13 sections

## System Scale
- 343 API endpoints across 28 modules
- 66 frontend pages
- 50 DB collections
- 161 report endpoints
- 218 automated V&V tests
- Tested at 375K+ rows (50 sites, 1K parties, 50K bills, 60K payments)

## QA Status (Feb 2026)
- **V&V Harness**: 218/218 PASS at 375K+ scale (130.6s)
- **CI Pipeline**: `/app/backend/ci_pipeline.sh` (smoke + full modes)
- **Performance**: All SLAs met — List APIs <500ms, Reports <7s
- **Invariants**: All 7 pass (atomicity, amounts, dues, inventory, idempotency, referential, RBAC)
- **Security**: Auth, XSS, secrets leak tests all pass
- **Report Coverage**: 161/161 endpoints tested
- **Unique Indexes**: salary_entries(company_id+staff_party_id+salary_month)

## Performance at Scale
| Category | Max p95 | SLA |
|----------|---------|-----|
| List APIs | 268ms | 500ms |
| Report APIs | 1779ms | 7000ms |
| Outstanding Payables | 351ms | 7000ms |

## Auth
Login: company_code + phone. Test: 1234 / 9876543210

## Completed (Feb 2026)
- [x] Salary Entry Module with auto site resolution
- [x] BG unpaid charges in Outstanding Payables
- [x] Nightly CI pipeline with 218-test harness
- [x] Load testing at 375K+ rows — all SLAs pass
- [x] Performance optimizations (aggregation pipelines, indexes)
- [x] Fixed: audit-trail 500, inventory movement 500, duplicate salary
- [x] Flight Readiness Report: GO FOR LAUNCH

## Upcoming/Future
- Mobile optimization for full app
- Saved Filters/Views for reports
- Enhanced audit trail with detailed logging
- Scale to 1M+ rows with sharding strategy
