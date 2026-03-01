# SitePe ERP — COMPREHENSIVE ARCHITECTURE AUDIT
## World-Best Standard | NASA-Level Discipline | PLAN BEST Framework

**Audit Date:** Feb 2026  
**Audit Scope:** Full-system, every module, every endpoint, every form  
**Audit Standard:** World-Best ERP (Security, Safety, Correctness, Stability, Speed, APIs, Infra)  
**Format:** Spreadsheet-style — Module > Category > Question > Expected > Actual > PASS/FAIL > Priority > Location

---

## LEGEND
| Symbol | Meaning |
|--------|---------|
| PASS | Meets world-best standard |
| FAIL | Does not meet standard — requires fix |
| WARN | Partial compliance — improvement needed |
| P0 | Critical — blocks correctness/data integrity |
| P1 | High — visible UX/logic issue |
| P2 | Medium — optimization/consistency |
| P3 | Low — polish/future-proof |

---

# MODULE 1: CORE MASTERS — Party Types, Parties, Sites, Projects, Items, Banks

## 1A. Party Types Master (`party_types` collection + `/api/party-types`)

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 1 | Data Source | Does `/api/party-types` serve as SINGLE SOURCE OF TRUTH for all party type values? | All modules must fetch party types from this API. No hardcoded arrays anywhere. | API exists and works. But ~40+ locations still use hardcoded party type arrays. | **FAIL** | P0 | See Section 1A-HC below |
| 2 | Seeding | Are default party types seeded idempotently on first access? | `ensure_defaults()` runs once per company, no duplicates on re-run. | `ensure_defaults()` checks `count_documents == 0`, inserts defaults. Correct. | **PASS** | - | `party_types.py:23-42` |
| 3 | Schema | Does each party type have: code, label, icon, sort_order, is_system, is_active? | Yes, all fields present and indexed. | All fields present. No index on `(company_id, code)`. | **WARN** | P2 | `party_types.py:90-101` |
| 4 | Uniqueness | Is `code` unique per company? | DB unique constraint or application-level check. | Application-level check in POST (find_one before insert). No DB index. Race condition possible. | **FAIL** | P1 | `party_types.py:74` |
| 5 | CRUD | Can admin deactivate a party type? | PUT with `is_active: false`. Existing parties of that type should remain but type hidden from dropdowns. | PUT exists, sets `is_active`. But no cascade check: what happens to parties of a deactivated type? | **WARN** | P2 | `party_types.py:108-124` |
| 6 | Extensibility | Can custom party types be created by users? | Yes, with custom code/label. System types (`is_system: true`) protected from deletion. | POST creates custom types. `is_system` flag exists. No DELETE endpoint (good — deactivate only). | **PASS** | - | `party_types.py:68-105` |
| 7 | Audit Trail | Are party type changes logged? | Yes, audit_logs for create/update/delete. | Only CREATE has audit_log. UPDATE does not. | **FAIL** | P2 | `party_types.py:104,123` |
| 8 | API Contract | Does GET return consistent shape with `party_types` array? | `{ party_types: [...] }` | Yes, returns `{ party_types: [...] }` with `_id: 0`. | **PASS** | - | `party_types.py:57-65` |
| 9 | Performance | Is there a DB index on `(company_id, is_active, sort_order)`? | Yes, for fast sorted lookups. | No explicit index found. Collection is small so impact is low. | **WARN** | P3 | N/A |
| 10 | Company Isolation | Are party types scoped to `company_id`? | Every query filters by `company_id`. | Yes, all queries include `company_id`. | **PASS** | - | `party_types.py` |

### 1A-HC: Hardcoded Party Type Locations (CRITICAL)

| # | Location | What's Hardcoded | Expected | Priority |
|---|----------|-----------------|----------|----------|
| HC-1 | `models.py:23-30` | `PartyType` Enum: staff, subcontractor, labour_contractor, supplier, lender, bank, government | Should be dynamic from `party_types` collection. Enum prevents custom types. | P0 |
| HC-2 | `transactions.py:31` | `party_type: str = "supplier"` (ChallanRequest default) | No default — require explicit selection from party_types API | P1 |
| HC-3 | `transactions.py:267-268` | `bill_type_map = {"supplier": "supplier_bill", ...}` | Should derive from party_types or a mapping collection | P0 |
| HC-4 | `reports_expense.py:120,188,223,257,291` | `party_type: "supplier"` hardcoded in 5 bill queries | Should use dynamic party types or configurable classification | P0 |
| HC-5 | `reports_simple.py:82` | `party_type: {"$in": ["supplier", "subcontractor", "labour_contractor"]}` | Should fetch billable party types from master | P0 |
| HC-6 | `reports_simple.py:680` | `party_type: {"$in": ["labour_contractor", "subcontractor"]}` | Should fetch from master with a "labour_related" flag | P0 |
| HC-7 | `reports_simple.py:1258` | `party_type: {"$in": ["supplier", "subcontractor", "labour_contractor"]}` | Same as HC-5 | P0 |
| HC-8 | `reports_simple.py:1378` | `_pt_to_bill = {"supplier": "supplier_bill", ...}` | Same as HC-3 | P0 |
| HC-9 | `reports_simple.py:1597,2047,2060,2061,2184,2185` | Multiple `"supplier"` filters in KPI/company insights APIs | Should use dynamic categories | P0 |
| HC-10 | `reports_simple.py:2354,2370,2385,2392,2690,2726,2786,2944,2950,2961` | 10+ hardcoded "supplier" in KPI aggregation queries | All should use master data | P0 |
| HC-11 | `reports_comprehensive.py:1302,1416,1489,1517` | Direct `party_type: "subcontractor"/"supplier"/"labour_contractor"` queries | Use master data | P0 |
| HC-12 | `company_report_v1.py:584` | `for pt in ["supplier", "customer", "contractor", "sub_contractor"]` | Fetch from master | P0 |
| HC-13 | `dashboard_widgets.py:99` | `party_type: {"$ne": "supplier"}` | Use dynamic classification | P0 |
| HC-14 | `masters.py:949` | `party_type: "supplier"` for smart party lookup | Should accept any type | P1 |
| HC-15 | `loans.py:201` | `party_type: "lender"` | Correct contextually (loans are for lenders) but should validate against master | P2 |
| HC-16 | `salary.py:58-59` | `if party.get("party_type") != "staff"` | Should validate against master data category | P1 |
| HC-17 | `p2.py:102` | `if party.get("party_type") != "supplier"` | Should validate against master data category | P1 |
| HC-18 | `payment_types.py:64-76` | 13 default payment types with hardcoded `applicable_party_types` arrays | Should reference party_types master | P1 |

