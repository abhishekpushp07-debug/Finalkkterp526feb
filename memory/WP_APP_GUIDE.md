# WORK PROGRAMME MODULE — COMPLETE APP DEVELOPMENT GUIDE (REBUILT)
# NO BOQ. Overlap allowed. Unlimited materials. Inventory matching.
# Served at: GET /api/docs/wp-guide
# Sample responses: GET /api/docs/wp-samples

===============================================================================
BASE URL: https://kkt-construction-erp--0j3lwram.preview.emergentagent.com
AUTH: POST /api/auth/login {"company_code":"3345","phone":"9876543210"}
HEADER: Authorization: Bearer <token>
===============================================================================

################################################################################
ARCHITECTURE — WHAT THIS MODULE IS
################################################################################

The Work Programme plans construction work across stages and months.
- A SITE has STAGES (Foundation, Plinth, Brickwork, Electric, Plumbing...)
- Each STAGE has month-wise planned % (overlaps between stages allowed)
- Each STAGE has unlimited MATERIALS with 6 columns: Planned/Target/Executed (Qty+Amt)
- Monthly ACHIEVED % is recorded → instant comparison with planned
- INVENTORY from ERP is matched READ-ONLY → short/excess flags

KEY RULES:
- NO BOQ concept anywhere
- Overlapping stages fully supported (Brickwork month 12-16 + Electric month 12-15)
- Each stage's monthly planned % MUST sum to exactly 100%
- Materials per stage: unlimited (25, 60, 200... any count)
- ERP inventory is READ-ONLY — WP never writes to ERP collections

COLLECTIONS: wp_site_config, wp_stage, wp_stage_plan_monthly, 
  wp_stage_achieved_monthly, wp_stage_material_plan, wp_stage_material_exec,
  wp_templates, wp_approvals, wp_alerts

################################################################################
SCREEN 1: SITE SETUP
################################################################################
Purpose: Choose site + set total project months

APIs:
  GET /api/work-programme/site-config?site_id=<uuid>
    Response: {config: {company_id, site_id, total_months, start_date}}
    If no config: {config: null, message: "No WP config for this site yet"}

  PUT /api/work-programme/site-config
    Body: {site_id: "<uuid>", total_months: 18, start_date: "2026-03-01"}
    Response: {message: "Site config saved", total_months: 18}

Sites come from ERP: GET /api/sites → {sites: [{id, name, ...}]}

################################################################################
SCREEN 2: STAGE LIST (Create/Edit/Delete stages)
################################################################################
Purpose: Define construction stages (Foundation, Plinth, Electric, etc.)

APIs:
  GET /api/work-programme/stages?site_id=<uuid>
    Response: {stages: [{id, stage_name, seq_no, is_active, color, created_at}], total: 5}

  POST /api/work-programme/stages?site_id=<uuid>
    Body: {stage_name: "Foundation", seq_no: 1, color: "#ef4444"}
    seq_no auto-increments if not provided
    Response: {message: "Stage created", stage: {...}}

  PATCH /api/work-programme/stages/<stage_id>
    Body: {stage_name: "Foundation Work", seq_no: 2, is_active: false, color: "#f59e0b"}
    Response: {message: "Stage updated"}

  DELETE /api/work-programme/stages/<stage_id>
    Deletes stage + all related plan/achieved/material data
    Response: {message: "Stage and related data deleted"}

################################################################################
SCREEN 3: TIMELINE GRID (Stage × Month planned %)
################################################################################
Purpose: THE CORE SCREEN. Enter planned % per stage per month. Overlaps allowed.

GET the full grid:
  GET /api/work-programme/sites/<site_id>/timeline-grid
  Response: {
    site_id, total_months: 18,
    stages: [{
      stage_id, stage_name, seq_no, color,
      total_planned_pct: 100.0,   ← must be 100
      total_achieved_pct: 87.0,
      valid: true,                ← true if total = 100%
      cells: {
        "1": {planned_pct: 25, achieved_pct: 20},
        "2": {planned_pct: 25, achieved_pct: 22},
        "3": {planned_pct: 50, achieved_pct: 45},
        "4": {planned_pct: 0, achieved_pct: 0},
        ... up to total_months
      }
    }]
  }

