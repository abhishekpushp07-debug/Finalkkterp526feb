# Site Pe ERP — Product Requirements Document

## Active Company
- **Mkt**: Code 5524, Phone 7004186276 (Manish)
- 2 Sites: Site 5524, Site 1878

## Implemented Modules

### Core ERP — Complete
Bills, Challans, Payments, Expenses, Govt Receipts, Inventory, P2, Roznamcha, Loans, Staff Advances, Checking, Reports

### Work Programme V2 — Complete + FROZEN
Stage-month planning, material planning, 13 reports. TIER-1 FROZEN.

### Site-to-Site Transfer — Complete
### Salary Module V2 — Complete
### UI Theme + Multi-select Migration — Complete (83+ pages)
### CI/CD Guard System — Complete (44/44 checks)
### WP Read-Only Documentation — Complete
### P1-A Filter Logic Audit — Complete (120+ endpoints, 0 issues)
### P1-B Nightly CI Pipeline — Complete (53/53 PASS)
### Mobile Optimization — Complete (15 phases)
### Login Page Redesign — Complete (Option C: Aurora Rainbow)

### Pre-Submit Image Attachments — Complete (Feb 2026)
- PreSubmitAttachments component: select/preview/remove images before submit
- Upload AFTER entity creation (no orphan files)
- Client-side compression (1200px max, 70% quality)
- Max 5 files, 5MB each, images + PDFs
- Upload progress modal with progress bar
- Applied to: BillFormPage, ChallanFormPage, PaymentFormPage
- Edit forms: Attachments section NOT shown (by design)

### Edit-Zero Bug Fix — Complete (Feb 2026)
- Changed `||` to `??` (nullish coalescing) for all numeric fields
- BillFormPage: discount_value, transport_charge, labour_charge, other_charge, gst_percent, line item quantities/rates
- PaymentFormPage: amount, bill_references
- Input value display: `String(value ?? '')` prevents hiding real 0s
- Testing: 100% pass — all values preserved correctly on edit

### Backend Safe Patch v1 — Complete (Feb 2026)
**Feature-flagged, additive-only, backward-compatible**
- `FF_LEDGER_INCLUDE_LINKS` (ENABLED): `GET /api/ledgers/{id}?include_links=true` → each entry adds `entity_id` + `entity_type`. Direct click-to-detail + heart attachment stable.
- `FF_LEDGER_DUE_ADV_SUMMARY` (ENABLED): Summary adds `due_amount`, `advance_amount`, `settlement_status` (derived from closing_balance, 0 formula change).
- `FF_LIST_REMARKS_EXPOSE` (ENABLED): Remarks already in list — documented marker.
- `FF_FILES_AUTH_HARDEN` (ENABLED): File serve → proper Content-Type + Content-Disposition headers.
- CI gates: `ci_frozen_guard.py` + `canonical_integrity_gate.py` updated with `ci_approved_changes.json` (persistent approval registry, auditable)
- Contract diff: flag-OFF responses 100% identical to baseline (4/4 PASS)
- Performance: 25ms overhead for include_links (0 extra queries per entry — batch already done)
- Rollback: `git checkout pre_ledger_safe_patch_v1 -- backend/routers/transactions.py backend/routers/uploads.py backend/feature_flags.py`
- Nightly CI: 60/60 PASS
- **Layout**: Removed 2-column grid (old 220px left panel). Single-column, full page width.
- **Filter bar**: Compact single row — `ServerSelect` (party typeahead) + `MultiSelectDropdown` (sites) + `DateDropdown` (custom dropdown) + Apply + Reset + Advanced toggle
- **Advanced drawer**: Collapsed by default. Party Type as `<select>` (NOT expanded list)
- **Date picker**: Custom `DateDropdown` component — button shows preset label → click → 6-option dropdown menu. Custom range shows date inputs inline only when Custom selected
- **Zero inline expanded lists** (0 items rendered outside dropdowns)
- **Ledger table**: Full page width (1246px). Sticky header.
- **Remarks**: Full-width colSpan=9 sub-rows, remarks from first column
- Testing: iteration_42 — 12/12 PASS
- Moved "Remarks" from bottom to TOP of Bill/Challan/Payment forms (inside Details card, before line items)
- Renamed to "Quick Note" with hint: "dikhega list mein, click ke bina"
- List: MessageSquare icon + slate-500 (was barely-visible italic gray)
- Ledger: inline SVG speech bubble icon + slate-600 text
- Testing: iteration_40, 100% PASS (8/8)

