"""Checking golden rule, Phase 2 (owner 2026-12): a final Rejected entry stays in its own list, entry page, Checking and history
(named Rejected), but its value counts nowhere: no total, balance, ledger, due, GST / TDS, stock, money export (CA / Tally / ledger), owner app
or client portal. Plain list exports keep it (with its Rejected status), like the list itself."""
REJECTED = "rejected"
# "$nor" (not a checked_status key), so merging it into a query never overwrites that query's own checked filter
COUNTS = {"$nor": [{"checked_status": REJECTED}]}
# Modules whose Rejected entries already count nowhere (Phase 2 goes module by module; each pocket adds its collections)
RULE_ON = frozenset({"bills", "challans", "payments", "expenses", "roznamcha_expenses", "stock_transactions", "govt_receipts", "other_income", "bill_withholding_remittances",
                     "p2_deals", "p2_receipts", "p2_expenses", "salary_payments", "salary_slips", "staff_advances", "staff_advance_settlements", "loan_payments_v2", "loan_disbursements_v2",
                     "fd_master", "fd_cash_movements", "fd_income", "bg_master", "bg_charges", "bg_expenses", "site_transfers_v2", "opening_balances", "salary_tds_deposits", "stock_counts",
                     "labour_register", "loan_rate_events", "trip_register", "kiraya_register"})
REJECTED_CHALLAN = "Rejected challan ka bill nahi banta. Pehle challan ko Edit karke theek kariye; Checking se pass hone par bill banega."


def counts(doc):
    return (doc or {}).get("checked_status") != REJECTED


def counting(query):
    """The same Mongo query, without final Rejected entries."""
    return {"$and": [query, COUNTS]} if "$nor" in query else {**query, **COUNTS}


def counting_for(collection, query):
    """For code that reads many modules by name: the rule applies to the modules already switched on."""
    return counting(query) if collection in RULE_ON else query


def counted(pipeline):
    """An aggregation pipeline that first leaves out final Rejected entries."""
    return [{"$match": COUNTS}, *pipeline]
