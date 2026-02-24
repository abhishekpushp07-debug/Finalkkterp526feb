# WORK PROGRAMME MODULE — COMPLETE READ-ONLY REFERENCE
# For App Agent / External Developer
# Date: 2026-02-22
# Status: TIER-1 FROZEN — Backend files LOCKED, CI-guarded

################################################################################
ABSOLUTE RULES FOR APP AGENT
################################################################################

1. YOU CAN ONLY USE GET ENDPOINTS (read-only)
2. YOU CANNOT MODIFY ANY BACKEND FILE — work_programme.py and
   work_programme_reports.py are TIER-1 FROZEN in freeze_policy.yml
3. YOU CANNOT CALL POST/PUT/PATCH/DELETE endpoints on WP routes
   unless the ERP owner explicitly unfreezes them
4. YOU CANNOT MODIFY server.py, deps.py, auth.py, or any existing router
5. YOU CANNOT CREATE NEW COLLECTIONS or modify existing wp_* collections
6. YOU CANNOT MODIFY freeze_policy.yml or any CI gate script
7. ALL YOUR CHANGES MUST PASS: python tools/canonical_integrity_gate.py
   Current baseline: 44/44 checks must pass
8. If you need WP data, USE ONLY the GET endpoints listed below
9. If you need to display WP data in UI, create NEW frontend pages (WP_ prefix)
   and add them to Tier-2 in freeze_policy.yml

VIOLATION = IMMEDIATE REVERT. No exceptions.

################################################################################
SECTION 1: ARCHITECTURE OVERVIEW
################################################################################

The Work Programme (WP) plans construction work across STAGES and MONTHS.

KEY CONCEPTS:
- A COMPANY has multiple SITES (construction projects)
- Each SITE has multiple STAGES (Foundation, Plinth, Brickwork, Electric, Plumbing...)
- Each STAGE has month-wise PLANNED % (must sum to 100%)
- Each STAGE has month-wise ACHIEVED % (actual progress recorded)
- Each STAGE has unlimited MATERIALS with 6 columns:
    Planned Qty/Amt, Target Qty/Amt, Executed Qty/Amt + Variance
- INVENTORY from ERP is matched READ-ONLY to show short/excess
- Overlapping stages fully supported (multiple stages active in same month)
- NO BOQ concept — materials are planned directly per stage

DATABASE COLLECTIONS (all prefixed wp_):
  wp_site_config          — Project duration config per site
  wp_stage                — Stage definitions (Foundation, Plinth, etc.)
  wp_stage_plan_monthly   — Monthly planned % per stage
  wp_stage_achieved_monthly — Monthly achieved % per stage
  wp_stage_material_plan  — Material planning (planned/target qty/amt)
  wp_stage_material_exec  — Material execution tracking
  wp_templates            — Saved plan templates
  wp_approvals            — Approval workflow records
  wp_alerts               — System-generated alerts

ERP COLLECTIONS READ BY WP (never written):
  sites, items, inventory_stock, stock_transactions, bills, challans, parties

################################################################################
SECTION 2: AUTHENTICATION
################################################################################

ALL WP endpoints require authentication via JWT token.

LOGIN:
  POST /api/auth/login
  Body: {"company_code": "5524", "phone": "7004186276"}
  Response: {"token": "JWT_TOKEN", "user": {...}, "company": {...}}

HEADER FOR ALL REQUESTS:
  Authorization: Bearer <token>

TEST CREDENTIALS:
  Company: Mkt
  Code: 5524
  Phone: 7004186276

################################################################################
SECTION 3: READ-ONLY GET ENDPOINTS (SAFE TO USE)
################################################################################

All endpoints below are GET requests. You can freely call these.
Base URL: Value of REACT_APP_BACKEND_URL environment variable

--- 3.1: SITE CONFIG ---

GET /api/work-programme/site-config?site_id=<uuid>
  Purpose: Get WP configuration for a site (total project months, start date)
  Response:
    {
      "config": {
        "company_id": "uuid",
        "site_id": "uuid",
        "total_months": 18,
        "start_date": "2026-03-01" | null,
        "created_by": "uuid",
        "updated_at": "ISO datetime"
      }
    }
  If no config exists: {"config": null, "message": "No WP config for this site yet"}

