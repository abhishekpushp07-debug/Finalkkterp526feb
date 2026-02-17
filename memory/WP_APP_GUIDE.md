# WORK PROGRAMME MODULE — COMPLETE APP DEVELOPMENT GUIDE
# Every endpoint, field, response, workflow, and UI screen
# For the mobile app agent to build a pixel-perfect WP module
# Served at: GET /api/docs/wp-guide

===============================================================================
BASE URL: https://erp-spacex-hardened.preview.emergentagent.com
AUTH: POST /api/auth/login {"company_code":"3345","phone":"9876543210"}
HEADER: Authorization: Bearer <token>
SAMPLE RESPONSES: GET /api/docs/wp-samples (JSON with all 21 WP responses)
===============================================================================

################################################################################
ARCHITECTURE: 51 ENDPOINTS, 10 COLLECTIONS, 10 SCREENS
################################################################################

COLLECTIONS (all wp_* prefix — separate from ERP):
  wp_stages, wp_prerequisites, wp_month_plans, wp_boq_items,
  wp_expected_materials, wp_target_materials, wp_achieved_materials,
  wp_approvals, wp_alerts, wp_templates, wp_settings

SCREENS (all under /work-programme):
  1. Overview         /work-programme
  2. Stage Matrix     /work-programme/matrix/{site_id}
  3. Stage Detail     /work-programme/stage/{stage_id}
  4. BOQ Management   /work-programme/boq/{site_id}
  5. Material Planning /work-programme/materials/{site_id}
  6. Reconciliation   /work-programme/reconciliation/{site_id}
  7. Reports          /work-programme/reports
  8. Approvals        /work-programme/approvals
  9. Templates        /work-programme/templates
  10. Settings        (inside overview or separate)


################################################################################
SCREEN 1: OVERVIEW (/work-programme)
################################################################################

PURPOSE: Landing page. Select site → see KPI summary + quick actions + alerts

UI SECTIONS:
  A) Site selector dropdown (from GET /api/sites → sites[])
  B) KPI Cards row: Stages | Completed | In Progress | Delayed | Not Started | Overall%
  C) Action buttons: Auto-Progress | Cascade Check | Run Alerts
  D) Alert panel (if unread alerts exist)
  E) Quick action cards: Stage Matrix | BOQ Management | Material Planning
  F) Stage list with progress bars

APIs USED:
  GET /api/work-programme/sites/{site_id}/stages
    Response: {stages:[{id,name,sequence,status,overall_percent_complete,color,prereqs_total,prereqs_complete,prereqs_all_done}], site:{id,name}, total}

  GET /api/work-programme/sites/{site_id}/schedule-summary
    Response: {total_stages, completed, in_progress, delayed, not_started, overall_percent, stages:[{id,name,sequence,status,percent}]}

  GET /api/work-programme/sites/{site_id}/alerts
    Response: {alerts:[{id,alert_type,severity,stage_name,message,is_read,created_at}], total, unread}

  POST /api/work-programme/sites/{site_id}/auto-progress
    Response: {message, updated}

  POST /api/work-programme/sites/{site_id}/cascade-check
    Response: {delayed_stages, cascaded_stages:[], alerts_created}

  POST /api/work-programme/sites/{site_id}/run-alerts
    Response: {alerts_generated, alerts:[{type,severity,message}]}

ALERT TYPES (8):
  material_overuse (high) — achieved > target + threshold%
  stockout_risk (high) — upcoming plan > current stock
  stage_delay (medium) — actual < planned by threshold
  cascading_delay (high) — upstream delay blocks downstream
  cpi_spi_breach (critical) — SPI or CPI < 0.9
  late_delivery (medium) — PO overdue
  approval_needed (medium) — pending approvals exist
  reconciliation_due (low) — unreconciled achieved items


################################################################################
SCREEN 2: STAGE MATRIX (/work-programme/matrix/{site_id})
################################################################################

PURPOSE: THE CORE SCREEN. Interactive stage × month grid.

UI LAYOUT:
  Header: Back button | Site name | Start month (month picker) | Total months (number input) | Add Stage | Save Grid
  Grid: table with sticky first 2 columns
    Row per stage: [sequence badge] [stage name with prereq icon] [month 1] [month 2] ... [month N] [SUM%] [delete]
    Each cell: editable number input (planned %)
    Below each cell: actual % (read-only, small text)
    Cell colors: Green=on track, Yellow=slight delay, Red=behind, Grey=0%
    SUM column: Green if 100%, Red if not
  Legend bar at bottom
  Add Stage dialog

