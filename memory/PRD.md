# SitePe ERP — Product Requirements Document

## Original Problem Statement
Complete architectural audit and refactoring of SitePe ERP to "world-best" quality standards.

## Tech Stack
- **Frontend:** React 18 + Shadcn/UI + Tailwind CSS + CRA (craco) — **same-origin /api**
- **Backend:** FastAPI (Python 3.11) + MongoDB (Motor async)
- **Serving:** static_server.mjs + env-inject.sh (SPA fallback + URL patching)

## Company Code Format (6-char)
- Format: `<2 letters><4 digits>` (e.g. KK5524)
- Login: company_code (6-char) + phone number

## Core Architecture Principle: Masters = Single Source of Truth

### Data Sourcing Rules
- **Lender** = `db.parties` where `party_type = "lender"` (sourced from Masters)
- **Staff** = `db.parties` where `party_type = "staff"` (auto-created when salary staff is added)
- **Supplier** = `db.parties` where `party_type = "supplier"`

### Cross-Module Payment Authority (DUAL WRITE)
**Principle:** Payment from ANY module has 100% same authority.

| Source Module | Creates in... | Also creates in... |
|---|---|---|
| Loan Module → `add_payment` | `loan_payments_v2` | `db.payments` (source_module=loan) |
| Salary Module → `create_salary_payment` | `salary_payments` | `db.payments` (source_module=salary) |
| Payment Module → `create_payment` with `source_loan_id` | `db.payments` | `loan_payments_v2` + updates schedule |
| Payment Module → `create_payment` with `source_salary_slip_id` | `db.payments` | `salary_payments` + updates slip balance |

### Salary Staff → Masters Link
- `salary_staff.masters_party_id` → `db.parties.id` (party_type=staff)
- Creating salary staff auto-creates Masters party if not exists
- Deduplication: matches by phone or name before creating

## Completed Work

### Core Foundation (Previous sessions)
- 220/220 masters, Zero Hallucination framework, R1 Runtime Truth Test
- B2-B SSOT, page loading fixes, audit/non-audit classification

### DEPLOY-S0: Env Drift Immunity — FROZEN
- Same-origin /api (78 files patched), build stamp, forbidden domain scan
- /api/health contract, S0_STRICT_BACKEND_MATCH guard (ENABLED)

### S3: Financial Canonicalization
- profit_engine → oracle.py (ENABLED)
- Pipeline drift fixes: 5 pipelines (ENABLED)
- Legacy export canonical fix (ENABLED)

### Production Hardening
- Auth refresh interceptor (single-flight, loop killer)
- ErrorBoundary (app-wide crash protection)
- /api/client-errors endpoint

### 6-Character Company Code
- Backend + Frontend fully updated

### WP Page Bug Fixes (2026-03-05)
- Fixed /work-programme/reports crash + stray '})' text
- Verified /work-programme/materials/:siteId loads correctly

### Masters-First Data Sourcing (2026-03-05) ✅ NEW
- **Loan Dual Write:** Loan payments now write to BOTH `loan_payments_v2` AND `db.payments`
- **Loan Reverse Link:** Payment module payments with `source_loan_id` auto-create `loan_payments_v2` entries and update loan schedule
- **Loan Lookup API:** `GET /api/loans-v2/by-party/{party_id}` — active loans by party
- **Salary Masters Link:** `POST /api/salary-v2/staff` auto-creates `db.parties` entry (party_type=staff), stores `masters_party_id`
- **Salary Dual Write:** Salary payments now write to BOTH `salary_payments` AND `db.payments`
- **Salary Reverse Link:** Payment module payments with `source_salary_slip_id` auto-create `salary_payments` and update slip balance/status
- **Salary Lookup API:** `GET /api/salary-v2/pending-slips-by-party/{party_id}` — unpaid slips by party
- **Payment Types Seeding:** Company signup auto-seeds `loan_repayment`, `staff_salary`, `supplier`, `staff_advance`
- **Lenders Fix:** `/api/loans-v2/lenders` now handles both `bank_name` and `name` fields
- Testing: iteration_75 — **10/10 tests passed (100%)**

