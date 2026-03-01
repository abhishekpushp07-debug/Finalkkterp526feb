# SitePe ERP — FAILURES REGISTER
## All FAIL items with fix spec, risk, rollback, flag name, parity tests
**Last Updated:** Feb 2026

---

## MODULE: CORE MASTERS (220 FAILs total — Top 20 Critical)

### FAIL-001 | core_masters | CM-B001 | P0 | masters.py uses SEPARATE DB connection
- Root Cause: `masters.py:19-22` creates its own `AsyncIOMotorClient` with different default `db_name` (`construction_erp` vs `site_pe_db`). Also duplicates `get_current_user` without auth cache.
- Fix Spec: Replace lines 19-67 with: `from deps import db, get_current_user, require_permission, serialize_doc`. Delete duplicate client, db, auth functions.
- Flag Name: `FF_MASTERS_SHARED_DB_V1`
- Rollback Plan: Revert import changes, restore local client.
- Parity Tests: All `/api/masters/*` endpoints must still work. Auth cache should now apply.
- Dependencies: None.

### FAIL-002 | core_masters | CM-A015 | P0 | No bill_types master collection
- Root Cause: Party→Bill type mapping is hardcoded in 4+ locations (`transactions.py:267`, `BillFormPage.js:95-103`, `reports_simple.py:1378`). No `bill_types` DB collection.
- Fix Spec: Create `bill_types` collection + CRUD API (like `payment_types`). Auto-seed defaults. Migrate all hardcoded mappings to use this collection.
- Flag Name: `FF_BILL_TYPES_MASTER_V1`
- Rollback Plan: Disable flag, revert to hardcoded map.
- Parity Tests: Challan→bill conversion must produce correct bill_type. All bill forms/reports must show correct types.
- Dependencies: Requires party_types integration.

### FAIL-003 | core_masters | CM-A007/D001-D005 | P0 | party_type not validated on create
- Root Cause: `PartyRequest.party_type: str` accepts any string. Bill, payment, challan, expense creation also accept any string for party_type.
- Fix Spec: Add `await db.party_types.find_one({"company_id": cid, "code": request.party_type, "is_active": True})` validation.
- Flag Name: `FF_VALIDATE_PARTY_TYPE_V1`
- Rollback Plan: Disable flag to skip validation.
- Parity Tests: Existing party types must pass. Invalid types must return 400.
- Dependencies: `party_types` collection must be seeded first.

### FAIL-004 | core_masters | CM-C001 | P0 | 40+ hardcoded party type locations in backend
- Root Cause: Reports, KPIs, profit engine all hardcode `"supplier"`, `"subcontractor"`, `"labour_contractor"` in DB queries.
- Fix Spec: Create helper `get_party_type_codes(company_id, category=None)` in `deps.py`. Replace all hardcoded arrays with helper calls.
- Flag Name: `FF_DYNAMIC_PARTY_TYPES_V1`
- Rollback Plan: Disable flag to use hardcoded fallbacks.
- Parity Tests: All reports must return same data for default types. Custom types must now appear.
- Dependencies: party_types must be populated per company.

### FAIL-005 | core_masters | CM-C002 | P0 | 23+ frontend pages with hardcoded types
- Root Cause: BillFormPage, PaymentFormPage, BillsPage, PaymentsPage, LedgersPage, DashboardPage, etc. all have hardcoded party/bill/payment type arrays.
- Fix Spec: Create shared hooks: `usePartyTypes()`, `useBillTypes()`, `usePaymentTypes()`. Replace all hardcoded arrays.
- Flag Name: N/A (frontend-only)
- Rollback Plan: Git revert.
- Parity Tests: All forms/filters must show correct dynamic types.
- Dependencies: Backend APIs must be reliable.

### FAIL-006 | core_masters | CM-E001 | P0 | Bill grand_total not server-validated
- Root Cause: `transactions.py:355` stores `grand_total: request.grand_total or total_amount` — frontend value trusted.
- Fix Spec: Add server-side recalculation: `computed = subtotal - discount + transport + labour + other + gst`. Reject if `abs(request.grand_total - computed) > 1.0`.
- Flag Name: `FF_SERVER_VALIDATE_GRAND_TOTAL_V1`
- Rollback Plan: Disable flag to trust frontend.
- Parity Tests: All existing bills must pass validation. Create bills via API and verify.
- Dependencies: None.

### FAIL-007 | core_masters | CM-H001-H008 | P0 | ZERO indexes on master collections
- Root Cause: No custom indexes created on parties, items, sites, projects, bank_accounts, party_types, payment_types, units, item_categories, expense_categories.
- Fix Spec: Run index creation script: `parties(company_id,party_type,status)`, `parties(company_id,name_lower)`, `items(company_id,status,name_lower)`, `sites(company_id,project_id,status)`, `party_types(company_id,code) UNIQUE`, etc.
- Flag Name: N/A (additive, non-breaking)
- Rollback Plan: `dropIndex` if needed.
- Parity Tests: All queries should work same as before, just faster.
- Dependencies: None.

