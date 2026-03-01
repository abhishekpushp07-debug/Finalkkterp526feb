# SitePe ERP — Product Requirements Document

## Original Problem Statement
Complete architectural audit and refactoring of the SitePe ERP application to "world-best" quality standards, following a strict module-by-module process: Read → Audit → Approve → Fix.

## Application Overview
SitePe is a construction ERP platform managing sites, bills, challans, payments, inventory, ledgers, salary, loans, staff advances, and 100+ reports across 40+ modules.

## Tech Stack
- **Frontend:** React 18 + Shadcn/UI + Tailwind CSS
- **Backend:** FastAPI (Python 3.11) + MongoDB (Motor async)
- **3rd Party:** jspdf, jspdf-autotable, xlsx

## User Personas
- **CEO:** Full access, company-wide analytics, all reports
- **Site Admin:** Site-scoped operations (challans, bills, payments)
- **Accountant:** Financial operations, ledgers, reconciliation

## Core Masters Module — COMPLETED (220/220 items addressed)

### Session 1 Fixes (168 items: 159 FIXED, 9 N/A)
- Backend validation module (validators.py)
- Dynamic React hooks (useMasterTypes, useBillTypes)
- Comprehensive server-side validation
- Lifecycle management endpoints
- Audit trail coverage
- Unique DB indexes on startup

### Session 2 Fixes (52 items: 48 FIXED, 4 N/A)
- **C001:** 40+ backend hardcoded party types → dynamic get_payable_party_types()
- **C017/E035/E036:** Payment types seed fixed (no more transporter/other)
- **C022-C025:** Type validation (unit, vehicle, equipment, owner)
- **C014/C015/C016:** Hierarchy support for categories, base_unit enrichment
- **C020:** Party phone duplicate detection
- **C021:** Site-party mapping relationship validation
- **D027/D028:** Outstanding pages → dynamic party types from API
- **D039:** CompanyReportPage → backend dynamic types
- **D043:** AuditTrailPage → dynamic entity_types from API
- **D058:** Bill references validation on payments
- **E008:** Opening balance negative (intentional for advances)
- **E023/E030:** Float precision (money_round, round avg_rate)
- **E024:** Challan discount validation
- **E028:** Govt receipt net_amount validation
- **E031:** Negative stock prevention (clamp to 0)
- **E032:** Rate contract min/max qty validation
- **E044/E045:** Sort order compaction, auto-primary unit
- **E046/E047:** Line item amount validation
- **F007:** Item categories lifecycle endpoint
- **F011:** Party type deactivation blocking (if parties exist)
- **F015:** Party types re-ordering endpoint
- **F025:** Item-supplier mapping lifecycle
- **G011:** MongoDB injection prevention (re.escape)
- **G014:** PII masking helper
- **H007/H008:** Missing indexes (units, equipment, categories)
- **H019:** Sites pagination (page/limit/search)
- **H021/H022:** DB-level search for units, vehicles
- **C008/C009:** Line item FK warnings

## Architecture
```
/app
├── backend/
│   ├── deps.py          # DB, auth, helpers
│   ├── server.py        # Main routes (parties, sites, projects, items)
│   ├── validators.py    # Centralized validation (type enums, money_round, etc.)
│   ├── feature_flags.py # All flags ENABLED
│   ├── routers/
│   │   ├── masters.py           # Units, vehicles, equipment, categories, mappings
│   │   ├── transactions.py      # Challans, bills, payments, receipts
│   │   ├── party_types.py       # Party type CRUD + reorder + compact-sort
│   │   ├── bill_types.py        # Bill type CRUD
│   │   ├── payment_types.py     # Payment type CRUD + seed
│   │   ├── reports_simple.py    # 25 simple reports + KPI dashboard
│   │   ├── reports_comprehensive.py  # 60 comprehensive reports
│   │   ├── reports_expense.py   # Expense analysis reports
│   │   ├── finance.py           # Audit logs, bank accounts
│   │   └── ... (40+ routers)
│   └── models/
├── frontend/
│   ├── src/
│   │   ├── pages/              # 40+ pages
│   │   ├── hooks/              # useMasterTypes, useBillTypes
│   │   ├── components/         # Shared UI components
│   │   └── services/api.js     # API client
│   └── .env                    # All feature flags ENABLED
└── memory/
    ├── PRD.md
    ├── remaining_fails.txt
    └── erp_audit/
        ├── ERP_AUDIT_MASTER.md
        ├── FAILURES_REGISTER.md
        └── modules/core_masters/TESTBANK_300.md
```

## Testing Status
- **Testing Agent v3 (iteration_69.json):** 24 backend + 5 frontend tests = 100% pass
- **Previous testing (iteration_1.json):** 32 backend tests = 100% pass
- **Total verified:** 56 backend + 5 frontend tests across both sessions

## P2 & Roznamcha (Wallet) — UNTOUCHABLE
These modules have unique business logic and must NOT be modified during the audit.

## Upcoming Tasks (Prioritized)
1. **P0:** Get user approval for Core Masters module completion
2. **P1:** Begin audit of next module — "Bills" (M04)
3. **P2:** Continue with remaining 38 modules per audit priority list

## Backlog
- Company Insights modals
- Site Lifecycle V1 enhancements  
- CEO Performance Dashboard
- Feature Flag Dashboard (optional per user)
