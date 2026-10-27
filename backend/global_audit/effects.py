"""Read-only source links. Never creates/mirrors transactions or invents totals."""
from deps import db
from access_control.record_scope import can_view, authorized_record
from global_audit.service import clean

# Each tuple: collection, source-reference field, visible resource, display title.
LINKS = {
    "equipment": [("equipment_assignments", "equipment_id", "masters.equipment", "Dated site assignments"),
                  ("expenses", "equipment_id", "finance.expense", "Source-linked equipment charges")],
    "bills": [("stock_transactions", "source_bill_id", "operations.inventory", "Stock receipts"),
              ("payments", "bill_references", "finance.payment", "Linked payments"),
              ("bill_withholding_remittances", "bill_id", "operations.supplier_settlements", "Deduction remittances")],
    "challans": [("stock_transactions", "source_challan_id", "operations.inventory", "Stock receipts"),
                 ("bills", "source_challan_id", "finance.bill", "Converted bills")],
    "salary_slips": [("salary_payments", "slip_id", "finance.salary", "Payroll payments"),
                     ("payments", "source_salary_slip_id", "finance.payment", "Linked cash postings"),
                     ("staff_advance_settlements", "salary_slip_id", "finance.advance", "Advance recoveries")],
    "loans_v2": [("loan_disbursements_v2", "loan_id", "finance.loan", "Dated drawdowns"),
                 ("loan_payments_v2", "loan_id", "finance.loan", "Principal / interest payments"),
                 ("payments", "source_loan_id", "finance.payment", "Linked cash postings"),
                 ("loan_rate_events", "loan_id", "finance.loan", "Dated rate changes"),
                 ("loan_interest_overrides", "loan_id", "finance.loan", "Interest corrections")],
    "stock_transactions": [("stock_transactions", "source_consumption_id", "operations.inventory", "Linked stock returns")],
    "site_transfers_v2": [("stock_transactions", "transfer_id", "operations.inventory", "Transfer movements")],
    "govt_receipts": [("govt_receipt_events", "receipt_id", "finance.receipt", "Deduction settlements"),
                      ("govt_receipts", "source_receipt_id", "finance.receipt", "Settlement cash postings")],
    "fd_master": [("fd_cash_movements", "fd_id", "finance.fd_bg", "FD cash movements"),
                  ("fd_income", "fd_id", "finance.fd_bg", "Actual interest income")],
    "bg_master": [("bg_charges", "bg_id", "finance.fd_bg", "Bank guarantee charges"),
                  ("bg_lien_events", "bg_id", "finance.fd_bg", "Collateral changes")],
    "p2_deals": [("p2_receipts", "p2_deal_id", "finance.p2", "Deal receipts"),
                 ("roznamcha_entries", "p2_deal_id", "finance.roznamcha", "Actual cash custody credits"),
                 ("p2_expenses", "p2_deal_id", "finance.p2", "Office commission / cancellation contra")],
    "staff_advances": [("staff_advance_settlements", "advance_id", "finance.advance", "Payroll recoveries / refunds"),
                       ("payments", "source_staff_advance_id", "finance.payment", "Advance cash postings")],
}
FIELDS = ["id", "date", "effective_date", "txn_date", "payment_date", "amount", "amount_total",
          "allocation_principal", "allocation_interest", "qty", "value", "total_value", "txn_type",
          "is_cash", "bank_account_id", "status", "payment_no", "bill_no", "interest_rate", "reason",
          "cash_amount", "revenue_amount", "net_amount", "amount_received", "total_amount", "movement_date",
          "remittance_date", "receipt_date", "charge_date", "kind", "component", "items",
          "deal_no", "bill_amount", "commission_amount", "net_receivable_amount", "received_total", "pending_amount",
          "salary_cost", "net_salary", "paid_amount", "balance", "site_costs", "source_payment_id", "reversal_of",
          "funding_basis", "principal_remaining", "principal_loss", "principal_returned", "interest_received",
          "lien_amount", "previous_lien", "from_site_id", "current_site_id", "equipment_id", "equipment_assignment_id",
          "settlement_type", "settlement_date", "remaining_amount", "settled_amount", "movement_type",
          "reverses_settlement_id", "reverses_drawdown_id", "reverses_movement_id", "equipment_site_id", "equipment_attribution_basis", "over_received_amount",
          "mode", "cash_wallet_id", "receiving_account_name", "source_wallet_entry_id", "source_receipt_id", "entry_date", "entry_type"]


async def source_effects(user, module, record_id):
    source, resource, deleted = await authorized_record(user, module, record_id, allow_deleted=True)
    groups = []
    for collection, reference, target_resource, title in LINKS.get(module, []):
        if not can_view(user, target_resource):
            groups.append({"key": collection, "title": title, "restricted": True})
            continue
        query = {"company_id": user["company_id"], reference: record_id}
        if module in {"site_transfers_v2", "equipment"} and user.get("assigned_site_ids") and not (user.get("is_owner") or user.get("is_admin")):
            query["site_id"] = {"$in": user["assigned_site_ids"]}
        projection = {"_id": 0, **{field: 1 for field in FIELDS}}
        rows = await db[collection].find(query, projection).sort("id", 1).limit(51).max_time_ms(10000).to_list(51)
        groups.append({"key": collection, "title": title, "restricted": False,
                       "rows": clean(rows[:50]), "has_more": len(rows) > 50})
    from global_audit.expectations import check_expected_links
    reconciliation = await check_expected_links(user, module, {**source, "id": record_id}, deleted)
    from source_action_service import action_options
    actions = await action_options(user, module, source, resource, deleted)
    label = next((source.get(key) for key in ["bill_no", "payment_no", "challan_no", "receipt_no", "deal_no", "loan_name", "staff_name", "name", "id"] if source.get(key)), record_id)
    return {"source": {"module": module, "id": record_id, "label": label, "deleted": deleted,
                       "status": source.get("status", source.get("payment_status")),
                       "site_id": source.get("site_id"),
                       "recorded_values": clean({key: source[key] for key in FIELDS if key in source and key not in {"id", "reason"}})},
            "groups": groups, "reconciliation": reconciliation, "actions": actions,
            "basis": "Existing source-linked records; groups can reference the same payment and must not be added together.",
            "coverage": "registered_links" if module in LINKS else "history_only",
            "empty_meaning": "No matching linked record found; this is not certification that all expected effects exist."}