--- 3.2: STAGES ---

GET /api/work-programme/stages?site_id=<uuid>
  Purpose: List all stages for a site, sorted by sequence
  Response:
    {
      "stages": [
        {
          "id": "uuid",
          "company_id": "uuid",
          "site_id": "uuid",
          "stage_name": "Foundation",
          "seq_no": 1,
          "is_active": true,
          "is_default": false,       // only on system "Unstaged" stage
          "is_system": false,        // only on system "Unstaged" stage
          "is_deletable": true,      // false for system stage
          "color": "#3b82f6",
          "created_by": "uuid",
          "created_at": "ISO datetime",
          "updated_at": "ISO datetime"
        }
      ],
      "total": 5
    }

GET /api/work-programme/stages/<stage_id>
  Purpose: Get single stage detail
  Response: {"stage": {<same fields as above>}}

GET /api/work-programme/sites/<site_id>/stages
  Purpose: Path-based alias for above (same response)

--- 3.3: STAGE DROPDOWN (for forms) ---

GET /api/work-programme/site-stages-dropdown/<site_id>
  Purpose: Get active stages for dropdown in bill/challan/transfer forms
  Note: Also creates "Unstaged" default stage if missing (idempotent)
  Response:
    {
      "stages": [
        {"id": "uuid", "stage_name": "Unstaged", "seq_no": 0, "is_default": true, "is_system": true, "is_deletable": false},
        {"id": "uuid", "stage_name": "Foundation", "seq_no": 1, "is_default": false}
      ],
      "total": 6
    }

--- 3.4: CHECK STAGE MATERIAL ---

GET /api/work-programme/check-stage-material/<site_id>/<stage_id>/<item_id>
  Purpose: Check if an item exists in a stage's material plan
  Response: {"exists": true|false, "material": {<material object>} | null}

--- 3.5: PLANNED % GRID (month-wise per stage) ---

GET /api/work-programme/stages/<stage_id>/plan-monthly
  Purpose: Get monthly planned % breakdown for a single stage
  Response:
    {
      "cells": [
        {"id": "uuid", "company_id": "uuid", "site_id": "uuid", "stage_id": "uuid",
         "month_no": 1, "planned_pct": 25.0, "updated_at": "ISO datetime"},
        {"month_no": 2, "planned_pct": 25.0, ...},
        {"month_no": 3, "planned_pct": 50.0, ...}
      ],
      "total_planned_pct": 100.0,
      "valid": true    // true if sum = 100%
    }

--- 3.6: TIMELINE GRID (Full stage x month matrix) ---

GET /api/work-programme/sites/<site_id>/timeline-grid
  Purpose: THE CORE DATA — full stage x month grid with planned + achieved
  Response:
    {
      "site_id": "uuid",
      "total_months": 18,
      "stages": [
        {
          "stage_id": "uuid",
          "stage_name": "Foundation",
          "seq_no": 1,
          "color": "#3b82f6",
          "total_planned_pct": 100.0,
          "total_achieved_pct": 87.0,
          "valid": true,
          "cells": {
            "1": {"planned_pct": 25.0, "achieved_pct": 20.0},
            "2": {"planned_pct": 25.0, "achieved_pct": 22.0},
            "3": {"planned_pct": 50.0, "achieved_pct": 45.0},
            "4": {"planned_pct": 0, "achieved_pct": 0},
            ... up to total_months
          }
        },
        ... more stages
      ]
    }

--- 3.7: ACHIEVED % ---

GET /api/work-programme/stages/<stage_id>/achieved-monthly
  Purpose: Get monthly achieved % for a single stage
  Response:
    {
      "cells": [
        {"company_id": "uuid", "stage_id": "uuid", "month_no": 1,
         "achieved_pct": 20.0, "site_id": "uuid",
         "updated_at": "ISO datetime", "updated_by": "uuid"},
        ...
      ],
      "total_achieved": 87.0
    }

--- 3.8: SCHEDULE SUMMARY ---

