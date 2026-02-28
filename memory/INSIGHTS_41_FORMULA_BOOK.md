# INSIGHTS_41_FORMULA_BOOK.md
# Company Insights v1 — 41 KPI Frozen Catalog
# Status: CANONICAL SPEC for CS8-S5 freeze
# Date: 2026-02-28

---

## COLLECTION SCHEMA KEY LISTS

### bills
```
id, bill_date, bill_no, bill_type, checked_status, company_id, created_at,
created_by, discount_amount, discount_type, discount_value, grand_total,
gst_amount, gst_percent, labour_charge, line_items[], other_charge,
paid_amount, party_id, party_name, party_type, remarks, site_id,
total_amount, transport_charge, updated_at
```
- `grand_total` = total_amount + labour + transport + other + gst - discount (CANONICAL)
- `total_amount` = SUM(line_items[i].quantity * rate) = base material cost
- `bill_type`: "supplier_bill" | "site_transfer_bill"
- `checked_status`: "unchecked" | "flagged" | "checked"

### payments
```
id, amount, attachments, bank_account_id, bill_references, checked_status,
company_id, created_at, created_by, is_cash, open_count, party_id,
party_type, payment_date, payment_no, payment_type, project_id,
reference_no, remarks, site_id, updated_at
```
- `amount` = single payment value (float)
- `party_type`: stored directly
- `checked_status`: "unchecked" | "checked"

### expenses
```
id, amount, attachments, bank_account_id, category, checked_status,
company_id, created_at, created_by, expense_date, is_cash, party_id,
project_id, remarks, site_id, updated_at
```
- `party_id`: NULL for all records currently (100%)
- `party_type`: NOT stored — requires join via parties
- `category`: "Diesel/Fuel" | "Electrical Petty" | "Labour Misc" | "Misc Petty Cash" | "Plumbing Petty" | "Repair/Maintenance" | "Safety/PPE" | "Salaries" | "Site Office" | "Tools/Consumables" | "Transport" | "Water/Supply"

### challans
```
attachments, challan_date, challan_no, checked_status, company_id,
created_at, created_by, grand_total, gst_amount, id, labour_charge,
line_items[{item_id, item_name, quantity, rate, unit}], other_charge,
party_id, party_type, remarks, site_id, status, total_amount,
transport_charge, updated_at
```
- `status`: "submitted" | "office_edited" | "converted"
- converted = now a bill (exclude from challan totals)

### inventory_stock
```
avg_rate, company_id, id, item_id, item_name, min_stock, quantity,
reorder_level, site_id, unit, value, wp_stage_id
```
- Per-site-per-item rows. `quantity` = authoritative current stock.
- `site_id` = site-scoped (can be OFFICE site)

### parties
```
id, company_id, name, party_type, opening_balance, ...
```
- `party_type`: "supplier" | "subcontractor" | "lender" | "staff"

### bank_accounts
```
id, company_id, balance, bank_name, ...
```

### sites
```
id, company_id, name, status, is_office, code, project_id, ...
```
- `is_office`: boolean (exactly 1 per company = true)
- `status`: "active" | "inactive"

---

## STATUS SEMANTICS (FINAL — P0 LOCK)

| Collection | Include | Exclude |
|---|---|---|
| bills | all checked_status | `bill_type = "site_transfer_bill"` |
| payments | all | none |
| expenses | all | none |
| challans | submitted, office_edited | `status = "converted"` (already counted as bills) |
| inventory_stock | all rows | none (no status field) |
| bank_accounts | all | none |
| sites | all statuses queryable | none |
| parties | all | none |

---

## 41 KPI MASTER TABLE

