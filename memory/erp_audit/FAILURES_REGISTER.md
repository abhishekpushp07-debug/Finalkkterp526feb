# SitePe ERP — FAILURES REGISTER
## All FAIL items with fix spec, risk, rollback, flag name, parity tests
**Last Updated:** Feb 2026

---

## MODULE: CORE MASTERS (196 FAILs remaining — 24 FIXED in Phase 1-9)

---

### P0 — CRITICAL (33 FAILs)

#### FAIL-GROUP-P0-01 | Dead Enum Code (3 FAILs)
**QIDs:** CM-A001, CM-A002, CM-A003
**Root Cause:** `models.py` defines `PartyType`, `VoucherType`, `PaymentType` Enums that are dead code — not enforced at API level but mislead developers.
**Fix Spec:** Remove all three Enums from `models.py` or convert to reference comments.
**Flag:** `FF_REMOVE_DEAD_ENUMS_V1` | **Rollback:** Re-add Enums | **Risk:** LOW
**Parity:** All API requests that previously worked must still work.

#### FAIL-002 | CM-B001 | P0 | masters.py uses SEPARATE DB connection
**Root Cause:** `masters.py:19-22` creates own `AsyncIOMotorClient` with `db_name='construction_erp'` default. `deps.py:26` uses `'site_pe_db'`. Separate connection pool, no auth cache.
**Fix Spec:** Replace lines 19-67 with: `from deps import db, get_current_user, require_permission, serialize_doc`.
**Flag:** `FF_MASTERS_SHARED_DB_V1` | **Rollback:** Restore local client | **Risk:** HIGH — data could go to wrong DB
**Parity:** All `/api/masters/*` endpoints must still work. Auth cache should now apply.

#### FAIL-003 | CM-B002 | P0 | masters.py duplicates get_current_user without auth cache
**Root Cause:** `masters.py:26-56` copies `deps.py:146-188` without `_auth_cache_get/set`. Every masters API = 2 extra DB queries.
**Fix Spec:** Covered by FAIL-002 fix (share deps.py imports).
**Flag:** Same as FAIL-002 | **Rollback:** Same | **Risk:** MEDIUM — performance waste
**Parity:** Same as FAIL-002.

#### FAIL-004 | CM-A011 | P0 | party_types DEFAULT_TYPES incomplete
**Root Cause:** Only 5 defaults (supplier, subcontractor, labour_contractor, staff, lender). Missing: `bank`, `government` (which ARE in the dead Enum).
**Fix Spec:** Add `bank` and `government` to `DEFAULT_TYPES` in `party_types.py`.
**Flag:** N/A (data seed) | **Rollback:** Remove added types | **Risk:** LOW
**Parity:** Existing 5 types unchanged. 2 new types auto-seed.

#### FAIL-GROUP-P0-02 | No bill_types master + hardcoded bill_type_map (2 FAILs)
**QIDs:** CM-A015, CM-D006
**Root Cause:** No `bill_types` collection. `transactions.py:267` hardcodes map with only 3 entries. Custom party types → "supplier_bill" fallback.
**Fix Spec:** Create `bill_types` collection + CRUD API + auto-seed + migrate hardcoded maps.
**Flag:** `FF_BILL_TYPES_MASTER_V1` | **Rollback:** Disable flag, use hardcoded fallback | **Risk:** HIGH
**Parity:** Challan→bill conversion must produce correct bill_type. All bill forms/reports must show correct types.

#### FAIL-GROUP-P0-03 | party_type/bill_type/payment_type not validated on transactions (5 FAILs)
**QIDs:** CM-D001, CM-D002, CM-D003, CM-D004, CM-D005
**Root Cause:** Challan, bill, payment creation accepts ANY string for party_type/bill_type/payment_type. Zero validation against master collections.
**Fix Spec:** Add `find_one` validation against `party_types`/`bill_types`/`payment_types` on each transaction create endpoint.
**Flag:** `FF_VALIDATE_TXN_TYPES_V1` | **Rollback:** Disable flag | **Risk:** MEDIUM
**Parity:** Existing valid types must pass. Invalid types must return 400.

#### FAIL-005 | CM-D007 | P0 | expense category not validated
**Root Cause:** `transactions.py:512-525` stores category as free-text. No validation against `expense_categories`.
**Fix Spec:** Add `find_one` check against `expense_categories` collection.
**Flag:** `FF_VALIDATE_EXPENSE_CAT_V1` | **Rollback:** Disable flag | **Risk:** LOW
**Parity:** Existing categories must pass.