GET /api/work-programme/sites/<site_id>/schedule-summary
  Purpose: Overview of all stages with status (completed/in_progress/not_started)
  Response:
    {
      "total_stages": 5,
      "completed": 0,
      "in_progress": 1,
      "delayed": 0,
      "not_started": 4,
      "overall_percent": 17.4,
      "stages": [
        {"id": "uuid", "name": "Foundation", "sequence": 1,
         "status": "in_progress", "percent": 87.0},
        {"id": "uuid", "name": "Plinth", "sequence": 2,
         "status": "not_started", "percent": 0},
        ...
      ]
    }

--- 3.9: PROGRESS SNAPSHOT (Key KPI) ---

GET /api/work-programme/sites/<site_id>/progress-snapshot?as_of_month=3
  Purpose: Planned vs Achieved comparison per stage at a point in time
  Parameters:
    as_of_month (optional): Compare up to this month. Default = total_months
  Response:
    {
      "as_of_month": 3,
      "stages": [
        {
          "stage_id": "uuid",
          "stage_name": "Foundation",
          "seq_no": 1,
          "planned_till_pct": 100.0,
          "achieved_till_pct": 87.0,
          "gap_pct": -13.0,
          "status": "Delayed"
        },
        ...
      ],
      "overall_planned_pct": 26.0,
      "overall_achieved_pct": 17.4,
      "overall_gap_pct": -8.6
    }

--- 3.10: STAGE MATERIALS ---

GET /api/work-programme/stages/<stage_id>/materials
  Purpose: List all materials for a stage with 6-column data + variance
  Response:
    {
      "materials": [
        {
          "id": "uuid",
          "company_id": "uuid",
          "site_id": "uuid",
          "stage_id": "uuid",
          "item_id": "uuid" | null,
          "item_name": "Cement OPC 43",
          "uom": "MT",
          "planned_qty": 500.0,
          "planned_amt": 4250000.0,
          "target_qty": 480.0,
          "target_amt": 4080000.0,
          "executed_qty": 0,
          "executed_amt": 0,
          "variance_qty": -480.0,
          "variance_amt": -4080000.0,
          "qty_status": "Short",       // Short | Excess | OK
          "amt_status": "Underbudget",  // Overbudget | Underbudget | OK
          "notes": "",
          "created_by": "uuid",
          "created_at": "ISO datetime",
          "updated_at": "ISO datetime"
        },
        ...
      ],
      "total": 4
    }

--- 3.11: INVENTORY MATCH ---

GET /api/work-programme/sites/<site_id>/inventory-match
  Purpose: Compare WP material targets vs ERP inventory stock
  Response:
    {
      "items": [
        {
          "item_id": "uuid" | null,
          "item_name": "Sand",
          "uom": "MT",
          "current_stock": 0,
          "target_qty": 950.0,
          "short_excess_qty": -950.0,
          "status": "SHORT",    // SHORT | OK
          "mapped": true,       // true if item_id linked to ERP item master
          "risk": "HIGH"        // HIGH | MEDIUM | LOW
        },
        ...
      ],
      "total": 4,
      "short_count": 3,
      "unmapped_count": 0
    }

--- 3.12: TEMPLATES ---

GET /api/work-programme/templates
  Purpose: List saved WP plan templates
  Response:
    {
      "templates": [
        {
          "id": "uuid",
          "company_id": "uuid",
          "name": "Standard Building Plan",
          "description": "",
          "source_site_id": "uuid",
          "total_months": 18,
          "stage_count": 5,
          "created_by": "uuid",
          "created_at": "ISO datetime"
        },
        ...
      ]
    }

--- 3.13: APPROVALS ---

GET /api/work-programme/approvals?status=pending
  Purpose: List approval requests
  Parameters: status = pending | approved | rejected
  Response: {"approvals": [...], "total": 0}

--- 3.14: ALERTS ---

GET /api/work-programme/sites/<site_id>/alerts
  Purpose: Get system-generated alerts for a site
  Response:
    {
      "alerts": [
        {
          "id": "uuid",
          "company_id": "uuid",
          "site_id": "uuid",
          "alert_type": "stage_delay" | "stockout_risk",
          "severity": "high" | "medium" | "low",
          "message": "Stage 'Foundation' behind: 87% vs 100% planned",
          "is_read": false,
          "created_at": "ISO datetime"
        },
        ...
      ],
      "unread": 3
    }

