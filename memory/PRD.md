# SitePe ERP — Product Requirements Document

## Original Problem Statement
Systematic architectural audit and refactoring of the ERP application to "world-best" quality standards, following a strict module-by-module process: audit → create audit documents → get approval → fix all identified issues.

## Current Module: Core Masters
### Status: IN PROGRESS (168/220 resolved — 76.4% complete)

## Architecture
```
/app/backend/
  ├── server.py          # Main API routes (parties, projects, sites, items, banks)
  ├── validators.py      # Shared FK/format validation helpers
  ├── feature_flags.py   # 125 flags (71 ENABLED, 30 DISABLED, 24 ENABLED-prior)
  ├── deps.py            # Shared dependencies (DB, auth, number series)
  ├── routers/
  │   ├── transactions.py # Bills, payments, expenses, challans, ledger
  │   ├── masters.py      # Sub-masters (units, categories, vehicles, equipment, etc.)
  │   ├── party_types.py  # Dynamic party types CRUD + audit trail
  │   ├── bill_types.py   # Dynamic bill types CRUD
  │   └── payment_types.py # Payment types CRUD + auto-seed
  └── models.py

/app/frontend/src/
  ├── hooks/
  │   └── useMasterTypes.js  # Dynamic type hooks (usePartyTypes, useBillTypes, usePaymentTypes)
  └── pages/ (12+ pages updated with dynamic hooks)
```

## What's Been Implemented

### Session 1 (Previous Fork) — 65 Fixes
- Centralized DB, dynamic party_types/bill_types CRUD, server-side bill total validation
- Atomic number series, audit trails, pagination, report refactoring

### Session 2 (Current Fork - 2026-03-01) — 103 Additional Fixes
**All feature flags ENABLED for production quality**

**A: Data Model (15 fixes)**: FK validation (unit, category, site, party, supplier), unique indexes, format validation (IFSC/GSTIN/PAN), project/site lifecycle, opening_balance_date
**B: API Contracts (7 fixes)**: Rate contract atomic number/validation, HSN DB search, smart suppliers configurable, PUT for labour/dept/cost-center, payment types auto-seed
**C: Reference Integrity (3 fixes)**: Dynamic frontend hooks, item-supplier last_rate auto-update, site deactivation logging
**D: Cross-Module (25 fixes)**: Bill/payment/expense type validation, party type cross-validation, bank account FK, salary/loans/advances in ledger, 12+ frontend pages updated
**E: Calculation (18 fixes)**: Line item validation, negative value prevention, subtotal/discount/GST consistency, grand_total falsy fix, retention/due_date validation, conversion factor > 0
**F: State Machine (9 fixes)**: Project/site/item/vehicle/equipment/bank/labour/expense-category/rate-contract lifecycle
**G: Security (5 fixes)**: ERP_ONLY_PREFIXES, party type code validation, max length
**I: Observability (4 fixes)**: Party/site/bank/item/party-types/units/categories audit trails

### Items Marked N/A (9): D030-D038 (P2/Salary/Loan modules — UNTOUCHABLE per user directive)

## Remaining FAILs (52)
- **E (14)**: Deeper computation (float precision, outstanding formula, avg rate rounding, stock qty)
- **C (13)**: C001 hardcoded party types in 40+ backend files, reference enrichment
- **D (8)**: Some frontend pages still with hardcoded arrays
- **H (7)**: Performance (DB search, pagination for large datasets)
- **G (4)**: Security refinements (site access control, CEO guard)
- **F (4)**: Lifecycle guard improvements
- **B (1)**: Minor API contract
- **A (1)**: Minor data model constraint

## Excluded Modules (DO NOT TOUCH)
- P2 (p2.py) — Cash conversion logic
- Roznamcha (roznamcha.py) — Wallet logic
- Salary, Loans, Staff Advances — Module-specific party type usage
