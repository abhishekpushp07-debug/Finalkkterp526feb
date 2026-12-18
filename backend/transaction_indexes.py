"""Index definitions matching the five bounded transaction list APIs."""
from pymongo import IndexModel


def transaction_index_specs():
    specs = {}
    specs["loans_v2"] = [IndexModel([("company_id", 1), ("status", 1), ("created_at", -1), ("id", -1)], name="loans_company_page")]
    for collection in ("loan_payments_v2", "loan_disbursements_v2"):
        specs[collection] = [IndexModel([("company_id", 1), ("loan_id", 1), ("date", -1), ("id", -1)], name=f"{collection}_source_date")]
    specs["loan_payments_v2"].append(IndexModel([("company_id", 1), ("reverses_payment_id", 1)], unique=True, name="loan_one_payment_reversal", partialFilterExpression={"event_type": "payment_reversal"}))
    specs["loan_disbursements_v2"].append(IndexModel([("company_id", 1), ("reverses_drawdown_id", 1)], unique=True,
        name="loan_one_draw_reversal", partialFilterExpression={"reverses_drawdown_id": {"$type": "string"}}))
    for collection in ("loan_rate_events", "loan_interest_overrides"):
        specs[collection] = [IndexModel([("company_id", 1), ("loan_id", 1), ("effective_date", -1), ("id", -1)], name=f"{collection}_effective")]
    specs["loan_schedule_v2"] = [IndexModel([("company_id", 1), ("loan_id", 1), ("period_start_date", 1)], name="loan_period_identity")]
    specs["bill_retention_events"] = [
        IndexModel([("company_id", 1), ("bill_id", 1), ("effective_date", 1), ("id", 1)], name="bill_retention_effective_date"),
        IndexModel([("company_id", 1), ("reverses_event_id", 1)], name="bill_retention_one_contra", unique=True,
            partialFilterExpression={"event_type": "release_reversal"}),
    ]
    specs["bill_withholding_remittances"] = [
        IndexModel([("company_id", 1), ("bill_id", 1), ("remittance_date", 1)], name="bill_withheld_due"),
        IndexModel([("company_id", 1), ("bank_account_id", 1), ("remittance_date", 1), ("amount", 1)], name="bill_withheld_bank_cash"),
        IndexModel([("company_id", 1), ("bank_account_id", 1), ("reference", 1)], name="bill_withheld_bank_reference", unique=True),
    ]
    for collection, field in {"bills": "bill_date", "challans": "challan_date",
                              "payments": "payment_date", "expenses": "expense_date",
                              "govt_receipts": "receipt_date"}.items():
        specs[collection] = [
            IndexModel([("company_id", 1), (field, -1), ("_id", -1)], name=f"{collection}_cursor_company"),
            IndexModel([("company_id", 1), ("site_id", 1), (field, -1), ("_id", -1)], name=f"{collection}_cursor_site"),
        ]
        if collection in {"bills", "challans", "payments"}:
            specs[collection].append(IndexModel(
                [("company_id", 1), ("party_id", 1), (field, -1), ("_id", -1)], name=f"{collection}_cursor_party"))
        specs[collection].append(IndexModel([("company_id", 1), ("checked_status", 1), ("created_at", 1)], name=f"{collection}_checking_queue"))  # Checking pending, oldest first

    specs["slow_reads"] = [IndexModel([("company_id", 1), ("week", 1), ("path", 1)], unique=True, name="slow_reads_one"),
                           IndexModel([("at", 1)], expireAfterSeconds=60 * 86400, name="slow_reads_60_days")]
    specs["payments"].append(IndexModel([("company_id", 1), ("source_payment_id", 1)],
        name="one_reversal_per_payment", unique=True, partialFilterExpression={"source_module": "payment_reversal"}))
    specs["payments"].append(IndexModel([("company_id", 1), ("source_payment_id", 1)],
        name="one_salary_payout_reversal", unique=True, partialFilterExpression={"source_module": "salary_payout_reversal"}))
    for field in ("source_salary_payment_id", "source_expense_id", "source_loan_payment_id"):   # bank_ledger.exclude_mirrored joins
        specs["payments"].append(IndexModel([(field, 1), ("company_id", 1)], name=f"payments_mirror_{field}",
                                            partialFilterExpression={field: {"$type": "string"}}))
    specs["payments"].append(IndexModel([("company_id", 1), ("source_salary_slip_id", 1), ("payment_date", 1)],   # R-BUG-210
        name="payments_salary_slip_date", partialFilterExpression={"source_salary_slip_id": {"$type": "string"}}))
    # Pocket 1: "seen in Checking?" reads an entry's review history (delete guard + list) without scanning the company's history
    specs["audit_logs"] = [IndexModel([("company_id", 1), ("entity_type", 1), ("entity_id", 1), ("created_at", -1)], name="audit_co_entity_date")]
    specs["verification_audit"] = [IndexModel([("company_id", 1), ("module", 1), ("entity_id", 1)], name="verification_by_entry")]
    specs["stock_transactions"] = [
        IndexModel([("company_id", 1), ("id", 1)], unique=True, name="stock_txn_tenant_id"),
        IndexModel([("company_id", 1), ("source_bill_id", 1)], name="stock_txn_bill_source"),
        IndexModel([("company_id", 1), ("source_challan_id", 1)], name="stock_txn_challan_source"),
        IndexModel([("company_id", 1), ("items.item_id", 1), ("site_id", 1), ("txn_date", 1)], name="stock_txn_item_ledger"),
        IndexModel([("company_id", 1), ("transfer_id", 1), ("txn_date", 1)], name="stock_transfer_dated_report"),
    ]
    specs["daily_summary"] = [IndexModel([("company_id", 1), ("site_id", 1), ("date", 1)], name="summary_tenant_scope_date")]
    specs["staff_advances"] = [
        IndexModel([("company_id", 1), ("staff_party_id", 1), ("advance_date", -1), ("_id", -1)], name="advance_staff_cursor"),
        IndexModel([("company_id", 1), ("advance_date", -1), ("_id", -1)], name="advance_company_cursor"),
        IndexModel([("company_id", 1), ("site_id", 1), ("advance_date", -1), ("_id", -1)], name="advance_site_cursor"),
        IndexModel([("company_id", 1), ("staff_party_id", 1), ("financial_contract_version", 1), ("advance_date", 1), ("id", 1)], name="advance_staff_recovery"),
        IndexModel([("company_id", 1), ("source_payment_id", 1)], name="advance_payment_identity_v167", unique=True,
            partialFilterExpression={"financial_contract_version": 2, "source_payment_id": {"$type": "string"}}),
        IndexModel([("company_id", 1), ("source_opening_balance_id", 1)], name="advance_opening_identity", unique=True,
            partialFilterExpression={"source_opening_balance_id": {"$type": "string"}}),
    ]
    specs["staff_advance_settlements"] = [
        IndexModel([("company_id", 1), ("reverses_settlement_id", 1)], unique=True, name="advance_one_settlement_reversal",
            partialFilterExpression={"reverses_settlement_id": {"$type": "string"}}),
        IndexModel([("company_id", 1), ("advance_id", 1), ("settlement_date", -1), ("id", -1)], name="advance_settlement_journey"),
        IndexModel([("company_id", 1), ("salary_slip_id", 1)], name="advance_salary_recovery_source"),
    ]
    specs["salary_slips"] = [
        IndexModel([("company_id", 1), ("financial_contract_version", 1), ("salary_date", 1)], name="payroll_cost_period"),
        IndexModel([("company_id", 1), ("staff_id", 1), ("month", 1)], name="ix_salslip_cid_staff_month"),
        IndexModel([("company_id", 1), ("site_costs.site_id", 1)], name="salary_slip_site_share"),   # R-BUG-212: a site CA's mixed-site slips
        # Pocket 3 (11 Dec): the night job and the "Abhi banaiye" button never make the same staff member's month twice
        IndexModel([("company_id", 1), ("staff_id", 1), ("auto_month", 1)], name="salary_auto_month_once", unique=True,
                   partialFilterExpression={"auto_month": {"$type": "string"}}),
        IndexModel([("company_id", 1), ("designation", 1), ("id", 1)], name="salary_slip_designation"),   # R-BUG-358: Salary Register filters read only these keys (and the next)
        IndexModel([("company_id", 1), ("staff_name", 1), ("id", 1)], name="salary_slip_staff_name"),
    ]
    specs["salary_payments"] = [IndexModel([("company_id", 1), ("slip_id", 1), ("payment_date", 1)], name="salary_payment_source_balance"),
        IndexModel([("company_id", 1), ("reverses_salary_payment_id", 1)], unique=True, name="salary_one_payout_reversal",
            partialFilterExpression={"reverses_salary_payment_id": {"$type": "string"}})]
    specs["salary_tds_deposits"] = [
        IndexModel([("company_id", 1), ("deposit_date", 1)], name="salary_tds_deposit_date"),
        IndexModel([("company_id", 1), ("bank_account_id", 1), ("deposit_date", 1), ("amount", 1)], name="salary_tds_bank_cash"),
        # one live deposit per slip line, one live reference per bank; a cancelled deposit (active False) frees both
        IndexModel([("company_id", 1), ("lines.slip_id", 1)], name="salary_tds_one_live_deposit_per_slip", unique=True, partialFilterExpression={"active": True}),
        IndexModel([("company_id", 1), ("bank_account_id", 1), ("reference", 1)], name="salary_tds_bank_reference", unique=True,
                   partialFilterExpression={"active": True}),
        IndexModel([("company_id", 1), ("reverses_deposit_id", 1)], name="salary_tds_one_cancel", unique=True,
                   partialFilterExpression={"reverses_deposit_id": {"$type": "string"}}),
    ]
    specs["fd_cash_movements"] = [
        IndexModel([("company_id", 1), ("id", 1)], name="fd_cash_event_identity", unique=True),
        IndexModel([("company_id", 1), ("reverses_movement_id", 1)], name="fd_one_movement_reversal", unique=True,
            partialFilterExpression={"reverses_movement_id": {"$type": "string"}}),
        IndexModel([("company_id", 1), ("fd_id", 1), ("movement_date", -1), ("created_at", -1)], name="fd_source_event_timeline"),
        IndexModel([("company_id", 1), ("bank_account_id", 1), ("movement_date", 1), ("amount", 1)], name="fd_cash_bank_period"),
    ]
    specs["roznamcha_entries"] = [
        IndexModel([("company_id", 1), ("wallet_id", 1), ("entry_date", 1)], name="wallet_dated_cash"),
        IndexModel([("company_id", 1), ("transfer_id", 1), ("entry_type", 1)], name="wallet_transfer_sides"),
        IndexModel([("company_id", 1), ("source_payment_id", 1), ("sub_type", 1)], name="wallet_one_leg_per_payment",
                   unique=True, partialFilterExpression={"source_payment_id": {"$type": "string"}}),
        IndexModel([("company_id", 1), ("source_expense_id", 1), ("sub_type", 1)], name="wallet_one_leg_per_expense",
                   unique=True, partialFilterExpression={"source_expense_id": {"$type": "string"}}),
        IndexModel([("company_id", 1), ("expense_id", 1)], name="wallet_leg_of_spend"),   # R-BUG-619: Category Kharch finds each Wallet Spend's entry number
    ]
    specs["roznamcha_wallets"] = specs.get("roznamcha_wallets", []) + [
        IndexModel([("company_id", 1)], name="one_factory_cash_wallet", unique=True,
                   partialFilterExpression={"is_factory_cash": True})]
    specs["wallet_access"] = [IndexModel([("company_id", 1), ("user_id", 1)], name="wallet_access_person", unique=True)]
    specs["user_pins"] = [IndexModel([("company_id", 1), ("user_id", 1)], name="one_pin_per_person", unique=True)]
    for collection, date, amount in [("payments", "payment_date", "amount"), ("govt_receipts", "receipt_date", "net_amount"), ("expenses", "expense_date", "amount")]:
        specs[collection].append(IndexModel([("company_id", 1), ("bank_account_id", 1), (date, 1), (amount, 1), ("is_cash", 1), ("is_deleted", 1)], name=f"{collection}_bank_book_cover"))
    specs.setdefault("govt_receipts", []).append(IndexModel([("company_id", 1), ("bank_account_id", 1), ("cheque_no", 1)], name="receipt_source_reference"))
    specs["govt_receipt_events"] = [IndexModel([("company_id", 1), ("receipt_id", 1), ("date", 1), ("created_at", 1), ("id", 1)], name="receipt_event_timeline"),
        IndexModel([("company_id", 1), ("reverses_event_id", 1)], name="receipt_one_event_reversal", unique=True, partialFilterExpression={"reverses_event_id": {"$type": "string"}})]
    specs.setdefault("stock_transactions", []).extend([
        IndexModel([("company_id", 1), ("usage_type", 1), ("vehicle_id", 1), ("txn_date", -1), ("_id", -1)], name="vehicle_fuel_history"),
        IndexModel([("company_id", 1), ("vehicle_id", 1), ("fuel_reference", 1)], name="vehicle_fuel_voucher"),
        IndexModel([("company_id", 1), ("site_id", 1), ("items.item_id", 1), ("txn_date", -1)], name="fuel_stock_dated_source"),
    ])
    specs.setdefault("inventory_stock", []).append(IndexModel([("company_id", 1), ("site_id", 1), ("unit", 1), ("item_name", 1), ("id", 1)], name="fuel_stock_picker_scope"))
    # Index review (12 Dec): a site person's party list asks per party "any opening on my sites?" (was: every opening of the company, per party)
    specs["opening_balances"] = [IndexModel([("company_id", 1), ("entity_id", 1), ("site_id", 1)], name="opening_entity_site")]
    return specs