### P01 Phase Testing — Complete (Feb 2026)
- **run_P01.py** script created: 55 endpoints tested, 49 PASS, 5 SKIP_DESTRUCTIVE, 1 BLOCKED_BY_INFRA, 0 FAIL
- Budget bootstrap chain: POST recalculate → GET monthly → PATCH +1 → REVERT = all 200
- `/admin/backups/run` = BLOCKED_BY_INFRA (requires human `confirm=true` gate in automated CI)
- Artifacts: `ci/artifacts_P01/` (7 files), `ci/artifacts_heart/` (proof pack + 5 screenshots)
- Heart icon verified: Bills list ✅, Bill detail ✅, Ledger rows ✅, Attachment modal ✅
- **N2 Smoke** expanded: +3 endpoints (budget/monthly, budget/categories, admin/backups list)
- **N3b Budget Regression** (NEW): 4 tests — categories GET, recalculate POST, monthly GET, PATCH+revert with rollback
- Canonical Gate: 44/44 (UI contract baseline updated for LedgersPage heart badge)
- Proof files created: `ci/budget_bootstrap_proof.json`, `ci/blocked_by_infra.json`, `ci/failing_P01.json`
- Created `AttachmentHeartBadge.js` component (blue heart #2563eb, count badge, opens AttachmentViewer modal)
- Created `AttachmentViewer` (modal: grid of images/files, full-screen preview, download)
- **List Pages**: Bills, Challans, Payments — heart badge per row (replaces old eye icon)
- **Detail Pages**: BillDetailPage, ChallanDetailPage, PaymentDetailPage — heart badge in header (next to Edit button)
- **Ledger Page**: `LedgerEntryHeart` component — lazy-resolves ref_no→entity_id via API on click, spinner during fetch, cached per row lifecycle, opens AttachmentViewer
- Testing: 100% PASS (testing agent iteration_39)

### Ledger Page Rebuild v3 — 7 UX Fixes (Feb 2026)
- FIX-1 through FIX-7 all PASS (iteration_43)
- include_links=true, entity_id direct in entries, portal DateDropdown, inline detail card
- Nightly CI: 60/60 PASS

### Checking Module v1 — 3 Fixes (Feb 2026)
- Issue 1: Removed stock_transactions from checking queue (was creating duplicate entry alongside bill)
- Issue 2: 30-sec timer moved from list to popup. Frontend: countdown starts when popup opens. Backend: POST /checking/{module}/{id}/open stamps first_opened_at; verify enforces from first_opened_at (not created_at)
- Issue 3: Beautiful popup — items table (item/unit/qty/rate/amount), totals, attachments, remarks, module-specific sections (BillDetail, PaymentDetail, GenericDetail)
- Added GET /api/govt-receipts/{id} missing individual endpoint
- Testing: iteration_44 — 16/17 PASS, nightly CI 60/60
### Checking Module v3 + Edit Fix (Feb 2026)
- Timer changed 30→45 seconds (frontend MIN_REVIEW_SECONDS + backend /open + /verify)
- SmartItemSelector: initialLabel prop — item names now show in edit mode (no blank fields)
- SmartPartySelector + SmartSupplierSelector: same initialLabel fix
- BillFormPage: passes initialLabel={line.item_name} and party_name to selectors
- ChallanFormPage: FULL EDIT MODE ADDED (useParams, loadExistingChallan, PUT on submit)
- ChallanFormPage: crash fix (selectedSite?.name with fallback), header title, submit guard
- CheckingPage: header shows '45s review enforced' (was hardcoded 30s)
- Testing: iteration_45 — 100% PASS (4 bugs caught and fixed by testing agent)
- Nightly CI: 60/60

### CEO Control Center — Complete (Feb 2026)
**Secure, isolated CEO dashboard for SaaS owner**
- **Access Control**: Server-side enforced. Only phone=9971803250 + code=5524 can access /api/ceo/* endpoints
- **Command Center Dashboard**: Platform KPIs (companies, signups, GMV, collections, churn risk)
- **Enhanced Module Adoption**: 6 modules tracked (Bills, Payments, Challans, Govt Receipts, Salary, Ledger)
- **KPI Filters**: Date range + segment filters (All, Healthy, At Risk, Critical, 7d Inactive)
- **Companies List**: Health scores, financial KPIs, status tabs (Active/Disabled/Archived)
- **Company 360 Page**: 7 tabs (Overview, Bills, Payments, Challans, Expenses, Audit, Activity)
  - All drilldowns are read-only with pagination
  - Audit log shows all CEO actions on the company
- **Admin Actions**: Disable, Enable, Archive (90d auto-delete), Delete All Data, Revoke Sessions
- **Broadcast Messaging**: Create styled broadcasts targeted by segment
- **Audit Trail**: Every CEO action logged with before/after state
- **Support Inbox (NEW)**: 
  - CEO can view/manage ALL support tickets across all companies
  - Filter by status (Open, In Progress, Resolved, Closed), priority, company
  - Reply to tickets, add internal notes (CEO-only), update status/priority
  - Stats dashboard (total tickets, open, critical, companies with open tickets)
  - Company users have floating Support Widget in ERP (create/view/reply to their tickets only)
  - Complete isolation: new collection `ceo_support_tickets`, new router `support.py`
- Testing: iteration_47 — 100% PASS (24/24 backend, all frontend features working)

## Prioritized Backlog

### P1 - COMPLETED
- Report Migration to MongoDB Aggregation: **DONE**
  - All 23 pipelines created and enabled in SHADOW mode
  - Monitor at `/ceo/reports` for shadow metrics and gate status
  - When report shows "Gate Ready" (100+ runs, 0 diffs), enable `on` mode in feature_flags.py
- Advanced Company Search/Filtering: **DONE**
  - Health score range (min/max)
  - Activity filters (active within X days, inactive > X days)
  - Outstanding amount range
  - Module usage filter (bills, payments, challans)
  - Sort by (health_score, outstanding, bills, payments, last_activity, created_at) + asc/desc
- Database Indexing: **DONE**
  - 65 total indexes (55 existing, 10 new for CEO collections)
  - Indexes for ceo_audit_logs, ceo_broadcasts, ceo_support_tickets

### P2
- Saved Filters/Views feature
- Enhanced audit trail UI
- Session rotation security
- "View as Company" impersonation for CEO

### Performance Optimization — Instagram-Grade (Feb 2026)
**MASTER PROMPT execution — systematic, evidence-based**

**Stage 0 — Baseline & Bottleneck Map: COMPLETE**
- Backend: All APIs <400ms p95, payloads <6KB — NOT the bottleneck
- Frontend: Shell <400ms p95, Data <2000ms p95, CLS <0.01 — meets SLOs
- Build: 114 code-split chunks, main.js=162KB gz
- Instrumentation: PerfMiddleware (per-request logging), Server-Timing headers
- Full baseline report: `/app/memory/PERF_STAGE0_BASELINE.md`

**Stage 2 — Table Virtualization: COMPLETE (ENABLED)**
- react-window v2 `List` component in ResponsiveTable
- Threshold: 30+ rows triggers virtualization
- Fixed row height (44px), 10-row overscan, sticky header
- Feature flag: `perf_v2_virtualize_tables=ENABLED`

**Stage 3 — API Pagination: COMPLETE (ENABLED)**
- Cursor-based pagination per Pagination Contract v1
- `/api/parties`: cursor+limit+search+sort_by+sort_dir, default limit=50, max 200
- `/api/items`: cursor+limit+search+sort_by+sort_dir, default limit=50, max 200
- Response: `{data: [...], page: {limit, next_cursor, has_more, total_count}, meta: {request_id, server_time_ms, db_time_ms, query_count, resp_bytes}}`
- Opaque cursor: base64(json({sv, id, sb, sd, fh})) with filters_hash to prevent mixing
- Limit clamp: >200 → 200 automatically
- UI: Infinite scroll with debounced search (300ms), cancel in-flight on filter change
- Dropdown callers (SimpleReports, InventoryReports, Mappings, WalletSetup) use limit=200
- Feature flag: `perf_v2_api_pagination=ENABLED`
- R5 FAIL (Unbounded Lists) → FIXED

**Stage 6 — Regression & Parity Testing: COMPLETE**
- Golden dataset: 521 parties, 2101 items, 1502 bills, 601 payments
- A1-A4: Pagination integrity — PASS (0 duplicates, cursor safety, clamp)
- B1-B2: Filter parity — PASS (type filter, site filter, no cross-site leak)
- C1-C3: Totals parity — PASS (dashboard cold/warm, bills total, ledger header)
- D1-D2: Scroll performance — PASS (60fps at 100 rows)
- E1: No unbounded lists — PASS (max limit=200)
- F1: Cold query spike — PASS (<200ms)
- Summary: `/app/memory/S6_Z_summary_table.md`

**Remaining Stages:**
- Stage 1 refinement: Reduce main.js size (tree-shake lucide-react)
- Stage 4: DB Query Fixes (EXPLAIN-based)
- Stage 5: Cache & Aggregation (Redis/SWR)
- CEO Performance Dashboard (behind `perf_dashboard_ceo` flag)