APIs USED:
  GET /api/work-programme/sites/{site_id}/monthly-grid
    Response: {
      site: {id, name},
      stages: [{
        stage_id, name, sequence, status, color,
        planned_start, planned_end,
        prereqs_all_done, prereqs_total, prereqs_complete,
        total_planned_percent, total_actual_percent,
        cells: {"1": {planned_percent, actual_percent, month_label, status}, "2": {...}, ...}
      }],
      total_months, month_labels: {"1":"2026-03","2":"2026-04",...}
    }

  POST /api/work-programme/sites/{site_id}/monthly-grid
    Body: {
      total_months: 12,
      project_start_month: "2026-03",
      cells: [
        {stage_id:"uuid", month_index:1, month_label:"2026-03", planned_percent:40},
        {stage_id:"uuid", month_index:2, month_label:"2026-04", planned_percent:60},
        ...
      ]
    }
    VALIDATION: SUM(planned_percent) per stage MUST = 100. Server rejects with error if not.
    Response: {message, saved}

  POST /api/work-programme/sites/{site_id}/stages
    Body: {name:"Foundation", planned_start_month:2, planned_end_month:6, color:"#f59e0b"}
    Response: {message, stage:{id,name,...}}

  DELETE /api/work-programme/stages/{stage_id}
    Only if stage status = "not_started". Response: {message}


################################################################################
SCREEN 3: STAGE DETAIL (/work-programme/stage/{stage_id})
################################################################################

PURPOSE: Full detail for one stage. 6 tabs.

TAB 1: INFO
  Fields: sequence, status, planned_start_month, planned_end_month, description, overall%
  Status badges: not_started (grey) | in_progress (blue) | completed (green) | blocked (red)
  Action buttons: "Start Stage" (only if prereqs done + status=not_started), "Complete" (if in_progress)

TAB 2: PREREQUISITES
  List of prereqs with checkboxes
  Each: {id, description, type (document|approval|stage_completion|custom), is_complete, linked_stage_id}
  Actions: Toggle complete, Add new, Delete
  Types: document (has evidence_url), stage_completion (linked to another stage), custom
  GATING RULE: Stage cannot start until ALL prerequisites is_complete=true

TAB 3: BOQ (Bill of Quantities)
  Table: Item | Unit | Qty | Rate | Total | Category | Actions
  Lock/Unlock baseline buttons
  If locked: show "Baseline Locked" badge, edit creates approval request
  Actions: Add item, Delete item (if unlocked), Import CSV

TAB 4: SCHEDULE
  Table: Month | Label | Planned% | Actual% | Status
  Status: upcoming | active | completed | delayed

TAB 5: MATERIALS (4-column view per active month)
  For each month with planned%>0:
    Table: Item | Unit | BOQ Total | Expected | Target | Achieved | Variance%
    Color: red if variance < -5%, green if > 5%

TAB 6: HISTORY
  Audit trail: action, user, timestamp
  Approval history: entity_type, status (pending/approved/rejected), date

APIs USED:
  GET /api/work-programme/stages/{stage_id}
    Response: {stage:{...}, prerequisites:[...], boq_items:[...], month_plans:[...]}

  PUT /api/work-programme/stages/{stage_id}
    Body: {status:"in_progress"} or {name:"...", description:"..."}
    GATING: status=in_progress rejected if prerequisites incomplete

  POST /api/work-programme/stages/{stage_id}/prerequisites
    Body: {description:"Soil test", type:"document", linked_stage_id:null, evidence_url:null}

  PUT /api/work-programme/prerequisites/{prereq_id}
    Body: {is_complete:true}

  DELETE /api/work-programme/prerequisites/{prereq_id}

  POST /api/work-programme/stages/{stage_id}/boq
    Body: {item_name:"Cement", unit:"MT", quantity:500, unit_cost:8000, category:"structural"}

  PUT /api/work-programme/boq/{boq_id}
    Body: {quantity:600, unit_cost:8500}
    If locked: returns 400 "BOQ item is locked. Submit an approval request"

  DELETE /api/work-programme/boq/{boq_id}

  POST /api/work-programme/stages/{stage_id}/boq/lock
  POST /api/work-programme/stages/{stage_id}/boq/unlock
  POST /api/work-programme/boq/{boq_id}/request-change
    Body: {quantity:600, unit_cost:9000}
    Creates approval record → appears in Approvals screen

  GET /api/work-programme/stages/{stage_id}/materials/{month_index}
    Response: {expected:[...], targets:[...], achieved:[...], boq_items:[...], month_index}

  GET /api/work-programme/stages/{stage_id}/history
    Response: {history:[...], approvals:[...]}


