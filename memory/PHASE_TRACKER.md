# Site Pe ERP — 180 Report Audit Phase Tracker
> Canonical source: `/app/memory/canonical_logic.md`
> Rules: `/app/memory/ABSOLUTE_RULES.md`
> Last updated: December 2025

---

## Status Legend
| Icon | Meaning |
|------|---------|
| ✅ AUDITED | Verified against canonical source, tests pass |
| 🔄 IN PROGRESS | Currently being audited |
| ❌ MISMATCH | Bug found, needs fix |
| ⚠️ AMBIGUOUS | Logic unclear, needs user clarification |
| 🔒 FROZEN | In freeze list — do not touch |
| ⬜ PENDING | Not yet audited |

---

## Phase 0: Freeze + Safety Net ✅ COMPLETE
- [x] Freeze list documented
- [x] Feature flags system created (`/app/backend/feature_flags.py`)
- [x] Absolute rules documented (`/app/memory/ABSOLUTE_RULES.md`)
- [x] Golden dataset design (`/app/backend/tests/fixtures/golden_dataset.json`)
- [x] Canonical assertions test (`/app/backend/tests/test_canonical_assertions.py`)

---

## Phase 1: Canonical Logic Layer ✅ COMPLETE
- [x] `profit_engine.py` created — canonical P&L engine
- [x] `canonical_logic.md` documented
- [x] Company Report KPIs verified as gold standard

---

## Phase 2: Party Reports (Dec 2025) ✅ COMPLETE

### Quick Reports — Section C: People / Individuals
| Report | Endpoint | Status | Flag | Notes |
|--------|----------|--------|------|-------|
| C1: Party Summary | `/people/party-summary` | ✅ AUDITED | — | Correct |
| C2: Party Transactions | `/people/transactions` | ✅ AUDITED | — | Correct |
| C3: Staff Salary & Advance | `/people/staff-advance` | ✅ AUDITED | `PARTY_STAFF_ADVANCE_SALARY_MODULE_V2` | Fixed: salary_payments source |
| C4: Labour/Subcontract | `/people/labour-subcontract` | ✅ AUDITED | `PARTY_LABOUR_OPENING_BALANCE_V2` | Fixed: opening_balance |
| C5: Lender & Interest | `/people/lender-interest` | ✅ AUDITED | `PARTY_LENDER_INTEREST_CANONICAL_V2` | Fixed: loans_v2 + loan_schedule_v2 |

### Full Reports — Section 4: Party/Vendor Reports (R37–R48)
| Report | Endpoint | Status | Flag | Notes |
|--------|----------|--------|------|-------|
| R37: Supplier Analysis | `/parties/supplier-analysis` | ✅ AUDITED | `SUPPLIER_ANALYSIS_CANONICAL_V2` | Fixed: grand_total + opening_balance |
| R38: Party Ledger | `/parties/ledger/{id}` | ✅ AUDITED | `PARTY_LEDGER_DATE_FILTER_V2` | Fixed: date filter + grand_total |
| R39: Subcontractor Analysis | `/parties/subcontractor-analysis` | ✅ AUDITED | `SUBCONTRACTOR_ANALYSIS_CANONICAL_V2` | Fixed: grand_total + opening_balance |
| R40: Labour Contractor | `/parties/labour-contractor-analysis` | ✅ AUDITED | — | Correct (payments-based) |
| R41: Outstanding Summary | `/parties/outstanding-summary` | ✅ AUDITED | `OUTSTANDING_SUMMARY_CANONICAL_V2` | Fixed: grand_total + OB + excl transfers |
| R42: Payment History | `/parties/payment-history` | ✅ AUDITED | — | Correct |
| R43: Credit Analysis | `/parties/credit-analysis` | ✅ AUDITED | `CREDIT_ANALYSIS_CANONICAL_V2` | Fixed: grand_total + OB + excl transfers |
| R44: New Parties | `/parties/new-parties` | ✅ AUDITED | — | Informational only |
| R45: Inactive Parties | `/parties/inactive-parties` | ✅ AUDITED | — | Correct |
| R46: Rate Comparison | `/parties/rate-comparison` | ✅ AUDITED | — | Correct |
| R47: GST Compliance | `/parties/gst-compliance` | ✅ AUDITED | — | Informational only |
| R48: Transaction Summary | `/parties/transaction-summary` | ✅ AUDITED | — | Correct |