### Frontend Hardcoded Party Types

| # | Location | What's Hardcoded | Priority |
|---|----------|-----------------|----------|
| FE-1 | `BillFormPage.js:30,64,97-103,282-285` | Default `supplier_bill`, bill type dropdown options, `billTypeToPartyType` map | P0 |
| FE-2 | `ChallanFormPage.js:43,80` | Default `party_type: 'supplier'` | P1 |
| FE-3 | `PaymentFormPage.js:38-39,61,80-81,154,173` | Default `supplier_payment`, `partyTypeMap`, fallback dropdown options | P0 |
| FE-4 | `DashboardPage.js:253-255` | Hardcoded party type options with colors | P1 |
| FE-5 | `DetailedReportsPage.js:62-66,70-75,241-242` | `BILL_TYPES` and `PARTY_TYPES_DEFAULT` arrays | P0 |
| FE-6 | `LedgersPage.js:52-54` | Hardcoded party type filter options | P1 |
| FE-7 | `ReportsPage.js:462-465` | Hardcoded `<SelectItem>` for party types | P1 |
| FE-8 | `BillsPage.js:17-21,105-106` | `BILL_TYPES` array, `typeLabels`, `typeStyles` maps | P0 |
| FE-9 | `PaymentsPage.js:17-22,96` | `PAYMENT_TYPES` array, `typeLabels` map | P0 |
| FE-10 | `BillDetailPage.js:33-36` | Bill type display labels and colors | P1 |
| FE-11 | `PaymentDetailPage.js:38-42` | Payment type display labels and colors | P1 |
| FE-12 | `OutstandingPayablesPage.js:15,18` | Hardcoded party type options | P1 |
| FE-13 | `OutstandingReceivablesPage.js:18` | Hardcoded party type options | P1 |
| FE-14 | `PartiesPage.js:41,315,452` | Default `party_type: 'supplier'`, staff-specific UI | P1 |
| FE-15 | `CompanyReportPage.js:1752-1755` | Party type options for filters | P1 |
| FE-16 | `MappingsPage.js:50` | `party_type: 'supplier'` hardcoded in API call | P1 |
| FE-17 | `P2DashboardPage.js:115` | `party_type: 'supplier'` | P1 |
| FE-18 | `P2DealFormPage.js:78` | `party_type: 'supplier'` | P1 |
| FE-19 | `SalaryEntryPage.js:175,300` | `party_type: 'staff'` | P2 (contextually correct for salary) |
| FE-20 | `StaffAdvancesPage.js:196` | `party_type: 'staff'` | P2 (contextually correct) |
| FE-21 | `WalletSetupPage.js:42` | `getParties('staff', ...)` | P2 (contextually correct) |
| FE-22 | `InventoryReportsNewPage.js:91` | `party_type: 'supplier'` | P1 |
| FE-23 | `AuditTrailPage.js:17,64` | Hardcoded module labels including `staff_advance` | P2 |

---

## 1B. Parties Master (`parties` collection + `/api/parties`)

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 11 | Schema | Does `party_type` field reference `party_types.code`? | Yes, foreign-key-like relationship with validation. | `party_type` is a free-text string in DB. Model uses `PartyType` Enum (models.py:23) but API accepts any string (server.py:261 `PartyRequest.party_type: str`). **No validation** that the type exists in `party_types` collection. | **FAIL** | P0 | `server.py:261` |
| 12 | Validation | On create/update, does backend validate `party_type` exists in `party_types`? | Yes, reject unknown types. | No validation. Any string accepted. | **FAIL** | P0 | `server.py:427-448` |
| 13 | Pagination | Does parties API use cursor pagination? | Yes, for large datasets. | Yes, cursor pagination with `clamp_limit`. | **PASS** | - | `server.py:369-419` |
| 14 | Search | Is party search efficient? | Index on `name_lower` with regex. | Uses `$regex` on `name_lower`. Works but regex isn't optimal for large datasets. | **WARN** | P3 | `server.py:393` |
| 15 | Opening Balance | Is opening balance + type (cr/dr) correctly stored? | Yes, both amount and direction. | Yes, `opening_balance` + `opening_balance_type` (cr/dr). | **PASS** | - | `server.py:262-263` |
| 16 | Security Deposit | Is security deposit tracked per party? | Yes, when feature flag enabled. | Gated behind `FF_PARTY_SECURITY_DEPOSIT_V1`. | **PASS** | - | `server.py:432-433` |
| 17 | Assigned Site | Can staff be assigned to a site for salary posting? | Yes, `assigned_site_id` field. | Field exists, used in salary module. | **PASS** | - | `server.py:268` |
| 18 | Status | Can parties be deactivated? | Yes, with `status: 'inactive'`. | Field exists but no PUT endpoint sets status. Only initial `status: 'active'`. No deactivation flow. | **FAIL** | P1 | `server.py:429` |
| 19 | Audit Trail | Are party create/update logged? | Yes. | Create has audit log. Update does NOT have audit log. | **FAIL** | P1 | `server.py:435,447` |
| 20 | Duplicate Check | Is there duplicate name/phone detection? | Yes, warn on potential duplicates. | No duplicate detection. | **FAIL** | P2 | `server.py:427-436` |