#### FAIL-GROUP-P0-04 | 40+ hardcoded party types in backend (8 FAILs)
**QIDs:** CM-C001, CM-D008, CM-D009, CM-D010, CM-D011, CM-D012, CM-D047, CM-D048
**Root Cause:** `reports_simple.py`, `reports_comprehensive.py`, `reports_expense.py`, `dashboard_widgets.py`, `kpi.py` all hardcode `"supplier"`, `"subcontractor"`, `"labour_contractor"` in DB queries. 15+ KPI aggregation locations.
**Fix Spec:** Create helper `get_party_type_codes(company_id, category=None)` in `deps.py`. Replace ALL hardcoded arrays with helper calls.
**Flag:** `FF_DYNAMIC_PARTY_TYPES_V1` | **Rollback:** Disable flag, use hardcoded fallbacks | **Risk:** HIGH — touches 20+ files
**Parity:** All reports must return same data for default types. Custom types must now appear.

#### FAIL-006 | CM-D013 | P0 | profit_engine hardcoded party_type classification
**Root Cause:** Expense classification (accrual vs cash) based on hardcoded `party_type == "supplier"`.
**Fix Spec:** Use `get_party_type_codes()` helper with configurable category.
**Flag:** `FF_DYNAMIC_PARTY_TYPES_V1` | **Rollback:** Disable flag | **Risk:** HIGH — profit calculation changes
**Parity:** Default types must produce identical profit numbers.

#### FAIL-007 | CM-D014 | P0 | company_report_v1 uses non-existent party types
**Root Cause:** `company_report_v1.py:584` iterates `["supplier", "customer", "contractor", "sub_contractor"]` — "customer" and "sub_contractor" don't exist.
**Fix Spec:** Replace with dynamic query from `party_types` collection.
**Flag:** `FF_DYNAMIC_PARTY_TYPES_V1` | **Rollback:** Disable flag | **Risk:** MEDIUM
**Parity:** Report must still work for valid types.

#### FAIL-008 | CM-D015 | P0 | dashboard_widgets hardcoded party_type filter
**Root Cause:** `dashboard_widgets.py:99` uses `party_type: {"$ne": "supplier"}` — hardcoded negation.
**Fix Spec:** Use dynamic party type list from master.
**Flag:** `FF_DYNAMIC_PARTY_TYPES_V1` | **Rollback:** Disable flag | **Risk:** LOW
**Parity:** Dashboard data unchanged for default types.

#### FAIL-009 | CM-D049 | P0 | reports_expense.py hardcoded non-supplier classification
**Root Cause:** 5 locations use `payment_type: {"$ne": "supplier_payment"}` — hardcoded.
**Fix Spec:** Use dynamic payment type classification.
**Flag:** `FF_DYNAMIC_PARTY_TYPES_V1` | **Rollback:** Disable flag | **Risk:** MEDIUM
**Parity:** Expense reports unchanged for default types.

#### FAIL-010 | CM-C002 | P0 | 23+ frontend pages with hardcoded types
**Root Cause:** `BillFormPage`, `PaymentFormPage`, `BillsPage`, `PaymentsPage`, `LedgersPage`, `DashboardPage`, `DetailedReportsPage`, `OutstandingPayablesPage`, `OutstandingReceivablesPage`, etc. — all have hardcoded party/bill/payment type arrays.
**Fix Spec:** Create shared hooks: `usePartyTypes()`, `useBillTypes()`, `usePaymentTypes()`. Replace ALL hardcoded arrays in 23+ pages.
**Flag:** N/A (frontend) | **Rollback:** Git revert | **Risk:** HIGH — many pages
**Parity:** All forms/filters must show correct dynamic types.

#### FAIL-GROUP-P0-05 | Auto-create associated types on custom party type (2 FAILs)
**QIDs:** CM-C003, CM-C004
**Root Cause:** Creating custom party type does NOT auto-create associated bill_type or register in payment_types.
**Fix Spec:** In `party_types.py` POST, after creating type, auto-create corresponding `bill_types` entry and add to relevant `payment_types.applicable_party_types`.
**Flag:** `FF_BILL_TYPES_MASTER_V1` | **Rollback:** Disable flag | **Risk:** MEDIUM
**Parity:** Existing types unchanged. New types get proper associations.

#### FAIL-011 | CM-C017 | P0 | payment_types seed has hardcoded party types
**Root Cause:** `payment_types.py:63-81` seeds `applicable_party_types: ["supplier"]` etc. — hardcoded strings.
**Fix Spec:** After `FF_DYNAMIC_PARTY_TYPES_V1`, seed should reference dynamic party type codes.
**Flag:** `FF_DYNAMIC_PARTY_TYPES_V1` | **Rollback:** Disable flag | **Risk:** LOW
**Parity:** Seeded types must still work.