--- 3.15: HELPER — SITE ACHIEVED SUGGESTION ---

GET /api/work-programme/helpers/site-achieved-suggestion
  Parameters: site_id (required), item_id (required), stage_id (optional),
              month_from (optional, format: "2026-01"), month_to (optional)
  Purpose: Suggest achieved qty from inventory movements for auto-fill
  Response:
    {
      "item_id": "uuid",
      "site_id": "uuid",
      "stage_id": "uuid" | null,
      "suggested_qty": 150.5,
      "suggested_amt": 1275000.0,
      "qty_source": "site_stage_movements" | "site_movements"
    }

--- 3.16: HELPER — LATEST PURCHASE RATE ---

GET /api/work-programme/helpers/latest-rate?item_id=<uuid>&site_id=<uuid>
  Purpose: Get latest purchase rate for an item
  Priority: site_latest > company_latest > master_default
  Response:
    {
      "item_id": "uuid",
      "rate": 8500.0,
      "rate_source": "site_latest" | "company_latest" | "master_default" | "none",
      "source_detail": "Site: Site 5524, Date: 2026-01-15",
      "found": true
    }

################################################################################
SECTION 4: WP REPORTS (10 Reports — ALL READ-ONLY GET)
################################################################################

All reports require: ?site_id=<uuid>

--- 4.1: REPORT CATALOG ---

GET /api/wp-reports/catalog
  Purpose: Get the full list of available WP reports
  Response:
    {
      "sections": [
        {
          "id": "stock",
          "name": "Stock vs Work Programme",
          "reports": [
            {"id": "S1", "name": "Stock vs Planned Requirement", "endpoint": "/S1-stock-vs-planned"},
            {"id": "S2", "name": "Next 30/60/90 Day Need vs Stock", "endpoint": "/S2-upcoming-need"},
            {"id": "S3", "name": "Stage-wise Material Availability Risk", "endpoint": "/S3-availability-risk"},
            {"id": "S4", "name": "Stock Movement vs Plan Variance (Monthly)", "endpoint": "/S4-movement-variance"},
            {"id": "S5", "name": "Excess/Dead Stock vs Plan", "endpoint": "/S5-excess-stock"}
          ]
        },
        {
          "id": "timely",
          "name": "Timely Execution",
          "reports": [
            {"id": "T1", "name": "Planned% vs Achieved% (Stage-Month)", "endpoint": "/T1-planned-vs-achieved"},
            {"id": "T2", "name": "Slippage & Critical Stages", "endpoint": "/T2-slippage"}
          ]
        },
        {
          "id": "consumption",
          "name": "Material Consumption",
          "reports": [
            {"id": "M1", "name": "Stage-wise Target vs Executed", "endpoint": "/M1-target-vs-executed"},
            {"id": "M2", "name": "Material-wise Consumption by Stage (Pivot)", "endpoint": "/M2-material-by-stage"},
            {"id": "M3", "name": "Monthly Consumption Trend vs Target", "endpoint": "/M3-monthly-trend"}
          ]
        },
        {
          "id": "stage_inventory",
          "name": "Stage-wise Inventory",
          "reports": [
            {"id": "R1", "name": "Stage-wise Stock Summary", "endpoint": "/R1-stage-stock-summary"},
            {"id": "R2", "name": "Stage-wise Material Inflow", "endpoint": "/R2-stage-material-inflow"},
            {"id": "R3", "name": "Stage-wise Consumption vs WP Target", "endpoint": "/R3-stage-consumption-vs-target"}
          ]
        }
      ]
    }

--- 4.2: STOCK REPORTS ---

GET /api/wp-reports/S1-stock-vs-planned?site_id=<uuid>
  Report: Stock vs Planned Requirement
  Response row fields:
    item_name, uom, current_stock, planned_requirement, target_requirement,
    executed_so_far, remaining_need, short_excess, days_cover, status (Short|Excess|OK)

GET /api/wp-reports/S2-upcoming-need?site_id=<uuid>&window_months=3
  Report: Next 30/60/90 Day Need vs Stock
  Extra param: window_months (default 3, controls 30/60/90 day window)
  Response row fields:
    item_name, uom, need_next_window, current_stock, net_short, action (Procure|OK)