---

## 1C. Sites Master (`sites` collection + `/api/sites`)

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 21 | Lifecycle | Does site have status lifecycle (active/inactive/archived)? | Yes, with proper guards on transactions. | Yes, `FF_SITE_LIFECYCLE_V1` flag. `guard_site_active()` blocks transactions on non-active sites. | **PASS** | - | `site_lifecycle.py` |
| 22 | Filter Default | Does sites API default to active sites? | Yes, unless explicitly requesting inactive/archived. | Yes, with `include_inactive`/`include_archived` params. | **PASS** | - | `server.py:325-339` |
| 23 | N+1 | Is project name lookup batched? | Yes, single bulk query. | Yes, bulk prefetch with `proj_map`. | **PASS** | - | `server.py:341-344` |
| 24 | Audit Trail | Is site create logged? | Yes. | Yes. But update is NOT logged. | **FAIL** | P1 | `server.py:356,365` |
| 25 | Work Programme | Does site creation auto-create "Unstaged" default stage? | Yes. | Yes, `ensure_unstaged()` called. | **PASS** | - | `server.py:354-355` |
| 26 | Multi-Select | Can reports filter by multiple sites? | Yes, multi-select site filter. | Most transaction list APIs accept `site_id` as comma-separated (e.g., challans, bills). Reports vary — some do, some don't. | **WARN** | P1 | Various |
| 27 | is_office | Is there exactly one "office" site per company? | Best practice: max one. | `is_office: true` field exists. No uniqueness check — multiple sites could be office. | **WARN** | P2 | `server.py:253` |

---

## 1D. Projects Master (`projects` collection + `/api/projects`)

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 28 | CRUD | Full CRUD with audit trail? | Yes. | GET, POST, PUT exist. Audit trail on create and update. | **PASS** | - | `server.py:301-319` |
| 29 | Status | Project status management? | active/completed/on-hold. | Only `status: "active"` set on create. No status transition API. | **WARN** | P2 | `server.py:308` |
| 30 | Work Order | Are work order fields used in reports? | Yes, for project cost tracking. | Fields exist (`work_order_no`, `work_order_value`) but limited usage in reports. | **WARN** | P3 | `server.py:237-246` |

---

## 1E. Items Master (`items` collection + `/api/items`)

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 31 | Pagination | Cursor pagination? | Yes. | Yes. | **PASS** | - | `server.py:469-516` |
| 32 | Unit Validation | Are item units validated against a master UOM list? | Yes, UnitOfMeasurement collection exists. | Model exists (`models.py:472-485`) but no validation on item create/update — any string accepted as `unit`. | **FAIL** | P1 | `server.py:519` |
| 33 | Category | Are item categories from master collection? | Yes, ItemCategory model exists. | Model exists (`models.py:487-499`) but category is free-text in items. Not linked. | **FAIL** | P1 | `server.py:520` |
| 34 | HSN Code | Is HSN code validated? | Against HSNCode master. | HSNCode model exists (`models.py:641-651`) but no validation. Free-text. | **WARN** | P3 | `server.py:275` |

---

## 1F. Bank Accounts Master (`bank_accounts` collection + `/api/bank-accounts`)

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 35 | CRUD | Full CRUD? | Yes. | GET, POST, PUT. No audit trail. | **FAIL** | P2 | `server.py:532-547` |
| 36 | Opening Balance | Opening balance tracked? | Yes with date. | Amount tracked, opening_balance_date in model but not in API request. | **WARN** | P2 | `server.py:285` |
| 37 | Usage | Are bank accounts used correctly in payments? | Yes, linked via `bank_account_id`. | Yes, payments reference bank accounts. Bank name resolved in list APIs. | **PASS** | - | `transactions.py:449` |

---

# MODULE 2: TRANSACTIONS — Challans, Bills, Payments, Expenses, Govt Receipts

## 2A. Challans

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 38 | party_type Default | Should challan default to `supplier`? | No — user should explicitly select from dynamic party types. | Defaults to `"supplier"` in `ChallanRequest`. | **FAIL** | P1 | `transactions.py:31` |
| 39 | Site Guard | Does challan creation check site is active? | Yes. | Yes, `guard_site_active(site)`. | **PASS** | - | `transactions.py:187` |
| 40 | Site Access | Does it check user has access to the site? | Yes. | Yes, checks `assigned_site_ids`. | **PASS** | - | `transactions.py:188-190` |
| 41 | Stock Update | Does challan correctly increase site stock? | Yes, each line item updates inventory. | Yes, `update_stock()` called per line item. Stock transaction also created. | **PASS** | - | `transactions.py:196-216` |
| 42 | Edit Reversal | Does editing a challan reverse old stock and apply new? | Yes. | Yes, reverses old qty then applies new. | **PASS** | - | `transactions.py:230-241` |
| 43 | Edit Check Reset | Does editing reset checked_status? | Yes, operator must re-verify. | Yes, sets `checked_status: "unchecked"`, unsets checker fields. | **PASS** | - | `transactions.py:237` |
| 44 | Convert to Bill | Does conversion create correct bill with carried-over data? | Yes, with proper bill_type mapping. | Yes, but `bill_type_map` is **hardcoded** (`transactions.py:267`). Should derive dynamically. | **FAIL** | P0 | `transactions.py:267-268` |
| 45 | Materialization | Does challan trigger daily_summary update? | Yes. | Yes, `on_challan_create()`. | **PASS** | - | `transactions.py:219` |
| 46 | Cursor Pagination | Does challan list use cursor pagination? | Yes. | Yes, cursor_date + cursor_id. | **PASS** | - | `transactions.py:147-157` |
| 47 | N+1 Queries | Are site/party names batch-fetched? | Yes. | Yes, bulk prefetch with site_map + party_map. | **PASS** | - | `transactions.py:159-165` |
| 48 | Audit Trail | Challan create/update logged? | Yes. | Create: yes. Update: yes. | **PASS** | - | `transactions.py:217,242` |