################################################################################
SCREEN 4: BOQ MANAGEMENT (/work-programme/boq/{site_id})
################################################################################

PURPOSE: See all BOQ items across all stages. Expandable accordion.

UI: Each stage = collapsible section showing BOQ table + site total at top.
Actions: Add item per stage, Delete, Lock/Unlock

APIs: Same as Stage Detail Tab 3 — per stage.
  GET /api/work-programme/stages/{stage_id}/boq → {boq_items:[], total_value, total_items}
  POST /api/work-programme/stages/{stage_id}/boq → add item
  POST /api/work-programme/stages/{stage_id}/boq/import → bulk JSON
  POST /api/work-programme/stages/{stage_id}/boq/import-csv?csv_text=... → CSV text
  POST /api/work-programme/stages/{stage_id}/boq/copy-from → {source_stage_id:"uuid"}


################################################################################
SCREEN 5: MATERIAL PLANNING (/work-programme/materials/{site_id})
################################################################################

PURPOSE: View + manage Expected / Target / Achieved per stage-month.

UI:
  Selectors: Stage dropdown + Month number input
  Table: Item | Unit | BOQ Total | Expected | Target | Achieved | Var(Exp) | Var(Tgt)
  Auto-Calculate button: fills Expected = BOQ × (planned% / 100)
  Color coding: red if achieved > target, green if under

APIs:
  GET /api/work-programme/stages/{stage_id}/materials/{month_index}
    Response: {expected:[], targets:[], achieved:[], boq_items:[], month_index}
    Each expected: {id, boq_item_id, item_name, unit, expected_qty, expected_cost}
    Each target: {id, boq_item_id, item_name, unit, target_qty, target_cost, variance_from_expected_pct}
    Each achieved: {id, boq_item_id, item_name, unit, achieved_qty, achieved_cost, variance_from_expected, variance_from_target, variance_pct, reconciled}

  POST /api/work-programme/stages/{stage_id}/materials/{month_index}/expected
    Body: {items:[{boq_item_id, item_name, unit, qty, cost, notes}]}

  POST /api/work-programme/stages/{stage_id}/materials/{month_index}/target
    Body: {items:[{boq_item_id, item_name, unit, qty, cost}]}

  POST /api/work-programme/stages/{stage_id}/materials/{month_index}/auto-calculate
    No body. Auto-fills Expected from BOQ × planned%.
    Response: {message:"Auto-calculated 4 expected materials from BOQ × 30.0%", created:4}

  POST /api/work-programme/stages/{stage_id}/achieved/{month_index}
    Body: {items:[{boq_item_id, item_name, unit, achieved_qty, achieved_cost, source_type:"manual"}]}


################################################################################
SCREEN 6: RECONCILIATION (/work-programme/reconciliation/{site_id})
################################################################################

PURPOSE: Match achieved materials to inventory. Flag and resolve variances.

UI:
  Month filter
  KPI cards: Total Items | Reconciled | Unreconciled | % Done
  Table: Item | Achieved Qty | Variance% | Status (icon) | Reconcile button
  Reconcile dialog: textarea for reason

APIs:
  GET /api/work-programme/sites/{site_id}/reconciliation?month_label=2026-05
    Response: {total_items, reconciled, unreconciled, high_variance, percent_reconciled, unreconciled_items:[], high_variance_items:[]}

  POST /api/work-programme/achieved/{achieved_id}/reconcile
    Body: {reason:"Approved wastage", notes:""}


################################################################################
SCREEN 7: REPORTS (/work-programme/reports)
################################################################################

PURPOSE: 15 reports across 5 categories with filters + data tables + charts.

UI: Report catalog → click → filter + view data. Same pattern as existing ERP reports.

