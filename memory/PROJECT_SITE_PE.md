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
