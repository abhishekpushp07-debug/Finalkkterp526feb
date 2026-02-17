# Site Pe ERP — Product Requirements Document

## Original Problem Statement
Multi-company ERP named "Site Pe" for government contractors. Features include Bills, Challans, Payments, Inventory, Site-to-Site Transfers, Work Programme, and multi-company auth.

## Core Architecture
- **Backend**: FastAPI + Motor (async MongoDB)
- **Frontend**: React + Tailwind CSS + Shadcn UI
- **Database**: MongoDB with stage-tagged inventory

## What's Been Implemented

### Core ERP (Complete)
- Multi-company auth (company code + phone)
- Bills, Challans, Payments, Expenses, Govt Receipts
- Inventory tracking with stage tags
- P2 module, Roznamcha, Salary, Loans, Staff Advances
- Checking/Verification dashboard
- Comprehensive reports center

### Work Programme Module (Complete - Rebuilt V2)
- Stage-month overlap planning (no BOQ)
- Stage-wise material planning (Planned/Target/Executed)
- 10 specific reports, Inventory matching, Templates and alerts

### Site-to-Site Transfer (Complete - Rebuilt Feb 2026)
- Source stock-driven item picker (items from source site stock only)
- Unit auto-lock from source stock, quantity validation
- Company-wide rate auto-fetch from latest purchase bill
- Depreciation/Appreciation adjustment (type + %, editable final rate)
- Stock movements: source decreases, destination increases
- Accounting entries: income for source, cost for destination
- WP stage-material enforcement popup for destination site
- Full lifecycle: Create → Approve → Dispatch → Receive → Close (or Quick-Complete)

### Site Transfer KPI Dashboard (Complete - Feb 2026)
8 KPI reports with advanced filters (date range, source/dest site, item, status):
1. **Transfer Summary** — Total transfers, value, quantity, by status + monthly trend
2. **Site-wise Net Volume** — Each site's sent vs received with net value
3. **Item-wise Register** — Most transferred items by qty, value, frequency
4. **Income from Transfers** — Source site income breakdown
5. **Cost from Transfers** — Destination site cost breakdown
6. **Valuation Impact** — Depreciation/appreciation impact on values
7. **Transfer Ageing** — Pending/stuck transfers with 5 ageing buckets
8. **Stock Utilization** — % of source stock transferred out per site/item

### Branding (Complete)
- Rebranded to "Site Pe" with custom logo

## Key Bug Fixes (Feb 2026)
1. `site_stages_dropdown` had NO return statement — fixed
2. `transfer_accounting_summary` function body was split across two routes — fixed
3. `quick-complete` endpoint was missing accounting entries — fixed
4. Frontend transfer form used global item list instead of source stock — rebuilt
5. Transfer form had no depreciation/appreciation or auto-rate-fetch — added

## Test Credentials
- **Sharma Construction**: code=3345, phone=9876543210
- **Mkt**: code=5524, phone=9065899081

## Prioritized Backlog

### P0 (Next)
- Universal multi-select dropdowns with "Select All" across all site/party/supplier filters

### P1
- Full mobile optimization pass
- CI pipeline configuration

### P2
- CEO Dashboard ("Site Pe" analytics app)
- Saved Filters/Views across report pages
- Enhanced audit trail UI
- Session rotation security model
