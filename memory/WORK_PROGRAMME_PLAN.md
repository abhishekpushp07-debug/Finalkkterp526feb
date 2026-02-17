# WORK PROGRAMME MODULE — COMPLETE IMPLEMENTATION PLAN
# Inside Construction ERP, as a separate section
# Zero impact on existing ERP features, speed, or quality
# Date: 2026-02-16

===============================================================================
GOLDEN RULE: NO EXISTING FILE TOUCHED. ALL NEW CODE.
===============================================================================
- New backend routers: /app/backend/routers/work_programme.py, work_programme_reports.py
- New frontend pages: /app/frontend/src/pages/WP_*.js (all prefixed WP_)
- New DB collections: wp_stages, wp_prerequisites, wp_month_plans, wp_boq_items,
  wp_expected_materials, wp_target_materials, wp_achieved_materials, wp_approvals
- READS from existing: sites, items, inventory_stock, bills, challans, stock_transactions, parties
- WRITES ONLY to wp_* collections
- Existing 359+ endpoints: UNTOUCHED
- Existing 67 pages: UNTOUCHED
===============================================================================

################################################################################
PHASE 1: DATA MODEL (8 New Collections)
################################################################################

--- 1.1: wp_stages ---
{
  id: uuid,
  company_id: uuid,
  site_id: uuid (FK → sites),
  name: string ("Foundation", "Floor 1", "Finishing"),
  sequence: integer (execution order: 1, 2, 3...),
  description: text,
  planned_start_month: integer (month index: 1 = project month 1),
  planned_end_month: integer,
  actual_start_month: integer (null until started),
  actual_end_month: integer (null until completed),
  status: enum (not_started | in_progress | completed | blocked),
  overall_percent_complete: decimal (0-100, auto-calculated from month plans),
  total_boq_value: decimal (sum of all BOQ items for this stage),
  color: string (optional, for UI Gantt display),
  remarks: text,
  created_by: uuid,
  created_at: datetime,
  updated_at: datetime
}
Indexes: (company_id, site_id, sequence), (company_id, site_id, status)

--- 1.2: wp_prerequisites ---
{
  id: uuid,
  company_id: uuid,
  stage_id: uuid (FK → wp_stages),
  description: string ("Agreement signed", "Soil test report", "Foundation completed"),
  type: enum (document | approval | stage_completion | custom),
  linked_stage_id: uuid (if type=stage_completion, points to prerequisite stage),
  is_complete: boolean (default false),
  completed_by: uuid,
  completed_at: datetime,
  evidence_url: string (optional, link to uploaded document),
  created_at: datetime
}
Indexes: (company_id, stage_id)

--- 1.3: wp_month_plans ---
{
  id: uuid,
  company_id: uuid,
  site_id: uuid,
  stage_id: uuid (FK → wp_stages),
  month_index: integer (1, 2, 3... = project month number),
  month_label: string ("2026-03", "2026-04"... actual calendar month),
  planned_percent: decimal (0-100, what % of this stage is planned for this month),
  actual_percent: decimal (0-100, actual progress achieved),
  status: enum (upcoming | active | completed | delayed),
  delay_days: integer (0 = on track, >0 = delayed),
  notes: text,
  approved_by: uuid,
  approved_at: datetime,
  created_at: datetime,
  updated_at: datetime
}
Indexes: (company_id, site_id, stage_id, month_index), (company_id, site_id, month_label)
CONSTRAINT: SUM(planned_percent) per stage must = 100

--- 1.4: wp_boq_items ---
{
  id: uuid,
  company_id: uuid,
  site_id: uuid,
  stage_id: uuid (FK → wp_stages),
  item_id: uuid (FK → items, optional — can be custom),
  item_name: string,
  description: string,
  unit: string (MT, bag, sqm, nos, etc.),
  quantity: decimal (total BOQ quantity for this stage),
  unit_cost: decimal (rate per unit),
  total_cost: decimal (quantity × unit_cost),
  category: string (structural, electrical, plumbing, finishing, etc.),
  is_locked: boolean (true after baseline approval — changes need approval),
  remarks: text,
  created_by: uuid,
  created_at: datetime,
  updated_at: datetime
}
Indexes: (company_id, site_id, stage_id), (company_id, item_id)