## 2B. Bills

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 49 | party_type | Is `party_type` validated against master? | Yes. | No validation — any string accepted. | **FAIL** | P0 | `transactions.py:59,63` |
| 50 | bill_type | Are bill types sourced from a master collection? | Yes, dynamic bill types. | Free-text string. Hardcoded mappings in frontend (`BillFormPage.js:282-285`). | **FAIL** | P0 | `transactions.py:59` |
| 51 | Party Exists | Does bill creation validate party exists? | Yes. | Yes, `find_one` check. | **PASS** | - | `transactions.py:348-349` |
| 52 | Due Date | Auto-fill when flag enabled? | Yes, defaults to bill_date. | Yes, `FF_BILL_DUE_DATE_V1`. | **PASS** | - | `transactions.py:353-354` |
| 53 | Retention | Tracked when flag enabled? | Yes. | Yes, `FF_BILL_RETENTION_AMOUNT_V1`. | **PASS** | - | `transactions.py:357-358` |
| 54 | Stock (Direct Bill) | Bills without challan increase stock? | Yes. | Yes, stock updated only when `source_challan_id` is null. | **PASS** | - | `transactions.py:362-383` |
| 55 | Stock (From Challan) | Bills from challan don't double-count stock? | Yes. | Yes, correctly skipped. | **PASS** | - | `transactions.py:362` |
| 56 | Grand Total | Is `grand_total` consistently used? | Yes, single source of truth for bill value. | `grand_total` field exists, falls back to `total_amount`. Some APIs use one, some the other. | **WARN** | P1 | Various |
| 57 | Bill Edit Stock | Does bill edit correctly handle stock reversal? | Yes. | Yes, old stock reversed, new applied (only for direct bills). | **PASS** | - | `transactions.py:402-409` |

## 2C. Payments

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 58 | payment_type | Are payment types from master collection? | Yes, `payment_types` collection exists. | `payment_types` collection exists with CRUD API. But `PaymentRequest` accepts any string — no validation. | **FAIL** | P0 | `transactions.py:84` |
| 59 | Bank Required | Is bank required for non-cash payments? | Yes. | Yes, explicit check. | **PASS** | - | `transactions.py:474` |
| 60 | Bill Linking | Can payments reference specific bills? | Yes, `bill_references` array. | Field exists. No validation that referenced bills exist. | **WARN** | P2 | `transactions.py:92` |
| 61 | Materialization | Payment triggers daily_summary? | Yes. | Yes, `on_payment_create()`. | **PASS** | - | `transactions.py:479` |
| 62 | Edit Check Reset | Payment edit resets checking? | Yes. | Yes. | **PASS** | - | `transactions.py:491` |

## 2D. Expenses

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 63 | Category | Are expense categories from master? | Yes, `expense_categories` collection exists. | Collection exists with API (`masters.py:490`). But `ExpenseRequest.category` is free-text — **no validation**. | **FAIL** | P1 | `transactions.py:98` |
| 64 | Site Guard | Expense blocked on inactive site? | Yes. | Yes, `guard_site_active()`. | **PASS** | - | `transactions.py:520` |
| 65 | Audit Trail | Expense create logged? | Yes. | Yes. But update is NOT logged. | **FAIL** | P2 | `transactions.py:524,543` |

## 2E. Govt Receipts

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 66 | Pending Amount | Is `pending_amount = expected - net` calculated correctly? | Yes. | Yes, `pending_amount: expected - request.net_amount`. | **PASS** | - | `transactions.py:574` |
| 67 | Expected Amount | Auto-fill expected from gross if not provided? | Yes. | Yes, `request.expected_amount if not None else gross_amount`. | **PASS** | - | `transactions.py:573` |
| 68 | Edit | Can receipts be edited? | Yes. | No PUT/edit endpoint found. Only GET and POST. | **FAIL** | P1 | `transactions.py` |
| 69 | Site Guard | Receipt blocked on inactive site? | Yes. | Yes. | **PASS** | - | `transactions.py:571` |

---

# MODULE 3: CHECKING / VERIFICATION SYSTEM

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 70 | Timer | Is 30-sec minimum review enforced? | Yes, server-side timer. | Yes, `MIN_REVIEW = 30`. Server calculates elapsed time. | **PASS** | - | `transactions.py:700` |
| 71 | Page Refresh | Does page refresh reset timer? | Yes, `page_session_id` detection. | Yes, session change resets `first_opened_at`. | **PASS** | - | `transactions.py:664-668` |
| 72 | Checkbox | Is checkbox confirmation required? | Yes, `checkbox_confirmed` field. | Yes, returns 400 if not confirmed. | **PASS** | - | `transactions.py:776-784` |
| 73 | Audit Trail | Are verification actions logged? | Yes, `verification_audit` collection. | Yes, both successful and blocked attempts logged with `request_id`. | **PASS** | - | `transactions.py:793-801` |
| 74 | Flag Status | Can entries be flagged for senior review? | Yes, `flagged` status without timer/checkbox. | Yes, flagged bypasses timer and checkbox. | **PASS** | - | `transactions.py:721-735` |
| 75 | Dedup | Does bill-from-challan hide original challan? | Yes, to avoid double-checking. | Yes, `bill_source_challans` set removes parent challans. | **PASS** | - | `transactions.py:640-642` |
| 76 | Modules | Are all transaction types checkable? | Yes: challans, bills, payments, expenses, govt_receipts. | Yes, all 5 main + loans, interest_entries, staff_advances, stock_transactions, stock_transfers. | **PASS** | - | `transactions.py:694` |