GET /api/wp-reports/S3-availability-risk?site_id=<uuid>
  Report: Stage-wise Material Availability Risk
  Response row fields:
    stage_name, stage_id, total_materials, critical_count,
    top_short: [{item, need, stock, gap}], risk (HIGH|MEDIUM|LOW)

GET /api/wp-reports/S4-movement-variance?site_id=<uuid>
  Report: Stock Movement vs Plan Variance (Monthly)
  Response row fields:
    month, planned_consumption, actual_consumption, variance

GET /api/wp-reports/S5-excess-stock?site_id=<uuid>
  Report: Excess/Dead Stock vs Plan
  Response row fields:
    item_name, current_stock, future_need, excess_qty, blocked_value, recommendation

--- 4.3: TIMELY EXECUTION REPORTS ---

GET /api/wp-reports/T1-planned-vs-achieved?site_id=<uuid>&as_of_month=3
  Report: Planned% vs Achieved% (Stage-Month)
  Extra param: as_of_month (optional)
  Response row fields:
    stage_name, seq_no, planned_till_pct, achieved_till_pct, gap_pct,
    status (On Track|Delayed)

GET /api/wp-reports/T2-slippage?site_id=<uuid>
  Report: Slippage & Critical Stages (only shows delayed stages)
  Response row fields:
    stage_name, slip_pct, next_month_target, risk (CRITICAL|HIGH|MEDIUM)

--- 4.4: MATERIAL CONSUMPTION REPORTS ---

GET /api/wp-reports/M1-target-vs-executed?site_id=<uuid>&stage_id=<uuid>
  Report: Stage-wise material Target vs Executed
  Extra param: stage_id (optional, filter to one stage)
  Response row fields:
    stage_name, item_name, uom, target_qty, target_amt,
    executed_qty, executed_amt, variance_qty, variance_amt,
    qty_status (Short|Excess|OK), amt_status (Overbudget|Underbudget|OK)

GET /api/wp-reports/M2-material-by-stage?site_id=<uuid>&item_name=<string>
  Report: Material-wise Consumption by Stage (Pivot table)
  Extra param: item_name (optional, filter to one material)
  Response row fields:
    item_name, stages: {stage_name: consumed_qty}, total_qty, total_amt

GET /api/wp-reports/M3-monthly-trend?site_id=<uuid>
  Report: Monthly Consumption Trend vs Target
  Response row fields:
    month, target_consumption, executed_consumption, variance

--- 4.5: STAGE-WISE INVENTORY REPORTS ---

GET /api/wp-reports/R1-stage-stock-summary?site_id=<uuid>
  Report: Stage-wise Stock Summary
  Response row fields:
    stage_name, stage_id, item_name, unit, received_qty, issued_qty,
    available_qty, value, rate

GET /api/wp-reports/R2-stage-material-inflow?site_id=<uuid>&stage_id=<uuid>&date_from=&date_to=
  Report: Stage-wise Material Inflow (bills/challans grouped by stage)
  Extra params: stage_id, date_from, date_to (all optional)
  Response row fields:
    stage_name, stage_id, bill_no, bill_date, party_name, item_name,
    quantity, rate, amount

GET /api/wp-reports/R3-stage-consumption-vs-target?site_id=<uuid>
  Report: Stage-wise Consumption vs WP Target
  Response row fields:
    stage_name, item_name, uom, site_rate, target_qty, target_amt,
    achieved_qty, achieved_amt, variance_qty, variance_amt,
    qty_status, amt_status

################################################################################
SECTION 5: WRITE ENDPOINTS (FORBIDDEN FOR APP AGENT)
################################################################################

THE FOLLOWING ENDPOINTS ARE WRITE OPERATIONS.
YOU MUST NOT CALL THESE. THEY ARE LISTED ONLY FOR DOCUMENTATION.

--- SITE CONFIG (WRITE) ---
PUT  /api/work-programme/site-config                           — Save site config

