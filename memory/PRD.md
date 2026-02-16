# Construction ERP - Product Requirements Document

## System Scale
- 343 API endpoints, 66 pages, 50 DB collections, 119 indexes
- 161 report endpoints, 218 automated V&V tests
- Tested at 375K+ rows (50 sites, 1K+ parties, 50K bills, 60K payments)

## Caching Layer (4 hot reports)
- Dashboard stats: 60s TTL (265ms→22ms, 92%)
- Site profit: 120s TTL (335ms→28ms, 92%)
- Expense summary: 90s TTL (1747ms→14ms, 99%)
- Financial summary: 90s TTL (963ms→15ms, 98%)

## Verification Cooldown
- 30-second server-side cooldown on all verify/check actions
- Cannot be bypassed from UI — server enforces created_at + 30s

## Roznamcha Quick Actions
- Wallet cards have Transfer/Spend buttons directly
- Empty state has "Create First Wallet" CTA
- Query params auto-open modals (?action=transfer/expense)

## Remarks
- Already in all transaction types (challan, bill, payment, expense, receipt, salary)
- Displayed as grey italic subtext below first column in ResponsiveTable
- Included in CSV exports

## Auth
Login: company_code + phone | Test: 1234 / 9876543210

## Completed (Feb 2026)
- [x] Full ERP: 10 modules, 161 reports, 10 responsive table pages
- [x] Report caching (4 hot endpoints, 92-99% speedup)
- [x] 30s verification cooldown (server-enforced)
- [x] Roznamcha entry visibility (wallet quick actions + empty CTA)
- [x] Remarks in tables as grey subtext + CSV exports
- [x] 218/218 V&V tests pass, zero regressions

## Upcoming
- Enhanced audit trail with IP logging
- Scale to 1M+ with Redis + MongoDB sharding