#### FAIL-GROUP-P0-06 | Bill/challan grand_total not server-validated (2 FAILs)
**QIDs:** CM-E001, CM-E002
**Root Cause:** Backend stores `request.grand_total or total_amount` — trusts frontend. No recalculation.
**Fix Spec:** Server-side recalc: `computed = subtotal - discount + transport + labour + other + gst`. Reject if `abs(request.grand_total - computed) > 1.0`.
**Flag:** `FF_SERVER_VALIDATE_GRAND_TOTAL_V1` | **Rollback:** Disable flag, trust frontend | **Risk:** MEDIUM
**Parity:** All existing bills must pass validation retroactively.

#### FAIL-GROUP-P0-07 | ZERO indexes on master collections (2 FAILs)
**QIDs:** CM-H001, CM-H002
**Root Cause:** `parties`, `items` collections have ZERO custom indexes. All queries do COLLSCAN.
**Fix Spec:** Create indexes: `parties(company_id,party_type,status)`, `parties(company_id,name_lower)`, `items(company_id,status)`, `items(company_id,name_lower)`, `items(company_id,category)`.
**Flag:** N/A (additive) | **Rollback:** `dropIndex` | **Risk:** LOW
**Parity:** All queries work same, just faster.

---

### P1 — HIGH (79 FAILs)

#### FAIL-GROUP-P1-01 | Missing FK validation on master fields (4 FAILs)
**QIDs:** CM-A007, CM-A008, CM-A009, CM-A029
**Root Cause:** party_type, item.unit, item.category, item_supplier_mapping.supplier — all accept free-text without FK validation.
**Fix Spec:** Add `find_one` validation against respective master collections.
**Flag:** `FF_VALIDATE_MASTER_FK_V1` | **Rollback:** Disable flag | **Risk:** LOW

#### FAIL-012 | CM-A012 | P1 | party_types.code uniqueness application-level only
**Fix Spec:** `db.party_types.createIndex({company_id:1, code:1}, {unique:true})`
**Flag:** N/A (additive) | **Rollback:** `dropIndex` | **Risk:** LOW

#### FAIL-013 | CM-A013 | P1 | is_system not enforced on party_types
**Fix Spec:** In PUT: `if existing.get("is_system") and req.is_active is False: raise 400`
**Flag:** N/A (bugfix) | **Rollback:** Remove check | **Risk:** LOW

#### FAIL-014 | CM-A016 | P1 | Project has no lifecycle management
**Fix Spec:** Add status field management (active/completed/on_hold/archived) with update endpoint.
**Flag:** `FF_PROJECT_LIFECYCLE_V1` | **Rollback:** Disable flag | **Risk:** LOW

#### FAIL-015 | CM-A021 | P1 | party assigned_site_id not validated
**Fix Spec:** Validate site exists and is active before storing.
**Flag:** N/A (validation) | **Rollback:** Remove check | **Risk:** LOW

#### FAIL-016 | CM-A031 | P1 | No party deactivation flow
**Fix Spec:** Add `PATCH /api/parties/{id}/status` endpoint or add `status` to PUT.
**Flag:** `FF_PARTY_LIFECYCLE_V1` | **Rollback:** Disable flag | **Risk:** LOW

#### FAIL-017 | CM-B003 | P1 | reports_comprehensive.py separate DB connection
**Fix Spec:** Replace `AsyncIOMotorClient` with `from deps import db`.
**Flag:** N/A (cleanup) | **Rollback:** Restore local client | **Risk:** LOW

#### FAIL-GROUP-P1-02 | Master list endpoints missing pagination (3 FAILs)
**QIDs:** CM-B006, CM-B007, CM-B008
**Root Cause:** Projects (to_list 100), sites (to_list 500), banks (to_list 100) — no cursor pagination.
**Fix Spec:** Implement cursor pagination matching parties/items pattern.
**Flag:** N/A (additive) | **Rollback:** Revert to to_list | **Risk:** LOW

#### FAIL-018 | CM-B010 | P1 | payment_types returns inactive types
**Fix Spec:** Add `is_active: True` filter to GET, or add query param `include_inactive=false`.
**Flag:** N/A (bugfix) | **Rollback:** Remove filter | **Risk:** LOW

#### FAIL-019 | CM-B015 | P1 | Party update returns no data
**Fix Spec:** Return updated party object in response.
**Flag:** N/A (improvement) | **Rollback:** Revert to message-only | **Risk:** LOW

#### FAIL-020 | CM-B019 | P1 | Runtime bug: undefined `item` var in rate_contracts GET
**Fix Spec:** Delete `masters.py` line 809. Line 808 already sets correct value.
**Flag:** N/A (bugfix) | **Rollback:** Restore line | **Risk:** LOW

#### FAIL-021 | CM-B024 | P1 | Party search regex injection
**Fix Spec:** Use `re.escape(search)` before `$regex`.
**Flag:** N/A (security fix) | **Rollback:** Remove escape | **Risk:** LOW

