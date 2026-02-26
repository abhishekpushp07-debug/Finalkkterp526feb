# S9H — Index List for Snapshot Pipelines

## Existing Indexes (from STEP 8) — Sufficient for All Snapshot Pipelines

### bills (11 indexes)
- `bills_co_billno`: [('company_id', 1), ('bill_no', 1)]
- `bills_co_checkstatus_date`: [('company_id', 1), ('checked_status', 1), ('bill_date', -1)]
- `bills_co_date`: [('company_id', 1), ('bill_date', -1), ('_id', -1)]
- `bills_co_party_date`: [('company_id', 1), ('party_id', 1), ('bill_date', -1), ('_id', -1)]
- `bills_co_site_date`: [('company_id', 1), ('site_id', 1), ('bill_date', -1), ('_id', -1)]
- `bills_co_site_status_date`: [('company_id', 1), ('site_id', 1), ('checked_status', 1), ('bill_date', -1)]
- `bills_id_unique`: [('id', 1)]
- `bills_pending_fast`: [('company_id', 1), ('bill_date', -1)]
- `company_id_1_bill_date_1_site_id_1`: [('company_id', 1), ('bill_date', 1), ('site_id', 1)]
- `company_id_1_checked_status_1`: [('company_id', 1), ('checked_status', 1)]

### payments (9 indexes)
- `company_id_1_checked_status_1`: [('company_id', 1), ('checked_status', 1)]
- `company_id_1_payment_date_1_site_id_1`: [('company_id', 1), ('payment_date', 1), ('site_id', 1)]
- `payments_co_checkstatus_date`: [('company_id', 1), ('checked_status', 1), ('payment_date', -1)]
- `payments_co_party_date`: [('company_id', 1), ('party_id', 1), ('payment_date', -1), ('_id', -1)]
- `payments_co_payno`: [('company_id', 1), ('payment_no', 1)]
- `payments_co_site_date`: [('company_id', 1), ('site_id', 1), ('payment_date', -1), ('_id', -1)]
- `payments_id_unique`: [('id', 1)]
- `payments_pending_fast`: [('company_id', 1), ('payment_date', -1)]

### expenses (7 indexes)
- `company_id_1_checked_status_1`: [('company_id', 1), ('checked_status', 1)]
- `company_id_1_expense_date_1_site_id_1`: [('company_id', 1), ('expense_date', 1), ('site_id', 1)]
- `expenses_co_checkstatus_date`: [('company_id', 1), ('checked_status', 1), ('expense_date', -1)]
- `expenses_co_site_date`: [('company_id', 1), ('site_id', 1), ('expense_date', -1), ('_id', -1)]
- `expenses_id_unique`: [('id', 1)]
- `expenses_pending_fast`: [('company_id', 1), ('expense_date', -1)]

### challans (10 indexes)
- `challans_co_challano`: [('company_id', 1), ('challan_no', 1)]
- `challans_co_checkstatus_date`: [('company_id', 1), ('checked_status', 1), ('challan_date', -1)]
- `challans_co_party_date`: [('company_id', 1), ('party_id', 1), ('challan_date', -1)]
- `challans_co_site_date`: [('company_id', 1), ('site_id', 1), ('challan_date', -1), ('_id', -1)]
- `challans_co_status_date`: [('company_id', 1), ('status', 1), ('challan_date', -1)]
- `challans_id_unique`: [('id', 1)]
- `challans_pending_fast`: [('company_id', 1), ('challan_date', -1)]
- `company_id_1_challan_date_1_site_id_1`: [('company_id', 1), ('challan_date', 1), ('site_id', 1)]
- `company_id_1_checked_status_1`: [('company_id', 1), ('checked_status', 1)]

## New Indexes Required: NONE
All snapshot aggregation pipelines are covered by existing STEP 8 compound indexes.