# SitePe ERP — Product Requirements Document (PRD)
**Last Updated:** March 2026

## 1. Original Problem Statement
The user mandates a complete architectural audit and refactoring of the SitePe ERP application to achieve "world-best" quality standards. All feature development is paused. The process follows a strict "PLAN BEST — MASTER PROMPT" with module-by-module auditing, 300-question test banks, and approval gates.

## 2. Current Status
- **Stage 0 (Discovery):** COMPLETE — 40 modules, 91 DB collections, 105 routes discovered. CANONICAL_SOURCE_MATRIX filled.
- **Stage 1 (Core Masters Audit):** COMPLETE — 300Q test bank created + 24 FAILs FIXED in code.
- **Fixes Applied (24 total):**
  - masters.py → shared deps.py DB + cached auth (B001, B002, B003, H025, G015)
  - Dead enum deprecation (A001, A002, A003)
  - Compound indexes on 8 master collections (H001-H006)
  - Runtime bugfix: rate_contracts line 809 (B019)
  - Security: party_types permission gate + regex escape + defaults (G004, B024, A011)
  - bill_types collection + CRUD API + auto-seed (A015, D006)
  - Party type validation on create (A007, flag-gated)
  - Server-side grand_total validation (E001, E002, flag-gated)
  - Atomic number series generation (E041)
  - reports_comprehensive.py shared DB (B003)
  - Dynamic party type helpers + report integration (D008, D009)
  - Payment/expense amount validation (E012, E013)
  - Transaction type validation: challan + payment (D001, D003, flag-gated)
  - Frontend billTypeAPI added

## 3. Architecture
```
/app
├── backend/ (FastAPI + MongoDB)
│   ├── server.py (main app, 900+ lines)
│   ├── deps.py (shared DB, auth, helpers, get_party_type_codes)
│   ├── feature_flags.py (all flags, includes 8 new audit flags)
│   ├── models.py (Pydantic models, deprecated enums marked)
│   └── routers/ (53 files including new bill_types.py)
├── frontend/ (React)
│   └── src/services/api.js (includes billTypeAPI)
└── memory/
    ├── ERP_AUDIT_MASTER.md
    └── erp_audit/
        ├── CANONICAL_SOURCE_MATRIX.md
        ├── FAILURES_REGISTER.md (196 remaining FAILs)
        └── modules/core_masters/ (TESTBANK_300 + ACCEPTANCE_PACKET + MANIFEST)
```

## 4. Remaining Work (196 FAILs)
### P0 (Critical): ~24 remaining
- Hardcoded party types in backend reports/KPIs (8 P0s) — helper deployed, needs integration in 20+ files
- Frontend hardcoded type arrays (1 P0 + 13 P1s)

### P1 (High): ~68 remaining
- Ledger missing salary/loans/advances entries
- Frontend type hooks integration
- Lifecycle management for parties, projects, items
- Missing audit trails

### P2 (Medium): ~102 remaining
- Validation (negative amounts, format checks, FK constraints)
- Pagination for projects/sites/banks
- State machine gaps
- Observability/audit trails

## 5. Feature Flags Deployed (Audit)
| Flag | Status | Purpose |
|------|--------|---------|
| FF_MASTERS_SHARED_DB_V1 | ENABLED | masters.py shared DB |
| FF_MASTERS_INDEXES_V1 | ENABLED | Compound indexes |
| FF_SERVER_VALIDATE_GRAND_TOTAL_V1 | DISABLED | Server-side bill validation |
| FF_BILL_TYPES_MASTER_V1 | DISABLED | Dynamic bill types |
| FF_VALIDATE_PARTY_TYPE_V1 | DISABLED | Party type validation |
| FF_DYNAMIC_PARTY_TYPES_V1 | DISABLED | Dynamic type helpers |
| FF_VALIDATE_TXN_TYPES_V1 | DISABLED | Transaction type validation |
| FF_COMPLETE_LEDGER_V1 | DISABLED | Complete ledger entries |

## 6. Next Tasks (Priority Order)
1. Continue fixing remaining P0 FAILs in Core Masters
2. Integrate dynamic party types in remaining 15+ backend files
3. Create frontend hooks for dynamic type management
4. Begin Bills module audit (Stage 2)
5. Continue with Payments, Ledger, Challans, Inventory modules

## 7. Excluded Modules
- Current Status
- Company Insights