| ID | kpi_key | Label | Tab | Section | Format | Unit | Compute Source | Real Data Stage | S10A Parity KPI |
|---|---|---|---|---|---|---|---|---|---|
| 1 | total_revenue | Total Revenue | financial | financial_summary | money | INR | Part-B: gross_received + income_from_source | CS8-S2 DONE | ~KPI#1+income |
| 2 | total_expenditure | Total Expenditure | financial | financial_summary | money | INR | Part-B: total_expense | CS8-S2 DONE | ~KPI#1+#5 combined |
| 3 | net_position | Net Position | financial | financial_summary | money | INR | Part-B: status_value | CS8-S2 DONE | ~KPI#9 variant |
| 4 | outstanding_payables | Outstanding Payables | financial | financial_kpis | money | INR | Own: bills agg (grand_total - paid_amount) | CS8-S3 DONE | — |
| 5 | outstanding_receivables | Outstanding Receivables | financial | financial_kpis | money | INR | Part-B: total_bill_value - gross_received | CS8-S3 DONE | ~KPI#9 |
| 6 | cash_in_hand | Cash in Hand | financial | financial_kpis | money | INR | Own: bank_accounts.balance SUM | CS8-S3 DONE | — |
| 7 | total_bills_count | Total Bills | financial | financial_kpis | count | # | Own: bills agg (shared w/ #4) | CS8-S3 DONE | KPI#2 |
| 8 | total_payments_count | Total Payments | financial | financial_kpis | count | # | Own: payments.count_documents | CS8-S3 DONE | KPI#4 |
| 9 | avg_bill_value | Avg Bill Value | financial | financial_kpis | money | INR | Derived: total_bill_value / bills_count | CS8-S3 DONE | — |
| 10 | collection_efficiency_pct | Collection Efficiency | financial | financial_kpis | percent | % | Derived: (gross_received / total_bill_value) * 100 | CS8-S3 DONE | — |
| 11 | cost_ratio_pct | Cost to Revenue Ratio | financial | financial_kpis | percent | % | Derived: (total_expense / total_revenue) * 100 | CS8-S3 DONE | — |
| 12 | transfer_net_effect | Transfer Net Effect | financial | financial_kpis | money | INR | Part-B: transfer_net_effect | CS8-S3 DONE | — |
| 13 | other_cost_total | Other Costs | financial | financial_kpis | money | INR | Part-B: other_cost | CS8-S3 DONE | KPI#13 |
| 14 | active_sites | Active Sites | operational | operational_summary | count | # | Part-B: company_totals.active_sites | CS8-S4 DONE | — |
| 15 | inactive_sites | Inactive Sites | operational | operational_summary | count | # | Own: sites $group by status | CS8-S4 DONE | — |
| 16 | total_parties | Total Parties | operational | operational_summary | count | # | Own: parties.count_documents | CS8-S4 DONE | — |
| 17 | total_challans | Total Challans | operational | operational_summary | count | # | Own: challans $group by status | CS8-S4 DONE | KPI#8 |
| 18 | pending_challans | Pending Challans | operational | operational_summary | count | # | Derived: total - converted | CS8-S4 DONE | — |
| 19 | unchecked_bills | Unchecked Bills | operational | operational_summary | count | # | Own: bills.count_documents(checked_status != checked) | CS8-S4 DONE | — |
| 20 | unchecked_expenses | Unchecked Expenses | operational | operational_summary | count | # | Own: expenses.count_documents(checked_status != checked) | CS8-S4 DONE | — |
| 21 | last_activity_days | Days Since Last Activity | operational | operational_summary | days | days | Own: max(latest bill_date, payment_date) vs today | CS8-S4 DONE | — |
| 22 | avg_payment_days | Avg Payment Days | operational | operational_kpis | days | days | Own: AVG(payment_date - matched_bill_date) via bill_references | CS8-S5 TODO | — |
| 23 | bills_per_month_avg | Bills per Month (avg) | operational | operational_kpis | count | # | Derived: bills_count / months_in_range | CS8-S5 TODO | — |
| 24 | payments_per_month_avg | Payments per Month (avg) | operational | operational_kpis | count | # | Derived: payments_count / months_in_range | CS8-S5 TODO | — |
| 25 | expenses_per_month_avg | Expenses per Month (avg) | operational | operational_kpis | money | INR | Derived: expenses_total / months_in_range | CS8-S5 TODO | — |
| 26 | top_party_outstanding | Top Party Outstanding | operational | operational_kpis | money | INR | Own: bills GROUP BY party_id, SUM(grand_total) - payments, TOP 1 | CS8-S5 TODO | ~KPI#22 |
| 27 | top_site_expenditure | Top Site Expenditure | operational | operational_kpis | money | INR | Own: bills+expenses GROUP BY site_id, TOP 1 | CS8-S5 TODO | ~KPI#25+#27 |
| 28 | stock_items_count | Stock Items Tracked | operational | operational_kpis | count | # | Own: inventory_stock.distinct(item_id).length | CS8-S5 TODO | — |
| 29 | low_stock_alerts | Low Stock Alerts | operational | operational_kpis | count | # | Own: inventory_stock.count(quantity < min_stock) | CS8-S5 TODO | — |
| 30 | challan_conversion_rate | Challan Conversion Rate | operational | operational_kpis | percent | % | Derived: (converted / total_challans) * 100 | CS8-S5 TODO | — |
| 31 | retention_money | Retention Money | adhoc | adhoc_summary | money | INR | Own: TBD (retention field on bills or separate collection) | CS8-S6 TODO | — |
| 32 | bg_amount | Bank Guarantee Amount | adhoc | adhoc_summary | money | INR | Own: TBD (bg_documents collection or site-level field) | CS8-S6 TODO | — |
| 33 | advance_balance | Advance Balance | adhoc | adhoc_summary | money | INR | Own: parties WHERE party_type=supplier, SUM(opening_balance) | CS8-S6 TODO | — |
| 34 | security_deposit | Security Deposit | adhoc | adhoc_summary | money | INR | Own: TBD (deposits collection or site_config) | CS8-S6 TODO | — |
| 35 | overdue_bills_count | Overdue Bills | adhoc | adhoc_summary | count | # | Own: bills WHERE due_date < today AND paid_amount < grand_total | CS8-S6 TODO | — |
| 36 | interest_accrued | Interest Accrued | adhoc | adhoc_kpis | money | INR | Own: loan_schedule SUM(interest) via PARTY_LENDER flag | CS8-S6 TODO | — |
| 37 | overdue_amount | Overdue Amount | adhoc | adhoc_kpis | money | INR | Derived: SUM(grand_total - paid_amount) WHERE overdue | CS8-S6 TODO | — |
| 38 | cash_burn_rate | Cash Burn Rate | adhoc | adhoc_kpis | money | INR/mo | Derived: total_expenditure / months_active | CS8-S6 TODO | — |
| 39 | highest_expense_category | Highest Expense Category | adhoc | adhoc_kpis | text | text | Own: expenses GROUP BY category, TOP 1 by total | CS8-S6 TODO | KPI#38 |
| 40 | expense_category_count | Expense Categories Used | adhoc | adhoc_kpis | count | # | Own: expenses.distinct(category).length | CS8-S6 TODO | — |
| 41 | month_on_month_change | MoM Revenue Change | adhoc | adhoc_kpis | percent | % | Derived: (this_month_billed - last_month_billed) / last_month * 100 | CS8-S6 TODO | — |

