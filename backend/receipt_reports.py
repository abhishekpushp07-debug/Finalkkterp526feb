"""Receipt positions from original classified receipts plus their dated events, once."""
from financial_report_common import complete, scoped, group, period_bounds, inside, known_sum, report
from receipt_service import calculate_receipt
from rejected_rule import counting
from supplier_settlement import money
from profit_rules import CASH_IN, govt_income, govt_cost


def rule_revenue(source, event):
    if event["kind"] in CASH_IN:
        return 0.0 if event.get("earned_before") else money(event.get("amount", 0))
    return -govt_income(source) if event["kind"] == "receipt_reversal" else 0.0


async def receipt_report(user, start=None, end=None, site_ids=None, *, checked=None, minimum=None, maximum=None, keyword=None):
    end, previous = period_bounds(start, end)
    query = {**scoped(user, site_ids), "receipt_date": {"$lte": end}, "source_receipt_id": {"$in": [None, ""]}}
    if checked and checked != "all":
        query["checked_status"] = checked
    receipts = await complete("govt_receipts", query if checked == "rejected" else counting(query))
    from opening_contracts import opening_receipt
    opening_q = {**scoped(user, site_ids), "kind": "government", "status": "posted",
        "effective_date": {"$lte": end}, **({"checked_status": checked} if checked and checked != "all" else {})}
    openings = await complete("opening_balances", opening_q if checked == "rejected" else counting(opening_q))
    receipts.extend(opening_receipt(entry) for entry in openings)
    if keyword:
        term = keyword.casefold()
        receipts = [r for r in receipts if term in " ".join(str(r.get(k, "")) for k in ("receipt_no", "ra_bill_no", "remarks")).casefold()]
    receipts = [r for r in receipts if (minimum is None or r.get("gross_amount", 0) >= minimum) and (maximum is None or r.get("gross_amount", 0) <= maximum)]
    ids = [r["id"] for r in receipts]
    events = await complete("govt_receipt_events", counting({"company_id": user["company_id"], "receipt_id": {"$in": ids}, "date": {"$lte": end}}))
    by_parent = group(events, "receipt_id")
    from register_reports import lookup
    sites = await lookup(user, "sites", [r.get("site_id") for r in receipts])
    site_name = lambda r: sites.get(r.get("site_id"), {}).get("name") or "Unassigned"  # noqa: E731
    positions, movements, history = [], [], []
    for source in receipts:
        native = source.get("receipt_contract_version") == 2 and source.get("record_type") == "original"
        # Owner 1C.3: receipt date, else the site's date; passed by the end date = Due, blank or later = Deferred.
        due_on = source.get("retention_due_date") or sites.get(source.get("site_id"), {}).get("retention_due_date") or ""
        # 1K.1: an "Already earned" opening retention follows the same date rule (blank = Deferred); its income stays as it was.
        due = bool(due_on) and due_on <= end
        row = {"source_id": source["id"], "source_type": "opening" if source.get("source_opening_balance_id") else "receipt", "receipt_no": source.get("receipt_no", ""),
            "site_id": source.get("site_id"), "date": source["receipt_date"], "checked": source.get("checked_status", "unchecked"),
            "recorded_gross": money(source.get("gross_amount", 0)), "history_status": "verified_source" if native else "classification_missing",
            "site": site_name(source), "ra_bill_no": source.get("ra_bill_no") or "", "recorded_net": money(source.get("net_amount", 0)),
            "recorded_deductions": money(sum(source.get(f"{k}_deduction", 0) or 0 for k in ("tds", "gst", "retention", "other"))),
            "retention_basis": source.get("retention_basis") or "", "retention_due_on": due_on,
            # Owner 9 Dec: a Time Extension the department held back (inside Other), its return date (blank = not known)
            "recorded_te_held": money(source.get("time_extension_held") or 0), "te_due_on": source.get("time_extension_due_date") or "",
            "expected": money(source["expected_amount"] if source.get("expected_amount") is not None else source.get("gross_amount", 0)),
            **{f"recorded_{k}": money(source.get(f"{k}_deduction", 0) or 0) for k in ("tds", "gst", "retention", "other")}}
        actions = sorted(by_parent[source["id"]], key=lambda e: (e["date"], e.get("created_at", ""), e["id"]))
        if native:
            close = calculate_receipt(source, actions, end)
            before = calculate_receipt(source, actions, previous or "0001-01-01")
            row.update({"status": close["status"], "cash_received_to_date": close["cash_received"],
                "opening_recoverables": money(sum(before["balances"].values())),
                "period_cash_received": money(close["cash_received"] - before["cash_received"]),
                "period_revenue_recognized": money(close["revenue_recognized"] - before["revenue_recognized"]),
                "period_deduction_expense": money(close["expense_recognized"] - before["expense_recognized"]),
                "recoverable_tds": close["balances"]["tds"], "recoverable_gst": close["balances"]["gst"],
                "recoverable_other": close["balances"]["other"], "refund_pending": money(sum(close["refund_pending"].values())),
                "te_held_left": close["balances"].get("time_extension", 0),
                "earned_retention": close["balances"]["retention"] if due else 0,
                "deferred_retention": close["balances"]["retention"] if not due else 0})
            row["earned_receivable"] = money(row["recoverable_tds"] + row["recoverable_gst"] + row["recoverable_other"] + row["earned_retention"])
        else:
            row.update({key: None for key in ("te_held_left", "opening_recoverables", "period_revenue_recognized", "period_deduction_expense", "refund_pending",
                "recoverable_tds", "recoverable_gst", "recoverable_other", "earned_retention", "deferred_retention", "earned_receivable")})
            row["period_cash_received"] = money(source.get("net_amount", 0)) if inside(source["receipt_date"], start, end) else 0
            row["cash_received_to_date"] = money(source.get("net_amount", 0))
            history.append({"source_id": source["id"], "status": "Deduction classifications unavailable; recorded cash shown, assets/revenue not inferred"})
        row["period_gross_net"] = row["recorded_gross"] * (int(inside(source["receipt_date"], start, end)) - sum(e.get("kind") == "receipt_reversal" and inside(e["date"], start, end) for e in actions))
        positions.append(row)
        if inside(source["receipt_date"], start, end):
            movements.append({"source_id": source["id"], "source_type": "receipt", "receipt_no": source.get("receipt_no", ""), "site": site_name(source),
                "entry": "receipt", "date": source["receipt_date"], "type": "original_receipt", "gross": money(source.get("gross_amount", 0)),
                "cash": money(source.get("net_amount", 0)), "revenue": govt_income(source) if native else None,
                "deduction_expense": govt_cost(source) if native else None,
                **{f"recorded_{k}": money(source.get(f"{k}_deduction", 0)) for k in ("tds", "gst", "retention", "other")}})
        for event in actions:
            if inside(event["date"], start, end):
                movements.append({"source_id": source["id"], "source_type": "receipt", "receipt_no": source.get("receipt_no", ""), "site": site_name(source),
                    "entry": "reversal" if event["kind"].endswith("reversal") else "settlement", "reference": event.get("reference", ""),
                    "gross": -money(source.get("gross_amount", 0)) if event["kind"] == "receipt_reversal" else 0.0, "event_id": event["id"], "date": event["date"],
                    "type": event["kind"], "component": event.get("component"), "amount": event.get("amount", 0),
                    "cash": event.get("cash_amount", 0), "revenue": rule_revenue(source, event), "deduction_expense": -govt_cost(source) if event["kind"] == "receipt_reversal" else 0.0})
    keys = ("period_gross_net", "period_cash_received", "period_revenue_recognized", "period_deduction_expense", "earned_receivable", "refund_pending",
            "recoverable_tds", "recoverable_gst", "recoverable_other", "earned_retention", "deferred_retention", "opening_recoverables")
    counts = {"receipt_count": len(positions), "open_count": sum(r.get("status") == "open" for r in positions),
              "settled_count": sum(r.get("status") == "settled" for r in positions), "reversed_count": sum(r.get("status") == "reversed" for r in positions),
              "period_receipt_count": sum(inside(r["date"], start, end) for r in positions)}
    return report("Government Receipt Positions", start, end, {**{f"verified_{k}": known_sum(positions, k) for k in keys}, "verified_recoverable_now": known_sum(positions, "earned_retention"), **counts, "missing_history_count": len(history)},
        basis="Original classified receipt plus dated settlement/reversal; mirror receipts excluded. Known amounts and missing classifications remain separate.",
        positions=positions, period_movements=sorted(movements, key=lambda r: (r["date"], r.get("event_id", r["source_id"]))), missing_history=history)