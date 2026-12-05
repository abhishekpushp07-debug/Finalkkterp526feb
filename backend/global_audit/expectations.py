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
        from rejected_rule import counting
        await checks.amount("salary-paid", "Recorded payroll payout", "salary_payments", counting({"slip_id": sid}), "amount",
                            source.get("paid_amount", 0), ["finance.salary"])
        if source.get("financial_contract_version") == 2:
            await checks.amount("salary-recovery", "Recorded advance recovery", "staff_advance_settlements",
                                {"salary_slip_id": sid, "settlement_type": {"$in": ["salary_recovery", "salary_recovery_reversal"]}}, "amount",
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
        if source.get("source_opening_balance_id"):
            await checks.amount("advance-opening", "Recorded opening advance", "opening_balances",
                {"id": source["source_opening_balance_id"], "kind": "staff_advance", "status": "posted"}, "amount",
                source["amount"], ["masters.opening_balance"])
        else:
            await checks.exists("advance-cash", "Advance cash posting", "payments",
                                {"id": source.get("source_payment_id"), "source_staff_advance_id": sid}, ["finance.payment"])
        from rejected_rule import counting
        await checks.amount("advance-settlement", "Recorded advance settlement", "staff_advance_settlements",
                            counting({"advance_id": sid}), "amount", source.get("settled_amount", 0), ["finance.advance"])
        await checks.mirrors("advance-refund-cash", "Advance refund / reversal cash", "staff_advance_settlements",
                             {"advance_id": sid, "settlement_type": {"$in": ["cash_refund", "bank_refund", "cash_refund_reversal", "bank_refund_reversal"]}},
                             "payments", "source_advance_settlement_id", "source_payment_id", ["finance.payment"],
                             [("advance_id", "source_staff_advance_id"), ("settlement_date", "payment_date"), ("bank_account_id", "bank_account_id")], signed_amount=-1)
    elif module == "fd_master":
        from rejected_rule import counting
        await checks.amount("fd-closure", "FD closure bank receipt", "fd_cash_movements", counting({"fd_id": sid}), "amount",
                            source.get("amount_received", source.get("maturity_received", 0)), ["finance.fd_bg"])
        await checks.amount("fd-interest", "Actual FD interest postings", "fd_income", counting({"fd_id": sid}), "amount",
                            source.get("interest_earned", 0), ["finance.fd_bg"])
        await checks.mirrors("fd-interest-sources", "Dated FD interest source links", "fd_cash_movements",
                             counting({"fd_id": sid, "interest_received": {"$ne": 0}}), "fd_income", "source_cash_movement_id", None, ["finance.fd_bg"],
                             [("fd_id", "fd_id"), ("interest_received", "amount"), ("movement_date", "income_date")])
        if source.get("closure_cash_id"):
            await checks.exists("fd-closure-link", "FD closure link", "fd_cash_movements",
                                {"fd_id": sid, "id": source["closure_cash_id"]}, ["finance.fd_bg"])
    elif module == "govt_receipts" and source.get("receipt_contract_version") == 2:
        await checks.mirrors("receipt-events", "Receipt settlement postings", "govt_receipt_events", {"receipt_id": sid},
                             "govt_receipts", "source_event_id", "mirror_receipt_id", ["finance.receipt"],
                             [("receipt_id", "source_receipt_id"), ("cash_amount", "net_amount"), ("date", "receipt_date")])
    elif module == "p2_deals":
        checks.checks.append({"key": "p2-source-evidence", "title": "Underlying commercial source", "status": "unresolved",
                             "message": "Source unresolved: recorded totals or financial closure are not proof of a genuine underlying transaction."})
        from rejected_rule import COUNTS, counts
        await checks.amount("p2-receipts", "Recorded net collections", "p2_receipts", {"p2_deal_id": sid, **COUNTS},
                            "amount_received", source.get("received_total", 0), ["finance.p2"])
        commission = source.get("commission_amount", 0)
        await checks.amount("p2-commission", "Office commission including cancellation contra", "p2_expenses",
                            {"p2_deal_id": sid, **COUNTS}, "amount", 0 if source.get("status") == "CANCELLED" or not counts(source) else commission, ["finance.p2"])
        if commission:
            await checks.exists("p2-original", "Original commission posting", "p2_expenses",
                                {"p2_deal_id": sid, "amount": {"$gt": 0}}, ["finance.p2"])
        cash = {"p2_deal_id": sid, "mode": "cash", "cash_wallet_id": {"$exists": True, "$nin": [None, ""]}}
        await checks.mirrors("p2-cash-custody", "Actual cash collection custody", "p2_receipts", {**cash, "reverses_receipt_id": None},
            "roznamcha_entries", "source_receipt_id", "source_wallet_entry_id", ["finance.p2", "finance.roznamcha"],
            [("cash_wallet_id", "wallet_id"), ("amount_received", "amount"), ("receipt_date", "entry_date")])
        await checks.mirrors("p2-cash-cancel", "Cancelled cash collection taken out of its wallet", "p2_receipts", {**cash, "reverses_receipt_id": {"$ne": None}},
            "roznamcha_entries", "source_receipt_id", "source_wallet_entry_id", ["finance.p2", "finance.roznamcha"],
            [("cash_wallet_id", "wallet_id"), ("cancelled_amount", "amount"), ("receipt_date", "entry_date")])
    elif module == "expenses" and source.get("equipment_id"):
        if source.get("equipment_assignment_id"):
            await checks.exists("equipment-assignment", "Dated equipment assignment source", "equipment_assignments",
                                {"equipment_id": source["equipment_id"], "id": source["equipment_assignment_id"],
                                 "site_id": source.get("equipment_site_id", source["site_id"]), "effective_date": {"$lte": source["expense_date"]}}, ["masters.equipment"])
        else:
            checks.checks.append({"key": "equipment-assignment-evidence", "title": "Historical equipment assignment", "status": "unresolved",
                                 "message": "Historic assignment is not recorded. This charge retains its explicitly entered site; recording is not blocked."})
    elif module == "loans_v2":
        checks.checks.append({"key": "legacy-loan-opening", "title": "Legacy opening source", "status": "unresolved",
                             "message": "Recorded legacy balance retained; dated draw/interest correction needs reviewed opening sources. No cash movement inferred."})
    return checks.response()