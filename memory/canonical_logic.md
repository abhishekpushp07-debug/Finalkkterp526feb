# Site Pe ERP — Canonical Logic Reference
> Single source of truth for all data sources, formulas, and business rules.
> All reports MUST use these definitions. Do not deviate.

---

## 1. Collections (MongoDB) — Source of Truth

| Module | Collection | Primary Date Field | Amount Field |
|--------|-----------|-------------------|--------------|
| Challans | `challans` | `challan_date` | `grand_total` |
| Bills | `bills` | `bill_date` | `grand_total` or `total_amount` |
| Payments | `payments` | `payment_date` | `amount` |
| Daily Kharch | `expenses` | `expense_date` | `amount` |
| Salary Expense | `expenses` WHERE `expense_type='salary'` | `expense_date` | `amount` |
| Salary Payments | `salary_payments` | `payment_date` | `amount` |
| Govt Receipts | `govt_receipts` | `receipt_date` | `gross_amount` / `net_amount` |
| Site Transfers | `site_transfers_v2` | `transfer_date` | `total_amount` |
| Roznamcha/Wallet | `roznamcha_expenses` | `expense_date` or `entry_date` | `amount` |
| Other Income | `other_income` | `income_date` | `total_amount` |
| Loans | `loans_v2` | `start_date` | `loan_amount` |
| Loan Disbursements | `loan_disbursements_v2` | `date` | `amount` |
| Loan Payments | `loan_payments_v2` | `date` | `amount_total`, `allocation_interest`, `allocation_principal` |
| Loan Schedule | `loan_schedule_v2` | `period_end_date` | `interest_due_final` |
| P2 Deals | `p2_deals` | `deal_date` | `bill_amount`, `commission_amount`, `net_receivable_amount` |
| Fixed Deposits | `fd_master` | `start_date` | `principal_amount` |
| Bank Guarantees | `bg_master` | `issue_date` | `bg_amount` |
| Inventory GRN | `grn_headers` + `grn_line_items` | `grn_date` | computed |
| Inventory Stock | `inventory_stock` | — | `quantity`, `value` |
| Stock Transactions | `stock_transactions` | `txn_date` | `total_amount` |
| Work Programme | `wp_stage`, `wp_site_config` | — | — |
| Parties | `parties` | — | — |
| Sites | `sites` | — | — |
| Items (Inventory) | `items` | — | — |

---

## 2. Bill Types (canonical)

```python
BILL_TYPES = {
    'supplier_bill':       'Supplier',
    'subcontractor_bill':  'Subcontractor',
    'labour_bill':         'Labour',
    'staff_claim':         'Staff Claim',
    'office_expense':      'Office Expense',
    'site_transfer_bill':  'Site Transfer',  # EXCLUDE from P&L totals
}
```

**Rule**: When computing "Total Supplier Bills" for Company Report KPI #7:
- Filter: `bill_type != 'site_transfer_bill'`
- Use `grand_total` (with tax/discount) not `total_amount` (subtotal)

---

## 3. Payment Party Types (canonical)

```python
PAYMENT_TYPES = ['supplier', 'subcontractor', 'labour_contractor', 'staff', 'lender', 'other']
```

**Rule for Non-Supplier Payments** (Company Report Part B):
- Filter: `party_type != 'supplier'`
- Reason: Supplier payments settle bills — bills already captured separately

---

## 4. Site Status (canonical formula)

Used in: Company Report Part B site cards, Summary Report

```
Total Cost = Non-Supplier Payments + Other Expense
Total Expense = Bill Value + Total Cost

IF Transfer Net >= 0 (GREEN — site received more than sent):
  Status = (Cheque Received + Income from Source + Transfer Net) − Total Expense

IF Transfer Net < 0 (RED — site sent more):
  Status = (Cheque Received + Income from Source) − (Total Expense + |Transfer Net|)
```

---

## 5. Other Expense (canonical — matches sidebar module)

Site-tagged components:
- Daily Kharch: `db.expenses` WHERE `expense_type != 'salary'`
- Salary Expense: `db.expenses` WHERE `expense_type = 'salary'`
- Roznamcha/Wallet: `db.roznamcha_expenses`
- P2 Commission: `db.p2_deals.commission_amount` (site-tagged)

Company-level only (not distributable to sites):
- Loan Interest Accrued: `db.loan_schedule_v2.interest_due_final`
- BG Charges: `db.bg_expenses.amount`

---

## 6. Revenue (canonical)

```
Gross Govt Receipt  = SUM(govt_receipts.gross_amount) for active sites
TDS Deduction       = SUM(govt_receipts.tds_deduction)
GST Deduction       = SUM(govt_receipts.gst_deduction)
Retention           = SUM(govt_receipts.retention_deduction)
Other Deductions    = SUM(govt_receipts.other_deduction)
Net Govt Receipt    = Gross - TDS - GST - Retention - Other

Other Income        = SUM(other_income.total_amount)
Total Revenue       = Net Govt Receipt + Other Income
```

