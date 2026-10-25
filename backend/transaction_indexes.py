"""Index definitions matching the five bounded transaction list APIs."""
from pymongo import IndexModel


def transaction_index_specs():
    specs = {}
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
    specs["payments"].append(IndexModel([("company_id", 1), ("source_payment_id", 1)],
        name="one_reversal_per_payment", unique=True, partialFilterExpression={"source_module": "payment_reversal"}))
    specs["stock_transactions"] = [
        IndexModel([("company_id", 1), ("id", 1)], unique=True, name="stock_txn_tenant_id"),
        IndexModel([("company_id", 1), ("source_bill_id", 1)], name="stock_txn_bill_source"),
        IndexModel([("company_id", 1), ("source_challan_id", 1)], name="stock_txn_challan_source"),
        IndexModel([("company_id", 1), ("items.item_id", 1), ("site_id", 1), ("txn_date", 1)], name="stock_txn_item_ledger"),
    ]
    specs["daily_summary"] = [IndexModel([("company_id", 1), ("site_id", 1), ("date", 1)], name="summary_tenant_scope_date")]
    for collection, date, amount in [("payments", "payment_date", "amount"), ("govt_receipts", "receipt_date", "net_amount"), ("expenses", "expense_date", "amount")]:
        specs[collection].append(IndexModel([("company_id", 1), ("bank_account_id", 1), (date, 1), (amount, 1), ("is_cash", 1), ("is_deleted", 1)], name=f"{collection}_bank_book_cover"))
    return specs