#### FAIL-022 | CM-B027 | P1 | payment_types list returns inactive
**Fix Spec:** Same as FAIL-018.

#### FAIL-023 | CM-B031 | P1 | smart/suppliers hardcoded to party_type=supplier
**Fix Spec:** Accept `party_type` as query param, default "supplier".
**Flag:** N/A (improvement) | **Rollback:** Remove param | **Risk:** LOW

#### FAIL-GROUP-P1-03 | Ledger missing salary/loans/advances (3 FAILs)
**QIDs:** CM-D016, CM-D017, CM-D018
**Root Cause:** Ledger endpoint only queries `bills` and `payments`. Missing `salary_entries`, `salary_slips`, `salary_payments`, `loans_v2`, `loan_disbursements_v2`, `loan_payments_v2`, `staff_advances`.
**Fix Spec:** Expand ledger query to include all transaction types for the party.
**Flag:** `FF_COMPLETE_LEDGER_V1` | **Rollback:** Disable flag | **Risk:** HIGH — new data in ledger
**Parity:** Existing bill/payment entries unchanged. New entries added.

#### FAIL-GROUP-P1-04 | Frontend hardcoded type arrays — forms (5 FAILs)
**QIDs:** CM-D019, CM-D020, CM-D021, CM-D037, CM-D044
**Root Cause:** `BillFormPage`, `PaymentFormPage`, `ChallanFormPage`, `ReportsPage` have hardcoded bill_type/payment_type/party_type arrays/maps.
**Fix Spec:** Replace with API-driven hooks: `usePartyTypes()`, `useBillTypes()`, `usePaymentTypes()`.
**Flag:** N/A (frontend) | **Rollback:** Git revert | **Risk:** MEDIUM

#### FAIL-GROUP-P1-05 | Frontend hardcoded type arrays — list/filter pages (8 FAILs)
**QIDs:** CM-D022, CM-D023, CM-D024, CM-D025, CM-D026, CM-D027, CM-D028, CM-D039
**Root Cause:** `BillsPage`, `PaymentsPage`, `LedgersPage`, `DashboardPage`, `DetailedReportsPage`, `OutstandingPayablesPage`, `OutstandingReceivablesPage`, `CompanyReportPage` — hardcoded filter options.
**Fix Spec:** Same hooks as FAIL-GROUP-P1-04.
**Flag:** N/A (frontend) | **Rollback:** Git revert | **Risk:** MEDIUM

#### FAIL-GROUP-P1-06 | Frontend hardcoded type labels/colors (2 FAILs)
**QIDs:** CM-D045, CM-D046
**Root Cause:** `BillDetailPage` and `PaymentDetailPage` hardcode type display labels and colors.
**Fix Spec:** Store `label`, `color` in bill_types/payment_types master.
**Flag:** N/A (frontend) | **Rollback:** Git revert | **Risk:** LOW

#### FAIL-GROUP-P1-07 | Hardcoded party_type in module-specific pages (5 FAILs)
**QIDs:** CM-D030, CM-D031, CM-D032, CM-D033, CM-D038
**Root Cause:** `PartiesPage` staff check, `MappingsPage` supplier filter, `P2DashboardPage`/`P2DealFormPage` supplier type, `InventoryReportsNewPage` supplier type.
**Fix Spec:** Use dynamic hooks or accept configurable type parameter.
**Flag:** N/A (frontend) | **Rollback:** Git revert | **Risk:** LOW

#### FAIL-GROUP-P1-08 | Module-specific hardcoded type validation (3 FAILs)
**QIDs:** CM-D034, CM-D035, CM-D036
**Root Cause:** `salary.py` hardcodes `"staff"`, `loans.py` hardcodes `"lender"`, `p2.py` hardcodes `"supplier"`.
**Fix Spec:** Validate against `party_types` collection with category/tag.
**Flag:** `FF_DYNAMIC_PARTY_TYPES_V1` | **Rollback:** Disable flag | **Risk:** LOW

#### FAIL-GROUP-P1-09 | Transaction FK validation missing (3 FAILs)
**QIDs:** CM-D050, CM-D053, CM-D054
**Root Cause:** Challan doesn't validate party exists. Expense doesn't validate party. Bill/payment party_type can mismatch actual party type.
**Fix Spec:** Add `find_one` validation and cross-check party_type.
**Flag:** `FF_VALIDATE_TXN_FK_V1` | **Rollback:** Disable flag | **Risk:** LOW

#### FAIL-024 | CM-C005 | P1 | No cascade warning on party_type deactivation
**Fix Spec:** Check existing parties count and return warning before deactivating.
**Flag:** N/A (improvement) | **Rollback:** Remove check | **Risk:** LOW

