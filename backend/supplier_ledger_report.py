"""Chronological supplier source events: invoice liability is not the party cash net."""
from collections import defaultdict
from financial_report_common import report, inside
from supplier_report_sources import supplier_sources
from supplier_settlement import money


async def supplier_ledger_report(user, start=None, end=None, site_ids=None, party_ids=None, party_types=None):
    source = await supplier_sources(user, start, end, site_ids, party_ids, party_types)
    end = source["end"]
    bills = {b["id"]: b for b in source["bills"]}
    parties = {p["id"]: p for p in source["parties"]}
    payments = {p["id"]: p for p in source["payments"]}
    events, missing = [], []
    def event(doc, day, kind, priority, *, liability=0, held=0, tax=0, advance=0, cash=0, source_type="bill", source_id=None, related=None):
        events.append({"date": day, "type": kind, "priority": priority, "event_id": f"{doc['id']}:{kind}:{related or ''}",
            "supplier_id": doc["party_id"], "site_id": doc.get("site_id"), "source_type": source_type, "source_id": source_id or doc["id"],
            "related_payment_id": related, "liability_delta": money(liability), "held_delta": money(held), "tax_delta": money(tax),
            "advance_delta": money(advance), "cash_out": money(cash)})
    for bill in bills.values():
        gross = money(bill.get("grand_total", bill.get("total_amount", 0)))
        tax, held = money(bill.get("withholding_amount", 0)), money(bill.get("retention_amount", 0))
        event(bill, bill["bill_date"], "invoice", 0, liability=gross-tax, held=held, tax=tax)
    for payment in payments.values():
        original = payments.get(payment.get("source_payment_id"), payment)
        classified = original.get("cost_basis") == "liability_settlement" or original.get("allocations") or parties[payment["party_id"]].get("party_type") == "supplier"
        amount = money(payment["amount"])
        # A contra first restores its allocations, then returns the cash.
        event(payment, payment["payment_date"], "settlement_cash" if classified else "unclassified_cash", 20 if amount > 0 else 35,
            advance=amount if classified else 0, cash=amount, source_type="payment")
        if amount <= 0:
            continue
        reversal = payments.get(payment.get("reversal_id"))
        for allocation in payment.get("allocations", []):
            bill = bills.get(allocation.get("bill_id"))
            if not bill or bill["party_id"] != payment["party_id"] or bill.get("site_id") != payment.get("site_id"):
                continue
            day = allocation.get("allocation_date")
            if not day:
                missing.append({"source_id": payment["id"], "status": "Undated allocation excluded; no inferred allocation date"})
                continue
            if day > end or (reversal and reversal["payment_date"] < day):
                continue
            amount = money(allocation["amount"])
            event(bill, day, "payment_allocation", 30, liability=-amount, advance=-amount, related=payment["id"])
            if reversal:
                event(bill, reversal["payment_date"], "allocation_reversal", 30, liability=amount, advance=amount, related=reversal["id"])
    for release in source["releases"]:
        parent = bills[release["bill_id"]]
        event({**parent, "id": release["id"]}, release["effective_date"], release.get("event_type", "retention_release"), 10,
            held=-money(release["amount"]), source_id=parent["id"])
    for remission in source["remittances"]:
        parent = bills[remission["bill_id"]]
        event({**parent, "id": remission["id"]}, remission["remittance_date"], "tax_remittance", 40,
            tax=-money(remission["amount"]), cash=money(remission["amount"]), source_id=parent["id"])
    balances = defaultdict(lambda: {"supplier_liability": 0, "held_retention": 0, "tax_due": 0, "unapplied_advance": 0})
    for party in parties.values():
        dated = party.get("opening_events")
        if dated is None and party.get("opening_balance_date"):
            dated = [{"source_id": party["id"], "effective_date": party["opening_balance_date"],
                "amount": money(party.get("opening_balance", 0)) * (-1 if party.get("opening_balance_type") in ("dr", "debit") else 1)}]
        if dated is not None:
            for initial in dated:
                if initial["effective_date"] <= end:
                    event({"id": initial["source_id"], "party_id": party["id"], "site_id": party.get("assigned_site_id")},
                        initial["effective_date"], "opening_balance", -1, liability=max(initial["amount"], 0),
                        advance=max(-initial["amount"], 0), source_type="opening" if party.get("source_opening_balance_id") else "party")
            continue
        value = money(party.get("opening_balance", 0)) * (-1 if party.get("opening_balance_type") in ("dr", "debit") else 1)
        if value:
            row = balances[(party["id"], party.get("assigned_site_id"))]
            row.update(supplier_liability=max(value, 0), unapplied_advance=max(-value, 0))
    entries, opening = [], None
    def total():
        return {key: money(sum(b[key] for b in balances.values())) for key in ("supplier_liability", "held_retention", "tax_due", "unapplied_advance")}
    for action in sorted(events, key=lambda r: (r["date"], r["priority"], r["event_id"])):
        in_period = inside(action["date"], start, end)
        if in_period and opening is None:
            opening = total()
        row = balances[(action["supplier_id"], action["site_id"])]
        for source_key, position_key in (("liability_delta", "supplier_liability"), ("held_delta", "held_retention"), ("tax_delta", "tax_due"), ("advance_delta", "unapplied_advance")):
            row[position_key] = money(row[position_key] + action[source_key])
        if in_period:
            entries.append({"label": f'{parties[action["supplier_id"]]["name"]} · {action["type"].replace("_", " ")}',
                **{k: v for k, v in action.items() if k != "priority"}, "supplier": parties[action["supplier_id"]]["name"],
                "party_type": parties[action["supplier_id"]].get("party_type"), "site_name": source["sites"].get(action["site_id"], "Unassigned"),
                **row, "payable_now": money(row["supplier_liability"]-row["held_retention"]), "net_position": money(row["supplier_liability"]-row["unapplied_advance"])})
    close = total()
    return report("Supplier Source Ledger", start, end, {**{f"opening_{k}": v for k, v in (opening or close).items()},
        **{f"closing_{k}": v for k, v in close.items()},
        "period_supplier_cash_net": money(sum(e["cash_out"] for e in entries if e["source_type"] == "payment")),
        "period_tax_remitted": money(sum(e["cash_out"] for e in entries if e["type"] == "tax_remittance")),
        "period_cash_out": money(sum(e["cash_out"] for e in entries)), "missing_history_count": len(missing)},
        basis="Chronological per supplier/site liability, held retention, tax and advance. Allocations/releases are not cash; tax remittance is not supplier cash settlement. Current recorded source history only.",
        transactions=entries, missing_history=missing)