--- 1.5: wp_expected_materials ---
{
  id: uuid,
  company_id: uuid,
  site_id: uuid,
  stage_id: uuid,
  month_index: integer,
  month_label: string,
  boq_item_id: uuid (FK → wp_boq_items),
  item_id: uuid,
  item_name: string,
  unit: string,
  expected_qty: decimal (planned consumption for this month),
  expected_cost: decimal (expected_qty × unit_cost from BOQ),
  notes: text,
  created_at: datetime,
  updated_at: datetime
}
Indexes: (company_id, site_id, stage_id, month_index)
DERIVATION: expected_qty = BOQ total qty × (planned_percent for this month / 100)

--- 1.6: wp_target_materials ---
{
  id: uuid,
  company_id: uuid,
  site_id: uuid,
  stage_id: uuid,
  month_index: integer,
  month_label: string,
  boq_item_id: uuid,
  item_id: uuid,
  item_name: string,
  unit: string,
  target_qty: decimal (management-set goal, can be < expected for efficiency),
  target_cost: decimal,
  variance_from_expected_pct: decimal (auto: (expected - target) / expected × 100),
  set_by: uuid,
  approved_by: uuid,
  created_at: datetime,
  updated_at: datetime
}
Indexes: (company_id, site_id, stage_id, month_index)

--- 1.7: wp_achieved_materials ---
{
  id: uuid,
  company_id: uuid,
  site_id: uuid,
  stage_id: uuid,
  month_index: integer,
  month_label: string,
  boq_item_id: uuid,
  item_id: uuid,
  item_name: string,
  unit: string,
  achieved_qty: decimal (actual consumption from inventory),
  achieved_cost: decimal (actual cost from inventory transactions),
  source_type: enum (manual | auto_from_inventory | auto_from_bill | auto_from_grn),
  source_transaction_ids: [uuid] (links to stock_transactions or bills),
  reconciled: boolean,
  reconciled_by: uuid,
  reconciled_at: datetime,
  variance_from_expected: decimal (auto: expected_qty - achieved_qty),
  variance_from_target: decimal (auto: target_qty - achieved_qty),
  variance_pct: decimal,
  notes: text,
  created_at: datetime,
  updated_at: datetime
}
Indexes: (company_id, site_id, stage_id, month_index), (company_id, item_id)

--- 1.8: wp_approvals ---
{
  id: uuid,
  company_id: uuid,
  entity_type: enum (stage_plan | boq_change | target_change | variance_override | month_close),
  entity_id: uuid,
  stage_id: uuid,
  site_id: uuid,
  requested_by: uuid,
  requested_at: datetime,
  approver_id: uuid,
  status: enum (pending | approved | rejected),
  decision_at: datetime,
  old_value: object (snapshot before change),
  new_value: object (snapshot after change),
  reason: text,
  remarks: text
}
Indexes: (company_id, status), (company_id, site_id, entity_type)


