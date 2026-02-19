# Golden Dataset — Expected Outputs
> Company: GOLDEN_CO (synthetic, deterministic)
> These numbers are manually computed and must ALWAYS match ERP output.
> If ERP output differs → BUG.

---

## Setup: GOLDEN_CO Data

### Company
- Name: Golden Test Co
- Sites: Site-A (project), Site-B (project), Site-C (office)
- Period: FY 2025-26

### Transactions (Summary)
| Type | Amount | Notes |
|------|--------|-------|
| Govt Receipts (gross) | ₹50,00,000 | Site-A: 30L, Site-B: 20L |
| Govt Receipts (TDS 2%) | ₹1,00,000 | |
| Govt Receipts (net) | ₹49,00,000 | |
| Supplier Bills | ₹20,00,000 | excl. transfer bills |
| Labour Bills | ₹5,00,000 | |
| Subcon Bills | ₹3,00,000 | |
| Site Transfer Bills | ₹2,00,000 | **EXCLUDED from P&L** |
| Payments to Suppliers | ₹15,00,000 | |
| Payments to Labour | ₹4,00,000 | |
| Salary (Salary Module) | ₹2,00,000 | 2 staff members |
| Daily Kharch | ₹50,000 | |
| Loan Interest (accrued) | ₹30,000 | 1 loan, 10L principal |
| BG Charges | ₹20,000 | Site-A |
| Roznamcha | ₹10,000 | |
| Other Income | ₹1,00,000 | |

---

## Expected KPIs

### Revenue
```
Net Govt Receipts  = 49,00,000
Other Income       = 1,00,000
Total Revenue      = 50,00,000
```

### Expenses
```
Supplier Bills (accrual)      = 20,00,000 + 5,00,000 + 3,00,000 = 28,00,000
Non-Supplier Payments (cash)  = 15,00,000 + 4,00,000 = 19,00,000
Daily Kharch                  = 50,000
Salary (Salary Module)        = 2,00,000
Loan Interest                 = 30,000
BG Charges                    = 20,000
Roznamcha                     = 10,000
Total Overhead                = 3,10,000
Total Expense                 = 28,00,000 + 19,00,000 + 3,10,000 = 50,10,000
```

### Profit
```
Gross Profit = Revenue - Supplier Bills - Non-Sup Payments - DK
             = 50,00,000 - 28,00,000 - 19,00,000 - 50,000
             = 2,50,000

Net Profit   = Revenue - Total Expense
             = 50,00,000 - 50,10,000
             = -10,000 (loss)
```

---

## Expected Party Outstanding (Supplier 1)
```
Bills (grand_total)   = 12,00,000
Payments              =  8,00,000
Opening Balance (Dr)  =  1,00,000
Due                   =  5,00,000
```

## Expected Lender Interest
```
Loan Principal     = 10,00,000
Interest Accrued   =    30,000   (loan_schedule_v2)
Interest Paid      =         0
Interest Due       =    30,000
```

---

## Reconciliation Rules

1. `company_report.total_revenue == d3_net_profit.tiles.gross_profit + d3_net_profit.tiles.overhead + d3_net_profit.tiles.interest + net_profit`
2. `r11_outstanding_payables.total_outstanding == sum(r41_outstanding_summary.payable_rows)`
3. `r2_bills_analysis.external_bills_total == supplier_bills + labour_bills + subcon_bills` (no transfers)
4. `c5_lender_interest.total_interest_due == loan_schedule_v2.SUM(interest_due_final)`