---

## DETAILED FORMULAS PER KPI

### Financial Summary (3 KPIs) — CS8-S2 DONE

**KPI #1: total_revenue**
```
Source: Part-B wrapper (compute_partb_site_table)
Formula: round(company_totals.gross_received + company_totals.income_from_source, 2)
DB Queries: 0 (shared Part-B call)
Site_id: APPLIES (Part-B accepts site_ids)
Party_type: IGNORED (Part-B ignores party_type)
Date: bill_date/payment_date in [from, to]
Status: bills excl site_transfer_bill (Part-B canonical)
```

**KPI #2: total_expenditure**
```
Source: Part-B wrapper
Formula: round(company_totals.total_expense, 2)
  total_expense = total_cost + total_daily_kharch (from Part-B)
DB Queries: 0 (shared)
Site/Party/Date/Status: Same as #1
```

**KPI #3: net_position**
```
Source: Part-B wrapper
Formula: round(company_totals.status_value, 2)
  status_value = -(total_expense - gross_received - income_from_source)
DB Queries: 0 (shared)
Site/Party/Date/Status: Same as #1
```

### Financial KPIs (10 KPIs) — CS8-S3 DONE

**KPI #4: outstanding_payables**
```
Source: Own query (bills aggregate)
Pipeline:
  db.bills.aggregate([
    {"$match": {"company_id": CID, "bill_date": {"$gte": FROM, "$lte": TO}}},
    {"$group": {"_id": null, "total_grand": {"$sum": "$grand_total"},
                "total_paid": {"$sum": {"$ifNull": ["$paid_amount", 0]}}, "count": {"$sum": 1}}}
  ])
Formula: round(total_grand - total_paid, 2)
DB Queries: 1
Site_id: NOT applied (current impl). TODO: add when filters come.
Party_type: NOT applied. TODO.
Date: bill_date in [from, to]
Status: No exclusion currently. TODO: exclude site_transfer_bill.
Divide-by-zero: N/A
```

**KPI #5: outstanding_receivables**
```
Source: Part-B wrapper
Formula: round(total_bill_value - gross_received, 2)
DB Queries: 0 (shared)
```

