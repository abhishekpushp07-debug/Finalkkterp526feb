# Construction ERP - Product Requirements Document

## System Inventory (Discovered)
- **64 frontend routes**, **90+ backend API endpoints**, **41 MongoDB collections**, **74 report endpoints**, **2125 total documents**
- 8 report sections: Expense(10), Site Transfer(10), Roznamcha(5), Inventory(10), Detailed(6), Simple(12), Comprehensive(10), Legacy(9), Outstanding(2)

## QA Results — 83/83 PASSED (Feb 15, 2026)

### Test Coverage
| Layer | Tests | Status |
|-------|-------|--------|
| All 74 Reports (default + dates + schema) | 4 | PASS |
| Comprehensive Financial Reports (10) | included | PASS |
| Simple Reports (12) | included | PASS |
| Legacy Reports (9) | included | PASS |
| Business Invariants (math, inventory, roznamcha) | 10 | PASS |
| Security (auth, IDOR, SQLi, XSS, payload) | 7 | PASS |
| Performance (login, dashboard, list, search, reports, create) | 6 | PASS |
| Critical Flows (challan, payment, roznamcha, transfers, outstanding) | 5 | PASS |
| Concurrency & Edge Cases | 7 | PASS |
| Data Integrity (dupes, fields, exports, audit) | 6 | PASS |

### SLA Results
- Login: <2s ✅ | Dashboard: <2s ✅ | List APIs p95: <700ms ✅
- Search p95: <300ms ✅ | Reports p95: <12s ✅ | Create transaction: <1200ms ✅
- Zero crashes ✅ | Zero RBAC bypass ✅ | Zero data corruption ✅

### Defects Found & Fixed (Previous Run)
1. 44 duplicate document numbers — FIXED
2. 1 negative inventory — FIXED
3. 19 amount inconsistencies — FIXED
4. Profit engine missing roznamcha field — FIXED
5. 13 DB indexes added for performance

## Core Rules (Immutable)
- Supplier = Bill-based (accrual). Non-supplier = Payment-based (cash). Challans = NEVER expense.
- Site-to-site: eliminated at company level. Roznamcha: only EXPENSE debits count.
- Profit engine: `profit_engine.py` is single source of truth.

## Auth
Login: company_code + phone (passwordless). Account: 1234 / 9876543210

## Future/Backlog
- Unique DB constraints on document numbers
- Mobile optimization
- Saved Filters for reports
