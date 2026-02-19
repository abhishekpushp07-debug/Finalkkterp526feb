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

## Phase 3: Quick Reports — All Sections (PENDING)

### Section A: Suppliers
| Report | Endpoint | Status | Notes |
|--------|----------|--------|-------|
| A1: Supplier Due Summary | `/suppliers/due-summary` | ✅ AUDITED | |
| A2: Supplier Transactions | `/suppliers/transactions` | ✅ AUDITED | |
| A3: Supplier Item Spend | `/suppliers/item-spend` | ✅ AUDITED | |
| A4: Rate Compare | `/suppliers/rate-compare` | ✅ AUDITED | |
| A5: Unchecked List | `/suppliers/unchecked` | ✅ AUDITED | |

### Section B: Sites / Projects
| Report | Endpoint | Status | Notes |
|--------|----------|--------|-------|
| B1: Site Money Snapshot | `/sites/money-snapshot` | ✅ AUDITED | |
| B2: Site Cost Split | `/sites/cost-split` | ⚠️ AMBIGUOUS | Uses `expenses` for 'other' — needs clarification: include salary from expenses or salary_payments? |
| B3: Site Material Summary | `/sites/material-summary` | ✅ AUDITED | |
| B4: Site Due Snapshot | `/sites/due-snapshot` | ✅ AUDITED | |
| B5: Site Unchecked Control | `/sites/unchecked-control` | ✅ AUDITED | |

### Section D: Company Profit & Summary
| Report | Endpoint | Status | Notes |
|--------|----------|--------|-------|
| D1: Company Money Summary | `/company/money-summary` | ✅ AUDITED | |
| D2: Gross Profit | `/company/gross-profit` | ✅ AUDITED | Uses profit_engine |
| D3: Net Profit | `/company/net-profit` | ✅ AUDITED | Uses profit_engine |
| D4: Where Money Went | `/company/where-money-went` | ✅ AUDITED | |
| D5: Cash Flow | `/company/cashflow` | ✅ AUDITED | |

### Section E: Payments
| Report | Endpoint | Status | Notes |
|--------|----------|--------|-------|
| E1: Payment Summary | `/payments/summary` | ✅ AUDITED | |
| E2: By Bank | `/payments/by-bank` | ✅ AUDITED | |
| E3: By Party Type | `/payments/by-party-type` | ⬜ PENDING | |
| E4: Large Payments | `/payments/large-payments` | ⬜ PENDING | |
| E5: Payment Trend | `/payments/trend` | ⬜ PENDING | |

---

## Phase 4: Full Reports — Remaining Sections (PENDING)

### Section 2: Inventory Reports (R13–R24)
| Report | Status |
|--------|--------|
| R13–R24 (all inventory) | ⬜ PENDING |

### Section 3: Project/Operations Reports (R25–R36)
| Report | Status |
|--------|--------|
| R25–R36 (all operations) | ⬜ PENDING |

---

## Phase 5: Expense & Other Reports

### Expense Reports
| Report | File | Status |
|--------|------|--------|
| All expense reports | `reports_expense.py` | ⬜ PENDING (prev. audited in moon landing — re-verify) |

### Detailed Reports (Sidebar)
| Report | File | Status |
|--------|------|--------|
| All detailed reports | `reports_detailed.py` | ✅ AUDITED (moon landing session) |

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

## Ambiguous Reports — Needs User Clarification

| # | Report | Question |
|---|--------|----------|
| 1 | B2: Site Cost Split | Should "other" cost include salary from `expenses` collection OR exclusively from `salary_payments`? |
| 2 | E3–E5: Payment Reports | Are bank-transfer payments (between company accounts) excluded from outflows? |

---

## PR Batch Log

| Batch | Date | Reports Changed | Flag Names | Status |
|-------|------|-----------------|------------|--------|
| Phase 2 Party Batch | Dec 2025 | C3,C4,C5,R2,R11,R37,R38,R39,R41,R43 | See ABSOLUTE_RULES.md | ✅ DONE |