async def migrate_advance_opening_indexes(database):
    """Install both real-payment and opening identities before removing the null cap."""
    await database.staff_advances.create_indexes(transaction_index_specs()["staff_advances"])
    indexes = await database.staff_advances.index_information()
    old = indexes.get("advance_payment_identity")
    if old:
        if old.get("key") != [("company_id", 1), ("source_payment_id", 1)] or old.get("partialFilterExpression") != {"financial_contract_version": 2}:
            raise RuntimeError("Unexpected advance identity definition; source review required")
        await database.staff_advances.drop_index("advance_payment_identity")


async def migrate_deposit_event_indexes(database):
    """Install stronger per-event identities BEFORE removing obsolete per-type cap.

    No source documents are changed. Existing closure/interest history remains.
    Duplicate existing identities fail migration rather than silently deduplicate.
    """
    await database.fd_cash_movements.create_indexes(transaction_index_specs()["fd_cash_movements"])
    await database.fd_income.create_indexes([IndexModel([("company_id", 1), ("source_cash_movement_id", 1)],
        name="fd_one_income_per_cash_event", unique=True,
        partialFilterExpression={"source_cash_movement_id": {"$type": "string"}})])
    indexes = await database.fd_cash_movements.index_information()
    if "fd_one_closure" in indexes:
        if indexes["fd_one_closure"].get("key") != [("company_id", 1), ("fd_id", 1), ("movement_type", 1)]:
            raise RuntimeError("Unexpected legacy FD index definition; manual review required")
        await database.fd_cash_movements.drop_index("fd_one_closure")