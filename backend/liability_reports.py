"""Keep native obligations/assets gross; never use purchases-minus-receipts as receivables."""
import asyncio

from financial_report_common import period_bounds, report, known_sum, scoped, complete, group
from supplier_reports import supplier_report
from supplier_settlement import money, external_bill_query
from receipt_reports import receipt_report
from loan_reports import loan_report
from staff_report_positions import staff_positions
from p2_reporting import position as p2_position
from rejected_rule import counting
import salary_tds


async def balance_report(user, start=None, end=None, site_ids=None, direction="both", party_type=None, party_ids=None):
    end, _ = period_bounds(start, end)
    suppliers, receipts, loans, staff, staff_tds = await asyncio.gather(
        supplier_report(user, start, end, site_ids), receipt_report(user, start, end, site_ids),
        loan_report(user, start, end, site_ids), staff_positions(user, end, site_ids), salary_tds.payable(user, end, site_ids))
    payable, receivable, deferred = [], [], []
    def add(target, family, amount, row, **extra):
        if amount is None or amount:
            target.append({"family": family, "amount": amount, "site_id": row.get("site_id"),
                "source_id": row.get("source_id") or row.get("supplier_id"), "source_type": row.get("source_type", "party"),
                "party_id": row.get("supplier_id") or row.get("staff_party_id") or row.get("lender_party_id") or row.get("party_id"), **extra})
    for row in suppliers["table"]:
        add(payable, "supplier_current", row["payable_now"], row, party=row["supplier"])
        add(payable, "supplier_retention", row["held_retention"], row, party=row["supplier"])
        add(payable, "supplier_withholding", row["tax_due"], row, party=row["supplier"])
        add(receivable, "supplier_unapplied_advance", row["unapplied_advance"], row, party=row["supplier"])
    for row in staff["salary"]:
        add(payable, "salary_payable", row["salary_payable"], row, staff=row["staff"])
        add(receivable, "salary_overpayment", row["salary_overpayment"], row, staff=row["staff"])
    for row in staff["advances"]:
        add(receivable, "staff_advance", row["advance_outstanding"], row)
    for row in staff_tds:  # cut on salary slips, not yet deposited: owed to the Govt (the staff member's own due stays the slip's Net)
        add(payable, "salary_tds_payable", row["amount"], row, party=f"Govt · Salary TDS ({row['slips']} {'slip' if row['slips'] == 1 else 'slips'})")
    for row in loans["sections"]["positions"]:
        add(payable, "loan_principal", row["principal_outstanding"], row, loan_no=row.get("loan_no"))
        add(payable, "loan_interest_due", row["interest_due_unpaid"], row, loan_no=row.get("loan_no"))
        add(payable, "loan_interest_accrued_not_due", row["accrued_not_due"], row, loan_no=row.get("loan_no"))
        add(receivable, "prepaid_loan_interest", row["prepaid_interest"], row, loan_no=row.get("loan_no"))
    for row in receipts["sections"]["positions"]:
        ref = " · ".join(x for x in (row.get("receipt_no"), row.get("ra_bill_no")) if x)
        add(receivable, "earned_receipt_recoverables", row["earned_receivable"], row, reference=ref)
        add(deferred, "deferred_retention_claim", row["deferred_retention"], row, reference=ref)
    # P2 belongs to its original Office/site source, not today's counterparty master.
    q = scoped(user, site_ids)
    selected = q.pop("site_id", None)
    if selected:
        q["$expr"] = {"$in": [{"$ifNull": ["$office_site_id", "$site_id"]}, selected["$in"]]}
    deals = await complete("p2_deals", {**q, "deal_date": {"$lte": end}})
    child = {"company_id": user["company_id"], "p2_deal_id": {"$in": [d["id"] for d in deals]}}
    collections, expenses = await asyncio.gather(complete("p2_receipts", counting({**child, "receipt_date": {"$lte": end}})), complete("p2_expenses", counting(child)))
    collections, expenses = group(collections, "p2_deal_id"), group(expenses, "p2_deal_id")
    p2_missing = []
    for deal in deals:
        pos = p2_position({**deal, "_receipts": collections[deal["id"]], "_expenses": expenses[deal["id"]]}, end)
        row = {"source_id": deal["id"], "source_type": "p2_deal", "party_id": deal.get("counterparty_party_id"), "site_id": deal.get("office_site_id") or deal.get("site_id")}
        add(receivable, "p2_net_receivable", pos["pending"], row)
        add(payable, "p2_excess_refundable", pos["excess"], row)
        if pos["status"] == "UNRESOLVED":
            p2_missing.append({"source_id": deal["id"], "status": "P2 cancellation history missing"})
    missing = [*staff["missing_history"], *loans["sections"]["missing_history"], *receipts["sections"]["missing_history"], *p2_missing]
    if (party_type and party_type != "all") or party_ids:
        from financial_report_common import reader
        party_query = {"company_id": user["company_id"]}
        if party_type and party_type != "all":
            party_query["party_type"] = {"$in": party_type.split(",")}
        if party_ids:
            party_query["id"] = {"$in": party_ids.split(",") if isinstance(party_ids, str) else party_ids}
        parties = await reader(user, site_ids).parties.find(party_query, {"_id": 0, "id": 1}).to_list(None)
        ids = {p["id"] for p in parties}
        payable, receivable, deferred = [[r for r in values if r.get("party_id") in ids] for values in (payable, receivable, deferred)]
        included = {r["source_id"] for r in payable + receivable + deferred}
        missing = [r for r in missing if r["source_id"] in included]
    from register_reports import lookup
    every = payable + receivable + deferred
    parties = await lookup(user, "parties", [r.get("party_id") for r in every])
    sites = await lookup(user, "sites", [r.get("site_id") for r in every])
    for r in every:
        r["family_label"] = FAMILY_LABELS.get(r["family"], r["family"].replace("_", " ").capitalize())
        r["name"] = r.get("party") or r.get("staff") or parties.get(r.get("party_id"), {}).get("name") or r.get("loan_no") or r.get("reference") or ""
        r["site"] = sites.get(r.get("site_id"), {}).get("name") or ""
    sections = {"missing_history": missing}
    summary = {"missing_history_count": len(missing)}
    if direction != "receivable":
        sections["payables"] = payable
        summary["verified_gross_payables"] = known_sum(payable, "amount")
    if direction != "payable":
        by_family = {}
        for r in receivable:
            row = by_family.setdefault(r["family"], {"family": r["family"], "family_label": r["family_label"], "count": 0, "amount": 0.0})
            row["count"] += 1
            row["amount"] = money(row["amount"] + (r["amount"] or 0))
        sections.update(receivables=receivable, by_family=sorted(by_family.values(), key=lambda r: -r["amount"]), deferred_claims=deferred)
        summary.update(verified_gross_receivables=known_sum(receivable, "amount"), verified_deferred_claims=known_sum(deferred, "amount"),
                       receivable_count=len(receivable), deferred_claim_count=len(deferred),
                       **{f"{family}_amount": known_sum([r for r in receivable if r["family"] == family], "amount") for family in RECEIVABLE_FAMILIES})
    return report("Native Outstanding " + {"payable": "Payables", "receivable": "Receivables", "both": "Positions"}[direction], start, end, summary,
        basis="Gross native families at cutoff. Deferred claims are not earned receivables; principal is not cost; no cross-party/site netting or purchase-minus-receipt gap.", **sections)