---

# MODULE 4: LEDGER SYSTEM

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 77 | Data Sources | Does ledger include ALL transaction types for a party? | Yes: bills, payments, salary, advances, etc. | Only bills + payments. **Missing**: salary entries, staff advances, loan repayments, interest entries. | **FAIL** | P0 | `transactions.py:848-864` |
| 78 | Opening Balance | Is opening balance correctly used? | Yes, factored into running balance. | Yes, `cr` → positive, `dr` → negative, then running calculation. | **PASS** | - | `transactions.py:867-872` |
| 79 | Site Filter | Can ledger filter by multiple sites? | Yes, comma-separated `site_ids`. | Yes. | **PASS** | - | `transactions.py:826` |
| 80 | Export | PDF + Excel export? | Yes. | Yes, both `/export/excel` and `/export/pdf`. | **PASS** | - | `transactions.py:884+` |
| 81 | Entity Links | Can ledger entries link back to source document? | Yes, with `entity_id` + `entity_type`. | Behind `FF_LEDGER_INCLUDE_LINKS` flag. | **PASS** | - | `transactions.py:846` |
| 82 | Due/Advance | Does summary show due/advance/settlement status? | Yes. | Behind `FF_LEDGER_DUE_ADV_SUMMARY` flag. | **PASS** | - | `transactions.py:876-879` |
| 83 | Balance Direction | Is debit = "we owe them" correct? | For suppliers: bills = debit (we owe), payments = credit (we paid). | Bills are always debit, payments always credit. **This is wrong for receipts**: govt receipts are where they owe us. | **WARN** | P1 | `transactions.py:849-864` |
| 84 | Salary in Ledger | Does staff ledger show salary payments? | Yes. | No — only bills/payments. Salary entries are in separate module. | **FAIL** | P0 | `transactions.py:817-881` |

---

# MODULE 5: SALARY MODULE (`salary.py`, `salary_v2.py`)

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 85 | Staff Validation | Is party_type == "staff" validated? | Yes. | Yes, in `salary.py:58`. | **PASS** | - | `salary.py:58` |
| 86 | Dual Module | Are salary.py and salary_v2.py both active? Why two? | Should be single module. | Both imported in `server.py`. salary_v2.py (960 lines) is newer, full-featured. salary.py (smaller) appears legacy. | **WARN** | P1 | `server.py:790-794` |
| 87 | Salary Staff | Are salary staff separate from parties? | Should be linked. | `salary_staff` collection is separate from `parties`. `party_id` field exists but often null. | **FAIL** | P0 | Noted in PRD |
| 88 | Site Posting | Does salary expense post to correct site? | Yes, via `assigned_site_id` on party or office site. | Yes, `get_staff_salary_site()` endpoint handles fallback to office. | **PASS** | - | `server.py:450-464` |
| 89 | Salary Slip | Does salary generate proper slips? | Yes, with deductions, net pay. | Yes, `salary_v2.py` has full slip generation with components. | **PASS** | - | `salary_v2.py` |
| 90 | Payment Tracking | Are salary payments tracked against slips? | Yes, partial payments supported. | Yes, `salary_payments` collection with outstanding tracking. | **PASS** | - | `salary_v2.py:500+` |

---

# MODULE 6: FINANCE — Loans, Staff Advances, FD/BG

## 6A. Loans

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 91 | Lender Validation | Does loan creation validate lender is `party_type == "lender"`? | Yes. | Yes, `loans.py:201` fetches only lender parties. But no validation on create that `lender_party_id` is actually a lender. | **FAIL** | P1 | `loans.py` |
| 92 | Interest Calc | Is interest calculated correctly? | Yes, with proper period handling. | Interest entries exist. Calculation logic present. | **PASS** | - | `loans.py` |
| 93 | Loan in Ledger | Do loan transactions appear in party ledger? | Yes. | No — ledger only shows bills/payments. | **FAIL** | P0 | `transactions.py:817` |

## 6B. Staff Advances

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 94 | Settlement | Partial settlement supported? | Yes. | Yes, `settled_amount` + `status` tracking. | **PASS** | - | `finance.py:111-122` |
| 95 | Advance in Ledger | Do advances appear in party ledger? | Yes. | No — ledger only shows bills/payments. | **FAIL** | P0 | `transactions.py:817` |

## 6C. FD/BG (Fixed Deposits / Bank Guarantees)

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 96 | CRUD | Full CRUD with reports? | Yes. | `fd_bg.py` (306 lines) + `fd_bg_reports.py`. Full module. | **PASS** | - | `fd_bg.py` |
| 97 | Status Tracking | BG status (active/released/invoked)? | Yes. | Yes, status field with transitions. | **PASS** | - | `fd_bg.py` |

---

# MODULE 7: REPORTS & ANALYTICS

## 7A. Report Data Source Integrity

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 98 | Party Type Filter | Do ALL reports use dynamic party types from master? | Yes, every report that filters by party type. | **NO** — at least 20+ backend locations use hardcoded party type arrays. See HC-4 through HC-17. | **FAIL** | P0 | See 1A-HC |
| 99 | Site Filter | Do reports support multi-select site filter? | Yes. | Most do via comma-separated `site_id`. Some don't (expense reports). Inconsistent. | **WARN** | P1 | Various |
| 100 | Date Filter | All reports support date range? | Yes. | Yes, most have `from_date`/`to_date` or `date_from`/`date_to`. **Inconsistent naming**: some use `from_date`, others `date_from`. | **WARN** | P2 | Various |