#### FAIL-GROUP-P1-10 | Optional item_id in line items (2 FAILs)
**QIDs:** CM-C008, CM-C009
**Root Cause:** Challan/bill line items accept `item_id: Optional` — free-text items bypass master.
**Fix Spec:** When `item_name` provided without `item_id`, require flag `allow_free_text_items`.
**Flag:** `FF_REQUIRE_ITEM_ID_V1` | **Rollback:** Disable flag | **Risk:** MEDIUM

#### FAIL-GROUP-P1-11 | Item/site cascade guards missing (2 FAILs)
**QIDs:** CM-C018, CM-C019
**Root Cause:** No check for existing transactions when deactivating item/site.
**Fix Spec:** Count active challans/bills referencing entity before allowing deactivation.
**Flag:** N/A (guard) | **Rollback:** Remove guard | **Risk:** LOW

#### FAIL-025 | CM-C021 | P1 | site_party_mapping relationship not validated
**Fix Spec:** Validate relationship against party_types codes.
**Flag:** N/A (validation) | **Rollback:** Remove check | **Risk:** LOW

#### FAIL-GROUP-P1-12 | Bill calculation not server-validated (4 FAILs)
**QIDs:** CM-E004, CM-E005, CM-E006, CM-E007
**Root Cause:** Bill line item amounts, tax_amount, subtotal, total_amount — all trusted from frontend.
**Fix Spec:** Server-side recalc: `line.amount = line.qty * line.rate`, `subtotal = SUM(amounts)`, `tax = SUM(line_taxes)`, `total = subtotal + tax`.
**Flag:** `FF_SERVER_VALIDATE_GRAND_TOTAL_V1` | **Rollback:** Disable flag | **Risk:** MEDIUM

#### FAIL-026 | CM-E008 | P1 | opening_balance no min/max constraint
**Fix Spec:** Document that negative is valid (party owes us). Add explicit comment in model.
**Flag:** N/A (documentation) | **Rollback:** N/A | **Risk:** LOW

#### FAIL-GROUP-P1-13 | Zero/negative amount validation missing (2 FAILs)
**QIDs:** CM-E012, CM-E013
**Root Cause:** Payment and expense amount can be zero or negative.
**Fix Spec:** Add `if request.amount <= 0: raise 400`.
**Flag:** N/A (validation) | **Rollback:** Remove check | **Risk:** LOW

#### FAIL-027 | CM-E020 | P1 | project work_order_value no minimum
**Fix Spec:** Add `ge=0` constraint to Pydantic model.
**Flag:** N/A (validation) | **Rollback:** Remove constraint | **Risk:** LOW

#### FAIL-028 | CM-E023 | P1 | Float precision for financial calculations
**Fix Spec:** Use `round(value, 2)` for all financial computations. Consider `Decimal` for critical paths.
**Flag:** N/A (improvement) | **Rollback:** Remove rounding | **Risk:** LOW

#### FAIL-029 | CM-E037 | P1 | item-supplier last_rate stale
**Fix Spec:** After challan/bill creation, update `item_supplier_mappings.last_rate` for matching item+supplier.
**Flag:** `FF_AUTO_UPDATE_LAST_RATE_V1` | **Rollback:** Disable flag | **Risk:** LOW

#### FAIL-GROUP-P1-14 | Missing indexes on non-primary collections (4 FAILs)
**QIDs:** CM-H003, CM-H004, CM-H005, CM-H006
**Root Cause:** sites, projects, party_types, payment_types — ZERO custom indexes.
**Fix Spec:** Create compound indexes per collection.
**Flag:** N/A (additive) | **Rollback:** dropIndex | **Risk:** LOW

#### FAIL-GROUP-P1-15 | List endpoints without pagination (2 FAILs)
**QIDs:** CM-H018, CM-H019
**Root Cause:** Projects GET (to_list 100), Sites GET (to_list 500).
**Fix Spec:** Implement cursor pagination.
**Flag:** N/A (improvement) | **Rollback:** Revert | **Risk:** LOW

#### FAIL-030 | CM-H025 | P1 | masters.py duplicate DB connection pool
**Fix Spec:** Same as FAIL-002 (share deps.py connection).

#### FAIL-031 | CM-G004 | P1 | party_types POST/PUT no permission check
**Fix Spec:** Change `get_current_user` to `require_permission("master_party")` on POST/PUT.
**Flag:** N/A (security fix) | **Rollback:** Revert dependency | **Risk:** LOW

#### FAIL-032 | CM-G006 | P1 | Masters accessible regardless of site assignment
**Fix Spec:** For app-api, filter masters by user's assigned sites. For ERP, keep company-wide access.
**Flag:** `FF_SITE_SCOPED_MASTERS_V1` | **Rollback:** Disable flag | **Risk:** MEDIUM