FAMILY_LABELS = {"supplier_current": "Supplier payable now", "supplier_retention": "Supplier retention held", "supplier_withholding": "Individual TDS withheld (to deposit)",
    "supplier_unapplied_advance": "Advance paid to party (not yet adjusted)", "salary_payable": "Salary payable", "salary_tds_payable": "Salary TDS (to deposit)", "salary_overpayment": "Salary overpaid (to recover)",
    "staff_advance": "Staff advance outstanding", "loan_principal": "Loan principal", "loan_interest_due": "Loan interest due",
    "loan_interest_accrued_not_due": "Loan interest accrued (not due)", "prepaid_loan_interest": "Prepaid loan interest",
    "earned_receipt_recoverables": "Govt receipt recoverable (Govt TDS / GST / other / earned retention)", "deferred_retention_claim": "Retention claim (deferred)",
    "p2_net_receivable": "P2 deal receivable", "p2_excess_refundable": "P2 excess to refund"}
RECEIVABLE_FAMILIES = ("supplier_unapplied_advance", "salary_overpayment", "staff_advance", "prepaid_loan_interest", "earned_receipt_recoverables", "p2_net_receivable")


def document_tax_amount(gst, tax):
    gst, tax = money(gst), money(tax)
    return None if gst and tax and gst != tax else (gst or tax)