SAVE planned % for a single stage:
  PUT /api/work-programme/stages/<stage_id>/plan-monthly
  Body: {cells: [{month_no: 1, planned_pct: 25}, {month_no: 2, planned_pct: 25}, {month_no: 3, planned_pct: 50}]}
  VALIDATION: Sum of all cells MUST = 100. Server rejects if not.
  Response: {message: "Plan saved (3 months, total 100.0%)", total: 100.0}

OVERLAP EXAMPLE:
  Brickwork: month 12:20, 13:30, 14:25, 15:15, 16:10 = 100%
  Electric:  month 12:25, 13:25, 14:25, 15:25 = 100%
  Plumbing:  month 11:20, 12:30, 13:30, 14:20 = 100%
  ALL save successfully — no overlap restriction.

UI DESIGN:
  - Sticky left columns: seq# + stage name
  - Month columns: 1 to N (scrollable)
  - Each cell: number input (planned %)
  - Below each cell: small text showing achieved % (if any)
  - Right column: SUM (green if 100%, red if not)
  - Color coding: green = achieved >= planned, red = behind

################################################################################
SCREEN 4: MONTHLY ACHIEVED UPDATE
################################################################################
Purpose: Record actual progress per stage per month → instant KPI

SAVE achieved:
  PUT /api/work-programme/stages/<stage_id>/achieved-monthly
  Body: {cells: [{month_no: 1, achieved_pct: 20}, {month_no: 2, achieved_pct: 22}, {month_no: 3, achieved_pct: 45}]}
  Response: {message: "Achieved updated for 3 months"}

GET achieved:
  GET /api/work-programme/stages/<stage_id>/achieved-monthly
  Response: {cells: [{month_no, achieved_pct, updated_by, updated_at}], total_achieved: 87.0}

INSTANT PROGRESS SNAPSHOT (the key KPI screen):
  GET /api/work-programme/sites/<site_id>/progress-snapshot?as_of_month=3
  Response: {
    as_of_month: 3,
    stages: [{
      stage_name: "Foundation", seq_no: 1,
      planned_till_pct: 100.0,    ← sum of planned months 1-3
      achieved_till_pct: 87.0,    ← sum of achieved months 1-3
      gap_pct: -13.0,             ← achieved - planned
      status: "Delayed"           ← "On Track" if gap >= 0, "Delayed" if < 0
    }, ...],
    overall_planned_pct: 20.0,
    overall_achieved_pct: 17.4,
    overall_gap_pct: -2.6
  }

################################################################################
SCREEN 5: STAGE MATERIAL PLANNER
################################################################################
Purpose: Add unlimited materials per stage with 6 columns + variance

LIST materials for a stage:
  GET /api/work-programme/stages/<stage_id>/materials
  Response: {
    materials: [{
      id, item_name: "Cement OPC 43", uom: "MT",
      planned_qty: 500, planned_amt: 4250000,
      target_qty: 480, target_amt: 4080000,
      executed_qty: 0, executed_amt: 0,        ← from wp_stage_material_exec
      variance_qty: -480, variance_amt: -4080000,  ← executed - target
      qty_status: "Short",                      ← Short/Excess/OK
      amt_status: "Underbudget"                 ← Overbudget/Underbudget/OK
    }, ...],
    total: 4
  }

ADD material:
  POST /api/work-programme/stages/<stage_id>/materials
  Body: {
    item_name: "Cement OPC 43", item_id: "<uuid or null>", uom: "MT",
    planned_qty: 500, planned_amt: 4250000,
    target_qty: 480, target_amt: 4080000,
    notes: ""
  }
  Response: {message: "Material added", material: {...}}

UPDATE material:
  PATCH /api/work-programme/stages/<stage_id>/materials/<material_id>
  Body: {planned_qty: 600, target_qty: 580}

DELETE material:
  DELETE /api/work-programme/stages/<stage_id>/materials/<material_id>

AUTO-RECALC EXECUTED FROM INVENTORY:
  POST /api/work-programme/materials/recalc-executed?site_id=<uuid>
  Response: {message: "Recalculated executed for 4 materials from inventory", updated: 4}

MANUAL EXECUTED ENTRY (fallback):
  POST /api/work-programme/materials/manual-executed
  Body: {stage_id, item_id, item_name, uom, executed_qty: 100, executed_amt: 850000, as_of_date: "2026-05-15"}