################################################################################
PHASE 2: BACKEND API DESIGN (All under /api/work-programme/*)
################################################################################

New router: /app/backend/routers/work_programme.py
Prefix: /api/work-programme

--- 2.1: Stage Management ---
GET    /api/work-programme/sites/{site_id}/stages              → list all stages for a site
POST   /api/work-programme/sites/{site_id}/stages              → create stage
PUT    /api/work-programme/stages/{stage_id}                   → update stage
DELETE /api/work-programme/stages/{stage_id}                   → delete stage (only if not_started)
POST   /api/work-programme/stages/{stage_id}/reorder           → change sequence
GET    /api/work-programme/stages/{stage_id}                   → stage detail with prereqs + BOQ

--- 2.2: Prerequisites ---
GET    /api/work-programme/stages/{stage_id}/prerequisites     → list prerequisites
POST   /api/work-programme/stages/{stage_id}/prerequisites     → add prerequisite
PUT    /api/work-programme/prerequisites/{prereq_id}           → update (mark complete etc.)
DELETE /api/work-programme/prerequisites/{prereq_id}           → remove

--- 2.3: Monthly Plan (the grid) ---
GET    /api/work-programme/sites/{site_id}/monthly-grid        → full stage×month matrix
POST   /api/work-programme/sites/{site_id}/monthly-grid        → save/update entire grid (batch)
PUT    /api/work-programme/month-plans/{plan_id}               → update single cell
GET    /api/work-programme/sites/{site_id}/schedule-summary    → aggregated progress per stage

--- 2.4: BOQ Items ---
GET    /api/work-programme/stages/{stage_id}/boq               → list BOQ items for stage
POST   /api/work-programme/stages/{stage_id}/boq               → add BOQ item
PUT    /api/work-programme/boq/{boq_id}                        → update BOQ item
DELETE /api/work-programme/boq/{boq_id}                        → remove BOQ item
POST   /api/work-programme/stages/{stage_id}/boq/import        → bulk import BOQ from CSV/template
POST   /api/work-programme/stages/{stage_id}/boq/copy-from     → copy BOQ from another stage/site

--- 2.5: Material Planning (Expected + Target) ---
GET    /api/work-programme/stages/{stage_id}/materials/{month_index}  → get expected+target+achieved for a stage-month
POST   /api/work-programme/stages/{stage_id}/materials/{month_index}/expected  → set expected materials
POST   /api/work-programme/stages/{stage_id}/materials/{month_index}/target    → set target materials
POST   /api/work-programme/stages/{stage_id}/materials/{month_index}/auto-calculate → auto-fill expected from BOQ × planned%

--- 2.6: Achieved Materials ---
GET    /api/work-programme/stages/{stage_id}/achieved/{month_index}   → get achieved for stage-month
POST   /api/work-programme/stages/{stage_id}/achieved/{month_index}   → manually record achieved
POST   /api/work-programme/sites/{site_id}/sync-achieved              → auto-sync from inventory transactions

--- 2.7: Reconciliation ---
GET    /api/work-programme/sites/{site_id}/reconciliation             → reconciliation report
POST   /api/work-programme/achieved/{achieved_id}/reconcile           → mark reconciled with notes

--- 2.8: Approvals ---
GET    /api/work-programme/approvals?site_id=&status=pending          → list pending approvals
POST   /api/work-programme/approvals/{approval_id}/decide             → approve or reject

--- 2.9: Templates ---
GET    /api/work-programme/templates                                  → list saved plan templates
POST   /api/work-programme/templates                                  → save current site plan as template
POST   /api/work-programme/sites/{site_id}/apply-template/{tpl_id}    → apply template to a site

TOTAL: ~35 new endpoints, all under /api/work-programme/*
ZERO changes to existing 359 endpoints.


################################################################################
PHASE 3: REPORTS (15 New Reports)
################################################################################

New router: /app/backend/routers/work_programme_reports.py
Prefix: /api/wp-reports

Catalog: GET /api/wp-reports/catalog → {sections:[...]}

--- Section 1: Progress Reports ---
1.  GET /api/wp-reports/site-progress?site_id=&date_from=&date_to=
    → Overall % complete per site, planned vs actual, Gantt data
2.  GET /api/wp-reports/stage-progress?site_id=&stage_id=
    → Per-stage monthly planned vs actual % with deviation
3.  GET /api/wp-reports/delay-analysis?site_id=
    → Stages behind schedule, days delayed, cascading impact

--- Section 2: Material Reports ---
4.  GET /api/wp-reports/boq-vs-actual?site_id=&stage_id=
    → BOQ budget vs actual spend per item, variance %, waterfall chart
5.  GET /api/wp-reports/monthly-material-usage?site_id=&item_id=&date_from=&date_to=
    → Expected vs Target vs Achieved per month per item, line chart
6.  GET /api/wp-reports/material-efficiency?site_id=
    → Yield variance per item: (Expected - Achieved) / Expected × 100

--- Section 3: Financial Reports ---
7.  GET /api/wp-reports/earned-value?site_id=&date_from=&date_to=
    → EV, PV, AC, SPI, CPI, SV, CV per month — S-curve chart
8.  GET /api/wp-reports/site-margin-impact?site_id=
    → How material/time variances affect profit per site
9.  GET /api/wp-reports/cashflow-forecast?site_id=&months_ahead=6
    → Forecasted spend (from Expected) vs actual cash outflows

--- Section 4: Inventory Reports ---
10. GET /api/wp-reports/inventory-reconciliation?site_id=&month_label=
    → Issued from inventory vs achieved usage, mismatches flagged
11. GET /api/wp-reports/stock-vs-plan?site_id=
    → Current stock vs upcoming months' planned requirements, shortfall alerts
12. GET /api/wp-reports/supplier-performance?date_from=&date_to=
    → Delivery timeliness, price variance, on-time %

--- Section 5: Executive Reports ---
13. GET /api/wp-reports/kpi-dashboard?site_id=
    → SPI, CPI, Yield Variance%, Inventory Turns, Stock Accuracy — gauges
14. GET /api/wp-reports/multi-site-portfolio
    → Compare SPI, CPI, material variance, progress across all sites
15. GET /api/wp-reports/stage-burn-rate?site_id=&stage_id=
    → Monthly cost consumed vs % work done, spending rate analysis

Export: All reports support Excel + PDF via existing /api/export/report engine


################################################################################
PHASE 4: FRONTEND PAGES (All new files, WP_ prefixed)
################################################################################

New pages in /app/frontend/src/pages/:

--- 4.1: Navigation ---
Sidebar: New section "Work Programme" with sub-items:
  - Programme Overview  → /work-programme
  - Stage Matrix        → /work-programme/matrix/{site_id}
  - BOQ Management      → /work-programme/boq/{site_id}
  - Material Planning   → /work-programme/materials/{site_id}
  - Reconciliation      → /work-programme/reconciliation/{site_id}
  - WP Reports          → /work-programme/reports
  - WP Approvals        → /work-programme/approvals

--- 4.2: WP_OverviewPage.js ---
Route: /work-programme
Content:
  - Site selector dropdown (reuse existing sites)
  - KPI cards per selected site: Total Stages, % Complete, On Track/Delayed count,
    Total BOQ Value, Actual Spend, SPI, CPI
  - Quick links: Open Matrix, View Reports
  - Alert badges: "3 stages delayed", "5 materials over target"

--- 4.3: WP_MatrixPage.js (THE CORE SCREEN) ---
Route: /work-programme/matrix/{site_id}
Content:
  - Interactive grid: Rows = stages (sorted by sequence), Columns = months
  - Each cell: planned % (editable) + actual % (read-only, color-coded)
    - Green: actual >= planned
    - Yellow: actual within 10% of planned
    - Red: actual < 90% of planned
    - Grey: 0% (no work planned)
  - Stage row click → expands to show prerequisites + BOQ summary
  - Month column header shows: calendar month label + cumulative site % complete
  - Toolbar: Add Stage, Reorder Stages, Save Grid, Auto-Calculate Expected Materials
  - Filter: Show all / Active only / Delayed only
  - Prerequisite badges on stage names (✓ all done / ⚠ pending)
  - Validation: SUM of planned% per stage must = 100% (show error if not)
  - Responsive: On mobile, show one stage at a time with month carousel

--- 4.4: WP_StageDetailPage.js ---
Route: /work-programme/stage/{stage_id}
Content:
  Tabs:
  Tab 1: Info — name, sequence, status, dates, remarks, edit button
  Tab 2: Prerequisites — list with checkboxes, add new, link to stage
  Tab 3: BOQ — table of items (name, unit, qty, rate, total), add/edit/delete/import
  Tab 4: Monthly Plan — this stage's row expanded: month-by-month planned vs actual
  Tab 5: Materials — for each active month:
         Table: Item | BOQ Qty | Expected | Target | Achieved | Variance
         Color coding on variance cells
  Tab 6: History — audit trail of changes to this stage

--- 4.5: WP_BOQPage.js ---
Route: /work-programme/boq/{site_id}
Content:
  - All stages listed with their BOQ items in expandable accordion
  - Total BOQ value per stage and site total
  - Actions: Add item (searchable from Items master), Edit, Delete, Import CSV
  - Copy BOQ from another site (template feature)
  - Lock/unlock BOQ (needs approval to change after lock)

--- 4.6: WP_MaterialPlanningPage.js ---
Route: /work-programme/materials/{site_id}
Content:
  - Select stage + month
  - Table showing all BOQ items for that stage:
    | Item | Unit | BOQ Total | Expected This Month | Target | Achieved | Variance |
  - Auto-calculate button: fills Expected = BOQ Qty × (planned% / 100)
  - Target is editable (management goal)
  - Achieved: auto-populated from inventory or manually entered
  - Variance cells: red if achieved > target, green if under
  - Save button to persist expected + target values

--- 4.7: WP_ReconciliationPage.js ---
Route: /work-programme/reconciliation/{site_id}
Content:
  - Month selector
  - Table: Item | Issued from Inventory | Achieved Recorded | Difference | Status
  - Status: ✓ Reconciled | ⚠ Variance | ✗ Unreconciled
  - Action: Click to reconcile (add reason for variance: waste, theft, error, return)
  - Summary cards: % reconciled, total variance value, top 5 discrepancies

--- 4.8: WP_ReportsPage.js ---
Route: /work-programme/reports
Content:
  - Report catalog (15 reports organized in 5 sections)
  - Click report → filters + data view + charts
  - Export: Excel + PDF buttons
  - Uses same pattern as existing SimpleReportsPage/ReportsCenterPage

--- 4.9: WP_ApprovalsPage.js ---
Route: /work-programme/approvals
Content:
  - List of pending approvals: BOQ changes, target overrides, variance approvals
  - Each item: what changed, who requested, old vs new values
  - Approve / Reject buttons with remarks field

--- 4.10: WP_TemplatePage.js ---
Route: /work-programme/templates
Content:
  - List of saved templates (stage + BOQ sets from previous sites)
  - Apply to new site: select template → select site → creates stages + BOQ
  - Save current site plan as template


################################################################################
PHASE 5: BUSINESS RULES & VALIDATIONS
################################################################################

5.1 PREREQUISITE GATING
  - Stage status cannot change to "in_progress" until ALL prerequisites marked complete
  - If prerequisite type = stage_completion, auto-check when linked stage status = completed
  - UI shows lock icon on stages with incomplete prerequisites

5.2 PERCENT CONSTRAINTS
  - SUM(planned_percent) per stage across all months MUST = 100
  - Backend rejects save if sum ≠ 100 (with clear error message)
  - actual_percent can only increase (no reducing progress without approval)

5.3 CASCADE LOGIC
  - If stage N is delayed (actual_percent < planned_percent by end of month):
    - Auto-flag downstream stages (those with prerequisite on stage N)
    - Calculate delay_days = estimated slip
    - Send alert to project manager
    - Optionally auto-shift downstream planned months (configurable)

5.4 BOQ LOCK
  - Once baseline approved, BOQ items become is_locked = true
  - Changes to locked BOQ require approval (creates wp_approvals record)
  - Original BOQ preserved for variance comparison

5.5 ACHIEVED AUTO-SYNC
  - When stock_transactions records are created (GRN, consumption, transfer) at a site:
    - System can auto-populate wp_achieved_materials for the current month
    - Matching logic: match by site_id + item_id + month
    - Manual override allowed (with reason)

5.6 VARIANCE THRESHOLDS (configurable)
  - Default: alert if achieved > target by 5%
  - Default: alert if stage progress < planned by 20%
  - Default: alert if CPI < 0.9 or SPI < 0.9
  - Thresholds stored in company settings (profit_settings collection)

5.7 APPROVAL WORKFLOWS
  - BOQ change after lock → needs PM approval
  - Target set below 90% of expected → needs PM approval
  - Variance > 10% → needs manager approval to close month
  - Stage completion → needs site engineer sign-off


################################################################################
PHASE 6: INTEGRATION WITH EXISTING ERP (READ-ONLY)
################################################################################

The Work Programme module READS from these existing collections:
  - sites → to list sites and link stages
  - items → to select materials for BOQ
  - inventory_stock → to check available stock vs planned requirements
  - stock_transactions → to auto-populate achieved materials
  - bills → to link bill values to stage costs
  - challans → to link material receipts to stages
  - parties → to show supplier info in reports
  - govt_receipts → to include in earned value calculations

It NEVER WRITES to these collections. All WP data lives in wp_* collections.

Integration points:
  A) When user creates a bill at a site → WP can auto-detect and suggest updating achieved
  B) When stock_transaction is created → WP sync job updates achieved materials
  C) BOQ item_id links to items master → shows current stock, last rate
  D) Stage site_id links to sites → site-level reports aggregate WP + existing data


################################################################################
PHASE 7: PERFORMANCE DESIGN
################################################################################

7.1 INDEXES (all wp_* collections)
  - Every collection: compound index on (company_id, site_id)
  - wp_month_plans: compound index on (company_id, site_id, stage_id, month_index)
  - wp_achieved_materials: compound index on (company_id, site_id, item_id, month_label)
  - wp_boq_items: compound index on (company_id, stage_id)

7.2 QUERY PATTERNS
  - Matrix grid: ONE query to wp_month_plans filtered by (company_id, site_id) → all cells
  - Stage detail: ONE query to wp_boq_items + ONE to wp_expected + ONE to wp_achieved
  - No N+1 patterns — all bulk prefetch from day 1

7.3 CACHING
  - Monthly grid data cached with 5-minute TTL (using existing cache.py)
  - KPI calculations cached with 15-minute TTL
  - Cache invalidated on write operations

7.4 SCALE TARGETS
  - 100 stages × 24 months = 2,400 month plan records per site → trivial
  - 50 sites × 2,400 = 120,000 records → well within MongoDB comfort zone
  - Reports use aggregation pipelines with indexes → sub-second response


################################################################################
PHASE 8: ALERTS & NOTIFICATIONS
################################################################################

Alerts stored in a new wp_alerts collection or reuse audit_logs:

8.1 Material Overuse: achieved > target + threshold% → alert to PM
8.2 Stockout Risk: upcoming planned usage > current stock + pending POs → alert to procurement
8.3 Stage Delay: actual < planned by threshold at month-end → alert to PM + site engineer
8.4 Cascading Delay: upstream delay threatens downstream start → alert downstream team
8.5 CPI/SPI Breach: CPI < 0.9 or SPI < 0.9 → alert to management
8.6 Late Delivery: PO past due date and not received → alert to procurement
8.7 Approval Needed: plan change submitted → alert to approver
8.8 Reconciliation Due: month closed but unreconciled items exist → alert to finance

Delivery: In-app notification badge + optional email (future)


################################################################################
PHASE 9: KPI FORMULAS (Exact)
################################################################################

Material Usage Variance (%) = (Expected_Qty - Achieved_Qty) / Expected_Qty × 100
Material Yield (%) = (Achieved_Qty / Expected_Qty) × 100
Wastage Rate (%) = (Waste_Qty / Delivered_Qty) × 100

Earned Value:
  PV (Planned Value) = SUM(expected_cost) for work scheduled to date
  EV (Earned Value) = SUM(boq_cost × actual_percent_complete / 100)
  AC (Actual Cost) = SUM(achieved_cost) actual spend
  SPI (Schedule Performance Index) = EV / PV (>1 = ahead, <1 = behind)
  CPI (Cost Performance Index) = EV / AC (>1 = under budget, <1 = over budget)
  SV (Schedule Variance) = EV - PV
  CV (Cost Variance) = EV - AC
  EAC (Estimate at Completion) = BAC / CPI (where BAC = total BOQ budget)
  ETC (Estimate to Complete) = EAC - AC

Inventory:
  Inventory Turnover = COGS / Average Inventory
  Days of Inventory = 365 / Inventory Turnover
  Stock Accuracy (%) = (1 - |System_Qty - Physical_Qty| / System_Qty) × 100


################################################################################
PHASE 10: IMPLEMENTATION ORDER (4 phases, incremental delivery)
################################################################################

PHASE A (Core — 1 week):
  Backend: wp_stages, wp_prerequisites, wp_month_plans CRUD
  Frontend: WP_OverviewPage, WP_MatrixPage, WP_StageDetailPage (tabs 1-2)
  Test: Create stages, set monthly %, prerequisite gating works
  Deliverable: Working stage-month grid with prerequisite enforcement

PHASE B (Materials — 1 week):
  Backend: wp_boq_items, wp_expected_materials, wp_target_materials CRUD
  Backend: Auto-calculate expected from BOQ × planned%
  Frontend: WP_BOQPage, WP_MaterialPlanningPage, StageDetail tabs 3-5
  Test: BOQ entry, auto-fill expected, set targets, variances calculate
  Deliverable: Full material planning with 4-column view

PHASE C (Achieved + Reconciliation — 1 week):
  Backend: wp_achieved_materials, sync from inventory, reconciliation
  Backend: wp_approvals workflow
  Frontend: WP_ReconciliationPage, WP_ApprovalsPage
  Test: Achieved auto-populates from stock transactions, reconciliation flags mismatches
  Deliverable: Complete material tracking loop with approvals

PHASE D (Reports + Analytics — 1 week):
  Backend: 15 report endpoints with EVM calculations
  Frontend: WP_ReportsPage with charts (Recharts)
  Frontend: WP_TemplatePage
  Test: All 15 reports produce correct numbers, export works
  Deliverable: Full reporting suite + templates

TOTAL: ~4 weeks for complete implementation
Each phase is independently testable and deployable.
Full FRR test suite runs after each phase to prove zero regression on existing ERP.


################################################################################
PHASE 11: PERMISSIONS (New permissions added to existing system)
################################################################################

New permissions (added to permissions collection, assigned to designations):
  wp_view          — view work programme data
  wp_edit          — edit stages, monthly plans, BOQ
  wp_materials     — manage expected/target materials
  wp_achieved      — record/edit achieved materials
  wp_reconcile     — perform reconciliation
  wp_approve       — approve changes and variance overrides
  wp_reports       — view WP reports
  wp_templates     — manage templates

These are ADDED to the existing 54 permissions. Existing permissions untouched.


################################################################################
PHASE 12: TESTING STRATEGY
################################################################################

12.1 Unit Tests (per endpoint):
  - CRUD for all 8 collections
  - Validation: percent sum = 100, prerequisite gating, BOQ lock
  - Auth + RBAC: wp_* endpoints respect permissions

12.2 Integration Tests:
  - Create bill → check achieved materials auto-updated
  - Create stages with prerequisites → verify gating enforced
  - Full workflow: stages → BOQ → monthly plan → expected → achieved → reconcile

12.3 Regression:
  - After EACH phase: run full existing FRR test suite (43 tests)
  - Verify all existing 359 endpoints still return same responses
  - Performance gate: existing p95 must not change

12.4 Performance Tests:
  - Load test: 50 sites × 100 stages × 24 months = 120K month plan records
  - Matrix grid query must return in < 500ms
  - Report generation must complete in < 7s


################################################################################
END OF PLANNING DOCUMENT
################################################################################
This document is the complete blueprint for the Work Programme module.
No code has been written. Ready to implement when approved.
Estimated: 4 weeks for complete, production-grade implementation.
Zero impact on existing ERP guaranteed by architecture (all new files, new collections).
