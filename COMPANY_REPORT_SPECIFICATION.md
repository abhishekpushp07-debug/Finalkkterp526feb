# Company Report (40-Point Analysis) - Complete Specification

## Document Purpose
This specification is intended for another AI agent to build a mobile app version of the Company Report feature. It contains ALL logic, formulas, APIs, data sources, and UI behavior required to replicate the report exactly.

---

## CRITICAL DESIGN PRINCIPLE

### API Returns EVERYTHING Pre-Calculated - App Just Displays!

The mobile app **MUST NOT** perform any calculations. The backend API returns:
- All KPI values **pre-calculated**
- All formulas **already applied**
- All site totals **already computed**
- Status values **already determined** (green/red)
- Percentages **already calculated**

**App's ONLY job**: Call API → Display returned data → Handle UI interactions

```
┌─────────────────────────────────────────────────────────────┐
│                    BACKEND (Server)                          │
│  ✅ Fetches from MongoDB                                     │
│  ✅ Applies all formulas                                     │
│  ✅ Calculates KPIs, totals, percentages                     │
│  ✅ Determines status (surplus/deficit)                      │
│  ✅ Returns complete JSON with ALL values                    │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    MOBILE APP (Client)                       │
│  ✅ Calls GET /api/simple-reports/company/detailed-analysis  │
│  ✅ Displays kpis[] array as cards                           │
│  ✅ Displays site_table[] as list                            │
│  ✅ Formats numbers for display (₹ symbol, commas)           │
│  ✅ Applies colors based on status field                     │
│  ❌ NO calculations                                          │
│  ❌ NO formula logic                                         │
│  ❌ NO database queries                                      │
└─────────────────────────────────────────────────────────────┘
```

---