### Cross-Module Linking UI (2026-03-05)
- **Payment Form:** Selecting lender party auto-shows "Link to Loan" cards (blue) with active loans
- **Payment Form:** Selecting staff party auto-shows "Link to Salary Slip" cards (amber) with pending slips
- **Auto-fill:** Clicking a loan/slip card auto-fills amount and links payment
- **Payments List:** Shows "Loan Linked" / "Salary Linked" source tags
- **Loans Page:** Shows "via Payment Module" badge on cross-module payments
- Testing: iteration_76 — **100% pass (frontend: 11/11, backend: 5/5)**

### S3 Oracle Integration Refactoring (2026-03-05)
- **profit_engine.py:** Rewritten oracle-only (466 → 226 lines). Legacy path, shadow compare, _loan_interest removed
- **report_pipelines.py:** `pipeline_net_profit` and `pipeline_financial_summary` now use `canonical_snapshot`
- **reports_comprehensive.py:** `outstanding_payables` uses `canonical_party_outstanding`, `expenses_analysis` uses `canonical_interest`
- **reports_legacy.py:** `dues_summary` verified oracle-aligned (_source tag added)
- **reports_simple.py:** `_loan_interest` reference replaced with `canonical_interest`
- **CRITICAL FIX: Dual-Write Double Counting Prevention**
  - `oracle.canonical_payments` now EXCLUDES `source_module=['salary','loan']` from P&L
  - `dashboard_widgets.py` (Current Status): pay_match excludes dual-write — site + company level
  - `reports_simple.py` (Insights): pay_q and spq exclude dual-write — all 40 KPIs clean
  - Salary counted ONLY via `canonical_salary` (salary_payments), NOT db.payments
  - Loan interest counted ONLY via `canonical_interest` (loan_schedule_v2), NOT db.payments
  - Dual-write payments remain VISIBLE in Payment ledger but DON'T contaminate P&L
  - `profit_engine.py`: `bills_by_type` excludes site_transfer_bill, `supplier_payments_cashflow` excludes dual-write
- Testing: iteration_77 (S3 refactor: 15/15) + iteration_78 (oracle fix: 14/14) + iteration_79 (dashboard+insights fix: 15/15) — **all passed**

## Key Feature Flags
| Flag | State | Purpose |
|------|-------|---------|
| S3_PROFIT_ENGINE_ORACLE_V1 | ENABLED | profit_engine → oracle.py |
| S3_PIPELINE_EXCLUDE_TRANSFERS_V1 | ENABLED | Pipeline transfer exclusion |
| S0_STRICT_BACKEND_MATCH | ENABLED | Frontend host match guard |
| FF_VALIDATE_MASTER_FK_V1 | ENABLED | Payment type validation |

## Key API Endpoints (Cross-Module)
| Endpoint | Purpose |
|---|---|
| `GET /api/loans-v2/by-party/{party_id}` | Active loans for a lender (Payment module uses this) |
| `GET /api/salary-v2/pending-slips-by-party/{party_id}` | Unpaid salary slips for staff (Payment module uses this) |
| `POST /api/payments` (with `source_loan_id`) | Create payment linked to loan |
| `POST /api/payments` (with `source_salary_slip_id`) | Create payment linked to salary slip |

## Upcoming Tasks
1. **P2:** Bills Module "PLAN BEST" audit
2. **P2:** Large-Scale Seed Test (C5 - 1M bills)
3. **P2:** ULTIMATE ERP TEST (300-question validation suite)

## Backlog
- Employee registration endpoint + company selector
- Company Insights modals, Site Lifecycle V1, CEO Dashboard
- DNS: redirect www.sitepe.app → sitepe.app

## Test Credentials
- Company code: TE5678, Phone: +919999999999 (no password needed)