**KPI #6: cash_in_hand**
```
Source: Own query (bank_accounts)
Pipeline: db.bank_accounts.find({"company_id": CID}, {"balance": 1})
Formula: round(SUM(balance), 2)
DB Queries: 1
Site_id: N/A (bank accounts are company-level)
Party_type: N/A
Date: N/A (point-in-time balance)
```

**KPI #7: total_bills_count**
```
Source: Shared with #4 (bills aggregate "count" field)
Formula: int(count)
DB Queries: 0 (shared with #4)
```

**KPI #8: total_payments_count**
```
Source: Own query
Pipeline: db.payments.count_documents({"company_id": CID, "payment_date": {"$gte": FROM, "$lte": TO}})
DB Queries: 1
```

**KPI #9: avg_bill_value**
```
Source: Derived
Formula: round(total_bill_value / bills_count, 2) if bills_count > 0 else 0.0
DB Queries: 0 (from Part-B + #4)
Divide-by-zero guard: if bills_count == 0 → 0.0
```

**KPI #10: collection_efficiency_pct**
```
Source: Derived
Formula: round((gross_received / total_bill_value) * 100, 2) if total_bill_value > 0 else 0.0
DB Queries: 0
Divide-by-zero guard: if total_bill_value == 0 → 0.0
```

**KPI #11: cost_ratio_pct**
```
Source: Derived
Formula: round((total_expense / total_revenue) * 100, 2) if total_revenue > 0 else 0.0
DB Queries: 0
Divide-by-zero guard: if total_revenue == 0 → 0.0
```

**KPI #12: transfer_net_effect**
```
Source: Part-B wrapper
Formula: round(company_totals.transfer_net_effect, 2)
DB Queries: 0
```

**KPI #13: other_cost_total**
```
Source: Part-B wrapper
Formula: round(company_totals.other_cost, 2)
DB Queries: 0
S10A Parity: == KPI#13 (other_total from bills.other_charge). Note: Part-B "other_cost" may differ from S10A #13 if computation varies. Parity verification needed.
```

### Operational Summary (8 KPIs) — CS8-S4 DONE

**KPI #14: active_sites**
```
Source: Part-B wrapper (company_totals.active_sites)
DB Queries: 0 (shared)
Site_id: APPLIES (Part-B)
Party_type: IGNORED (Part-B)
```

**KPI #15: inactive_sites**
```
Source: Own query
Pipeline: db.sites.aggregate([{"$match": {"company_id": CID}}, {"$group": {"_id": "$status", "count": {"$sum": 1}}}])
Formula: status_map.get("inactive", 0)
DB Queries: 1
Site_id: N/A (counting sites themselves)
Party_type: N/A
Date: N/A (current state)
MN-2 Lock: Only counts "inactive". Future lifecycle enums (archived/closed) require registry amendment.
```

**KPI #16: total_parties**
```
Source: Own query
Pipeline: db.parties.count_documents({"company_id": CID})
DB Queries: 1
Site_id: N/A (parties are company-level)
Party_type: N/A
Date: N/A (current state)
```

**KPI #17: total_challans**
```
Source: Own query
Pipeline: db.challans.aggregate([{"$match": {"company_id": CID, "challan_date": {"$gte": FROM, "$lte": TO}}}, {"$group": {"_id": "$status", "count": {"$sum": 1}}}])
Formula: SUM(all status counts)
DB Queries: 1
Date: challan_date in [from, to]
```

**KPI #18: pending_challans**
```
Source: Derived from #17
Formula: total_challans - ch_map.get("converted", 0)
  pending = submitted + office_edited (= all EXCEPT converted)
DB Queries: 0 (shared with #17)
```

**KPI #19: unchecked_bills**
```
Source: Own query
Pipeline: db.bills.count_documents({"company_id": CID, "checked_status": {"$ne": "checked"}})
DB Queries: 1
Date: N/A (all-time count of unchecked)
```

**KPI #20: unchecked_expenses**
```
Source: Own query
Pipeline: db.expenses.count_documents({"company_id": CID, "checked_status": {"$ne": "checked"}})
DB Queries: 1
Date: N/A
```