--- STAGES (WRITE) ---
POST   /api/work-programme/stages?site_id=<uuid>              — Create stage
PATCH  /api/work-programme/stages/<stage_id>                   — Update stage
DELETE /api/work-programme/stages/<stage_id>                   — Delete stage + related data

--- PLANNED % (WRITE) ---
PUT  /api/work-programme/stages/<stage_id>/plan-monthly        — Save planned %

--- ACHIEVED % (WRITE) ---
PUT  /api/work-programme/stages/<stage_id>/achieved-monthly    — Save achieved %

--- MATERIALS (WRITE) ---
POST   /api/work-programme/stages/<stage_id>/materials         — Add material to stage
PATCH  /api/work-programme/stages/<stage_id>/materials/<id>    — Update material
DELETE /api/work-programme/stages/<stage_id>/materials/<id>    — Delete material
POST   /api/work-programme/stage-materials/quick-add           — Quick-add from transaction

--- EXECUTED (WRITE) ---
POST /api/work-programme/materials/recalc-executed?site_id=    — Recalc from inventory
POST /api/work-programme/materials/manual-executed             — Manual entry

--- TEMPLATES (WRITE) ---
POST /api/work-programme/templates?site_id=<uuid>              — Save as template
POST /api/work-programme/sites/<site_id>/apply-template/<id>   — Apply template

--- ACTIONS (WRITE) ---
POST /api/work-programme/sites/<site_id>/auto-progress         — Auto-update progress
POST /api/work-programme/sites/<site_id>/cascade-check         — Check cascading delays
POST /api/work-programme/sites/<site_id>/run-alerts            — Generate alerts

################################################################################
SECTION 6: DATA MODELS (MongoDB Collection Schemas)
################################################################################

--- 6.1: wp_site_config ---
{
  company_id: string (uuid),
  site_id: string (uuid),
  total_months: integer (default 18),
  start_date: string (ISO date) | null,
  created_by: string (uuid),
  updated_at: string (ISO datetime)
}

--- 6.2: wp_stage ---
{
  id: string (uuid),
  company_id: string (uuid),
  site_id: string (uuid),
  stage_name: string ("Foundation", "Plinth", etc.),
  seq_no: integer (execution order: 0, 1, 2, 3...),
  is_active: boolean (default true),
  is_default: boolean (only for "Unstaged"),
  is_system: boolean (only for "Unstaged"),
  is_deletable: boolean (false for system stage),
  color: string (hex color, e.g., "#3b82f6"),
  created_by: string (uuid),
  created_at: string (ISO datetime),
  updated_at: string (ISO datetime)
}

--- 6.3: wp_stage_plan_monthly ---
{
  id: string (uuid),
  company_id: string (uuid),
  site_id: string (uuid),
  stage_id: string (uuid),
  month_no: integer (1, 2, 3... = project month number),
  planned_pct: float (0-100, what % of this stage for this month),
  updated_at: string (ISO datetime)
}
CONSTRAINT: SUM(planned_pct) per stage MUST = 100 (validated server-side, tolerance 0.5)

--- 6.4: wp_stage_achieved_monthly ---
{
  company_id: string (uuid),
  site_id: string (uuid),
  stage_id: string (uuid),
  month_no: integer,
  achieved_pct: float (0-100, actual progress achieved),
  updated_by: string (uuid),
  updated_at: string (ISO datetime)
}

--- 6.5: wp_stage_material_plan ---
{
  id: string (uuid),
  company_id: string (uuid),
  site_id: string (uuid),
  stage_id: string (uuid),
  item_id: string (uuid) | null (links to ERP items collection),
  item_name: string,
  uom: string ("MT", "nos", "sqm", "bag", etc.),
  planned_qty: float,
  planned_amt: float,
  target_qty: float,
  target_amt: float,
  notes: string,
  created_by: string (uuid),
  created_at: string (ISO datetime),
  updated_at: string (ISO datetime)
}

--- 6.6: wp_stage_material_exec ---
{
  company_id: string (uuid),
  site_id: string (uuid),
  stage_id: string (uuid),
  item_id: string (uuid/item_name key),
  item_name: string,
  uom: string,
  executed_qty: float,
  executed_amt: float,
  source: string ("auto" | "manual"),
  as_of_date: string (ISO datetime),
  updated_at: string (ISO datetime)
}