#### FAIL-033 | CM-G015 | P1 | masters.py auth bypasses shared cache
**Fix Spec:** Same as FAIL-002.

#### FAIL-GROUP-P1-16 | State machine lifecycle missing (3 FAILs)
**QIDs:** CM-F001, CM-F002, CM-F011
**Root Cause:** Party and project have no lifecycle state transitions. party_type deactivation has no cascade check.
**Fix Spec:** Add status management endpoints + cascade guards.
**Flag:** `FF_PARTY_LIFECYCLE_V1`, `FF_PROJECT_LIFECYCLE_V1` | **Rollback:** Disable flags | **Risk:** LOW

#### FAIL-GROUP-P1-17 | Missing audit trails on updates (2 FAILs)
**QIDs:** CM-I002, CM-I004
**Root Cause:** Party update and site update have no `create_audit_log()` call.
**Fix Spec:** Add audit log calls with before/after data.
**Flag:** N/A (additive) | **Rollback:** Remove calls | **Risk:** LOW

---

### P2 — MEDIUM (107 FAILs)

#### FAIL-GROUP-P2-01 | Missing FK validation on sub-master fields (8 FAILs)
**QIDs:** CM-A010, CM-A022, CM-A023, CM-A024, CM-A025, CM-A026, CM-A027, CM-A030
**Root Cause:** hsn_code, vehicle.owner_party_id, equipment.owner_party_id, equipment.current_site_id, rate_contract.supplier/item/unit_id, cost_center.site_id — all stored without validation.
**Fix Spec:** Add `find_one` validation for each FK field.
**Flag:** `FF_VALIDATE_MASTER_FK_V1` | **Rollback:** Disable flag

#### FAIL-GROUP-P2-02 | Missing uniqueness constraints (3 FAILs)
**QIDs:** CM-A014, CM-A033, CM-A034, CM-A035
**Root Cause:** payment_type.code, project.code, site.code, item.code — no uniqueness enforcement.
**Fix Spec:** Add unique compound indexes per company.
**Flag:** N/A (additive) | **Rollback:** dropIndex

#### FAIL-GROUP-P2-03 | API inconsistencies (5 FAILs)
**QIDs:** CM-A006, CM-A018, CM-A019, CM-A020, CM-A028
**Root Cause:** opening_balance_type not validated, bank opening_balance_date not in API, site.is_office no uniqueness, inconsistent soft-delete pattern, rate_contract date range not validated.
**Fix Spec:** Add Literal validation, expose missing fields, add guards.
**Flag:** Various | **Rollback:** Remove validations

#### FAIL-GROUP-P2-04 | Missing CRUD endpoints (3 FAILs)
**QIDs:** CM-B043, CM-B044, CM-B045
**Root Cause:** labour_categories, departments, cost_centers have no UPDATE endpoint.
**Fix Spec:** Add PUT endpoints matching existing pattern.
**Flag:** N/A (additive) | **Rollback:** Remove endpoints

#### FAIL-GROUP-P2-05 | Missing pagination/search on lists (5 FAILs)
**QIDs:** CM-B033, CM-B034, CM-B035, CM-B042, CM-B023
**Root Cause:** Projects, sites, banks no pagination. HSN in-memory search. rate_contract_no race condition.
**Fix Spec:** Add cursor pagination. Use DB-level search. Use atomic counter.
**Flag:** N/A (improvement) | **Rollback:** Revert

#### FAIL-GROUP-P2-06 | API behavior inconsistencies (3 FAILs)
**QIDs:** CM-B026, CM-B028, CM-B030
**Root Cause:** Rate contract date comparison unreliable. PUT missing 404 check. payment_types no auto-seed.
**Fix Spec:** Fix date comparison to use Date objects. Add result check. Add auto-seed.
**Flag:** N/A | **Rollback:** Revert

#### FAIL-GROUP-P2-07 | Master enrichment/hierarchy missing (3 FAILs)
**QIDs:** CM-C014, CM-C015, CM-C016
**Root Cause:** Units GET doesn't enrich base_unit. Categories don't expose tree hierarchy.
**Fix Spec:** Add enrichment lookups. Add tree-building endpoint.
**Flag:** N/A (improvement) | **Rollback:** Revert

#### FAIL-GROUP-P2-08 | Missing cascade/duplicate guards (3 FAILs)
**QIDs:** CM-C013, CM-C020, CM-E039
**Root Cause:** item_supplier last_rate not auto-updated. No party duplicate detection. Duplicate item+supplier mappings possible.
**Fix Spec:** Auto-update last_rate. Add duplicate check. Add unique constraint.
**Flag:** Various | **Rollback:** Disable/revert