API: GET /api/wp-reports/catalog
Response: {sections:[
  {id:"progress", name:"Progress Reports", reports:[
    {id:"site-progress", name:"Site Progress Dashboard", endpoint:"/site-progress"},
    {id:"stage-progress", name:"Stage Progress Detail", endpoint:"/stage-progress"},
    {id:"delay-analysis", name:"Delay Analysis", endpoint:"/delay-analysis"},
  ]},
  {id:"materials", name:"Material Reports", reports:[
    {id:"boq-vs-actual", name:"BOQ vs Actual Variance", endpoint:"/boq-vs-actual"},
    {id:"monthly-material-usage", name:"Monthly Material Usage", endpoint:"/monthly-material-usage"},
    {id:"material-efficiency", name:"Material Efficiency (Yield)", endpoint:"/material-efficiency"},
  ]},
  {id:"financial", name:"Financial Reports", reports:[
    {id:"earned-value", name:"Earned Value Management (EVM)", endpoint:"/earned-value"},
    {id:"site-margin-impact", name:"Site Margin Impact", endpoint:"/site-margin-impact"},
    {id:"cashflow-forecast", name:"Cashflow Forecast", endpoint:"/cashflow-forecast"},
  ]},
  {id:"inventory", name:"Inventory Reports", reports:[
    {id:"inventory-reconciliation", name:"Inventory Reconciliation", endpoint:"/inventory-reconciliation"},
    {id:"stock-vs-plan", name:"Stock vs Plan Requirements", endpoint:"/stock-vs-plan"},
    {id:"supplier-performance", name:"Supplier Performance", endpoint:"/supplier-performance"},
  ]},
  {id:"executive", name:"Executive Reports", reports:[
    {id:"kpi-dashboard", name:"KPI Dashboard", endpoint:"/kpi-dashboard"},
    {id:"multi-site-portfolio", name:"Multi-Site Portfolio", endpoint:"/multi-site-portfolio"},
    {id:"stage-burn-rate", name:"Stage Burn Rate", endpoint:"/stage-burn-rate"},
  ]},
]}

To fetch a report: GET /api/wp-reports{endpoint}?site_id=X
Most reports require site_id. Some (multi-site-portfolio, supplier-performance) don't.

KEY REPORT: Earned Value Management
  GET /api/wp-reports/earned-value?site_id=X
  Response: {
    report_name, bac (total budget),
    data: [{month_index, month_label, pv, ev, ac, cum_pv, cum_ev, cum_ac, spi, cpi, sv, cv, eac}],
    current: {spi, cpi, cum_ev, eac} (latest month)
  }
  SPI > 1 = ahead of schedule, CPI > 1 = under budget
  Show S-curve chart: PV vs EV vs AC over months


################################################################################
SCREEN 8: APPROVALS (/work-programme/approvals)
################################################################################

PURPOSE: Approve/reject BOQ changes, target overrides, variance overrides.

UI:
  List of pending approvals
  Each: entity_type, reason, old_value vs new_value, requested_at
  Approve / Reject buttons with remarks textarea

APIs:
  GET /api/work-programme/approvals?status=pending
    Response: {approvals:[{id, entity_type, entity_id, stage_id, site_id, requested_by, requested_at, status, old_value, new_value, reason}], total}

  POST /api/work-programme/approvals/{approval_id}/decide
    Body: {status:"approved", remarks:"Approved by PM"}
    or: {status:"rejected", remarks:"Budget exceeded"}


################################################################################
SCREEN 9: TEMPLATES (/work-programme/templates)
################################################################################

PURPOSE: Save a site's work programme as reusable template. Apply to new sites.

UI:
  List of saved templates (name, stage count, date)
  "Save as Template" button → select source site + enter name
  "Apply to Site" button → select target site (must have no existing stages)

APIs:
  GET /api/work-programme/templates
    Response: {templates:[{id, name, description, stage_count, source_site_id, created_at}]}

  POST /api/work-programme/templates?site_id=X
    Body: {name:"Standard 18-Month Plan", description:""}
    Snapshots stages + BOQ + prerequisites + month plans from source site

  POST /api/work-programme/sites/{site_id}/apply-template/{template_id}
    Creates all stages + BOQ + prereqs + plans in target site
    Response: {message, stages_created, boq_created}


################################################################################
SCREEN 10: SETTINGS (configurable thresholds)
################################################################################

PURPOSE: Configure alert thresholds.