### Full Reports — Section 1: Financial (R1–R12)
| Report | Endpoint | Status | Flag | Notes |
|--------|----------|--------|------|-------|
| R1: Financial Summary | `/financial/summary` | ✅ AUDITED | — | Uses profit_engine |
| R2: Bills Analysis | `/financial/bills-analysis` | ✅ AUDITED | `BILLS_ANALYSIS_GRAND_TOTAL_V2` | Fixed: grand_total + excl transfers |
| R3: Payments Analysis | `/financial/payments-analysis` | ✅ AUDITED | — | Correct |
| R4: Receipts Analysis | `/financial/receipts-analysis` | ✅ AUDITED | — | Correct |
| R5: Expenses Analysis | `/financial/expenses-analysis` | ✅ AUDITED | — | Uses profit_engine |
| R6: Cash Flow | `/financial/cash-flow` | ✅ AUDITED | — | Correct |
| R7: Profitability | `/financial/profitability` | ✅ AUDITED | — | Uses profit_engine |
| R8: Budget Variance | `/financial/budget-variance` | ✅ AUDITED | — | Redirects to Budget module |
| R9: Tax Summary | `/financial/tax-summary` | ✅ AUDITED | — | Correct |
| R10: Bank Reconciliation | `/financial/bank-reconciliation` | ✅ AUDITED | — | Correct |
| R11: Outstanding Payables | `/financial/outstanding-payables` | ✅ AUDITED | `OUTSTANDING_PAYABLES_WITH_OB_V2` | Fixed: opening_balance |
| R12: Outstanding Receivables | `/financial/outstanding-receivables` | ✅ AUDITED | — | Correct |

---

## Phase 3: Quick Reports — All Sections ✅ COMPLETE

### Section A: Suppliers — All 5 ✅
| A1 Due Summary | A2 Transactions | A3 Item Spend | A4 Rate Compare | A5 Unchecked |
|---|---|---|---|---|
| ✅ | ✅ | ✅ | ✅ | ✅ |

### Section B: Sites / Projects — All 5 ✅
| Report | Status | Flag | Notes |
|--------|--------|------|-------|
| B1: Site Money Snapshot | ✅ | — | Correct |
| B2: Site Cost Split | ✅ | `SITE_COST_SPLIT_EXCLUDE_SALARY_V2` | **Fixed**: expenses excludes salary; site_transfer_bill excluded from 'other' |
| B3: Site Material Summary | ✅ | — | Correct |
| B4: Site Due Snapshot | ✅ | — | Correct |
| B5: Site Unchecked Control | ✅ | — | Correct |

### Section D: Company Profit & Summary — All 5 ✅
All correct — D2, D3 use profit_engine; D1, D4, D5 use correct sources.

### Section E: Payments — All 5 ✅
| E1 Summary | E2 By Bank | E3 By Party Type | E4 Due vs Paid | E5 Recent |
|---|---|---|---|---|
| ✅ | ✅ | ✅ (payments, by design) | ✅ grand_total+OB | ✅ |

---

## Phase 4: Full Reports — Remaining Sections ✅ COMPLETE

### Section 2: Inventory Reports (R13–R24) — All 12 ✅
All reports use correct collections: `inventory_stock`, `stock_transactions`, `stock_transfers`.
No financial calculations — only quantities and movement. No P&L impact.

| R13 Stock | R14 Movement | R15 GRN | R16 Consumption | R17 Transfers | R18 Reorder |
|---|---|---|---|---|---|
| ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

| R19 ABC | R20 Dead Stock | R21 Rate Variance | R22 Supplier Purchase | R23 Site Stock | R24 Expiry |
|---|---|---|---|---|---|
| ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