---

## 7. P&L Formula (canonical)

```
Gross Profit = Net Govt Receipt
             − Bills (excl. office site)
             − Non-Supplier Payments (excl. office site)
             − Other Expense (excl. office site, site-level only)
             − Loan Interest Accrued
             − BG Charges

Net Profit   = Total Revenue (= Net Govt + Other Income)
             − Total Bills (all sites incl. office)
             − Non-Supplier Payments (all sites)
             − Company Other Expense (DK+Sal+Wallet+P2+Interest+BG)
```

---

## 8. Active Sites Rule

- Active sites: `db.sites WHERE status = 'active'`
- Office site: `site.is_office = True` — excluded from Gross Profit calculation but included in Net Profit
- All KPIs use ACTIVE sites only (never closed/inactive sites)

---

## 9. Interest (canonical)

Primary source: `loan_schedule_v2.interest_due_final` (accrual basis)
Fallback: `interest_entries.interest_due` (old module)

Always use ACCRUED interest for P&L (not cash-paid interest).

---

## 10. Salary (canonical)

Two collections used:
- `salary_payments` — actual payments made to staff
- `expenses` WHERE `expense_type='salary'` — expense entries linked to salary slips

For P&L Total Salary Cost → use `salary_payments.amount` (actual cash outflow)

---

## 11. Site Transfers (canonical)

Transfer accounting creates **two entries** per transfer in `transfer_accounting`:
- `income_from_transfer` → for the site that SENT materials (they lose stock, gain money)
- `cost_from_transfer`   → for the site that RECEIVED materials (they gain stock, incur cost)

Transfer NET per site = Sent Value − Received Value
- Positive = net income to that site (received less than sent, so they have income)

Wait, actually:
- `transfer_sent_by_site[src]` = total value sent FROM this site
- `transfer_recv_by_site[dst]` = total value received BY this site
- Transfer Net = sent − received
  - If positive: site SENT more than received → net expense to the site (they gave away more)
  - If negative: site RECEIVED more than sent → net income to the site

In company report code: `s_transfer_net = round(s_sent - s_recv, 2)`
- When s_transfer_net > 0 (sent > received) → treated as expense: `t_exp = s_transfer_net`
- When s_transfer_net < 0 (received > sent) → treated as income: `t_inc = abs(s_transfer_net)`

**Status formula uses Transfer NET as:**
- GREEN (transfer_net >= 0 means received more) → add to income side
- RED (transfer_net < 0 means sent more) → add to expense side

---

## 12. Inventory (canonical)

- Stock per site: `inventory_stock.quantity` and `inventory_stock.value`
- Transactions: `stock_transactions` (GRN=inward, Consumption=outward, Transfer=move)
- Items master: `items` collection (company_id scoped)
- **Real Stock Status**: Uses `wp-reports/real-stock-status` endpoint

---

## 13. Checking Status (canonical)

All transactional documents have `checked_status` field:
- `'unchecked'` — default, needs verification
- `'checked'` — verified by authorized user

**Rule**: Reports showing financial totals should allow filter by checked_status.

---

## 14. Date Range (canonical — Indian Financial Year)

Default period for all company reports:
```python
FY_START = f"{year if month >= 4 else year-1}-04-01"  # April 1
FY_END   = current_date
```

Presets:
- This FY: Apr 1 → today
- This Year (CY): Jan 1 → today
- Last 2 Years: 2 years ago → today
- Last 3 Years: 3 years ago → today
- All Time: no filter
- Custom: user-specified

---

## 15. Party-wise Dues (canonical)

```
Due per party = SUM(bills to party) − SUM(payments to party)
```
Where Due > 0 → we owe them  
Where Due < 0 → they owe us (advance paid)

---

## 16. Modules Frozen (DO NOT modify internals)

- Real Stock Status (`real_stock_status.py`, `RealStockStatusPage.js`)
- Salary Module (`salary.py`, `salary_v2.py`, `salary_ctc_reports.py`, `SalaryModulePage.js`)

---

## 17. Multi-tenant Rule

ALL queries MUST include `company_id` filter. Never query without it.

---

## 18. Report Theme (Company Report Inner Theme)

All report UIs must use:
- Background: `linear-gradient(160deg,#f8fafc,#f1f5f9,#e2e8f0)`
- Cards: `FloatCard` from `/app/frontend/src/components/Theme.jsx`
- Section labels: `SectionLabel` component
- Deep purple grand total rows: `linear-gradient(135deg,#1e1b4b,#312e81)`
- PALETTE colors for variety
- Table column headers: teal/accent colored, uppercase, small