--- 6.7: wp_templates ---
{
  id: string (uuid),
  company_id: string (uuid),
  name: string,
  description: string,
  source_site_id: string (uuid),
  total_months: integer,
  stage_count: integer,
  data: [
    {
      stage: {stage object},
      plans: [{plan_monthly objects}],
      materials: [{material_plan objects}]
    }
  ],
  created_by: string (uuid),
  created_at: string (ISO datetime)
}

--- 6.8: wp_approvals ---
{
  company_id: string (uuid),
  status: string ("pending" | "approved" | "rejected"),
  ... other fields
}

--- 6.9: wp_alerts ---
{
  id: string (uuid),
  company_id: string (uuid),
  site_id: string (uuid),
  alert_type: string ("stage_delay" | "stockout_risk"),
  severity: string ("high" | "medium" | "low"),
  message: string,
  is_read: boolean,
  created_at: string (ISO datetime)
}

################################################################################
SECTION 7: BUSINESS LOGIC & FORMULAS
################################################################################

--- 7.1: PLANNED % VALIDATION ---
Each stage's monthly planned % MUST sum to exactly 100%
Server rejects save if: abs(sum - 100) > 0.5
Example valid plan:
  Month 1: 25%, Month 2: 25%, Month 3: 50% = 100% OK
Example invalid:
  Month 1: 25%, Month 2: 25% = 50% REJECTED

--- 7.2: PROGRESS CALCULATION ---
planned_till_pct(stage, month M) = SUM(planned_pct for months 1..M)
achieved_till_pct(stage, month M) = SUM(achieved_pct for months 1..M)
gap_pct = achieved_till_pct - planned_till_pct
status = "On Track" if gap >= 0, "Delayed" if gap < 0

--- 7.3: MATERIAL VARIANCE ---
variance_qty = executed_qty - target_qty
variance_amt = executed_amt - target_amt
qty_status = "Excess" if variance_qty > 0, "Short" if < 0, "OK" if = 0
amt_status = "Overbudget" if variance_amt > 0, "Underbudget" if < 0, "OK" if = 0

--- 7.4: INVENTORY MATCH ---
short_excess = current_stock - target_qty
status = "SHORT" if short_excess < 0, "OK" if >= 0
risk = "HIGH" if short_excess < -20% of target, "MEDIUM" if short, "LOW" if OK

--- 7.5: SCHEDULE SUMMARY STATUS ---
stage status:
  "completed" if total achieved >= 100%
  "in_progress" if total achieved > 0 but < 100%
  "not_started" if total achieved = 0

overall_percent = average of all stages' achieved percentages

--- 7.6: SLIPPAGE ---
slip_pct = achieved_till_pct - planned_till_pct (negative = behind schedule)
risk:
  "CRITICAL" if slip < -20%
  "HIGH" if slip < -10%
  "MEDIUM" if slip < 0%

--- 7.7: UPCOMING NEED (S2 report) ---
1. Determine current_month from latest achieved data
2. upcoming_months = range(current_month, current_month + window_months)
3. For each material: need = target_qty * SUM(planned_pct for upcoming months) / 100
4. net_short = current_stock - need
5. action = "Procure" if net_short < 0, "OK" otherwise

--- 7.8: DAYS COVER (S1 report) ---
remaining_need = target_requirement - executed_so_far
days_cover = (current_stock / remaining_need) * 30  (if remaining > 0, else 999)

--- 7.9: EXECUTED FROM INVENTORY (Auto-recalc) ---
Reads stock_transactions for the site (types: consumption, bill_receive, grn_receive)
Aggregates by item_name → total qty and amt
Matches against wp_stage_material_plan by item_id/item_name
Updates wp_stage_material_exec with aggregated values

--- 7.10: ALERT GENERATION ---
Stage delay alert: If planned > 10% and achieved < 80% of planned
Stock alert: If target_qty > 0 and current stock < 20% of target

################################################################################
SECTION 8: ERP ENDPOINTS USED BY WP (READ-ONLY)
################################################################################

These existing ERP endpoints provide data that WP reads:

GET /api/sites
  Purpose: List all sites for the company
  Response: {"sites": [{id, name, code, is_office, status, project_name}]}