### FAIL-008 | core_masters | CM-B019 | P1 | Runtime bug in rate_contracts GET
- Root Cause: `masters.py:809` references undefined `item` variable. Line 808 correctly sets `c["item_name"]` but line 809 overwrites with buggy code.
- Fix Spec: Delete line 809.
- Flag Name: N/A (bugfix)
- Rollback Plan: Restore line.
- Parity Tests: GET `/api/masters/rate-contracts` must return without error.
- Dependencies: None.

### FAIL-009 | core_masters | CM-A012 | P1 | party_types code uniqueness not DB-enforced
- Root Cause: Application-level `find_one` check before insert. Race condition possible.
- Fix Spec: `db.party_types.createIndex({company_id:1, code:1}, {unique:true})`.
- Flag Name: N/A (additive)
- Rollback Plan: `dropIndex`.
- Parity Tests: Duplicate creation must return error.
- Dependencies: Ensure no duplicates exist in current data.

### FAIL-010 | core_masters | CM-A013/F022 | P1 | System party types can be deactivated
- Root Cause: `party_types.py:108-124` PUT does not check `is_system`.
- Fix Spec: Add: `if existing.get("is_system") and req.is_active is False: raise HTTPException(400, "Cannot deactivate system party type")`.
- Flag Name: N/A (bugfix)
- Rollback Plan: Remove check.
- Parity Tests: PUT with `is_active: false` on system type must return 400.
- Dependencies: None.

### FAIL-011 | core_masters | CM-I002/I004/I007/I008/I009/I010 | P1 | Missing audit trails
- Root Cause: Party update, site update, bank account CRUD, item CRUD, party_type update, all masters.py operations — zero audit logging.
- Fix Spec: Add `create_audit_log()` calls to all mutation endpoints.
- Flag Name: N/A (additive)
- Rollback Plan: Remove calls.
- Parity Tests: After each operation, verify audit_logs collection has entry.
- Dependencies: masters.py must first import from deps.py (FAIL-001).

### FAIL-012 | core_masters | CM-G004 | P1 | party_types POST/PUT has no permission check
- Root Cause: Any authenticated user can create/modify party types. Should require admin or `master_party` permission.
- Fix Spec: Change `Depends(get_current_user)` to `Depends(require_permission("master_party"))` on POST/PUT.
- Flag Name: N/A (security fix)
- Rollback Plan: Revert dependency.
- Parity Tests: Non-admin user must get 403. Admin must succeed.
- Dependencies: None.

### FAIL-013 | core_masters | CM-E041 | P1 | Number series not atomic
- Root Cause: `deps.py:218-235` uses separate `find_one` + `update_one`. Concurrent requests can get same number.
- Fix Spec: Use `db.number_series.find_one_and_update(filter, {"$inc": {"current_number": 1}}, upsert=True, return_document=True)`.
- Flag Name: N/A (bugfix)
- Rollback Plan: Revert to old logic.
- Parity Tests: Concurrent challan/bill creation must produce unique numbers.
- Dependencies: None.

### FAIL-014 | core_masters | CM-B003 | P1 | reports_comprehensive.py uses separate DB connection
- Root Cause: Same as FAIL-001 — creates own `AsyncIOMotorClient`.
- Fix Spec: Replace with `from deps import db`.
- Flag Name: N/A (cleanup)
- Rollback Plan: Restore local client.
- Parity Tests: All comprehensive reports must work.
- Dependencies: None.

### FAIL-015 | core_masters | CM-D006 | P0 | Challan→bill conversion hardcoded bill_type_map
- Root Cause: `transactions.py:267` hardcodes 3 types only. Custom party types → "supplier_bill".
- Fix Spec: Query `bill_types` collection (when created) for mapping.
- Flag Name: `FF_BILL_TYPES_MASTER_V1`
- Rollback Plan: Disable flag, use hardcoded fallback.
- Parity Tests: All party types must map to correct bill type.
- Dependencies: FAIL-002 (bill_types collection).

---

## SUMMARY

| Module | Total FAILs | P0 | P1 | P2 | P3 | Fixed | Remaining |
|--------|------------|-----|-----|-----|-----|-------|-----------|
| core_masters | 220 | 36 | 72 | 109 | 3 | 0 | 220 |

---

**Register Status:** POPULATED for core_masters module. 220 FAILs total. Top 15 critical failures documented with full fix specs. Remaining 205 FAILs have status/fix details in TESTBANK_300.md.