**KPI #21: last_activity_days**
```
Source: Own query (2 queries)
Pipeline:
  latest_bill = db.bills.find({"company_id": CID}).sort("bill_date", -1).limit(1)
  latest_pay = db.payments.find({"company_id": CID}).sort("payment_date", -1).limit(1)
Formula: (today_IST - max(latest_bill_date, latest_payment_date)).days
DB Queries: 2
MN-1 Lock: Uses server date. IST-strict = ZoneInfo("Asia/Kolkata") when needed.
```

### Operational KPIs (9 KPIs) — CS8-S5 TODO

**KPI #22: avg_payment_days**
```
Source: Own query
Logic: For payments with bill_references, compute AVG(payment_date - bill.bill_date)
  1. Find payments with non-empty bill_references
  2. For each, look up referenced bill's bill_date
  3. Compute days between
  4. AVG across all
Pipeline: payments with $lookup to bills via bill_references.bill_id
DB Queries: 1-2 (payments + bills lookup)
Divide-by-zero: if no matched pairs → null
```

**KPI #23: bills_per_month_avg**
```
Source: Derived
Formula: round(total_bills_count / months_in_range, 1)
  months_in_range = max(1, (to_date - from_date).days / 30)
DB Queries: 0 (from #7)
Divide-by-zero: if months == 0 → use 1
```

**KPI #24: payments_per_month_avg**
```
Source: Derived
Formula: round(total_payments_count / months_in_range, 1)
DB Queries: 0 (from #8)
```

**KPI #25: expenses_per_month_avg**
```
Source: Derived
Formula: round(total_expenditure / months_in_range, 2)
  Note: Uses total_expenditure (#2) which includes expenses. Alternatively use expenses-only total.
DB Queries: 0
```

**KPI #26: top_party_outstanding**
```
Source: Own query
Pipeline:
  db.bills.aggregate([
    {"$match": {"company_id": CID, "bill_type": {"$ne": "site_transfer_bill"}}},
    {"$group": {"_id": "$party_id", "billed": {"$sum": "$grand_total"}}},
    {"$sort": {"billed": -1}}, {"$limit": 1}
  ])
  + db.payments.aggregate([{"$match": {"company_id": CID}}, {"$group": {"_id": "$party_id", "paid": {"$sum": "$amount"}}}])
  Merge: outstanding = billed - paid, TOP 1
DB Queries: 2
Status: excl site_transfer_bill
```

**KPI #27: top_site_expenditure**
```
Source: Own query
Pipeline:
  db.bills.aggregate([...GROUP BY site_id, SUM grand_total...])
  + db.expenses.aggregate([...GROUP BY site_id, SUM amount...])
  Merge: total_spend per site = billed + expenses, TOP 1
DB Queries: 2
Status: bills excl site_transfer_bill
```

**KPI #28: stock_items_count**
```
Source: Own query
Pipeline: len(await db.inventory_stock.distinct("item_id", {"company_id": CID}))
DB Queries: 1
Site_id: if filtered, count items for that site only
```

**KPI #29: low_stock_alerts**
```
Source: Own query
Pipeline: db.inventory_stock.count_documents({"company_id": CID, "$expr": {"$lt": ["$quantity", "$min_stock"]}})
  Counts items where current qty < min_stock threshold
DB Queries: 1
Note: min_stock=0 or missing → excluded from alert count
```

**KPI #30: challan_conversion_rate**
```
Source: Derived from #17 data
Formula: round((converted_count / total_challans) * 100, 2) if total > 0 else 0.0
DB Queries: 0 (from #17 pipeline)
Divide-by-zero: if total_challans == 0 → 0.0
```

### Adhoc Summary (5 KPIs) — CS8-S6 TODO

**KPI #31: retention_money**
```
Source: TBD
Logic: Sum of retention amounts held back from bills/payments.
  Depends on: retention_amount field on bills (if exists) or separate retention collection.
DB Queries: TBD (1 likely)
Note: May require schema investigation. If field doesn't exist → placeholder until feature lands.
```

**KPI #32: bg_amount**
```
Source: TBD
Logic: Sum of bank guarantee amounts across active sites.
  Depends on: bg_documents collection or site-level bg_amount field.
DB Queries: TBD (1 likely)
Note: May require schema investigation.
```

**KPI #33: advance_balance**
```
Source: Own query
Pipeline: db.parties.aggregate([
  {"$match": {"company_id": CID, "opening_balance": {"$gt": 0}}},
  {"$group": {"_id": null, "total": {"$sum": "$opening_balance"}}}
])
DB Queries: 1
Party_type: Can filter by type if needed
```