async def tax_report(user, start=None, end=None, site_ids=None):
    end, _ = period_bounds(start, end)
    suppliers, receipts = await asyncio.gather(supplier_report(user, start, end, site_ids), receipt_report(user, start, end, site_ids))
    bills = await complete("bills", {**scoped(user, site_ids), **external_bill_query(),
        "bill_date": {**({"$gte": start} if start else {}), "$lte": end}})
    from register_reports import lookup
    parties, sites = await asyncio.gather(lookup(user, "parties", [b.get("party_id") for b in bills]), lookup(user, "sites", [b.get("site_id") for b in bills]))
    documents, conflicts = [], []
    for bill in bills:
        gst, tax = money(bill.get("gst_amount", 0)), money(bill.get("tax_amount", 0))
        document_tax = document_tax_amount(gst, tax)
        conflict = document_tax is None
        documents.append({"source_id": bill["id"], "source_type": "bill", "bill_no": bill.get("bill_no", ""), "date": bill["bill_date"],
            "recorded_header_gst": gst, "recorded_tax_alias": tax, "document_tax": document_tax,
            "document_subtotal": money(bill.get("subtotal", 0)), "tax_basis": "Conflicting tax fields; source review required" if conflict else "Recorded GST / tax alias, counted once",
            "party": parties.get(bill.get("party_id"), {}).get("name") or "", "site": sites.get(bill.get("site_id"), {}).get("name") or "",
            "document_total": money(bill.get("grand_total") if bill.get("grand_total") is not None else bill.get("total_amount", 0))})
        if conflict:
            conflicts.append({"source_id": bill["id"], "status": "Conflicting tax aliases; no sum inferred"})
    documents.sort(key=lambda d: (d["date"], d["bill_no"]), reverse=True)   # newest first, never the database's own order
    totals = suppliers["tiles"]
    staff_tds = await salary_tds.period_figures(user, start, end, site_ids)
    summary = {"recorded_purchase_tax": known_sum(documents, "document_tax"),
        **{key: totals.get(key, 0) for key in ("opening_tax_due", "period_withholding", "period_tax_remitted", "tax_due")},
        **{key: value for key, value in receipts["sections"]["summary"].items() if key in
            ("verified_recoverable_tds", "verified_recoverable_gst", "verified_recoverable_other", "verified_period_deduction_expense", "missing_history_count")}}
    summary["missing_history_count"] = summary.get("missing_history_count", 0) + len(conflicts)
    summary["purchase_document_count"] = len(documents)
    summary["purchase_taxable_amount"] = known_sum(documents, "document_subtotal")
    summary.update(staff_tds)   # Salary TDS (staff slips) stands apart from the Individual TDS of party bills
    return report("Tax Source Bridge", start, end, summary,
        basis="Purchase documentary tax, supplier withholding liability and government recoverable assets/permanent deductions are separate; not statutory eligibility or filing certification.",
        purchase_documents=documents, supplier_tax_events=suppliers["settlement_events"], receipt_tax_events=receipts["sections"]["period_movements"],
        receipt_positions=receipts["sections"]["positions"], missing_history=[*receipts["sections"]["missing_history"], *conflicts])