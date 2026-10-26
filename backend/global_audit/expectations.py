"""Source-specific expectations. No new financial definitions or automatic repair."""
from global_audit.link_checks import LinkChecks


async def check_expected_links(user, module, source, deleted=False):
    checks = LinkChecks(user)
    sid = source["id"]
    if deleted:
        return checks.response()
    if module in {"bills", "challans"}:
        from stock_receipts import receipt_items
        kind = "bill" if module == "bills" else "challan"
        if source.get("bill_type") != "site_transfer_bill" and receipt_items(kind, source):
            query = {f"source_{kind}_id": sid}
            # Converted invoices share the physical challan receipt, not a second GRN.
            if source.get("source_challan_id"):
                query = {"source_challan_id": source["source_challan_id"]}
            await checks.exists("material-receipt", "Material receipt", "stock_transactions", query, ["operations.inventory"])
        if module == "challans" and (source.get("is_converted") or source.get("converted_bill_id")):
            await checks.exists("converted-bill", "Converted invoice", "bills", {"source_challan_id": sid}, ["finance.bill"])
    elif module == "salary_slips":
        await checks.amount("salary-paid", "Recorded payroll payout", "salary_payments", {"slip_id": sid}, "amount",
                            source.get("paid_amount", 0), ["finance.salary"])
        if source.get("financial_contract_version") == 2:
            await checks.amount("salary-recovery", "Recorded advance recovery", "staff_advance_settlements",
                                {"salary_slip_id": sid, "settlement_type": "salary_recovery"}, "amount",
                                source.get("advance_recovery_amount", 0), ["finance.advance"])
            await checks.mirrors("salary-cash", "Payroll cash postings", "salary_payments", {"slip_id": sid},
                                 "payments", "source_salary_payment_id", "source_payment_id", ["finance.payment"],
                                 [("slip_id", "source_salary_slip_id"), ("amount", "amount"),
                                  ("payment_date", "payment_date"), ("bank_account_id", "bank_account_id")])
    elif module == "loans_v2" and source.get("interest_contract_version") == 2:
        await checks.mirrors("loan-cash", "Loan repayment cash postings", "loan_payments_v2", {"loan_id": sid},
                             "payments", "source_loan_payment_id", "source_payment_id", ["finance.payment"],
                             [("loan_id", "source_loan_id"), ("amount_total", "amount"), ("date", "payment_date"),
                              ("bank_account_id", "bank_account_id")])
    elif module == "staff_advances" and source.get("financial_contract_version") == 2:
        await checks.exists("advance-cash", "Advance cash posting", "payments",
                            {"id": source.get("source_payment_id"), "source_staff_advance_id": sid}, ["finance.payment"])
        await checks.amount("advance-settlement", "Recorded advance settlement", "staff_advance_settlements",
                            {"advance_id": sid}, "amount", source.get("settled_amount", 0), ["finance.advance"])
    elif module == "fd_master" and (source.get("closure_cash_id") or source.get("close_date")):
        await checks.amount("fd-closure", "FD closure bank receipt", "fd_cash_movements", {"fd_id": sid}, "amount",
                            source.get("amount_received", source.get("maturity_received", 0)), ["finance.fd_bg"])
        await checks.exists("fd-closure-link", "FD closure link", "fd_cash_movements",
                            {"fd_id": sid, "id": source.get("closure_cash_id")}, ["finance.fd_bg"])
    elif module == "govt_receipts" and source.get("receipt_contract_version") == 2:
        await checks.mirrors("receipt-events", "Receipt settlement postings", "govt_receipt_events", {"receipt_id": sid},
                             "govt_receipts", "source_event_id", "mirror_receipt_id", ["finance.receipt"],
                             [("receipt_id", "source_receipt_id"), ("cash_amount", "net_amount"), ("date", "receipt_date")])
    elif module == "p2_deals":
        await checks.amount("p2-receipts", "Recorded net collections", "p2_receipts", {"p2_deal_id": sid},
                            "amount_received", source.get("received_total", 0), ["finance.p2"])
        commission = source.get("commission_amount", 0)
        await checks.amount("p2-commission", "Office commission including cancellation contra", "p2_expenses",
                            {"p2_deal_id": sid}, "amount", 0 if source.get("status") == "CANCELLED" else commission, ["finance.p2"])
        if commission:
            await checks.exists("p2-original", "Original commission posting", "p2_expenses",
                                {"p2_deal_id": sid, "amount": {"$gt": 0}}, ["finance.p2"])
    return checks.response()