**KPI #34: security_deposit**
```
Source: TBD
Logic: Sum of security deposits across sites/contracts.
DB Queries: TBD
Note: May require schema investigation.
```

**KPI #35: overdue_bills_count**
```
Source: Own query
Logic: Bills where due_date < today AND paid_amount < grand_total
  Depends on: due_date field on bills (if exists). If not → derive from bill_date + payment_terms.
DB Queries: 1
Note: If due_date field missing → placeholder until feature.
```

### Adhoc KPIs (6 KPIs) — CS8-S6 TODO

**KPI #36: interest_accrued**
```
Source: Own query (via PARTY_LENDER flag)
Logic: SUM(interest) from loan_schedule collection.
  Gated by: PARTY_LENDER_INTEREST_CANONICAL_V2 (ENABLED)
DB Queries: 1
```

**KPI #37: overdue_amount**
```
Source: Derived from #35 query
Formula: SUM(grand_total - paid_amount) for overdue bills
DB Queries: 0 (shared with #35)
```

**KPI #38: cash_burn_rate**
```
Source: Derived
Formula: round(total_expenditure / months_active, 2)
  months_active = company age in months (from first transaction)
DB Queries: 0 (from #2) or 1 (to find earliest transaction)
Divide-by-zero: if months == 0 → total_expenditure (assume 1 month)
```

**KPI #39: highest_expense_category**
```
Source: Own query
Pipeline: db.expenses.aggregate([
  {"$match": {"company_id": CID, "expense_date": {"$gte": FROM, "$lte": TO}}},
  {"$group": {"_id": "$category", "total": {"$sum": "$amount"}}},
  {"$sort": {"total": -1}}, {"$limit": 1}
])
Formula: result[0]._id (category name)
DB Queries: 1
S10A Parity: Same pipeline as KPI#38/39 expense_analysis (top category)
```

**KPI #40: expense_category_count**
```
Source: Own query
Pipeline: len(await db.expenses.distinct("category", {"company_id": CID}))
DB Queries: 1
```

**KPI #41: month_on_month_change**
```
Source: Derived
Formula:
  this_month_billed = SUM(bills.grand_total) WHERE bill_date in current month
  last_month_billed = SUM(bills.grand_total) WHERE bill_date in previous month
  change = round(((this_month - last_month) / last_month) * 100, 2) if last_month > 0 else 0.0
DB Queries: 1 (bills GROUP BY month, last 2 months)
Divide-by-zero: if last_month == 0 → 0.0
Status: excl site_transfer_bill
```

---

## ENDPOINT / COMPUTE MAPPING

| KPI IDs | Endpoint | Compute | Flag Gate |
|---|---|---|---|
| 1-3 | insights_v1 | _build_financial_summary (Part-B shared) | FF_DASH_INSIGHTS_V1 + FF_DASH_INSIGHTS_V1_REALDATA_S1 |
| 4-13 | insights_v1 | _build_financial_kpis (Part-B + 3 own queries) | FF_DASH_INSIGHTS_V1 + FF_DASH_INSIGHTS_V1_REALDATA_S2 |
| 14-21 | insights_v1 | _build_operational_summary (Part-B + 7 own queries) | FF_DASH_INSIGHTS_V1 + FF_DASH_INSIGHTS_V1_REALDATA_O1 |
| 22-30 | insights_v1 | _build_operational_kpis (TODO) | FF_DASH_INSIGHTS_V1 + FF_DASH_INSIGHTS_V1_REALDATA_O2 (new) |
| 31-35 | insights_v1 | _build_adhoc_summary (TODO) | FF_DASH_INSIGHTS_V1 + FF_DASH_INSIGHTS_V1_REALDATA_A1 (new) |
| 36-41 | insights_v1 | _build_adhoc_kpis (TODO) | FF_DASH_INSIGHTS_V1 + FF_DASH_INSIGHTS_V1_REALDATA_A2 (new) |

### S10A Section Endpoints (KPI 30-45 reports — separate from Insights)
| KPI IDs | S10A Endpoint | Flag |
|---|---|---|
| S10A #30-33 | /api/report/company/v1/section/monthly_trend | FF_REPORT_SECTIONS_V1 |
| S10A #34-37 | /api/report/company/v1/section/outstanding | FF_REPORT_SECTIONS_V1 |
| S10A #38-41 | /api/report/company/v1/section/expense_analysis | FF_REPORT_SECTIONS_V1 |
| S10A #42-45 | /api/report/company/v1/section/stock_overview | FF_REPORT_SECTIONS_V1 |