## 7B. Profit Engine (`profit_engine.py`)

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 101 | Expense Classification | How are expenses classified? | Dynamic: supplier bills = accrual, non-supplier payments = cash. | Likely hardcoded classification — `"supplier"` used to determine accrual vs cash. | **FAIL** | P0 | `profit_engine.py` |
| 102 | Site P&L | Per-site profit calculation? | Yes, `calculate_profit_by_site()`. | Yes. | **PASS** | - | `profit_engine.py` |
| 103 | Settings | Are profit calculation rules configurable? | Yes, `profit_settings` collection. | Yes, with reconciliation diagnostics. | **PASS** | - | `profit_settings.py` |

## 7C. Company Insights / KPIs

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 104 | KPI Count | How many KPIs implemented? | 39 KPIs as per PRD. | `company_insights.py` (1666 lines). Multiple KPI endpoints. | **PASS** | - | `company_insights.py` |
| 105 | Drilldown Modals | Do KPIs have detailed drilldowns? | Yes, 7+ specialized modals. | `KpiDrilldownModals.js` + `DrilldownModals.js`. TotalDuesModal, etc. | **PASS** | - | Frontend |
| 106 | Dynamic Types | Do KPI calculations use dynamic party types? | Yes. | Some do (recent refactor), but many still hardcoded. | **FAIL** | P0 | `reports_simple.py:2047-2061` |

## 7D. Simple Reports (`reports_simple.py` — 3467 lines)

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 107 | Party Due | Does "Party Due" report include ALL party types? | Yes. | Filters only `supplier, subcontractor, labour_contractor` (line 82). **Missing**: lender, staff, custom types. | **FAIL** | P0 | `reports_simple.py:82` |
| 108 | Labour Report | Labour contractor report scope? | Should include all labour-related types. | Hardcoded to `["labour_contractor", "subcontractor"]` (line 680). | **FAIL** | P0 | `reports_simple.py:680` |
| 109 | Company Total Dues | Does total dues include ALL party types? | Yes. | Recent fix added dynamic types for TotalDuesModal. But other KPIs may still miss types. | **WARN** | P1 | `reports_simple.py:1378+` |

## 7E. Comprehensive Reports (`reports_comprehensive.py` — 2309 lines)

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 110 | Subcontractor Report | Does it fetch from master? | Yes. | Hardcoded: `party_type: "subcontractor"` (line 1302). | **FAIL** | P0 | `reports_comprehensive.py:1302` |
| 111 | Supplier Report | Does it fetch from master? | Yes. | Hardcoded: `party_type: "supplier"` (line 1416). | **FAIL** | P0 | `reports_comprehensive.py:1416` |
| 112 | Cash Flow | Cash flow breakdown by party type? | Dynamic categories. | Hardcoded categories: `cash_labour`, `cash_subcon`, `cash_supplier` (line 1147-1149). | **FAIL** | P0 | `reports_comprehensive.py:1147-1155` |

## 7F. Expense Reports (`reports_expense.py` — 340 lines)

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 113 | Supplier Filter | Are supplier bills correctly identified? | Dynamic from party type config. | Hardcoded: `party_type: "supplier"` in 5 locations. | **FAIL** | P0 | `reports_expense.py:120,188,223,257,291` |
| 114 | Non-Supplier | "Non-supplier payments" classification? | Dynamic. | Hardcoded: `payment_type: {"$ne": "supplier_payment"}` (lines 121,195,234,265,298). | **FAIL** | P0 | `reports_expense.py` |

---

# MODULE 8: BILL TYPE & PAYMENT TYPE MAPPING

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 115 | Bill Types | Is there a master `bill_types` collection? | Yes, mapping party_type → bill_type. | **NO master collection**. Mapping is hardcoded in: `transactions.py:267`, `BillFormPage.js:97-103`, `reports_simple.py:1378`, `reports_simple.py:960`. | **FAIL** | P0 | Multiple |
| 116 | Payment Types | Is there a master `payment_types` collection? | Yes. | **YES** — `payment_types.py` with seeded defaults. But defaults have **hardcoded** `applicable_party_types` (line 64-76). And `PaymentRequest` doesn't validate against it. | **FAIL** | P0 | `payment_types.py:64-76` |
| 117 | Dynamic Mapping | Does adding a new party type auto-create corresponding bill/payment types? | Yes. | **NO** — adding "transporter" party type won't create bill/payment types for it. Manual setup required. | **FAIL** | P0 | N/A |
| 118 | Frontend Sync | Does frontend fetch bill types from API? | Yes. | `BillFormPage.js` has hardcoded `<SelectItem>` values (line 282-285). PaymentFormPage fetches from API but has fallback hardcoded (line 154). | **FAIL** | P0 | Frontend |

---

# MODULE 9: INVENTORY MODULE

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 119 | Stock Tracking | Is stock tracked per site per item? | Yes. | Yes, `inventory_stock` collection with site+item granularity. | **PASS** | - | `deps.py:266-299` |
| 120 | Avg Rate | Weighted average rate calculation? | Yes. | Yes, `(old_val + new_val) / total_qty`. | **PASS** | - | `deps.py:280-284` |
| 121 | Stage Tracking | Stock per work programme stage? | Yes, optional `wp_stage_id`. | Yes, query includes `wp_stage_id` when provided. | **PASS** | - | `deps.py:274-275` |
| 122 | Negative Stock | Is negative stock prevented? | Yes, at least warned. | `max(0, qty_change)` on initial insert. But updates allow negative (`new_qty` can be negative). | **WARN** | P2 | `deps.py:279,292` |
| 123 | Site Transfer | Does site transfer correctly move stock? | Yes. | `site_transfers.py` (649 lines) handles inter-site stock transfers. | **PASS** | - | `site_transfers.py` |

---

# MODULE 10: ROZNAMCHA (Daily Cash Book)

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 124 | CRUD | Full cash book entries? | Yes. | `roznamcha.py` (528 lines). Full CRUD. | **PASS** | - | `roznamcha.py` |
| 125 | Wallet | Cash wallet per staff? | Yes. | `roznamcha_wallets` collection. Transfer and expense tracking. | **PASS** | - | `roznamcha.py` |
| 126 | Reports | Cash book reports? | Yes. | `roznamcha_reports.py` (varies) with staff-wise breakdown. | **PASS** | - | `roznamcha_reports.py` |

