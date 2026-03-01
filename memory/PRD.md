# SitePe ERP — Product Requirements Document

## Original Problem Statement
Systematic architectural audit and refactoring of the ERP application to "world-best" quality standards, following a strict module-by-module process: audit → create audit documents → get approval → fix all identified issues.

## Current Module: Core Masters
### Status: IN PROGRESS (Phase 2 of fixing)

## What's Been Implemented

### Session 1 (Previous Fork) — 65 Fixes
- Centralized DB & Indexes for masters.py
- Dynamic party_types and bill_types CRUD APIs
- Server-side bill grand_total validation
- Atomic number series generation
- Audit trails & lifecycle for key masters
- Pagination on projects, sites, bank_accounts
- Report refactoring: replaced hardcoded party types in reports

### Session 2 (Current Fork - 2026-03-01) — ~65 Additional Fixes
**Batch A: Backend Validation & FK Constraints**
- A006: opening_balance_type Literal validation (cr/dr)
- A008/A009: Item unit/category FK validation against master collections
- A012/A014: Unique indexes for party_types.code, payment_types.code, bill_types.code
- A016: Project lifecycle management (active/completed/on_hold/archived)
- A018: Bank account opening_balance_date exposed in API
- A021: Party assigned_site_id validation against active sites
- A033-A035: Unique code enforcement for projects/sites/items
- A036-A039: Format validation (IFSC, GSTIN, PAN, account number)

**Batch B: Transaction Validations**
- B023: Rate contract atomic number generation
- B026/B028: Rate contract date/rate validation
- B031: Smart suppliers configurable party_type parameter
- B042: HSN codes DB-level search (replaced in-memory)
- B043-B045: Missing PUT endpoints for labour_categories, departments, cost_centers

**Batch C: Lifecycle & State Machine**
- C019: Site lifecycle management
- D002/D004/D005/D007: Bill/payment/expense type validation
- D016-D018: Salary, loans, staff advances in party ledger
- D053/D054: Party type cross-validation on transactions
- D057: Bank account FK validation
- F002-F010: Lifecycle for projects, sites, items, vehicles, equipment, expense categories, bank accounts, rate contracts

**Batch D: Computation Fixes**
- E004/E010/E011: Bill/challan line item validation (qty >= 0, rate >= 0, amount = qty*rate)
- E020: work_order_value >= 0 validation
- E037: Auto-update item_supplier_mappings.last_rate on bill create
- E043: grand_total 'is not None' fix
- E048/E049: retention_amount <= grand_total, due_date >= bill_date

**Batch E: Frontend Dynamic Types Hooks**
- Created usePartyTypes(), useBillTypes(), usePaymentTypes() hooks
- Updated DashboardPage, LedgersPage, BillsPage, PaymentsPage, DetailedReportsPage, ReportsPage

**Batch F: Audit Trails**
- I002/I004/I007/I008: Party, site, bank account, item update audit trails

## Scoreboard
- Total: 300 test items
- PASS (including FIXED): ~203
- FAIL: ~94 remaining
- PASS Rate: 67.7% (up from 47.3%)

## Remaining FAILs (~94) — Prioritized Backlog

### P0 (High Priority)
- CM-C001: 40+ hardcoded party types in backend (reports need more refactoring)
- CM-C017: payment_types seed defaults have hardcoded party types

### P1 (Medium Priority)
- CM-E005-E007: Bill tax_amount/subtotal/total_amount server validation
- CM-E023: Float precision in financial calculations
- CM-D019-D023: BillFormPage, PaymentFormPage hardcoded mappings
- CM-D030-D038: Module-specific hardcoded party types (salary, loans, P2)
- CM-G006/G008: Security improvements (site access, CEO guard)
- CM-F007/F011/F025: Item categories lifecycle, party type deactivation guard
- CM-I009/I010: Audit trails for party_types, masters.py operations

### P2 (Low Priority)
- CM-C014-C016: Unit/category hierarchy enrichment
- CM-C020-C025: Various field validation improvements
- CM-E008/E014-E018: Additional negative value prevention
- CM-E021-E022: Conversion factor zero prevention
- CM-E024-E026/E028-E032: Discount/GST/outstanding calculation validation
- CM-H021-H023: DB-level search for units/vehicles
- CM-D039-D046: Frontend pages with hardcoded type labels

## Architecture
```
/app/backend/
  ├── server.py          # Main API routes (parties, projects, sites, items, banks)
  ├── validators.py      # NEW: Shared FK/format validation helpers
  ├── feature_flags.py   # 125+ feature flags for safe rollout
  ├── deps.py            # Shared dependencies (DB, auth, number series)
  ├── routers/
  │   ├── transactions.py # Bills, payments, expenses, challans
  │   ├── masters.py      # Sub-masters (units, categories, vehicles, etc.)
  │   ├── party_types.py  # Dynamic party types CRUD
  │   ├── bill_types.py   # Dynamic bill types CRUD
  │   └── payment_types.py # Payment types CRUD
  └── models.py

/app/frontend/src/
  ├── hooks/
  │   └── useMasterTypes.js  # NEW: Dynamic type hooks
  └── pages/
      ├── DashboardPage.js   # Uses usePartyTypes hook
      ├── LedgersPage.js     # Uses usePartyTypes hook
      ├── BillsPage.js       # Uses useBillTypes hook
      ├── PaymentsPage.js    # Uses usePaymentTypes hook
      └── ...
```

## Upcoming Tasks
1. Fix remaining ~94 FAILs for Core Masters
2. Get user approval for Core Masters completion
3. Begin audit of next module (Bills)

## Excluded Modules (DO NOT TOUCH)
- P2 (p2.py) — Cash conversion logic
- Roznamcha (roznamcha.py) — Wallet logic