---

## PARITY MAP: S10A vs Part-B vs Insights-only

| Insights KPI | S10A KPI | Source Match | Parity Rule |
|---|---|---|---|
| #1 total_revenue | ~KPI#1 bills_total + income | PARTIAL | Insights includes income_from_source; S10A #1 is bills-only |
| #2 total_expenditure | ~KPI#1+#5 | PARTIAL | Insights = Part-B total_expense; S10A = separate sums |
| #3 net_position | ~KPI#9 | PARTIAL | Different formula basis |
| #5 outstanding_receivables | KPI#9 net_outstanding | CLOSE | Insights = billed-received; S10A = billed-paid |
| #7 total_bills_count | KPI#2 bills_count | YES | Must match for same date range |
| #8 total_payments_count | KPI#4 payments_count | YES | Must match |
| #13 other_cost_total | KPI#13 other_total | VERIFY | Part-B "other_cost" vs S10A SUM(bills.other_charge) |
| #17 total_challans | KPI#8 challans_count | PARTIAL | Insights = by status; S10A = by date range. Both exclude converted per P0 lock. |
| #26 top_party_outstanding | KPI#22 party_outstanding | YES | Same logic, Insights takes TOP 1 |
| #39 highest_expense_category | KPI#38 exp_category | YES | Same pipeline, Insights takes TOP 1 |
| All other Insights KPIs | — | INSIGHTS-ONLY | No S10A equivalent |

---

## FILTER APPLICABILITY PER KPI

| KPI ID | site_id | party_type | from/to date |
|---|---|---|---|
| 1-3 | Part-B (yes) | Part-B (ignored) | bill_date/payment_date |
| 4 | TODO | TODO | bill_date |
| 5 | Part-B (yes) | Part-B (ignored) | bill_date |
| 6 | N/A (company-level) | N/A | N/A (point-in-time) |
| 7 | TODO | TODO | bill_date |
| 8 | TODO | TODO | payment_date |
| 9-11 | Derived (inherits) | Derived | Derived |
| 12-13 | Part-B (yes) | Part-B (ignored) | bill_date |
| 14 | Part-B (yes) | Part-B (ignored) | N/A |
| 15 | N/A (counting sites) | N/A | N/A |
| 16 | N/A (company-level) | N/A | N/A |
| 17-18 | TODO | N/A | challan_date |
| 19 | TODO | N/A | N/A (all-time) |
| 20 | TODO | N/A | N/A (all-time) |
| 21 | N/A | N/A | N/A (latest entry) |
| 22 | TODO | TODO | payment_date |
| 23-25 | Derived | Derived | from/to |
| 26 | TODO | direct $match | bill_date |
| 27 | YES | N/A | bill_date + expense_date |
| 28-29 | YES | N/A | N/A (point-in-time) |
| 30 | Derived | N/A | challan_date |
| 31-35 | TBD | TBD | TBD |
| 36 | N/A | N/A | TBD |
| 37 | Derived | Derived | Derived |
| 38 | Derived | Derived | Derived |
| 39 | YES | allowed_party_ids | expense_date |
| 40 | N/A | N/A | N/A |
| 41 | TODO | TODO | bill_date (current+prev month) |

---

## UI THEME KEY MAPPING (for registry)