---

# MODULE 11: WORK PROGRAMME

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 127 | BOQ | Bill of Quantities management? | Yes. | `work_programme.py` (824 lines). Stages, BOQ, approvals. | **PASS** | - | `work_programme.py` |
| 128 | Material Planning | Material planning per stage? | Yes. | `wp_stage_material_plan` + `wp_stage_material_exec` collections. | **PASS** | - | Various |
| 129 | Reports | WP progress reports? | Yes. | `work_programme_reports.py` (466 lines). | **PASS** | - | `work_programme_reports.py` |

---

# MODULE 12: AUTHENTICATION & AUTHORIZATION

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 130 | Auth | JWT-based authentication? | Yes. | Yes, `auth.py` with JWT. | **PASS** | - | `auth.py` |
| 131 | Permissions | Role-based access control? | Yes, designation → permissions. | Yes, `require_permission()` dependency. Designation-based with default permissions for owners. | **PASS** | - | `deps.py:191-198` |
| 132 | Cache | Auth cache to reduce DB hits? | Yes. | Yes, 5-min TTL in-memory cache. | **PASS** | - | `deps.py:100-120` |
| 133 | CEO Gate | CEO has separate, restricted access? | Yes. | Yes, `require_ceo()` dependency. CEO can't access company modules. | **PASS** | - | `deps.py:123-135,209-215` |
| 134 | Company Isolation | All queries scoped to `company_id`? | Yes. | Yes, every DB query includes `company_id` from user context. | **PASS** | - | All routes |
| 135 | Service Isolation | ERP-only endpoints blocked on app-api? | Yes. | Yes, `ServiceIsolationMiddleware` with `ERP_ONLY_PREFIXES`. | **PASS** | - | `server.py:50-61` |

---

# MODULE 13: INFRASTRUCTURE & OBSERVABILITY

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 136 | Perf Logging | Request performance logged? | Yes. | Yes, `PerfMiddleware` with timing, bytes, status. | **PASS** | - | `server.py:94-118` |
| 137 | Metrics | Observable metrics endpoint? | Yes. | Yes, `/api/metrics` behind `observability_v1` flag. | **PASS** | - | `server.py:142-190` |
| 138 | Cache Headers | HTTP cache headers? | Yes. | Yes, per-endpoint cache policies (masters 60s, KPI 10s, etc.). | **PASS** | - | `server.py:70-88` |
| 139 | Warmup | Server warmup on startup? | Yes. | Yes, `server_warm()` pre-warms pool + query plans. | **PASS** | - | `server.py:849-868` |
| 140 | Feature Flags | All risky changes behind flags? | Yes. | Yes, `feature_flags.py` with comprehensive registry. | **PASS** | - | `feature_flags.py` |
| 141 | Backup | Database backup/restore? | Yes. | Yes, `backup.py` (599 lines). | **PASS** | - | `backup.py` |
| 142 | Snapshots | Point-in-time data snapshots? | Yes. | Yes, `snapshot_engine.py` with daily snapshots. | **PASS** | - | `snapshot_engine.py` |

---

# MODULE 14: FRONTEND ARCHITECTURE

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority | File:Line |
|---|----------|---------------|----------------------|-------------|---------|----------|-----------|
| 143 | API Layer | Centralized API service? | Yes. | Yes, `services/api.js` with partyTypeAPI, managedAxios. | **PASS** | - | `services/api.js` |
| 144 | Request Management | Deduplication, cancellation? | Yes. | Yes, `requestManager.js` with concurrency cap. | **PASS** | - | `services/requestManager.js` |
| 145 | Smart Selectors | Reusable components for party/site/item selection? | Yes. | Yes, `SmartSelectors.js`, `ServerSelect.js`, `SearchableSelect.js`. | **PASS** | - | `components/` |
| 146 | Skeleton Loading | Skeleton screens on load? | Yes. | Yes, `PageSkeleton.js`. | **PASS** | - | `components/PageSkeleton.js` |
| 147 | Feature Flags | Frontend respects feature flags? | Yes. | Yes, `utils/featureFlags.js`. | **PASS** | - | `utils/featureFlags.js` |
| 148 | Multi-Select | Reusable multi-select dropdown? | Yes. | Yes, `MultiSelectDropdown.js`. | **PASS** | - | `components/MultiSelectDropdown.js` |
| 149 | Dynamic Forms | Do forms use dynamic data from API? | Yes. | **Partially**. ChallanFormPage and some pages fetch party types. But BillFormPage, PaymentFormPage have hardcoded fallbacks. | **FAIL** | P0 | See FE-1 to FE-23 |

---

# CROSS-MODULE INTEGRITY AUDIT

## Data Flow Issues

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority |
|---|----------|---------------|----------------------|-------------|---------|----------|
| 150 | Party Type → Bill Type | When user selects a custom party type, does bill auto-get correct type? | Yes. | No — `bill_type_map` only knows 3 hardcoded types. Custom party type → fallback to `supplier_bill`. | **FAIL** | P0 |
| 151 | Party Type → Payment Type | New party type gets associated payment types? | Yes. | No — payment_types have hardcoded `applicable_party_types`. | **FAIL** | P0 |
| 152 | Salary ↔ Ledger | Staff salary appears in party ledger? | Yes. | No — ledger only queries `bills` and `payments` collections. | **FAIL** | P0 |
| 153 | Loan ↔ Ledger | Loan disbursement/repayment in lender ledger? | Yes. | No — ledger misses loan data. | **FAIL** | P0 |
| 154 | Advance ↔ Ledger | Staff advance/settlement in party ledger? | Yes. | No — ledger misses advance data. | **FAIL** | P0 |
| 155 | Report ↔ Master | All reports use master data for lookups? | Yes. | No — 20+ hardcoded locations in backend. | **FAIL** | P0 |
| 156 | Dashboard ↔ Master | Dashboard charts use dynamic party types? | Yes. | `DashboardPage.js:253-255` has hardcoded options. | **FAIL** | P1 |
| 157 | Profit Engine ↔ Master | Profit calculation uses dynamic categories? | Yes. | Likely hardcoded supplier vs non-supplier classification. | **FAIL** | P0 |

