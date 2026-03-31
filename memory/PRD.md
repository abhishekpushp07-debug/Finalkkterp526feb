# SitePe ERP — Product Requirements Document

## Original Problem Statement
Build a world-class construction ERP (SitePe) with comprehensive site, bill, challan, payment, expense, salary, inventory, loan, and reporting modules. The application has been through extensive hardening including 100% API test coverage, business logic verification, frontend testing, and a deep system audit.

## Architecture
- **Backend**: FastAPI (Python 3.11) + Motor (async MongoDB driver)
- **Frontend**: React 18 + Tailwind CSS + Shadcn/UI
- **Database**: MongoDB (local + Atlas for production)
- **Background Jobs**: APScheduler (Nightly CI, Daily Backups)
- **Frontend Server**: Custom Node.js static server with GZIP compression

## Core Modules
1. Authentication & Multi-tenant isolation
2. Projects & Sites management
3. Party management (Suppliers, Labour, Subcontractors)
4. Challans, Bills, Payments, Expenses
5. Government Receipts & Other Income
6. Salary Management (V2)
7. Inventory & Stock Management
8. Loans & Fixed Deposits
9. Bank Guarantees
10. Work Programme
11. Roznamcha (Daily Expense Wallet)
12. 60+ Reports (Simple, Comprehensive, Detailed)
13. CEO Dashboard & Multi-company management
14. Budget Management
15. CI/CD Pipeline Dashboard

## What's Been Implemented (Latest)

### Deep System Audit — Stages 1-3 (2026-03-31)
**Stage 1: Backend Core Architecture — Score: 91/100**
- Extracted 500+ lines of CRUD routes from server.py to routers/settings.py (42% reduction)
- Extracted update_stock business logic from deps.py to stock_service.py
- Added error boundaries to ServiceIsolation and Perf middleware
- Consolidated 3 startup events into 2 clean handlers

**Stage 2: Router Architecture — Score: 93/100**
- **CRITICAL FIX**: Fixed 217+ instances of .to_list(10000) silent data truncation across 21 files
- Verified permission enforcement, _id exclusion, audit logging, multi-tenant isolation

**Stage 3: Database Layer — Score: 92/100**
- Added 12 new compound indexes for production-critical collections
- Verified connection pool, multi-tenant isolation, ObjectId handling

### Previous Milestones
- 799/799 test pass rate (backend)
- 116/116 frontend tests passed
- Oracle.py business logic refactored (aggregation pipelines)
- Dashboard KPI bugs fixed
- 29 orphan API endpoints removed
- Nightly CI pipeline with React dashboard
- GZIP compression on frontend (72% payload reduction)
- Factory reset endpoint (local DB wiped successfully)
- Production deployment bugs fixed (MongoDB Atlas, asyncio)

## Test Results
- Backend: 976 tests (673 functional PASS + 303 mutation PASS, 7 data-volume skips from factory reset)
- Frontend: 116 tests PASS
- Zero code regressions from audit changes

## Prioritized Backlog

### P0 — In Progress
- Deep Audit Stages 4-6 (Authentication & Security, Business Logic, Frontend Architecture)

### P1 — Upcoming
- Deep Audit Stages 7-15
- Production factory reset execution

### P2 — Future
- Site Lifecycle V1
- CEO Performance Dashboard
- Seeder data quality improvements

## Key Files
- `/app/backend/server.py` (684 lines — orchestrator)
- `/app/backend/routers/settings.py` (849 lines — CRUD for Projects/Sites/Parties/Items/Banks)
- `/app/backend/stock_service.py` (75 lines — inventory stock management)
- `/app/backend/deps.py` (333 lines — shared dependencies)
- `/app/backend/core/oracle.py` (refactored business logic)
- `/app/test_reports/deep_audit_stages_1_3.json`

## Credentials
- Test: Phone=9000000001, Password=password123, Company=GC0001
- Production: Phone=7004186276, Company=KK5524