## Table of Contents
1. [Overview](#overview)
2. [API Endpoints](#api-endpoints)
3. [Part A: KPI Cards (40+ Point Analysis)](#part-a-kpi-cards)
4. [Part B: Site Summary Table](#part-b-site-summary-table)
5. [Drilldown Modals](#drilldown-modals)
6. [Data Sources & Collections](#data-sources--collections)
7. [Formulas & Calculations (Backend Reference)](#formulas--calculations)
8. [Module Visibility & Disabled Features](#module-visibility)
9. [UI/UX Guidelines](#uiux-guidelines)

---

## Overview

The Company Report provides a comprehensive 40-point analysis of a company's financial health, covering:
- **Revenue & Receipts** from Government
- **Bills** (supplier, labour, subcontractor)
- **Payments** by party type
- **Costs** (Daily Kharch, Salary, Wallet, P2 Commission, Interest)
- **Profit** calculations (Gross & Net)
- **Outstanding Dues** by party type
- **Finance instruments** (FD, BG, Loans)
- **Site-wise Summary** (Part B)

### Default Date Range
- **Default Period**: Current Financial Year (April 1 to Today)
- **FY Logic**: `fy_start = year-04-01 if month >= 4 else (year-1)-04-01`

### Access Control
- Regular company users can access this report
- CEO users are blocked (`require_not_ceo` middleware)

---

## API Endpoints

### Main Report Endpoint
```
GET /api/simple-reports/company/detailed-analysis
```

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `date_from` | string | FY Start | Start date (YYYY-MM-DD) |
| `date_to` | string | Today | End date (YYYY-MM-DD) |
| `site_ids` | string | All | Comma-separated site IDs |
| `party_types` | string | All | Filter: supplier,subcontractor,labour_contractor |
| `include_office` | string | "true" | Include office site in calculations |

**Response Structure:**
```json
{
  "report_name": "Company Analysis — KPIs + Site Summary",
  "period": { "from": "2024-04-01", "to": "2024-12-15" },
  "site_count": 5,
  "kpis": [ /* 40+ KPI objects */ ],
  "site_table": [ /* Site-wise summary rows */ ],
  "grand_totals": { /* Company-level totals */ },
  "material_rates": [ /* Recent item rates */ ]
}
```

### Supporting Endpoints

| Endpoint | Purpose |
|----------|---------|
| `GET /api/simple-reports/company/partb-drilldown` | Detailed drilldown for any Part B data point |
| `GET /api/simple-reports/company/concurrent-suppliers` | KPI #36: Supplier analysis by selected sites |
| `GET /api/simple-reports/company/concurrent-parties` | KPI #37: All party types by selected sites |
| `GET /api/simple-reports/company/party-individual-aggregate` | KPI #35: Individual party breakdown |

---

## Part A: KPI Cards

### KPI Object Structure
```json
{
  "no": 1,                          // Sequential KPI number
  "group": "Revenue",               // Category group
  "label": "Gross Govt Receipt",    // Display label
  "value": 5000000,                 // Numeric value
  "type": "currency",               // "currency" | "percent" | "number"
  "drilldown_type": null,           // Optional: "loan_aggregate", "expense_aggregate", etc.
  "details": {
    "formula": "SUM(gross_amount) from Govt Receipts",
    "data_source": "Govt Receipts module",
    "note": "Total government payment received before deductions",
    "site_breakdown": [
      { "site": "Site A", "value": 2000000 },
      { "site": "Site B", "value": 3000000 }
    ],
    "extra_sections": [ /* Additional breakdown tables */ ]
  }
}
```

### Complete KPI List with Formulas

#### GROUP 1: Revenue (KPI #1-7)

| KPI# | Label | Formula | Data Source |
|------|-------|---------|-------------|
| 1 | Gross Govt Receipt | `SUM(gross_amount)` | `govt_receipts` |
| 2 | Retention Amount | `SUM(retention_deduction)` | `govt_receipts` |
| 3 | Net Govt Receipt | `SUM(net_amount) = Gross - TDS - GST - Retention - Other` | `govt_receipts` |
| 4 | GST Deduction | `SUM(gst_deduction)` | `govt_receipts` |
| 5 | TDS Deduction | `SUM(tds_deduction)` | `govt_receipts` |
| 6 | Other Deductions | `SUM(other_deduction)` | `govt_receipts` |
| 7 | Total Income from Other Source | `SUM(total_amount)` | `other_income` |

#### GROUP 2: Bills (KPI #8)

| KPI# | Label | Formula | Data Source |
|------|-------|---------|-------------|
| 8 | Total Supplier Bills (excl. Transfer) | `SUM(grand_total) WHERE bill_type != 'site_transfer_bill'` | `bills` |

**CRITICAL**: Site-to-site transfer bills are ALWAYS excluded to prevent double counting.

#### GROUP 3: Payments (Dynamic KPIs #9+)

One KPI is generated per party type found in the data:

| Label Pattern | Formula |
|---------------|---------|
| Total Payment — {party_type} | `SUM(amount) WHERE party_type = '{type}'` |
| Total Payments (All Party Types) | Sum of all party-type payments |

**Common party types**: supplier, subcontractor, labour_contractor, staff, lender

#### GROUP 4: Cost (KPI #12-16)

| KPI# | Label | Formula | Data Source |
|------|-------|---------|-------------|
| 12 | Daily Kharch (Total) | `SUM(amount) WHERE expense_type != 'salary'` | `expenses` |
| 13 | Wallet / Roznamcha Expenses | `SUM(amount)` | `roznamcha_expenses` |
| 14 | Total Salary Paid | `SUM(amount)` | `salary_payments` |
| 15 | Total P2 Commission | `SUM(commission_amount)` | `p2_deals` |
| 16 | Other Cost to Company | `Site OE + P2 Commission + Interest Paid` | Multiple |
| 17 | Total Expense | `Bills + Total Payments + Other Cost` | Derived |

**Other Cost to Company Formula:**
```
Other Cost = Daily Kharch (all sites) 
           + Salary Expense (all sites) 
           + Wallet/Roznamcha (all sites) 
           + P2 Commission (company) 
           + Interest Paid (company)
```

#### GROUP 5: Profit (KPI #18-21)

| KPI# | Label | Formula |
|------|-------|---------|
| 18 | Gross Profit (Office Excluded) | `Net Receipt - Bills(excl office) - Payments(excl office) - Other Cost(excl office) - P2 - Interest` |
| 19 | Gross Margin % | `(Gross Profit / Net Receipt) * 100` |
| 20 | Net Profit | `(Net Govt Receipt + Other Income) - Bills - Payments - Other Cost - P2 - Interest` |
| 21 | Net Margin % | `(Net Profit / Total Revenue) * 100` |

**Key Difference:**
- **Gross Profit**: Excludes office site costs (field operations only)
- **Net Profit**: Includes ALL costs including office overhead

#### GROUP 6: Dues (Dynamic KPIs #22+)

One KPI per party type:

| Label Pattern | Formula |
|---------------|---------|
| Dues — {party_type} | `SUM(bills) - SUM(payments) WHERE party_type = '{type}'` |
| Total Dues (All Party Types) | Sum of all party-type dues |

**Special Case - Lender Dues:**
For lender party type, dues = unpaid loan interest from `loan_schedule_v2`, NOT from bills.

#### GROUP 7: Salary (KPI #25)

| KPI# | Label | Formula |
|------|-------|---------|
| 25 | Total Salary Paid (All Staff) | `SUM(amount)` from `salary_payments` |

#### GROUP 8: Analysis (KPI #26)

| KPI# | Label | Formula |
|------|-------|---------|
| 26 | Bills as % of Net Receipt | `(Total Bills / Net Receipt) * 100` |

#### GROUP 9: Finance (KPI #27-30)

| KPI# | Label | Formula | Data Source |
|------|-------|---------|-------------|
| 27 | Active Fixed Deposits | `COUNT + SUM(principal_amount) WHERE status='ACTIVE'` | `fd_master` |
| 28 | Active Bank Guarantees | `COUNT + SUM(bg_amount) WHERE status='ACTIVE'` | `bg_master` |
| 29 | Active Loans | `COUNT + SUM(principal_amount) WHERE status='active'` | `loans_v2` |
| 30 | Interest Expense (Accrued) | `SUM(interest_due_final) WHERE period_end in range` | `loan_schedule_v2` |

#### GROUP 10: Other Income (Dynamic KPIs #31+)

One KPI per income source found:

| Label Pattern | Formula |
|---------------|---------|
| Other Income — {source} | `SUM(total_amount) WHERE income_source = '{source}'` |

**Common sources**: fd_interest, rental, consultation, service, other

#### GROUP 11: Materials (KPI #33)

| KPI# | Label | Description |
|------|-------|-------------|
| 33 | Material Recent Rates | Most recent purchase rate per item from supplier bills |

#### GROUP 12: Special Drilldown Reports (KPI #34-41)

| KPI# | Label | drilldown_type | Description |
|------|-------|----------------|-------------|
| 34 | Supplier Aggregate Report | `supplier_aggregate` | Per-supplier bills vs payments |
| 35 | Individual Aggregate | `party_individual_aggregate` | All non-supplier parties |
| 36 | Concurrent Supplier | `concurrent_suppliers` | Site-filter driven supplier view |
| 37 | Concurrent Party | `concurrent_parties` | Site-filter driven all-party view |
| 40 | Loan Aggregate Report | `loan_aggregate` | All active loans with schedule |
| 41 | Aggregate All Expense | `expense_aggregate` | Complete expense breakdown |

---

## Part B: Site Summary Table

### Site Row Object Structure
```json
{
  "sl_no": 1,
  "site_id": "site_123",
  "site_name": "Site Alpha",
  "is_office": false,
  
  // Data #1: Bill Value
  "total_bill_value": 500000,
  
  // Data #2: Non-Supplier Payments
  "non_supplier_cost": 100000,
  
  // Data #3: Other Expense (DK + Salary + Wallet + P2)
  "other_cost": 50000,
  
  // Data #4: Transfer Net
  "transfer_sent": 30000,
  "transfer_received": 10000,
  "transfer_net_effect": 20000,
  
  // Data #5: Total Cost = #2 + #3
  "total_cost": 150000,
  
  // Data #6-9: Revenue
  "gross_received": 600000,
  "cheque_received": 550000,
  "retention_money": 50000,
  "income_from_source": 10000,
  
  // Data #10: Total Expense = #1 + #5
  "total_expense": 650000,
  
  // Status
  "status_value": -90000,
  "status": "red",
  "status_label": "Deficit"
}
```

### Site Status Formula

**CRITICAL STATUS CALCULATION:**

```
IF transfer_net_effect >= 0:
    Status = (Cheque + Income_Source + Transfer_Net) - Total_Expense

IF transfer_net_effect < 0:
    Status = (Cheque + Income_Source) - (Total_Expense + |Transfer_Net|)
```

**Explanation:**
- **Green Transfer Net** (received > sent): Site benefited from transfers → add to income
- **Red Transfer Net** (sent > received): Site gave away materials → add to expense

### Grand Totals Object
```json
{
  "total_bill_value": 2500000,
  "non_supplier_cost": 500000,
  "other_cost": 250000,
  "total_cost": 750000,
  "total_expense": 3250000,
  "gross_received": 3000000,
  "cheque_received": 2750000,
  "retention_money": 250000,
  "income_from_source": 50000,
  "p2_receivables": 100000,
  "bg_amount": 500000,
  "total_loan_amount": 1000000,
  "total_interest_paid": 50000,
  "total_interest_accrued": 75000,
  "total_bg_charges": 10000,
  "total_other_income": 50000,
  "total_revenue": 2800000,
  "net_govt_receipt": 2750000,
  "company_other_cost": 350000,
  "net_profit": -450000,
  "gross_profit": -200000,
  "p2_commission": 25000
}
```

---

## Drilldown Modals

### Part B Drilldown API
```
GET /api/simple-reports/company/partb-drilldown?site_id={id}&field={field}&date_from={}&date_to={}
```

**Available fields:**
| Field | Returns |
|-------|---------|
| `bill_value` | All bills for the site |
| `non_supplier_cost` | Non-supplier payments |
| `other_cost` | Daily Kharch + Salary + Wallet entries |
| `transfer_net` | Site transfers (in/out) |
| `gross_received` | Govt receipts (gross) |
| `cheque_received` | Govt receipts (net) |
| `retention_money` | Retention deductions |
| `income_from_source` | Other income entries |
| `total_expense` | All expense entries combined |

### Concurrent Supplier Modal (KPI #36)
```
GET /api/simple-reports/company/concurrent-suppliers?site_ids={ids}&date_from={}&date_to={}
```

**Response:**
```json
{
  "period": { "from": "...", "to": "..." },
  "selected_sites": [ { "id": "...", "name": "..." } ],
  "all_sites": [ ... ],
  "grand_total": {
    "bill_total": 1000000,
    "pay_total": 800000,
    "status": -200000,
    "remarks": "DUE"
  },
  "suppliers": [
    {
      "serial": 1,
      "supplier_id": "sup_123",
      "supplier_name": "ABC Suppliers",
      "bill_total": 500000,
      "pay_total": 400000,
      "status": -100000,
      "remarks": "DUE",
      "site_breakdown": [
        { "site_id": "...", "site_name": "...", "bill_total": 300000, "pay_total": 250000, "status": -50000, "remarks": "DUE" }
      ]
    }
  ]
}
```

### Status & Remarks Logic
```javascript
function getRemarks(status) {
  if (status > 0) return "ADVANCE";   // Paid more than billed
  if (status < 0) return "DUE";       // Billed more than paid
  return "SETTLED";                    // Exactly balanced
}
```

### Loan Aggregate Modal (KPI #40)
```json
{
  "loan_summaries": [
    {
      "loan_id": "loan_123",
      "loan_no": "L001",
      "loan_name": "Working Capital",
      "lender_name": "SBI Bank",
      "lender_type": "BANK",
      "start_date": "2024-01-15",
      "principal_amount": 1000000,
      "interest_rate": 12.5,
      "interest_frequency": "MONTHLY",
      "principal_disbursed": 1000000,
      "principal_outstanding": 800000,
      "principal_repaid": 200000,
      "total_interest_accrued": 125000,
      "interest_due_unpaid": 25000,
      "interest_paid_total": 100000,
      "next_due_date": "2024-12-31",
      "next_due_amount": 10416,
      "status": "active"
    }
  ]
}
```

### Expense Aggregate Modal (KPI #41)
```json
{
  "expense_breakdown": {
    "total": 1500000,
    "bills": 800000,
    "payments_non_supplier": 200000,
    "supplier_payments_excl": 150000,  // INFO ONLY - not in total
    "p2_commission": 25000,
    "interest": 75000,
    "daily_kharch": 100000,
    "wallet": 50000,
    "salary": 250000,
    "period": { "from": "...", "to": "..." }
  }
}
```

**Expense Total Formula (No Double Counting):**
```
Total = Bills (excl transfers)
      + Non-Supplier Payments
      + P2 Commission
      + Interest Accrued
      + Daily Kharch
      + Wallet/Roznamcha
      + Salary

// NOTE: Supplier payments EXCLUDED because supplier bills already count as expense
```

---

## Data Sources & Collections

### Primary Collections

| Collection | Purpose | Key Fields |
|------------|---------|------------|
| `govt_receipts` | Government payments received | `gross_amount`, `net_amount`, `tds_deduction`, `gst_deduction`, `retention_deduction`, `receipt_date`, `site_id` |
| `bills` | All bills (supplier, labour, etc.) | `grand_total`, `total_amount`, `bill_type`, `party_id`, `site_id`, `bill_date` |
| `payments` | All payments made | `amount`, `party_type`, `party_id`, `site_id`, `payment_date` |
| `expenses` | Daily Kharch entries | `amount`, `expense_type`, `category`, `site_id`, `expense_date` |
| `salary_payments` | Salary disbursements | `amount`, `staff_id`, `payment_date` |
| `roznamcha_expenses` | Wallet/petty cash | `amount`, `site_id`, `entry_date` |
| `p2_deals` | P2 commission deals | `commission_amount`, `pending_amount`, `site_id` |
| `loans_v2` | Active loans | `principal_amount`, `interest_rate`, `status` |
| `loan_schedule_v2` | Loan interest schedule | `interest_due_final`, `interest_paid`, `period_end_date` |
| `site_transfers_v2` | Material transfers | `total_amount`, `source_site_id`, `destination_site_id` |
| `other_income` | Non-govt income | `total_amount`, `income_source`, `site_id` |
| `fd_master` | Fixed deposits | `principal_amount`, `status` |
| `bg_master` | Bank guarantees | `bg_amount`, `status` |
| `salary_staff` | Staff master | `id`, `name`, `site_allocations` |
| `parties` | Party master | `id`, `name`, `party_type`, `status` |
| `sites` | Site master | `id`, `name`, `is_office`, `status` |

### Bill Types
```javascript
const BILL_TYPES = [
  'supplier_bill',
  'labour_bill',
  'subcontractor_bill',
  'staff_claim',
  'office_expense',
  'site_transfer_bill'  // ALWAYS EXCLUDED from reports
];
```

### Party Types
```javascript
const PARTY_TYPES = [
  'supplier',
  'subcontractor',
  'labour_contractor',
  'staff',
  'lender'
];
```

---

## Formulas & Calculations (Backend Reference)

> **NOTE FOR APP DEVELOPER**: These formulas are for UNDERSTANDING only. 
> The backend already applies all these calculations. 
> App receives `value` field with the final computed number.
> App should NEVER implement these formulas - just display what API returns!

### Revenue Formulas
```javascript
// Net Govt Receipt
netGovtReceipt = grossAmount - tdsDeduction - gstDeduction - retentionDeduction - otherDeduction;

// Total Revenue
totalRevenue = netGovtReceipt + totalOtherIncome;
```

### Cost Formulas
```javascript
// Site-level Other Cost (per site)
siteOtherCost = dailyKharch + salaryAllocated + walletExpense + p2Commission + bgCharges;

// Company Other Cost
companyOtherCost = sumOfAllSiteOtherCost + loanInterestAccrued + salaryCompanyLevel;

// Total Cost (per site)
totalCost = nonSupplierPayments + siteOtherCost;

// Total Expense (per site)
totalExpense = billValue + totalCost;

// Company Total Expense
companyTotalExpense = totalBills + totalNonSupplierPayments + companyOtherCost;
```

### Profit Formulas
```javascript
// Gross Profit (excludes office site)
grossProfit = netGovtReceipt 
            - billsExclOffice 
            - paymentsExclOffice 
            - otherCostExclOffice 
            - totalP2Commission 
            - loanInterestAccrued;

// Gross Margin %
grossMarginPct = (grossProfit / netGovtReceipt) * 100;

// Net Profit (includes all)
netProfit = totalRevenue 
          - totalBills 
          - totalPayments 
          - companyOtherCost;

// Net Margin %
netMarginPct = (netProfit / totalRevenue) * 100;
```

### Status Formula (Site Level)
```javascript
function calculateSiteStatus(site) {
  const income = site.chequeReceived + site.incomeFromSource;
  const expense = site.totalExpense;
  const transferNet = site.transferSent - site.transferReceived;
  
  if (transferNet >= 0) {
    // Site received more → transfer is income
    return (income + transferNet) - expense;
  } else {
    // Site sent more → transfer is expense
    return income - (expense + Math.abs(transferNet));
  }
}
```

### Dues Formula
```javascript
// For regular party types
partyDue = totalBilled - totalPaid;

// For lender type (special case)
lenderDue = SUM(interest_due_final - interest_paid) 
            FROM loan_schedule_v2 
            WHERE status IN ('DUE', 'PARTIAL');
```

### Salary Distribution
```javascript
// Salary is distributed to sites based on staff.site_allocations
for (const payment of salaryPayments) {
  const allocations = staffAllocMap[payment.staff_id] || [];
  
  if (allocations.length === 0) {
    // No allocation → company-level cost
    salaryCompanyLevel += payment.amount;
  } else {
    const totalPct = allocations.reduce((sum, a) => sum + a.allocation_pct, 0) || 100;
    for (const alloc of allocations) {
      const proportion = alloc.allocation_pct / totalPct;
      salaryBySite[alloc.site_id] += payment.amount * proportion;
    }
  }
}
```

---

## Module Visibility & Disabled Features

### How Disabled Modules Affect KPIs

Some companies may not have all modules enabled. When a module is disabled/not used:

| Module | Affected KPIs | Behavior When Disabled |
|--------|---------------|------------------------|
| **P2 (Commission)** | KPI #15 (Total P2 Commission), Part B other_cost | Value = 0, KPI still shows with ₹0 |
| **Loans Module** | KPI #29 (Active Loans), KPI #30 (Interest), KPI #40 (Loan Aggregate) | Value = 0, loan_summaries = [] |
| **FD Module** | KPI #27 (Active FDs) | Value = 0, count = 0 |
| **BG Module** | KPI #28 (Active BGs) | Value = 0, count = 0 |
| **Salary Module** | KPI #14, #25 (Salary Paid), Part B other_cost | Value = 0 |
| **Roznamcha/Wallet** | KPI #13 (Wallet Expenses) | Value = 0 |
| **Other Income** | KPI #31+ (Other Income by source) | No KPIs generated for that group |

### Dynamic KPI Generation

The API **dynamically generates KPIs** based on actual data:

1. **Payments by Party Type**: Only party types with data appear
   - If no `lender` payments → no "Total Payment — Lender" KPI
   
2. **Dues by Party Type**: Only party types with outstanding dues appear
   - If supplier dues = 0 → "Dues — Supplier" still shows with ₹0
   
3. **Other Income Sources**: Only sources with data appear
   - If no `fd_interest` income → no "Other Income — FD Interest" KPI

### App Display Logic

```javascript
// CORRECT: Just iterate and display what API returns
kpis.forEach(kpi => {
  renderKPICard(kpi);  // Display ALL KPIs returned
});

// WRONG: Don't filter or hide KPIs in app
// Let backend decide what to return
```

### Zero Value Display

KPIs with value = 0 are **intentionally returned** by API:
- Shows user that module exists but has no data
- User can tap to see drilldown (empty state)
- Maintains consistent card layout

**App should NOT hide zero-value KPIs** - display them with ₹0.

### Module Detection (For Info Display)

If app wants to show "Module not enabled" message:
```javascript
// Check if loan_summaries is empty
if (kpi.drilldown_type === 'loan_aggregate' && kpi.loan_summaries?.length === 0) {
  // Show "No active loans" instead of "Module disabled"
}
```

The API does NOT return a "module_enabled" flag. It returns data or empty arrays.

---

## UI/UX Guidelines

### Color Palette
```javascript
const KPI_PALETTE = [
  { bg: 'linear-gradient(145deg,#f0fdf4,#dcfce7)', accent: '#16a34a', shadow: '34,197,94'  },  // emerald
  { bg: 'linear-gradient(145deg,#eff6ff,#dbeafe)', accent: '#2563eb', shadow: '59,130,246' },  // blue
  { bg: 'linear-gradient(145deg,#f5f3ff,#ede9fe)', accent: '#7c3aed', shadow: '124,58,237' },  // violet
  { bg: 'linear-gradient(145deg,#fffbeb,#fef3c7)', accent: '#d97706', shadow: '245,158,11' },  // amber
  { bg: 'linear-gradient(145deg,#f0fdfa,#ccfbf1)', accent: '#0d9488', shadow: '20,184,166' },  // teal
  { bg: 'linear-gradient(145deg,#fff1f2,#ffe4e6)', accent: '#e11d48', shadow: '244,63,94'  },  // rose
];

const GROUP_STYLES = {
  Revenue:   { accent: '#059669', icon: 'money' },
  Bills:     { accent: '#dc2626', icon: 'receipt' },
  Payments:  { accent: '#2563eb', icon: 'credit-card' },
  Cost:      { accent: '#d97706', icon: 'chart' },
  Profit:    { accent: '#7c3aed', icon: 'trending-up' },
  Dues:      { accent: '#e11d48', icon: 'clock' },
  Salary:    { accent: '#0891b2', icon: 'users' },
  Finance:   { accent: '#ca8a04', icon: 'bank' },
  Income:    { accent: '#16a34a', icon: 'sparkles' },
};
```

### Card Design
- **Border radius**: 18px
- **Shadows**: Multi-layer with accent color
- **Hover effect**: translateY(-4px) + enhanced shadow
- **Top highlight**: 1.5px solid white (raised effect)
- **Bottom border**: 3px solid with accent shadow

### Status Colors
```javascript
const statusColors = {
  positive: { bg: '#f0fdf4', text: '#059669', border: '#bbf7d0' },
  negative: { bg: '#fff1f2', text: '#dc2626', border: '#fecdd3' },
  neutral:  { bg: '#f8fafc', text: '#64748b', border: '#e2e8f0' }
};
```

### Remarks Tags
```javascript
const remarkStyles = {
  DUE:     { bg: '#fef2f2', text: '#dc2626', border: '#fecaca' },
  ADVANCE: { bg: '#f0fdf4', text: '#059669', border: '#bbf7d0' },
  SETTLED: { bg: '#f8fafc', text: '#64748b', border: '#e2e8f0' }
};
```

### Currency Formatting
```javascript
function formatCurrency(value) {
  if (value === 0) return '₹0';
  const abs = Math.abs(value).toLocaleString('en-IN', { maximumFractionDigits: 0 });
  return value < 0 ? `-₹${abs}` : `₹${abs}`;
}
```

### Filter Bar Design
- **Period Dropdown**: Today, This Week, This Month, Last Month, This Quarter, This FY, Custom
- **Site Multi-select**: Dropdown with checkboxes
- **Party Type Filter**: Chip/tag style selection

---

## App Implementation Examples

### Example 1: Fetching Report Data

```javascript
// React Native / Flutter / Any Mobile Framework
async function fetchCompanyReport(token, dateFrom, dateTo) {
  const response = await fetch(
    `${API_BASE}/api/simple-reports/company/detailed-analysis?date_from=${dateFrom}&date_to=${dateTo}`,
    {
      headers: { 
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
      }
    }
  );
  return response.json();
}

// Usage
const report = await fetchCompanyReport(userToken, '2024-04-01', '2024-12-15');
// report.kpis → Array of 40+ KPI objects (all pre-calculated)
// report.site_table → Array of site summary rows (all pre-calculated)
// report.grand_totals → Company totals (all pre-calculated)
```

### Example 2: Displaying KPI Card

```javascript
// App receives this from API:
const kpi = {
  "no": 1,
  "group": "Revenue",
  "label": "Gross Govt Receipt",
  "value": 5000000,           // ← ALREADY CALCULATED BY BACKEND
  "type": "currency"
};

// App just displays:
function KPICard({ kpi }) {
  return (
    <View style={styles.card}>
      <Text style={styles.group}>{kpi.group}</Text>
      <Text style={styles.label}>{kpi.label}</Text>
      <Text style={styles.value}>
        {kpi.type === 'currency' ? formatCurrency(kpi.value) : 
         kpi.type === 'percent' ? `${kpi.value}%` : kpi.value}
      </Text>
    </View>
  );
}

// formatCurrency just adds ₹ symbol and commas - NO calculation!
function formatCurrency(value) {
  if (value === 0) return '₹0';
  const abs = Math.abs(value).toLocaleString('en-IN');
  return value < 0 ? `-₹${abs}` : `₹${abs}`;
}
```

### Example 3: Displaying Site Card (Part B)

```javascript
// App receives this from API:
const site = {
  "site_name": "Site Alpha",
  "total_bill_value": 500000,      // ← ALREADY CALCULATED
  "non_supplier_cost": 100000,     // ← ALREADY CALCULATED
  "total_expense": 650000,         // ← ALREADY CALCULATED
  "status_value": -90000,          // ← ALREADY CALCULATED
  "status": "red"                  // ← ALREADY DETERMINED
};

// App just displays:
function SiteCard({ site }) {
  return (
    <View style={styles.siteCard}>
      <Text>{site.site_name}</Text>
      <Text>Bill Value: {formatCurrency(site.total_bill_value)}</Text>
      <Text>Total Expense: {formatCurrency(site.total_expense)}</Text>
      <Text style={{ color: site.status === 'red' ? '#dc2626' : '#059669' }}>
        Status: {formatCurrency(site.status_value)}
      </Text>
    </View>
  );
}
```

### Example 4: Handling Drilldown

```javascript
// When user taps on a KPI or site metric:
async function handleDrilldown(siteId, field, dateFrom, dateTo) {
  const response = await fetch(
    `${API_BASE}/api/simple-reports/company/partb-drilldown?site_id=${siteId}&field=${field}&date_from=${dateFrom}&date_to=${dateTo}`,
    { headers: { 'Authorization': `Bearer ${token}` } }
  );
  const data = await response.json();
  
  // data.rows → Array of detailed entries (all pre-fetched)
  // data.meta → Summary info (label, formula, total)
  
  // App just displays the rows - NO processing needed
  showDrilldownModal(data);
}
```

### Example 5: Complete Report Screen

```javascript
function CompanyReportScreen() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadReport() {
      const data = await fetchCompanyReport(token, dateFrom, dateTo);
      setReport(data);  // Store EXACTLY what API returns
      setLoading(false);
    }
    loadReport();
  }, []);

  if (loading) return <Spinner />;

  return (
    <ScrollView>
      {/* Period Header - from API */}
      <Text>Report: {report.period.from} to {report.period.to}</Text>
      
      {/* KPI Cards - just map and display */}
      {report.kpis.map(kpi => (
        <KPICard key={kpi.no} kpi={kpi} />
      ))}
      
      {/* Site Cards - just map and display */}
      {report.site_table.map(site => (
        <SiteCard key={site.site_id} site={site} />
      ))}
      
      {/* Grand Total Card - from API */}
      <GrandTotalCard totals={report.grand_totals} />
    </ScrollView>
  );
}
```

---

## Authentication

All endpoints require Bearer token authentication:
```
Authorization: Bearer {jwt_token}
```

The token contains `company_id` which is automatically extracted by `get_current_user` middleware.

---

## Error Handling

| Status | Description |
|--------|-------------|
| 401 | Unauthorized - Invalid/missing token |
| 403 | Forbidden - CEO users blocked |
| 404 | Company/site not found |
| 422 | Validation error - Invalid parameters |

---

## Performance Notes

1. **Indexes exist** on: `company_id`, `site_id`, `party_id`, `bill_date`, `payment_date`, `receipt_date`
2. **Caching**: Consider caching KPI results for 60-120 seconds
3. **Pagination**: Drilldown endpoints return max 500-1000 rows
4. **Date Range**: Limit to maximum 1 year for performance

---

## Testing Credentials

```
Company: Mkt
Code: 5524
Phone: 7004186276
```

---

## Document Version
- **Created**: December 2024
- **Version**: 1.0
- **Author**: E1 Agent for Emergent

---

**END OF SPECIFICATION**