#### FAIL-GROUP-P2-09 | Missing type validation on free-text fields (4 FAILs)
**QIDs:** CM-C022, CM-C023, CM-C024, CM-C025
**Root Cause:** unit_type, vehicle_type, owner_type, equipment_type — all accept any string.
**Fix Spec:** Add Literal/Enum validation or create reference collections.
**Flag:** N/A (validation) | **Rollback:** Remove check

#### FAIL-GROUP-P2-10 | Frontend hardcoded contextual types (4 FAILs)
**QIDs:** CM-D040, CM-D041, CM-D042, CM-D043
**Root Cause:** SalaryEntryPage, StaffAdvancesPage, WalletSetupPage hardcode "staff". AuditTrailPage hardcodes module labels.
**Fix Spec:** Use dynamic hooks or configurable constants.
**Flag:** N/A (frontend) | **Rollback:** Git revert

#### FAIL-GROUP-P2-11 | Transaction FK validation missing (2 FAILs)
**QIDs:** CM-D057, CM-D058
**Root Cause:** bank_account_id on payments not validated to exist. bill_references not validated.
**Fix Spec:** Add `find_one` checks.
**Flag:** N/A (validation) | **Rollback:** Remove check

#### FAIL-GROUP-P2-12 | Negative value validation missing (10 FAILs)
**QIDs:** CM-E010, CM-E011, CM-E014, CM-E015, CM-E016, CM-E017, CM-E018, CM-E019, CM-E021, CM-E022
**Root Cause:** Challan rate/qty, bank opening_balance, GST percent, labour rates, equipment rates, budget, contract rate, conversion_factor — all allow zero/negative without validation.
**Fix Spec:** Add `ge=0` or `gt=0` constraints to Pydantic models as appropriate.
**Flag:** N/A (validation) | **Rollback:** Remove constraints

#### FAIL-GROUP-P2-13 | Server-side calculation validation missing (5 FAILs)
**QIDs:** CM-E024, CM-E025, CM-E026, CM-E028, CM-E047
**Root Cause:** Challan/bill discount, GST amount, govt receipt net_amount, bill line total — all trusted from frontend.
**Fix Spec:** Add server-side recalculation and tolerance check.
**Flag:** `FF_SERVER_VALIDATE_GRAND_TOTAL_V1` | **Rollback:** Disable flag

#### FAIL-GROUP-P2-14 | Computation integrity issues (7 FAILs)
**QIDs:** CM-E029, CM-E030, CM-E031, CM-E032, CM-E035, CM-E036, CM-E043
**Root Cause:** Outstanding has no canonical formula. avg_rate no rounding. Negative stock possible. rate_contract min/max not validated. payment_types seed references non-existent types. grand_total falsy check wrong.
**Fix Spec:** Create canonical formula. Add rounding. Add stock floor. Validate ranges. Fix seed data. Use `is not None` check.
**Flag:** Various | **Rollback:** Revert

#### FAIL-GROUP-P2-15 | Edge case handling (4 FAILs)
**QIDs:** CM-E041, CM-E044, CM-E045, CM-E046
**Root Cause:** Number series non-atomic. sort_order gaps. No-primary-unit fallback. Challan line item amount inconsistency.
**Fix Spec:** Use `find_one_and_update`. Handle gaps. Document fallback. Validate amounts.
**Flag:** N/A | **Rollback:** Revert

#### FAIL-GROUP-P2-16 | Missing business rule validation (3 FAILs)
**QIDs:** CM-E048, CM-E049, CM-E050
**Root Cause:** retention_amount can exceed grand_total. due_date can be before bill_date. work_order_value unused.
**Fix Spec:** Add cap validation. Add date comparison. Add usage in reports.
**Flag:** N/A (validation) | **Rollback:** Remove checks

#### FAIL-GROUP-P2-17 | Missing lifecycle for sub-masters (7 FAILs)
**QIDs:** CM-F004, CM-F005, CM-F007, CM-F008, CM-F009, CM-F010, CM-F025
**Root Cause:** Items, bank accounts, item_categories, expense_categories, vehicles, equipment, item_supplier_mappings — no deactivation/archive.
**Fix Spec:** Add status toggle endpoint for each collection.
**Flag:** N/A (additive) | **Rollback:** Remove endpoints

#### FAIL-GROUP-P2-18 | State machine gaps (3 FAILs)
**QIDs:** CM-F015, CM-F017, CM-F022
**Root Cause:** party_types no re-ordering. rate_contracts no status transitions. is_system not enforced on DELETE.
**Fix Spec:** Add sort_order update. Add status management. Add is_system guard.
**Flag:** N/A | **Rollback:** Revert

