"""Supplier/labour/subcontract ledger using their native dated source records."""
from ledger_periods import validate_period
from supplier_report_sources import supplier_sources
from supplier_report_math import snapshot
from bill_settlement_core import positions as bill_positions
from supplier_settlement import money
from party_ledger_rows import effect, master_opening_rows, statement
from payment_tds import ledger_kind, marks, part_text, parts as payment_parts


def paid_how(payment):
    from payment_purpose import purpose_label
    how = _paid_how(payment)
    return f"{how} · {purpose_label(payment)}" if purpose_label(payment) else how


def refund_text(payment):
    from payment_purpose import purpose_label
    return f"Jama wapas aaya (bank mein) · {purpose_label(payment)}" if payment.get("source_module") == "deposit_refund" else ""


def _paid_how(payment):
    """Words only: how the party was paid, read from the entry itself."""
    return "Party cash payment" if payment.get("is_cash") else "Party bank payment" if payment.get("bank_account_id") else "Party payment"


def trade_rows(party, src):
    """Dated ledger rows for one party from already-loaded sources (shared with Current Status comparisons)."""
    rows, carry, warnings = master_opening_rows(party, src["scope_ids"])
    bills = {bill["id"]: bill for bill in src["bills"]}
    for bill in bills.values():
        opening = bool(bill.get("source_opening_balance_id"))
        source_type = "opening" if opening else "bill"
        kind = "opening_supplier" if opening else "bill"
        rows.append(effect(bill["id"], source_type, kind, bill["bill_date"], bill.get("bill_no"), bill.get("site_id"),
                           bill.get("grand_total", bill.get("total_amount", 0)), "Opening liability" if opening else "Invoice liability", remarks=bill.get("remarks", ""), recorded_at=bill.get("created_at"),
                           checked_status=bill.get("checked_status")))
        if bill.get("withholding_amount"):
            rows.append(effect(bill["id"], source_type, "withholding", bill["bill_date"], bill.get("bill_no"),
                               bill.get("site_id"), -bill["withholding_amount"], "Individual TDS withheld; not supplier cash paid", recorded_at=bill.get("created_at")))
    for payment in src["payments"]:
        for part, amount in payment_parts(payment):   # Payment + TDS: two lines, one entry number
            rows.append(effect(payment["id"], "payment", ledger_kind(part, amount),
                               payment["payment_date"], payment.get("payment_no"), payment.get("site_id"), -amount,
                               part_text(payment, part, amount, refund_text(payment) or ("Payment contra / cash returned" if amount < 0 else paid_how(payment))),
                               reversal_of=payment.get("reversal_of") or (payment.get("source_payment_id") if amount < 0 else None),
                               remarks=payment.get("remarks", ""), recorded_at=payment.get("created_at"), checked_status=payment.get("checked_status"), **marks(payment)))
    for challan in (src.get("challans_by_party") or {}).get(party["id"], []):     # Kharcha Pocket 2: yellow, until its bill is made
        rows.append(effect(challan["id"], "challan", "challan_unbilled", challan["challan_date"], challan.get("challan_no"), challan.get("site_id"),
                           challan["remaining"], "Challan, bill abhi nahi bana (baaki mein)", remarks=challan.get("remarks", ""),
                           recorded_at=challan.get("created_at"), checked_status=challan.get("checked_status"), unbilled_challan=True))
    for key, kind, date_key, description in (("releases", "retention_release", "effective_date", "Retention reclassified; no cash or extra cost"),
                                            ("remittances", "tax_remittance", "remittance_date", "Tax remitted; already excluded from supplier balance")):
        for event in src[key]:
            parent = bills[event["bill_id"]]
            row = effect(event["bill_id"], "opening" if parent.get("source_opening_balance_id") else "bill", kind,
                         event[date_key], event.get("reference") or parent.get("bill_no"), parent.get("site_id"), 0,
                         description, effect_amount=event["amount"], event_id=event["id"], recorded_at=event.get("created_at"))
            row["row_id"] = f"{kind}:{event['id']}"
            rows.append(row)
    return rows, carry, warnings


async def trade_ledger(user, party, date_from=None, date_to=None, site_ids=None, limit=500, page=1, newest=False):
    validate_period(date_from, date_to)
    src = await supplier_sources(user, date_from, date_to or "9999-12-31", site_ids, party_ids=[party["id"]], party_types=[party["party_type"]], with_challans=True)
    rows, carry, warnings = trade_rows(party, src)
    positions = list(snapshot(src, await bill_positions(user["company_id"], src["bills"], src["end"]), src["end"]).values())
    period_payments = [p for p in src["payments"] if not date_from or p["payment_date"] >= date_from]
    extra = {"cash_paid_net": money(sum(p["amount"] for p in period_payments)),
             "held_retention": money(sum(p["retention_held"] for p in positions)),
             "withholding_due": money(sum(p["withholding_due"] for p in positions)),
             "payable_now": money(sum(p["payable_now"] for p in positions)),
             "unapplied_advance": money(sum(p["unapplied_advance"] for p in positions))}
    return statement(party, rows, src["sites"], date_from, date_to, src["scope_ids"],
                     carry=carry, warnings=warnings, limit=limit, page=page, extra=extra, newest=newest)