################################################################################
SCREEN 6: INVENTORY MATCH
################################################################################
Purpose: Compare WP targets vs ERP inventory → short/excess flags

  GET /api/work-programme/sites/<site_id>/inventory-match
  Response: {
    items: [{
      item_name: "Cement OPC 43", uom: "MT",
      current_stock: 200.0,
      target_qty: 480.0,
      short_excess_qty: -280.0,
      status: "SHORT",
      risk: "HIGH"     ← HIGH if gap > 20% of target, MEDIUM if short, LOW if OK
    }, ...],
    total: 4,
    short_count: 3
  }

################################################################################
SCREEN 7: REPORTS HUB (10 reports)
################################################################################

  GET /api/wp-reports/catalog
  Response: {sections: [
    {id:"stock", name:"Stock vs Work Programme", reports:[
      {id:"S1", name:"Stock vs Planned Requirement", endpoint:"/S1-stock-vs-planned"},
      {id:"S2", name:"Next 30/60/90 Day Need vs Stock", endpoint:"/S2-upcoming-need"},
      {id:"S3", name:"Stage-wise Material Availability Risk", endpoint:"/S3-availability-risk"},
      {id:"S4", name:"Stock Movement vs Plan Variance (Monthly)", endpoint:"/S4-movement-variance"},
      {id:"S5", name:"Excess/Dead Stock vs Plan", endpoint:"/S5-excess-stock"},
    ]},
    {id:"timely", name:"Timely Execution", reports:[
      {id:"T1", name:"Planned% vs Achieved% (Stage-Month)", endpoint:"/T1-planned-vs-achieved"},
      {id:"T2", name:"Slippage & Critical Stages", endpoint:"/T2-slippage"},
    ]},
    {id:"consumption", name:"Material Consumption", reports:[
      {id:"M1", name:"Stage-wise Target vs Executed", endpoint:"/M1-target-vs-executed"},
      {id:"M2", name:"Material-wise Consumption by Stage (Pivot)", endpoint:"/M2-material-by-stage"},
      {id:"M3", name:"Monthly Consumption Trend vs Target", endpoint:"/M3-monthly-trend"},
    ]},
  ]}

To fetch a report: GET /api/wp-reports/{endpoint}?site_id=<uuid>
Most need site_id. Optional: as_of_month, stage_id, item_name, window_months

REPORT RESPONSE FORMATS:

S1: {data: [{item_name, current_stock, planned_requirement, target_requirement, executed_so_far, remaining_need, short_excess, days_cover, status}]}
S2: {data: [{item_name, need_next_window, current_stock, net_short, action}]}
S3: {data: [{stage_name, total_materials, critical_count, top_short:[{item,need,stock,gap}], risk}]}
S4: {data: [{month, planned_consumption, actual_consumption, variance}]}
S5: {data: [{item_name, current_stock, future_need, excess_qty, blocked_value, recommendation}]}
T1: {data: [{stage_name, planned_till_pct, achieved_till_pct, gap_pct, status}]}
T2: {data: [{stage_name, slip_pct, next_month_target, risk}]}
M1: {data: [{stage_name, item_name, target_qty, target_amt, executed_qty, executed_amt, variance_qty, variance_amt, qty_status, amt_status}]}
M2: {data: [{item_name, stages:{stage_name: qty}, total_qty, total_amt}]}
M3: {data: [{month, target_consumption, executed_consumption, variance}]}

################################################################################
SCREEN 8: TEMPLATES
################################################################################
  GET /api/work-programme/templates → {templates: [{id, name, stage_count, created_at}]}
  POST /api/work-programme/templates?site_id=<uuid>  Body: {name:"Standard Plan"}
  POST /api/work-programme/sites/<site_id>/apply-template/<template_id>

################################################################################
SCREEN 9: APPROVALS
################################################################################
  GET /api/work-programme/approvals?status=pending → {approvals: [...], total}

################################################################################
SCREEN 10: ALERTS
################################################################################
  GET /api/work-programme/sites/<site_id>/alerts → {alerts: [...], unread: 3}

################################################################################
COMPLETE WORKFLOW (Step by Step)
################################################################################
1. Select site from ERP → GET /api/sites
2. Set total months → PUT /api/work-programme/site-config
3. Create stages → POST /api/work-programme/stages?site_id=X
4. Fill monthly % grid → PUT /api/work-programme/stages/{id}/plan-monthly (sum=100!)
5. Add materials per stage → POST /api/work-programme/stages/{id}/materials (unlimited)
6. Record monthly achieved % → PUT /api/work-programme/stages/{id}/achieved-monthly
7. View progress → GET /api/work-programme/sites/{id}/progress-snapshot?as_of_month=N
8. Check inventory match → GET /api/work-programme/sites/{id}/inventory-match
9. Auto-recalc executed → POST /api/work-programme/materials/recalc-executed?site_id=X
10. View 10 reports → GET /api/wp-reports/{report}?site_id=X