#### FAIL-GROUP-P2-19 | Security/access gaps (6 FAILs)
**QIDs:** CM-G008, CM-G009, CM-G011, CM-G014, CM-G016, CM-G017
**Root Cause:** CEO can access masters. ERP_ONLY_PREFIXES incomplete. Regex injection. PII unmasked. Empty/long codes allowed.
**Fix Spec:** Add CEO guard. Update prefix list. Use re.escape. Mask PII for non-admin. Add length validation.
**Flag:** Various | **Rollback:** Revert

#### FAIL-GROUP-P2-20 | Input length validation missing (3 FAILs)
**QIDs:** CM-G018, CM-G019, CM-G020
**Root Cause:** Party name, project code, site code — no max length.
**Fix Spec:** Add `max_length` to Pydantic models.
**Flag:** N/A (validation) | **Rollback:** Remove constraints

#### FAIL-GROUP-P2-24 | Missing format validation for financial identifiers (4 FAILs)
**QIDs:** CM-A036, CM-A037, CM-A038, CM-A039
**Root Cause:** Bank account number, IFSC code, GSTIN, PAN — no format validation. Any string accepted.
**Fix Spec:** Add regex validation: IFSC (`^[A-Z]{4}0[A-Z0-9]{6}$`), GSTIN (15-char pattern), PAN (`^[A-Z]{5}[0-9]{4}[A-Z]$`), account number (digits only, 9-18 chars).
**Flag:** N/A (validation) | **Rollback:** Remove regex checks | **Risk:** LOW

#### FAIL-GROUP-P2-21 | Missing indexes on secondary collections (2 FAILs)
**QIDs:** CM-H007, CM-H008
**Root Cause:** units, item_categories, expense_categories, vehicles, equipment — no indexes.
**Fix Spec:** Create compound indexes.
**Flag:** N/A (additive) | **Rollback:** dropIndex

#### FAIL-GROUP-P2-22 | In-memory filtering on GET endpoints (4 FAILs)
**QIDs:** CM-H020, CM-H021, CM-H022, CM-H023
**Root Cause:** smart/parties uses distinct on unindexed fields. units/vehicles/hsn_codes filter in Python.
**Fix Spec:** Add indexes + DB-level $regex search.
**Flag:** N/A (optimization) | **Rollback:** Revert to in-memory

#### FAIL-GROUP-P2-23 | Missing audit trails (4 FAILs)
**QIDs:** CM-I007, CM-I008, CM-I009, CM-I010
**Root Cause:** Bank account, item, party_type CRUD, and ALL masters.py operations — zero audit logging.
**Fix Spec:** Add `create_audit_log()` calls to all mutation endpoints.
**Flag:** N/A (additive) | **Rollback:** Remove calls

---

### P3 — LOW (1 FAIL)

#### FAIL-034 | CM-A040 | P3 | Phone format not validated
**Fix Spec:** Add optional regex validation for Indian mobile format.
**Flag:** N/A (validation) | **Rollback:** Remove check | **Risk:** LOW

---

## SUMMARY

| Module | Total FAILs | P0 | P1 | P2 | P3 | Fixed | Remaining |
|--------|------------|-----|-----|-----|-----|-------|-----------|
| core_masters | 196 | 24 FIXED | 33→~24 | 79→~68 | 107→~102 | 1 | 24 | 196 |

---

## FIX PRIORITY ORDER (Recommended)

| Phase | Flag/Fix | QIDs Resolved | Effort |
|-------|----------|---------------|--------|
| 1 | `FF_MASTERS_SHARED_DB_V1` (masters.py → deps.py) | B001, B002, G015, H025 | LOW |
| 2 | Dead Enum removal | A001, A002, A003 | LOW |
| 3 | Index creation script (all master collections) | H001-H008, H020-H023 | LOW |
| 4 | Bugfix: rate_contracts line 809 | B019 | LOW |
| 5 | Security: party_types permission + regex escape | G004, B024, G011 | LOW |
| 6 | `FF_BILL_TYPES_MASTER_V1` (new collection + API) | A015, D006, C003, C004 | MED |
| 7 | `FF_VALIDATE_TXN_TYPES_V1` (type validation) | D001-D005, D007 | MED |
| 8 | `FF_DYNAMIC_PARTY_TYPES_V1` (helper + refactor) | C001, D008-D015, D047-D049 | HIGH |
| 9 | `FF_SERVER_VALIDATE_GRAND_TOTAL_V1` | E001, E002, E004-E007 | MED |
| 10 | Frontend hooks refactor | C002, D019-D046 | HIGH |
| 11 | `FF_COMPLETE_LEDGER_V1` | D016, D017, D018 | HIGH |
| 12 | Remaining P1 validations + lifecycle | All remaining P1 | MED |
| 13 | P2 batch (validation, audit trails, pagination) | All P2 | MED |

**Register Status:** COMPLETE for core_masters module. All 220 FAILs documented with fix specs, flags, rollback plans, and priority ordering.