GET /api/masters/smart/items?search=<query>&limit=30
  Purpose: Search items for material picker
  Response: {"items": [{id, name, unit, code, category}]}

GET /api/site-transfers/available-stock/<site_id>
  Purpose: Get current stock at a site
  Response: {"items": [{item_id, item_name, unit, available_quantity, avg_rate, value}]}

GET /api/site-transfers/latest-purchase-rate/<item_id>
  Purpose: Get latest purchase rate for an item
  Response: {"item_id", "latest_rate", "latest_purchase_date", "bill_no", "site_name", "found"}

################################################################################
SECTION 9: COMPLETE WORKFLOW (Step by Step)
################################################################################

1. Get sites: GET /api/sites → pick a site_id
2. Check if WP configured: GET /api/work-programme/site-config?site_id=X
3. Get stages: GET /api/work-programme/stages?site_id=X
4. Get full grid: GET /api/work-programme/sites/X/timeline-grid
5. Get progress KPI: GET /api/work-programme/sites/X/progress-snapshot?as_of_month=N
6. Get materials per stage: GET /api/work-programme/stages/Y/materials
7. Get inventory match: GET /api/work-programme/sites/X/inventory-match
8. Get alerts: GET /api/work-programme/sites/X/alerts
9. Get reports catalog: GET /api/wp-reports/catalog
10. Fetch any report: GET /api/wp-reports/S1-stock-vs-planned?site_id=X

################################################################################
SECTION 10: RESPONSE KEY MAPPING (Quick Reference)
################################################################################

GET /api/work-programme/site-config?site_id=X         → response.config
GET /api/work-programme/stages?site_id=X              → response.stages[]
GET /api/work-programme/stages/{id}                   → response.stage
GET /api/work-programme/stages/{id}/plan-monthly      → response.cells[] + .total_planned_pct
GET /api/work-programme/stages/{id}/achieved-monthly   → response.cells[] + .total_achieved
GET /api/work-programme/stages/{id}/materials         → response.materials[] + .total
GET /api/work-programme/sites/{id}/timeline-grid      → response.stages[] (with .cells{})
GET /api/work-programme/sites/{id}/progress-snapshot  → response.stages[] + .overall_*
GET /api/work-programme/sites/{id}/schedule-summary   → response.stages[] + .total_stages etc.
GET /api/work-programme/sites/{id}/inventory-match    → response.items[] + .short_count
GET /api/work-programme/sites/{id}/alerts             → response.alerts[] + .unread
GET /api/work-programme/templates                     → response.templates[]
GET /api/work-programme/approvals                     → response.approvals[] + .total
GET /api/wp-reports/catalog                           → response.sections[]
GET /api/wp-reports/*                                 → response.data[]

################################################################################
SECTION 11: ENUM VALUES (Quick Reference)
################################################################################

stage.is_active: true | false
schedule status: completed | in_progress | not_started
progress status: On Track | Delayed
material qty_status: Short | Excess | OK
material amt_status: Overbudget | Underbudget | OK
inventory status: SHORT | OK
inventory risk: HIGH | MEDIUM | LOW
slippage risk: CRITICAL | HIGH | MEDIUM
excess recommendation: "Transfer to another site" | "Monitor"
executed source: auto | manual
alert_type: stage_delay | stockout_risk
alert severity: high | medium | low
approval status: pending | approved | rejected
rate_source: site_latest | company_latest | master_default | none

################################################################################
SECTION 12: FREEZE & GUARD SYSTEM
################################################################################

The following files are TIER-1 FROZEN and will trigger CI failure if modified:
  - backend/routers/work_programme.py
  - backend/routers/work_programme_reports.py

Guard commands:
  cd /app/backend && python tools/canonical_integrity_gate.py
  Expected: 44/44 PASS, 0 FAIL

Any modification to these files will:
  1. Fail ci_frozen_guard (Tier-1 check)
  2. Fail sha256 checksum verification (CHECK 3)
  3. Fail the master canonical_integrity_gate
  4. Trigger IMMEDIATE REVERT

################################################################################
END OF WP READ-ONLY REFERENCE
################################################################################
