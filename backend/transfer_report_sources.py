"""Internal cargo conservation from dated dispatch/receipt/return movements."""
from collections import defaultdict
from datetime import date
from financial_report_common import complete, scoped, period_bounds, inside
from material_report_sources import ids
from supplier_settlement import money
from reconciliation_proof import balance_proof
from transaction_queries import site_scope
from rejected_rule import counting


async def transfer_sources(user, filters):
    start = filters.get("date_from")
    end, _ = period_bounds(start, filters.get("date_to"))
    scope = scoped(user, filters.get("site_ids") or filters.get("sites"))
    selected = scope.get("site_id", {}).get("$in", [])
    allowed = site_scope(user).get("site_id", {}).get("$in")
    query = {"company_id": user["company_id"], "transfer_date": {"$lte": end}}
    if selected:
        query["$or"] = [{"source_site_id": {"$in": selected}}, {"destination_site_id": {"$in": selected}}]
    for param, field in (("source_sites", "source_site_id"), ("dest_sites", "destination_site_id")):
        if filters.get(param):
            scoped(user, filters[param])
            query[field] = {"$in": ids(filters[param])}
    docs = await complete("site_transfers_v2", counting(query), 5000)
    events = await complete("stock_transactions", counting({"company_id": user["company_id"],
        "transfer_id": {"$in": [d["id"] for d in docs]}, "txn_date": {"$lte": end}})) if docs else []
    grouped = defaultdict(list)
    for event in events:
        grouped[event["transfer_id"]].append(event)
    positions, lines, movements, proofs, missing = [], [], [], [], []
    wanted = set(ids(filters.get("items")))
    for doc in docs:
        own = grouped[doc["id"]]
        source_lines = doc.get("line_items", [])
        if wanted and not any(l.get("item_id") in wanted for l in source_lines):
            continue
        ledger = []
        for event in own:
            kind = event.get("txn_type")
            if kind not in ("transfer_out", "transfer_in", "return_in"):
                continue
            for index, line in enumerate(event.get("items", [])):
                parent_index = line.get("transfer_line_index", index if kind == "transfer_out" else None)
                if parent_index is None:
                    candidates = [i for i, parent in enumerate(source_lines) if parent.get("item_id") == line.get("item_id")
                                  and parent.get("unit", "") == line.get("unit", "")]
                    if len(candidates) == 1:
                        parent_index = candidates[0]
                if wanted and line.get("item_id") not in wanted:
                    continue
                value = line.get("amount")
                if value is None and line.get("rate") is not None:
                    value = line.get("quantity", 0) * line["rate"]
                ledger.append({"source_id": event["id"], "source_type": "stock_movement", "transfer_id": doc["id"],
                    "original_source_id": doc["id"], "original_source_type": "transfer",
                    "date": event["txn_date"], "site_id": event.get("site_id"), "kind": kind,
                    "line_index": parent_index, "item_id": line.get("item_id"), "item": line.get("item_name"),
                    "unit": line.get("unit", ""), "quantity": line.get("quantity", 0), "value": value})
        outgoing = [r for r in ledger if r["kind"] == "transfer_out"]
        gaps = []
        if not outgoing and doc.get("status") not in ("requested", "approved", "cancelled"):
            gaps.append("Recorded transfer lacks dated dispatch history")
        if any(r["value"] is None for r in ledger):
            gaps.append("Movement carrying value unavailable")
        if any(r["line_index"] is None for r in ledger):
            gaps.append("Receipt/return line identity unavailable")
        if gaps:
            missing.append({"source_id": doc["id"], "source_type": "transfer", "issues": gaps})
        def value(kind, period=False):
            return money(sum(r["value"] or 0 for r in ledger if r["kind"] == kind and (not period or inside(r["date"], start, end))))
        sent, received, returned = (value(k) for k in ("transfer_out", "transfer_in", "return_in"))
        remaining = money(sent - received - returned)
        remaining_by_line = defaultdict(float)
        for movement in ledger:
            remaining_by_line[movement["line_index"]] += movement["quantity"] * (1 if movement["kind"] == "transfer_out" else -1)
        has_pending = any(round(quantity, 4) > 0 for quantity in remaining_by_line.values())
        has_settlement = any(r["kind"] != "transfer_out" and r["quantity"] > 0 for r in ledger)
        age = (date.fromisoformat(end) - date.fromisoformat(min(r["date"] for r in outgoing))).days if outgoing else None
        status = "history_unavailable" if gaps else "partially_received" if has_pending and has_settlement else "dispatched" if has_pending else "received" if outgoing else doc.get("status", "requested")
        # A site filter narrows rows; only sites outside the actor's own access are masked.
        source_name = doc.get("source_site_name", "Source site") if allowed is None or doc.get("source_site_id") in allowed else "Restricted site"
        dest_name = doc.get("destination_site_name", "Destination site") if allowed is None or doc.get("destination_site_id") in allowed else "Restricted site"
        row = {"source_id": doc["id"], "source_type": "transfer", "transfer_no": doc.get("transfer_no", ""),
            "date": doc["transfer_date"], "from": source_name, "to": dest_name,
            "source_site_id": doc.get("source_site_id"), "destination_site_id": doc.get("destination_site_id"),
            "status": status, "recorded_status": doc.get("status"), "dispatched_value": sent,
            "in_transit": None if gaps else has_pending,
            "received_value": received, "returned_value": returned, "in_transit_value": None if gaps else remaining,
            "value": None if gaps else remaining, "days_in_transit": age, "company_profit_impact": 0,
            "period_dispatched": value("transfer_out", True), "period_received": value("transfer_in", True),
            "period_returned": value("return_in", True), "source_count": len(ledger)}
        positions.append(row)
        prior = [r for r in ledger if start and r["date"] < start]
        before = money(sum((r["value"] or 0) * (1 if r["kind"] == "transfer_out" else -1) for r in prior))
        proofs.append(balance_proof(doc["id"], row["transfer_no"], opening=before,
            increases=row["period_dispatched"], decreases=row["period_received"] + row["period_returned"],
            closing=row["in_transit_value"], missing=gaps, source_ids=[r["source_id"] for r in ledger]))
        for index, original in enumerate(source_lines):
            if wanted and original.get("item_id") not in wanted:
                continue
            own_line = [r for r in ledger if r["line_index"] == index]
            qty = lambda kind: round(sum(r["quantity"] for r in own_line if r["kind"] == kind), 4)
            sent_qty, received_qty, returned_qty = (qty(k) for k in ("transfer_out", "transfer_in", "return_in"))
            lines.append({"source_id": doc["id"], "source_type": "transfer", "item_id": original.get("item_id"),
                "item": original.get("item_name", ""), "unit": original.get("unit", ""),
                "dispatched_quantity": sent_qty, "received_quantity": received_qty, "returned_quantity": returned_qty,
                "in_transit_quantity": None if gaps else round(sent_qty - received_qty - returned_qty, 4),
                "dispatched_value": money(sum(r["value"] or 0 for r in own_line if r["kind"] == "transfer_out"))})
            before_quantity = sum(r["quantity"] * (1 if r["kind"] == "transfer_out" else -1) for r in own_line if start and r["date"] < start)
            period_line = [r for r in own_line if inside(r["date"], start, end)]
            proofs.append(balance_proof(doc["id"], row["transfer_no"] + " · " + original.get("item_name", ""),
                opening=before_quantity, increases=sum(r["quantity"] for r in period_line if r["kind"] == "transfer_out"),
                decreases=sum(r["quantity"] for r in period_line if r["kind"] != "transfer_out"),
                closing=None if gaps else sent_qty - received_qty - returned_qty, unit=original.get("unit") or "quantity",
                precision=4, missing=gaps, source_ids=[r["source_id"] for r in own_line]))
        movements.extend(r for r in ledger if (not selected or r["site_id"] in selected) and inside(r["date"], start, end))
    return {"positions": positions, "lines": lines, "movements": movements, "proofs": proofs,
        "missing": missing, "start": start, "end": end, "selected": selected}