| KPI ID | theme_key | category_label | category_icon | badge_color | accent_color |
|---|---|---|---|---|---|
| 1 | green | REVENUE | trending-up | #059669 | #10B981 |
| 2 | red | EXPENSE | trending-down | #DC2626 | #EF4444 |
| 3 | blue | NET | scale | #2563EB | #3B82F6 |
| 4 | amber | PAYABLES | alert-circle | #D97706 | #F59E0B |
| 5 | purple | RECEIVABLES | inbox | #7C3AED | #8B5CF6 |
| 6 | teal | CASH | wallet | #0D9488 | #14B8A6 |
| 7 | sky | BILLS | file-text | #0284C7 | #0EA5E9 |
| 8 | indigo | PAYMENTS | credit-card | #4F46E5 | #6366F1 |
| 9 | mint | AVG BILL | calculator | #059669 | #34D399 |
| 10 | emerald | EFFICIENCY | percent | #047857 | #10B981 |
| 11 | rose | COST RATIO | pie-chart | #BE123C | #F43F5E |
| 12 | slate | TRANSFERS | repeat | #475569 | #64748B |
| 13 | orange | OTHER COST | plus-circle | #C2410C | #F97316 |
| 14 | green | SITES | map-pin | #059669 | #10B981 |
| 15 | gray | SITES | map-pin-off | #6B7280 | #9CA3AF |
| 16 | blue | PARTIES | users | #2563EB | #3B82F6 |
| 17 | amber | CHALLANS | clipboard | #D97706 | #F59E0B |
| 18 | orange | CHALLANS | clock | #C2410C | #F97316 |
| 19 | red | UNCHECKED | alert-triangle | #DC2626 | #EF4444 |
| 20 | rose | UNCHECKED | alert-triangle | #BE123C | #F43F5E |
| 21 | purple | ACTIVITY | activity | #7C3AED | #8B5CF6 |
| 22 | teal | PAYMENTS | hourglass | #0D9488 | #14B8A6 |
| 23 | sky | VOLUME | bar-chart-2 | #0284C7 | #0EA5E9 |
| 24 | indigo | VOLUME | bar-chart-2 | #4F46E5 | #6366F1 |
| 25 | mint | VOLUME | bar-chart-2 | #059669 | #34D399 |
| 26 | red | OUTSTANDING | alert-circle | #DC2626 | #EF4444 |
| 27 | amber | SITES | building | #D97706 | #F59E0B |
| 28 | blue | STOCK | package | #2563EB | #3B82F6 |
| 29 | red | STOCK ALERT | alert-octagon | #DC2626 | #EF4444 |
| 30 | emerald | CONVERSION | check-circle | #047857 | #10B981 |
| 31 | purple | RETENTION | lock | #7C3AED | #8B5CF6 |
| 32 | teal | GUARANTEE | shield | #0D9488 | #14B8A6 |
| 33 | blue | ADVANCE | arrow-up-circle | #2563EB | #3B82F6 |
| 34 | indigo | DEPOSIT | key | #4F46E5 | #6366F1 |
| 35 | orange | OVERDUE | clock | #C2410C | #F97316 |
| 36 | amber | INTEREST | percent | #D97706 | #F59E0B |
| 37 | red | OVERDUE | alert-circle | #DC2626 | #EF4444 |
| 38 | rose | BURN RATE | flame | #BE123C | #F43F5E |
| 39 | green | EXPENSE CAT | folder | #059669 | #10B981 |
| 40 | sky | CATEGORIES | grid | #0284C7 | #0EA5E9 |
| 41 | emerald | MOM CHANGE | trending-up | #047857 | #10B981 |

---

## IMPLEMENTATION STATUS SUMMARY

| Stage | Section | KPIs | Status | Flag |
|---|---|---|---|---|
| CS8-S2 | financial_summary | #1-3 | DONE (real data) | FF_DASH_INSIGHTS_V1_REALDATA_S1 |
| CS8-S3 | financial_kpis | #4-13 | DONE (real data) | FF_DASH_INSIGHTS_V1_REALDATA_S2 |
| CS8-S4 | operational_summary | #14-21 | DONE (real data) | FF_DASH_INSIGHTS_V1_REALDATA_O1 |
| CS8-S5 | operational_kpis | #22-30 | TODO (placeholder) | FF_DASH_INSIGHTS_V1_REALDATA_O2 |
| CS8-S6 | adhoc_summary | #31-35 | TODO (placeholder) | FF_DASH_INSIGHTS_V1_REALDATA_A1 |
| CS8-S6 | adhoc_kpis | #36-41 | TODO (placeholder) | FF_DASH_INSIGHTS_V1_REALDATA_A2 |

### DB Query Budget (all flags ON)
| Component | Queries | Notes |
|---|---|---|
| Part-B shared call | 12 | Called ONCE for #1-3, #5, #12-14 |
| Financial KPIs extra | 3 | bills agg, bank_accounts, payments count |
| Operational Summary extra | 7 | sites, parties, challans, bills unchecked, expenses unchecked, 2x last activity |
| Operational KPIs extra (est) | 5-7 | avg_payment_days, top_party, top_site, stock count, low_stock |
| Adhoc Summary extra (est) | 3-5 | retention, bg, advance, security, overdue |
| Adhoc KPIs extra (est) | 3-4 | interest, expense category, MoM |
| **Total (estimated all 41)** | **33-38** | Budget: ≤ 50 |
