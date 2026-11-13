"""Shared source-to-report contract for supplier due and analysis entrypoints."""
import asyncio
from collections import defaultdict

from pydantic import BaseModel

from bill_settlement_core import positions
from supplier_settlement import money
from supplier_report_sources import supplier_sources
from supplier_report_math import snapshot, sum_rows, POSITION_KEYS


class SupplierReport(BaseModel):
    report_name: str
    basis: str
    period: dict
    coverage: dict
    tiles: dict
    table: list[dict]
    invoice_positions: list[dict]
    payment_sources: list[dict]
    settlement_events: list[dict]


async def supplier_report(user, date_from=None, date_to=None, site_ids=None,
                          party_ids=None, party_types=None, checked=None, item_ids=None):
    source = await supplier_sources(user, date_from, date_to, site_ids, party_ids, party_types, checked, item_ids)
    bills, cid, end, previous = source["bills"], user["company_id"], source["end"], source["previous"]
    older = [b for b in bills if previous and b["bill_date"] <= previous]
    closing_positions, opening_positions = await asyncio.gather(
        positions(cid, bills, end), positions(cid, older, previous))
    closing = snapshot(source, closing_positions, end)
    opening = snapshot(source, opening_positions, previous)
    parties = {p["id"]: p for p in source["parties"]}
    bills_by_relation = defaultdict(list)
    for bill in bills:
        bills_by_relation[(bill["party_id"], bill.get("site_id"))].append(bill)
    rows, invoice_rows = [], []
    unknown_dates = legacy_retained = 0
    for (pid, sid), close in closing.items():
        before = opening.get((pid, sid), {})
        selected_bills = bills_by_relation[(pid, sid)]
        period_bills = [b for b in selected_bills if not date_from or b["bill_date"] >= date_from]
        payable_bills = [b for b in selected_bills if closing_positions[b["id"]]["payable_now"] > 0]
        # A missing due date remains unknown; retention is not overdue cash.
        due_dates = [b["due_date"] for b in payable_bills if b.get("due_date")]
        unknown_dates += len(payable_bills) - len(due_dates)
        row = {"supplier_id": pid, "site_id": sid, "supplier": parties[pid]["name"],
            "site": source["sites"].get(sid, "Company / unallocated opening" if not sid else "Unavailable site"),
            "type": parties[pid].get("party_type", ""),
            "opening_supplier_liability": before.get("supplier_liability", 0),
            "opening_held_retention": before.get("retention_held", 0),
            "opening_tax_due": before.get("withholding_due", 0),
            "opening_advance": before.get("unapplied_advance", 0),
            "opening_net_position": before.get("net_position", 0),
            "period_invoice_face": money(sum(money(b.get("grand_total", b.get("total_amount"))) for b in period_bills if not b.get("source_opening_balance_id"))),
            "period_opening_liability": money(sum(b["party_liability_amount"] for b in period_bills if b.get("source_opening_balance_id"))),
            "period_opening_withholding": money(sum(b["withholding_amount"] for b in period_bills if b.get("source_opening_balance_id"))),
            # Dated party opening effective inside the period: + we owe the party, − party owes us.
            "period_party_opening": money(close["opening_balance"] - before.get("opening_balance", 0)),
            "period_withholding": money(close["withholding_amount"] - before.get("withholding_amount", 0)),
            "period_cash_paid": money(close["cash_paid"] - before.get("cash_paid", 0)),
            "period_allocations_net": money(close["allocated_amount"] - before.get("allocated_amount", 0)),
            "period_retention_released_net": money(close["retention_released"] - before.get("retention_released", 0)),
            "period_tax_remitted": money(close["withholding_remitted"] - before.get("withholding_remitted", 0)),
            "payable_now": close["payable_now"], "held_retention": close["retention_held"],
            "supplier_liability": close["supplier_liability"], "tax_due": close["withholding_due"],
            "unapplied_advance": close["unapplied_advance"], "net_position": close["net_position"],
            "legacy_unclassified_cash": close["unclassified_cash"], "unchecked_invoice_face": close["unchecked"],
            "oldest_payable_due_date": min(due_dates) if due_dates else None}
        if source["invoice_filtered"]:
            for key in ("opening_advance", "opening_net_position", "period_party_opening", "period_cash_paid", "unapplied_advance", "net_position", "legacy_unclassified_cash"):
                row[key] = None
        rows.append(row)
    for bill in bills:
        pos = closing_positions[bill["id"]]
        legacy = bool(bill.get("retention_amount") and bill.get("settlement_contract_version") != 2)
        legacy_retained += int(legacy)
        invoice_rows.append({"source_id": bill["id"], "source_type": "opening" if bill.get("source_opening_balance_id") else "bill", "bill_no": bill.get("bill_no", ""),
            "bill_date": bill["bill_date"], "supplier": parties[bill["party_id"]]["name"],
            "site": source["sites"].get(bill.get("site_id"), "Unavailable site"),
            **{key: pos[key] for key in POSITION_KEYS}, "checked": bill.get("checked_status", "unchecked"),
            "settlement_basis": "Legacy terms; release requires source review" if legacy else "Recorded invoice and dated settlements"})
    rows.sort(key=lambda r: (-abs(r["supplier_liability"]), r["supplier_id"], r["site_id"] or ""))
    numeric_keys = [k for k in (rows[0] if rows else []) if k not in ("supplier_id", "site_id", "supplier", "site", "type", "oldest_payable_due_date")]
    totals = {key: sum_rows(rows, key) for key in numeric_keys}
    if not rows:
        totals = {key: 0 for key in ("payable_now", "held_retention", "supplier_liability", "tax_due", "unapplied_advance", "net_position")}
        if source["invoice_filtered"]:
            totals.update(unapplied_advance=None, net_position=None)
    payments = [] if source["invoice_filtered"] else [{"source_id": p["id"], "payment_no": p.get("payment_no", ""),
        "date": p["payment_date"], "supplier": parties[p["party_id"]]["name"],
        "site": source["sites"].get(p.get("site_id"), "Unavailable site"), "cash_amount": money(p.get("amount")),
        "in_period": not date_from or p["payment_date"] >= date_from} for p in source["payments"]]
    events = [{"source_id": e["id"], "invoice_id": e["bill_id"], "bill_no": e.get("bill_no", ""),
        "date": e["effective_date"], "type": e.get("event_type", "release"), "amount": money(e["amount"]),
        "cash_effect": 0, "cost_effect": 0} for e in source["releases"]]
    events += [{"source_id": e["id"], "invoice_id": e["bill_id"], "bill_no": e.get("bill_no", ""),
        "date": e["remittance_date"], "type": "withholding_remittance", "amount": money(e["amount"]),
        "cash_effect": -money(e["amount"]), "cost_effect": 0} for e in source["remittances"]]
    events.sort(key=lambda e: (e["date"], e["source_id"]))
    return SupplierReport(report_name="Supplier Due Summary", basis="supplier-settlement-v164",
        period={"from": date_from or "All recorded history", "to": end},
        coverage={"population": "External invoices and source-linked settlements; inactive parties retained",
            "opening_basis": "Recorded company opening, attributed only to its assigned site; no inferred invoice allocation",
            "date_basis": "Balances at cutoff; period movements include older invoices. Allocations use recorded effective dates.",
            "invoice_filter": "Invoice subset only; cash/advances/net unavailable" if source["invoice_filtered"] else "All eligible invoices",
            "legacy_retained_invoice_count": legacy_retained, "missing_payable_due_date_count": unknown_dates,
            "unclassified_cash_basis": "Legacy contractor cash without invoice allocation is not assumed to be an advance",
            "source_history_limit": "Past overwritten allocation terms cannot be reconstructed from current records",
            "complete_row_set": True}, tiles=totals, table=rows,
        invoice_positions=invoice_rows, payment_sources=payments, settlement_events=events).model_dump()


def comprehensive_supplier(payload, name):
    return {"report_name": name, "basis": payload["basis"], "period": payload["period"],
        "sections": {"summary": payload["tiles"], "coverage": payload["coverage"],
            "by_supplier_site": payload["table"], "invoice_positions": payload["invoice_positions"],
            "payment_sources": payload["payment_sources"], "settlement_events": payload["settlement_events"]}}