################################################################################
RESPONSE KEY MAPPING
################################################################################
GET /api/work-programme/site-config?site_id=X      → response.config{}
GET /api/work-programme/stages?site_id=X           → response.stages[]
GET /api/work-programme/stages/{id}                → response.stage{}
GET /api/work-programme/stages/{id}/plan-monthly   → response.cells[] + total_planned_pct
GET /api/work-programme/stages/{id}/achieved-monthly → response.cells[] + total_achieved
GET /api/work-programme/stages/{id}/materials      → response.materials[] + total
GET /api/work-programme/sites/{id}/timeline-grid   → response.stages[] (with cells{})
GET /api/work-programme/sites/{id}/progress-snapshot → response.stages[] + overall_*
GET /api/work-programme/sites/{id}/inventory-match → response.items[] + short_count
GET /api/work-programme/templates                  → response.templates[]
GET /api/work-programme/approvals                  → response.approvals[]
GET /api/work-programme/sites/{id}/alerts          → response.alerts[] + unread
GET /api/wp-reports/catalog                        → response.sections[]
GET /api/wp-reports/*                              → response.data[]

################################################################################
FORMULAS
################################################################################
planned_till_pct(stage, month M) = SUM(planned_pct for months 1..M)
achieved_till_pct(stage, month M) = SUM(achieved_pct for months 1..M)
gap_pct = achieved_till_pct - planned_till_pct
status = "On Track" if gap >= 0, "Delayed" if gap < 0

variance_qty = executed_qty - target_qty
variance_amt = executed_amt - target_amt
qty_status = "Excess" if variance_qty > 0, "Short" if < 0, "OK" if = 0
amt_status = "Overbudget" if variance_amt > 0, "Underbudget" if < 0, "OK" if = 0

short_excess = current_stock - target_qty (for inventory match)

################################################################################
ENUM VALUES
################################################################################
stage.is_active: true | false
material qty_status: Short | Excess | OK
material amt_status: Overbudget | Underbudget | OK
inventory status: SHORT | OK
inventory risk: HIGH | MEDIUM | LOW
progress status: On Track | Delayed
slippage risk: CRITICAL | HIGH | MEDIUM
excess recommendation: "Transfer to another site" | "Monitor"
executed source: auto | manual

################################################################################
UPDATED: HELPER ENDPOINTS FOR ITEM PICKER + AUTO-FILL
################################################################################

ITEM SEARCH (for ItemPicker dropdown):
  GET /api/masters/smart/items?search=Cement&limit=30
  Response: {items: [{id, name, unit, code, category, ...}]}
  - Searchable, paginated, debounce 300ms

SITE ACHIEVED SUGGESTION (auto-fill achieved qty):
  GET /api/work-programme/helpers/site-achieved-suggestion?site_id=X&item_id=X&month_from=2026-01&month_to=2026-03
  Response: {item_id, site_id, suggested_qty, suggested_amt, qty_source: "site_movements"}

LATEST PURCHASE RATE (auto-fill rate):
  GET /api/work-programme/helpers/latest-rate?item_id=X&site_id=X
  Response: {item_id, rate, rate_source: "site_latest"|"company_latest"|"master_default", source_detail, found}
  Priority: site_latest > company_latest > master_default > manual

SITE STOCK FOR TRANSFERS:
  GET /api/site-transfers/available-stock/{site_id}
  Response: {items: [{item_id, item_name, unit, available_quantity, avg_rate, value}]}

TRANSFER LATEST RATE:
  GET /api/site-transfers/latest-purchase-rate/{item_id}
  Response: {item_id, latest_rate, latest_purchase_date, bill_no, site_name, found}

MATERIAL VALIDATION:
  POST /api/work-programme/stages/{id}/materials
  - item_id MUST exist in Item Master (validated server-side)
  - Invalid item_id → 400 "Item ID not found in Item Master. Select from dropdown."
  - UOM auto-derived from Item Master

KEY RULES:
  1. NO free-text items allowed — must select from ItemPicker dropdown
  2. item_id stored (not item_name) — for inventory matching
  3. UOM auto from Item Master
  4. Rate auto from latest purchase (site > company > default)
  5. Achieved qty auto from site movements