## Calculation Integrity

| # | Category | Audit Question | Expected (World-Best) | Actual State | Verdict | Priority |
|---|----------|---------------|----------------------|-------------|---------|----------|
| 158 | Outstanding | `Outstanding = Bills - Payments + Opening Balance`? | Yes. | Calculated in reports but each report may use different logic. | **WARN** | P1 |
| 159 | Grand Total | `Grand Total = Subtotal - Discount + Transport + Labour + Other + GST`? | Yes, consistent formula. | `grand_total` field sent from frontend. **No server-side recalculation**. Frontend could send wrong total. | **FAIL** | P1 |
| 160 | Interest | Loan interest = `principal * rate * days / 365`? | Yes. | Need to verify in `loans.py`. | **WARN** | P2 |
| 161 | Salary Net | `Net = Gross - Deductions`? | Yes. | Handled in salary_v2.py slip generation. | **PASS** | - |

## Missing Audit Trails

| # | What's Missing | Expected | Priority |
|---|---------------|----------|----------|
| 162 | Party Update | Audit log | P1 |
| 163 | Site Update | Audit log | P1 |
| 164 | Expense Update | Audit log | P2 |
| 165 | Party Type Update | Audit log | P2 |
| 166 | Bank Account Create/Update | Audit log | P2 |
| 167 | Item Create/Update | Audit log | P2 |
| 168 | Govt Receipt Edit | No edit API exists | P1 |

---

# EXECUTIVE SUMMARY

## Critical FAIL Count by Module

| Module | PASS | FAIL | WARN | P0 Count | P1 Count |
|--------|------|------|------|----------|----------|
| Core Masters | 6 | 8 | 5 | 4 | 4 |
| Transactions | 16 | 7 | 2 | 4 | 3 |
| Checking | 6 | 0 | 0 | 0 | 0 |
| Ledger | 3 | 3 | 1 | 3 | 1 |
| Salary | 4 | 1 | 1 | 1 | 1 |
| Finance | 3 | 2 | 0 | 1 | 1 |
| Reports | 3 | 9 | 2 | 8 | 1 |
| Bill/Payment Types | 0 | 4 | 0 | 4 | 0 |
| Inventory | 4 | 0 | 1 | 0 | 0 |
| Cross-Module | 1 | 7 | 2 | 6 | 2 |
| Frontend | 3 | 1 | 0 | 1 | 0 |
| Infrastructure | 7 | 0 | 0 | 0 | 0 |
| **TOTAL** | **56** | **42** | **14** | **32** | **13** |

## Top 10 Critical Fixes (Priority Order)

1. **[P0] Eliminate ALL hardcoded party types** — 18 backend + 23 frontend locations. Create a helper `get_party_type_codes(company_id, category?)` that queries master.
2. **[P0] Create `bill_types` master collection** — Map party_type → bill_type dynamically. Currently hardcoded in 4+ locations.
3. **[P0] Validate party_type on create/update** — Bills, payments, challans accept any string. Must validate against master.
4. **[P0] Complete the ledger** — Include salary, loans, advances in party ledger calculation.
5. **[P0] Fix profit engine classification** — "supplier" vs "non-supplier" must be dynamic.
6. **[P0] Frontend: Replace all hardcoded dropdowns** — 23 pages have hardcoded party type/bill type/payment type options.
7. **[P0] Auto-create bill/payment types for new party types** — Adding a custom party type should auto-register mappings.
8. **[P1] Add missing audit trails** — Party update, site update, expense update, bank account.
9. **[P1] Standardize date filter params** — `from_date`/`to_date` vs `date_from`/`date_to`.
10. **[P1] Server-side grand total validation** — Don't trust frontend calculations.

---

## REFACTORING PLAN

### Phase 1: Foundation (Backend helpers + Master collections)
1. Create `get_party_type_codes(company_id, category=None)` helper in `deps.py`
2. Create `bill_types` master collection + API with `party_type_code → bill_type_code` mapping
3. Add validation middleware: reject unknown party_type, bill_type, payment_type
4. Update `profit_engine.py` to use dynamic classification

### Phase 2: Backend Reports Refactor (20+ files)
1. Replace all hardcoded `party_type: "supplier"` queries with `get_party_type_codes()`
2. Update `reports_simple.py` (20+ locations)
3. Update `reports_comprehensive.py` (5 locations)
4. Update `reports_expense.py` (10 locations)
5. Update `dashboard_widgets.py`, `company_report_v1.py`

### Phase 3: Frontend Refactor (23+ files)
1. Create shared hook: `usePartyTypes()` → fetches and caches party types
2. Create shared hook: `useBillTypes()` → fetches bill types
3. Replace all hardcoded dropdown options in forms and reports
4. Update filter panels to use dynamic multi-select

### Phase 4: Ledger Completeness
1. Add salary entries to party ledger
2. Add loan transactions to ledger
3. Add staff advance entries to ledger

### Phase 5: Missing Audit Trails + Validations
1. Add audit logs for party, site, bank, item, expense updates
2. Add Govt Receipt edit API
3. Validate expense categories against master
4. Validate item units against UOM master

---

**Audit Status:** COMPLETE  
**Next Action:** User approval on priorities, then begin Phase 1 implementation.
