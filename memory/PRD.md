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
- 10 specific reports
- Inventory matching (READ-ONLY from ERP)
- Templates and alerts

### Site-to-Site Transfer (Complete - Rebuilt Feb 2026)
- **Source stock-driven item picker**: Items from source site stock only
- **Unit auto-lock**: From source stock record
- **Company-wide rate auto-fetch**: Latest purchase bill across all sites
- **Depreciation/Appreciation**: Adjustment type + percentage + editable final rate
- **Stock movements**: Source site stock decreases, destination increases
- **Accounting entries**: Income for source site, Cost for destination site
- **WP stage-material enforcement**: Popup to add material to destination stage if missing
- **Full lifecycle**: Create → Approve → Dispatch → Receive → Close (or Quick-Complete)

### Branding (Complete)
- Rebranded to "Site Pe" with custom logo

## Key Bug Fixes (Feb 2026)
1. `site_stages_dropdown` had NO return statement — fixed
2. `transfer_accounting_summary` function body was split across two routes — fixed
3. `quick-complete` endpoint was missing accounting entries — fixed
4. Frontend transfer form used global item list instead of source stock — rebuilt entirely
5. Transfer form had no depreciation/appreciation fields — added
6. Transfer form had no auto-rate-fetch from company-wide bills — added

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