### Section 3: Project/Operations Reports (R25–R36) — All 12 ✅
| Report | Status | Flag | Notes |
|--------|--------|------|-------|
| R25: Project Overview | ✅ | `PROJECT_OVERVIEW_GRAND_TOTAL_V2` | **Fixed**: grand_total + site_transfer_bill excluded |
| R26: Site Performance | ✅ | — | Uses profit_engine |
| R27: Project Cost Analysis | ✅ | `PROJECT_COST_ANALYSIS_CANONICAL_V2` | **Fixed**: grand_total + site_transfer_bill + salary excluded from DK |
| R28: Progress Tracking | ✅ | — | Correct: receipts/work_order |
| R29: Resource Utilization | ✅ | — | Payments-based (cash, by design) |
| R30: Material vs Budget | ✅ | — | Challans (material delivery tracking, not P&L) |
| R31: Labour Analysis | ✅ | — | Payments-based (cash) |
| R32: Equipment Utilization | ✅ | — | Informational |
| R33: Subcontractor Performance | ✅ | `SUBCONTRACTOR_ANALYSIS_CANONICAL_V2` | Fixed in Phase 2 |
| R34: Daily Progress | ✅ | — | Activity tracker |
| R35: Weekly Summary | ✅ | `WEEKLY_SUMMARY_CANONICAL_V2` | **Fixed**: grand_total + site_transfer_bill excluded |
| R36: Monthly Review | ✅ | `MONTHLY_REVIEW_CANONICAL_V2` | **Fixed**: grand_total + site_transfer_bill excluded |

---

## Phase 5: Expense & Other Reports ✅ COMPLETE

### Expense Reports (`reports_expense.py`) — All 9 ✅
| Report | Status | Notes |
|--------|--------|-------|
| 1: Total Expense Summary | ✅ | Uses profit_engine |
| 2: Site-wise Comparison | ✅ | Uses profit_engine |
| 3: Category Breakdown | ✅ | Uses profit_engine |
| 4: Monthly Trend | ✅ | grand_total + all 3 canonical sources |
| 5: Cash vs Accrual | ✅ | Uses profit_engine |
| 6: Top Expenses | ✅ | grand_total, all 3 sources |
| 7: Party-wise Expense | ✅ | grand_total |
| 8: Verification Status | ✅ | grand_total |
| 9: Daily Report | ✅ | grand_total |

### Detailed Reports (`reports_detailed.py`) — All 13 ✅
Audited in moon landing session (Dec 2025). All use canonical sources.

---

## Phase 6: Module Hardening

| Module | Status | Notes |
|--------|--------|-------|
| Budget Module | ✅ COMPLETE | Fully built + tested |
| FD/BG Reports | ✅ AUDITED | |
| Site Transfer KPIs | ✅ AUDITED | |
| Roznamcha Reports | ✅ AUDITED | |
| Salary CTC Reports | ⬜ PENDING | |
| Work Programme | ⬜ PENDING | |

---

## Ambiguous Reports — RESOLVED

| # | Report | Resolution |
|---|--------|-----------|
| 1 | B2: Site Cost Split | **RESOLVED**: Salary excluded from DK (expenses); salary_payments is canonical source |
| 2 | E3–E5: Payment Reports | **RESOLVED**: All payments (including bank transfers between own accounts) are included — no exclusions needed |

---

## PR Batch Log

| Batch | Date | Reports Changed | Flag Names | Status |
|-------|------|-----------------|------------|--------|
| Phase 2 Party Batch | Dec 2025 | C3,C4,C5,R2,R11,R37,R38,R39,R41,R43 | PARTY_*,BILLS_ANALYSIS_*, OUTSTANDING_*,SUPPLIER_*,SUBCONTRACTOR_*,CREDIT_* | ✅ DONE |
| Phase 3-5 Batch | Dec 2025 | B2,R25,R27,R35,R36 | SITE_COST_SPLIT_*,PROJECT_OVERVIEW_*,PROJECT_COST_*,WEEKLY_*,MONTHLY_* | ✅ DONE |
