# PROJECT SITE PE — CEO Analytics Dashboard
# Detailed Product Specification & Technical Blueprint
# Status: PLANNED (Not Started)
# Parent: Construction ERP (Multi-Tenant SaaS)

---

## 1. PRODUCT VISION

**Site Pe** is an internal analytics platform for the CEO/founders of the Construction ERP startup.
It is a SEPARATE application that connects to the same database as the ERP but provides
a bird's-eye view across ALL tenant companies. Customers (contractors) never see or access Site Pe.

**Tagline:** "See everything happening on every site, across every company, from one screen."

**Why "Site Pe":** Hindi for "On Site" — because you see what's happening on every construction
site across all your customers, sitting from your office.

---

## 2. ARCHITECTURE

```
┌─────────────────────────┐     ┌─────────────────────────┐
│   Construction ERP      │     │   SITE PE (CEO Panel)   │
│   app.yourcompany.com   │     │   admin.yourcompany.com │
│                         │     │                         │
│   React Frontend        │     │   React Frontend        │
│   FastAPI Backend       │     │   FastAPI Backend        │
│   Port 3000/8001        │     │   Port 3001/8002        │
│                         │     │   READ-ONLY ACCESS      │
│   Multi-tenant ERP      │     │   Cross-tenant analytics│
└────────┬────────────────┘     └────────┬────────────────┘
         │                               │
         │         ┌─────────┐           │
         └────────►│ MongoDB │◄──────────┘
                   │ Shared  │
                   │ DB      │
                   └─────────┘

Key Rule: ERP WRITES data. Site Pe only READS data. Never writes to ERP collections.
```

---

## 2B. THREE ARCHITECTURAL OPTIONS (CHOOSE BASED ON SCALE)

### OPTION A: Shared Database (Direct Read)
```
Site Pe Backend ──READ-ONLY──► Same MongoDB ◄──READ/WRITE── ERP Backend
```

**How it works:**
- Site Pe connects directly to the same MongoDB instance
- Runs aggregation queries on ERP collections (bills, payments, etc.)
- Has its own collections for platform_admins, access_logs, cache
- Uses a MongoDB user with READ-ONLY permissions on ERP collections

**Pros:**
- Simplest to build and deploy
- Real-time data (zero sync lag)
- No additional infrastructure needed
- Perfect for 1-50 companies

**Cons:**
- Heavy Site Pe queries could slow down ERP (if not careful)
- Must never accidentally write to ERP collections
- No query isolation — a bad aggregation pipeline can block ERP reads
- Harder to scale independently

**Mitigation:**
- Use MongoDB read preference `secondaryPreferred` (when you add replica set)
- Cache heavy aggregations in `platform_cache` collection (refresh hourly)
- Add query timeouts (maxTimeMS) to prevent runaway queries

**When to use:** 0-50 companies, early stage, single server

---

### OPTION B: API Gateway (ERP Exposes Platform Endpoints)
```
Site Pe Frontend ──► Site Pe Backend ──► ERP Backend /api/platform/* ──► MongoDB
```

**How it works:**
- ERP backend adds a new set of read-only endpoints under `/api/platform/*`
- These endpoints are protected by a special "platform API key" (not user JWT)
- Site Pe backend calls these endpoints to get data
- ERP controls exactly what data is exposed and how

**Pros:**
- Clean separation — Site Pe never touches the database directly
- ERP team controls data exposure (can add rate limits, field filtering)
- Easier to secure (API key + IP whitelist)
- ERP can optimize/cache platform queries independently
- Works across different servers/networks

**Cons:**
- Need to build and maintain platform API endpoints in ERP
- Slight latency (HTTP call overhead vs direct DB query)
- Need to keep platform API in sync with ERP schema changes
- More code to maintain in two places

**ERP Platform Endpoints to Build:**
```
GET /api/platform/companies                    → list all companies + stats
GET /api/platform/companies/{id}/summary       → bills/payments/receipts totals
GET /api/platform/companies/{id}/suppliers     → supplier list with totals
GET /api/platform/companies/{id}/sites         → site-wise breakdown
GET /api/platform/companies/{id}/financial     → P&L using profit engine
GET /api/platform/companies/{id}/users         → user list + activity
GET /api/platform/companies/{id}/receipts      → govt receipt summary
GET /api/platform/metrics                      → platform-wide GMV, counts
```