APIs:
  GET /api/work-programme/settings
    Response: {settings:{
      material_overuse_threshold_pct: 5,
      stage_delay_threshold_pct: 20,
      cpi_spi_threshold: 0.9,
      reconciliation_alert_threshold: 5,
      auto_cascade_enabled: true,
      auto_progress_enabled: true
    }}

  PUT /api/work-programme/settings
    Body: any subset of above fields


################################################################################
COMPLETE WORKFLOW (Step by Step)
################################################################################

1. SELECT SITE (from existing ERP sites)
2. CREATE STAGES: Add stages with names and month ranges
3. SET PREREQUISITES: Per stage — documents, approvals, or dependent stages
4. FILL MONTHLY GRID: Allocate % per month (must sum to 100 per stage)
5. ADD BOQ ITEMS: Per stage — item, quantity, rate, category
6. LOCK BOQ BASELINE: Locks items — future edits need approval
7. AUTO-CALCULATE EXPECTED: Per month = BOQ × planned%
8. SET TARGETS: Management efficiency goals (usually < expected)
9. RECORD ACHIEVED: Actual consumption (manual or from inventory sync)
10. RECONCILE VARIANCES: Compare achieved vs expected, add reasons
11. RUN ALERTS: Generate 8 alert types (stockout, delay, CPI breach, etc.)
12. CASCADE CHECK: Flag downstream stages when upstream is delayed
13. AUTO-PROGRESS: Sync actual% from achieved/expected ratio
14. VIEW REPORTS: 15 reports including EVM (SPI, CPI, S-curves)
15. SAVE TEMPLATE: Reuse plan across sites
16. APPROVE CHANGES: Review and approve/reject BOQ modifications

################################################################################
RESPONSE KEY MAPPING (critical for app development)
################################################################################

GET /api/work-programme/sites/{id}/stages     → response.stages[]
GET /api/work-programme/stages/{id}           → response.stage{} + prerequisites[] + boq_items[] + month_plans[]
GET /api/work-programme/stages/{id}/boq       → response.boq_items[] + total_value
GET /api/work-programme/sites/{id}/monthly-grid → response.stages[] (with cells{}) + total_months + month_labels{}
GET /api/work-programme/stages/{id}/materials/{mi} → response.expected[] + targets[] + achieved[] + boq_items[]
GET /api/work-programme/sites/{id}/reconciliation → response.unreconciled_items[] + high_variance_items[]
GET /api/work-programme/approvals             → response.approvals[]
GET /api/work-programme/templates             → response.templates[]
GET /api/work-programme/sites/{id}/alerts     → response.alerts[] + unread
GET /api/work-programme/settings              → response.settings{}
GET /api/wp-reports/catalog                   → response.sections[]
GET /api/wp-reports/*                         → response varies per report (see samples)

################################################################################
ENUM VALUES
################################################################################

stage.status: not_started | in_progress | completed | blocked
prerequisite.type: document | approval | stage_completion | custom
month_plan.status: upcoming | active | completed | delayed
achieved.source_type: manual | auto_from_inventory | auto_from_bill | auto_from_grn
approval.entity_type: stage_plan | boq_change | target_change | variance_override | month_close
approval.status: pending | approved | rejected
alert.alert_type: material_overuse | stockout_risk | stage_delay | cascading_delay | cpi_spi_breach | late_delivery | approval_needed | reconciliation_due
alert.severity: critical | high | medium | low
boq.category: structural | electrical | plumbing | finishing | general

################################################################################
IMPORTANT NOTES FOR APP DEVELOPER
################################################################################

1. ALL wp_* endpoints require auth header (Authorization: Bearer <token>)
2. site_id comes from existing ERP sites (GET /api/sites → sites[])
3. item_id can link to existing ERP items (GET /api/items → items[])
4. Monthly grid cells use month_index (1,2,3...) and month_label ("2026-03")
5. BOQ lock prevents direct edits — use request-change endpoint instead
6. Auto-calculate creates expected = BOQ qty × (planned% / 100) for that month
7. Variance = expected - achieved (positive = under-use, negative = over-use)
8. EVM: SPI=EV/PV (>1=ahead), CPI=EV/AC (>1=under budget)
9. Cascade check auto-blocks downstream stages when upstream is delayed
10. Templates snapshot entire site plan (stages+BOQ+prereqs+grid) for reuse