**Authentication for Platform API:**
- NOT JWT (that's for ERP users)
- Use a static API key stored in environment variable: `PLATFORM_API_KEY`
- ERP validates: `X-Platform-Key` header matches env variable
- Plus IP whitelist for extra security

**When to use:** 50-500 companies, multi-server deployment, team growing

---

### OPTION C: Data Pipeline (ETL to Separate Analytics DB)
```
MongoDB (ERP) ──ETL (nightly)──► Analytics MongoDB/PostgreSQL ◄── Site Pe Backend
```

**How it works:**
- A scheduled ETL (Extract-Transform-Load) job runs nightly (or hourly)
- Reads from ERP MongoDB, transforms into analytics-friendly schema
- Writes to a SEPARATE database (could be MongoDB or PostgreSQL)
- Site Pe reads ONLY from the analytics database
- ERP database is never directly accessed by Site Pe

**Pros:**
- Complete isolation — ERP performance is ZERO affected
- Analytics DB can have different schema optimized for reporting
- Can use PostgreSQL for analytics (better for complex joins/aggregations)
- Can keep historical snapshots (daily snapshots of company metrics)
- Scales independently — can add heavy analytics without touching ERP
- Data warehouse pattern — industry standard for SaaS analytics

**Cons:**
- Data is not real-time (lag = ETL frequency, typically 1-24 hours)
- Additional infrastructure (second database, ETL process)
- More complex deployment and monitoring
- Need to maintain ETL scripts when ERP schema changes
- Overkill for <100 companies

**ETL Job Design:**
```python
# Runs nightly at 3 AM (after ERP backup at 2 AM)
# For each company in ERP MongoDB:
#   1. Aggregate: total bills, payments, receipts, expenses
#   2. Aggregate: per-site breakdown
#   3. Aggregate: per-month trends
#   4. Count: users, suppliers, items, sites
#   5. Calculate: last_active, health_score
#   6. Write to analytics_db.company_snapshots (one doc per company per day)
```

**Analytics DB Schema (if PostgreSQL):**
```sql
company_snapshots (
    company_id, snapshot_date, company_name, company_code,
    total_bills, total_bill_value, total_payments, total_payment_value,
    total_receipts_gross, total_receipts_net, total_expenses,
    site_count, user_count, supplier_count, last_active_at,
    health_score, -- computed
    created_at
)

company_monthly_metrics (
    company_id, month, bills_count, bills_value, payments_value,
    receipts_value, new_users, new_sites
)
```

**When to use:** 500+ companies, investor reporting needs, dedicated data team

---

### DECISION MATRIX

| Factor | Option A (Shared DB) | Option B (API Gateway) | Option C (ETL Pipeline) |
|--------|---------------------|----------------------|------------------------|
| Build effort | 1 week | 2 weeks | 3-4 weeks |
| Data freshness | Real-time | Real-time | 1-24h lag |
| ERP performance impact | Low-Medium | None | None |
| Infrastructure | Same server | Same/different server | Separate DB server |
| Scale ceiling | ~50 companies | ~500 companies | Unlimited |
| Maintenance | Low | Medium | High |
| Best for stage | Pre-seed / Seed | Series A | Series B+ |

### RECOMMENDED PATH
```
NOW (0-50 companies):     Option A — Shared Database
GROWTH (50-500):          Migrate to Option B — API Gateway
SCALE (500+):             Migrate to Option C — Data Pipeline
```

Each migration is additive (not rewrite). Option A code becomes the basis for Option B endpoints.
Option B data contracts become the ETL source for Option C.

---

### Deployment
- Separate Git repo (or monorepo with /erp and /site-pe folders)
- Separate frontend build, separate backend process
- Same MongoDB connection string (read-only user recommended in production)
- Different subdomain/port
- Can be deployed on same server or different server

---

## 3. AUTHENTICATION (Site Pe has its own auth)

Site Pe does NOT use the ERP's company_code + phone login.
It has its own authentication:

- **Platform Admin table**: `platform_admins` collection (separate from ERP `users`)
  - email (unique)
  - password_hash (bcrypt)
  - name
  - role: SUPER_ADMIN / ANALYST / SUPPORT
  - created_at, last_login
- **Login**: Email + Password (standard)
- **Future**: Add 2FA for extra security
- **Session**: JWT with platform_admin_id + role
- **No connection to ERP auth** — completely independent

### Roles
| Role | Access |
|------|--------|
| SUPER_ADMIN | Full read access to all companies + platform settings |
| ANALYST | Read access to aggregated data, no individual transaction drill-down |
| SUPPORT | Read access to specific company (for customer support) |

---

## 4. DATA ACCESS PATTERN

Site Pe reads these ERP collections (READ-ONLY):

### Company & User Data
| Collection | What Site Pe Reads |
|------------|-------------------|
| `companies` | All companies: name, code, phone, created_at, status |
| `users` | Per company: count, roles, active/pending/rejected, last_login |
| `designations` | Per company: role structure |

### Transaction Data (Aggregated, not row-level initially)
| Collection | Aggregation Site Pe Runs |
|------------|-------------------------|
| `bills` | SUM(grand_total) per company, per site, per month |
| `payments` | SUM(amount) per company, per site, per month |
| `expenses` | SUM(amount) per company, per site, per month |
| `challans` | COUNT per company, per month |
| `govt_receipts` | SUM(gross_amount), SUM(net_amount) per company, per site |
| `salary_entries` | SUM(amount) per company, per month |

### Master Data (for context)
| Collection | What Site Pe Reads |
|------------|-------------------|
| `sites` | Per company: site names, count, is_office flag |
| `parties` | Per company: COUNT by party_type (suppliers, subcontractors, staff) |
| `items` | Per company: COUNT of items |
| `projects` | Per company: project names, count |

### Operational Data
| Collection | What Site Pe Reads |
|------------|-------------------|
| `audit_logs` | Login frequency, feature usage patterns |
| `p2_deals` | P2 activity per company |
| `fd_master` | FD count and principal per company |
| `bg_master` | BG count and amount per company |
| `roznamcha_wallets` | Wallet count per company |
| `backup_logs` | Backup health |

---

## 5. SCREENS / PAGES

### 5.1 Login Page
- Email + Password
- Clean, minimal, branded "Site Pe" logo
- No mention of ERP or customer-facing anything

### 5.2 Platform Dashboard (Home)
The main screen after login. Shows:

**Row 1: Platform KPIs (cards)**
- Total Companies Signed Up
- Total Active Companies (logged in within 30 days)
- Total Platform GMV (sum of all bills across all companies)
- Total Users (across all companies)
- Total Sites (across all companies)
- Companies Added This Month

**Row 2: Growth Charts**
- Company signups over time (monthly bar chart)
- Platform GMV over time (monthly area chart)
- Active users trend (DAU/MAU line chart)

**Row 3: Company Leaderboard**
- Top 10 companies by bill volume
- Top 10 companies by transaction count
- Top 10 companies by user count

### 5.3 Company Directory
Full list of all companies with:
| Column | Source |
|--------|--------|
| Company Name | companies.name |
| Code | companies.code |
| Admin Name | users (is_owner=true).name |
| Admin Phone | users (is_owner=true).phone |
| Signup Date | companies.created_at |
| Employees | COUNT(users where company_id) |
| Sites | COUNT(sites where company_id) |
| Total Bills | SUM(bills.grand_total where company_id) |
| Total Payments | SUM(payments.amount where company_id) |
| Last Active | MAX(audit_logs.created_at where company_id, action=login) |
| Health | Green/Yellow/Red based on last_active |

Features:
- Search by company name/code/admin phone
- Sort by any column
- Filter: active/inactive, signup date range
- Export to Excel

### 5.4 Company Detail Page (Drill-Down)
Click any company → see detailed view:

**Header:** Company name, code, admin contact, signup date, status

**Tab 1: Overview**
- KPI cards: Total Bills, Total Payments, Total Receipts, Total Expenses, Sites, Employees
- Monthly trend chart (bills vs payments vs receipts)
- Site-wise breakdown table

**Tab 2: Suppliers**
- Top suppliers by bill value
- Supplier count
- Average bill size

**Tab 3: Sites**
- List of all sites with per-site totals
- Site-wise bill value, payment, receipt breakdown

**Tab 4: Financial Summary**
- Uses same logic as ERP's profit engine (read-only)
- Company-level P&L
- Site-level P&L

**Tab 5: Users & Activity**
- List of users, their roles, last login
- Feature usage heatmap (which modules they use most)

**Tab 6: Govt Receipts**
- Gross received, cheque received, deductions
- Site-wise receipt table

### 5.5 Platform Analytics
Advanced analytics page:

- **Cohort Analysis**: Retention by signup month
- **Feature Adoption**: Which ERP modules are used most across companies
- **Usage Patterns**: Peak hours, busiest days
- **Churn Signals**: Companies that stopped logging in
- **Revenue Potential**: Companies by size tier (for future pricing)

### 5.6 Platform Settings
- Manage platform admins (add/remove analysts, support staff)
- Access logs (who viewed which company's data)
- System health (DB size, backup status, API error rates)

---

## 6. DATABASE (Site Pe's OWN collections)

Site Pe creates its own collections in the SAME database (or separate DB):

| Collection | Purpose |
|-----------|---------|
| `platform_admins` | Site Pe users (email/password/role) |
| `platform_sessions` | Login sessions and access logs |
| `platform_access_logs` | Audit: who viewed which company's data, when |
| `platform_cache` | Cached aggregations (refreshed hourly/daily) |
| `platform_settings` | Platform config (alert thresholds, etc.) |

These collections are NEVER read by the ERP. Complete separation.

---

## 7. API ENDPOINTS (Site Pe Backend)

### Auth
- `POST /api/platform/auth/login` — email + password login
- `POST /api/platform/auth/logout`
- `GET /api/platform/auth/me`

### Dashboard
- `GET /api/platform/dashboard/kpis` — platform-wide KPIs
- `GET /api/platform/dashboard/growth` — signup/GMV trends
- `GET /api/platform/dashboard/leaderboard` — top companies

### Companies
- `GET /api/platform/companies` — list all with stats
- `GET /api/platform/companies/{company_id}` — detailed view
- `GET /api/platform/companies/{company_id}/suppliers` — supplier list
- `GET /api/platform/companies/{company_id}/sites` — site breakdown
- `GET /api/platform/companies/{company_id}/financial` — P&L summary
- `GET /api/platform/companies/{company_id}/users` — user list
- `GET /api/platform/companies/{company_id}/receipts` — govt receipts

### Analytics
- `GET /api/platform/analytics/cohorts` — retention cohorts
- `GET /api/platform/analytics/features` — feature adoption
- `GET /api/platform/analytics/usage` — usage patterns
- `GET /api/platform/analytics/churn` — churn signals

### Export
- `POST /api/platform/export/companies` — export company list
- `POST /api/platform/export/company/{company_id}` — export company detail

### Settings
- `GET /api/platform/admins` — list platform admins
- `POST /api/platform/admins` — add platform admin
- `GET /api/platform/access-logs` — audit trail

---

## 8. TECH STACK (Same as ERP for consistency)

| Layer | Technology |
|-------|-----------|
| Frontend | React + Tailwind CSS + Shadcn UI |
| Backend | FastAPI (Python) |
| Database | MongoDB (shared with ERP, read-only for ERP collections) |
| Charts | Recharts |
| Auth | JWT (separate from ERP) |
| Deployment | Same server initially, separate process |

---

## 9. SECURITY RULES

1. **Site Pe NEVER writes to ERP collections** (bills, payments, users, etc.)
2. **Every data access is logged** in platform_access_logs
3. **Platform admins are separate** from ERP users — no overlap
4. **In production**: Use MongoDB read-only user for Site Pe's ERP collection access
5. **IP restriction**: Site Pe should only be accessible from known IPs (your office)
6. **No customer-facing**: Site Pe URL is never shared with customers

---

## 10. PRIVACY & TRUST CONSIDERATIONS

- Customers (contractors) trust you with their financial data
- Site Pe gives you read-only visibility — you can SUPPORT but never TAMPER
- Consider adding a Privacy Policy that discloses platform monitoring
- Never share one customer's data with another customer
- Access logs prove accountability

---

## 11. IMPLEMENTATION PHASES

### Phase 1: MVP (Week 1)
- Platform admin auth (email/password)
- Platform dashboard with KPIs
- Company directory with basic stats
- Company detail page (overview tab only)

### Phase 2: Intelligence (Week 2)
- Company detail: all tabs (suppliers, sites, financial, users, receipts)
- Platform analytics page
- Export functionality

### Phase 3: Operations (Week 3)
- Access logging and audit trail
- Churn detection alerts
- System health monitoring
- Platform admin management

### Phase 4: Scale (Future)
- Separate analytics database (ETL pipeline)
- Real-time dashboards (WebSocket)
- Automated investor reports
- SaaS billing integration

---

## 12. NAMING & BRANDING

- **Product Name**: Site Pe (सीट पे / साइट पे)
- **Tagline**: "Your construction SaaS command center"
- **URL Pattern**: admin.sitepe.com or platform.sitepe.com
- **ERP URL Pattern**: app.sitepe.com
- **Logo**: Separate from ERP, internal/admin look
- **Color Theme**: Dark theme (to visually distinguish from the light ERP)

---

## 13. KEY METRICS SITE PE MUST TRACK (for investors)

1. **Monthly Active Companies (MAC)** — companies with ≥1 login in 30 days
2. **Platform GMV** — total bill value across all companies
3. **Transaction Volume** — total transactions (bills+payments+challans) per month
4. **User Growth** — total users across all companies
5. **Retention Rate** — % of companies active after 30/60/90 days
6. **Feature Adoption** — % of companies using each module
7. **Average Revenue Per Company** (when pricing is added)
8. **Net Promoter Score** (when feedback is added)

---

## 14. WHEN TO BUILD

Build Site Pe AFTER the ERP has:
- ✅ Stable multi-company auth (DONE)
- ✅ Clean production database (DONE)
- ✅ At least 3-5 real companies signed up (PENDING)
- ✅ Core ERP features working reliably (DONE)

**Recommendation**: Get 3-5 real contractor companies using the ERP first.
Then build Site Pe to monitor them. Building it before you have customers
means you're building analytics for zero data.

---

*This document is the complete blueprint for Project Site Pe.
No code has been written. Ready to implement when the CEO gives the green signal.*
