"""Ten material transfer views without inventing financial revenue or costs."""
from collections import defaultdict
from fastapi import HTTPException
from financial_report_common import report, inside
from transfer_report_sources import transfer_sources
from material_report_sources import ids
from supplier_settlement import money
from report_row_filters import matches
from reconciliation_proof import balance_proof


async def transfer_view(view, user, filters):
    source = await transfer_sources(user, filters)
    start, end = source["start"], source["end"]
    # A dated window lists transfers dated in it, moving in it, or still carrying goods at its end.
    positions = [p for p in source["positions"] if matches(p, filters, "dispatched_value", ("transfer_no", "from", "to"))
                 and (not start or inside(p["date"], start, end) or p["period_dispatched"] or p["period_received"]
                      or p["period_returned"] or p["in_transit_value"] is None or p["in_transit_value"] != 0)]
    statuses = ids(filters.get("statuses") or filters.get("checked_status"))
    statuses = [mapped for status in statuses for mapped in ({"pending": ["requested", "approved"], "closed": ["received"],
        "completed": ["received"], "in_transit": ["dispatched", "partially_received"]}.get(status, [status]))]
    if statuses:
        positions = [p for p in positions if p["status"] in statuses]
    if view in ("in-transit", "delayed-receipts"):
        positions = [p for p in positions if p["in_transit"] is True
            or (p["in_transit_value"] is None and p["recorded_status"] in ("dispatched", "partially_received"))]
    if view == "delayed-receipts":
        days = filters.get("days_threshold", 3)
        if days < 0:
            raise HTTPException(422, "Days threshold cannot be negative")
        positions = [p for p in positions if p["days_in_transit"] is None or p["days_in_transit"] >= days]
    allowed = {p["source_id"] for p in positions}
    lines = [r for r in source["lines"] if r["source_id"] in allowed]
    moves = [r for r in source["movements"] if r["transfer_id"] in allowed]
    proofs = [p for p in source["proofs"] if p["entity_id"] in allowed]
    missing = [m for m in source["missing"] if m["source_id"] in allowed]
    summary = {"total_transfers": len(positions), "known_dispatched_value": money(sum(p["dispatched_value"] for p in positions)),
        "period_dispatched_value": money(sum(p["period_dispatched"] for p in positions)),
        "known_in_transit_value": money(sum(p["in_transit_value"] or 0 for p in positions)),
        "in_transit_value": None if missing else money(sum(p["in_transit_value"] or 0 for p in positions)),
        "period_received_value": money(sum(p["period_received"] for p in positions)),
        "period_returned_value": money(sum(p["period_returned"] for p in positions)),
        "company_profit_impact": 0, "missing_history_count": len(missing)}
    data = positions
    groups = defaultdict(list)
    if view in ("by-source", "by-destination", "warehouse-movement"):
        field, name = ("source_site_id", "from") if view == "by-source" else ("destination_site_id", "to")
        for p in positions:
            if view != "warehouse-movement" and source["selected"] and p[field] not in source["selected"]:
                continue
            groups[p[field] if view != "warehouse-movement" else (p["source_site_id"], p["destination_site_id"])].append(p)
        label = (lambda rows: {"route": rows[0]["from"] + " → " + rows[0]["to"]}) if view == "warehouse-movement" else (
            lambda rows: {"site_id": rows[0][field], "site": rows[0][name],
                          ("sent_to" if view == "by-source" else "received_from"): ", ".join(sorted({r["to" if view == "by-source" else "from"] for r in rows}))})
        data = [{**label(rows), "count": len(rows),
            "period_dispatched_value": money(sum(p["period_dispatched"] for p in rows)),
            "period_received_value": money(sum(p["period_received"] for p in rows)),
            "period_returned_value": money(sum(p["period_returned"] for p in rows)),
            "known_pending_value": money(sum(p["in_transit_value"] or 0 for p in rows))} for rows in groups.values()]
    elif view == "by-item":
        for line in lines:
            groups[(line["item_id"], line["unit"])].append(line)
        data = [{"item_id": key[0], "item": rows[0]["item"], "unit": key[1],
            **{k: None if any(r[k] is None for r in rows) else round(sum(r[k] for r in rows), 4 if "quantity" in k else 2) for k in ("dispatched_quantity", "received_quantity", "returned_quantity", "in_transit_quantity", "dispatched_value")}}
            for key, rows in groups.items()]
    elif view == "value-impact":
        names = {p["source_site_id"]: p["from"] for p in positions} | {p["destination_site_id"]: p["to"] for p in positions}
        for r in moves:
            groups[r["site_id"]].append(r)
        data = [{"site_id": key, "site": names.get(key, "Site"), "asset_increase": money(sum(r["value"] or 0 for r in rows if r["kind"] != "transfer_out")),
            "asset_decrease": money(sum(r["value"] or 0 for r in rows if r["kind"] == "transfer_out")),
            "net_asset_change": money(sum((r["value"] or 0) * (-1 if r["kind"] == "transfer_out" else 1) for r in rows)),
            "income": 0, "expense": 0} for key, rows in groups.items()]
    elif view == "exceptions":
        data = missing + [{"source_id": p["source_id"], "source_type": "transfer", "issue": "Received/returned value exceeds dispatched source"}
                          for p in positions if p["in_transit_value"] is not None and p["in_transit_value"] < 0]
        data.extend({"source_id": r["source_id"], "source_type": "transfer", "item": r["item"], "unit": r["unit"],
            "issue": "Received/returned quantity exceeds dispatched source", "quantity": r["in_transit_quantity"]}
            for r in lines if r["in_transit_quantity"] is not None and r["in_transit_quantity"] < 0)
    value_proofs = [p for p in proofs if p["unit"] == "INR"]
    if view == "value-impact" and not source["selected"]:
        # Internal relocation: what sites lose, sites gain or goods still on the road hold. Company total stays 0.
        transit_change = money(sum((p["closing"] or 0) - (p["opening"] or 0) for p in value_proofs if p["entity_id"] in allowed))
        site_net = money(sum(r["net_asset_change"] for r in data))
        summary.update(site_net_asset_change=site_net, in_transit_change=transit_change,
                       company_net_change=money(site_net + transit_change))
    total_proof = balance_proof("selected-in-transit", "Selected goods in transit",
        opening=sum(p["opening"] or 0 for p in value_proofs), increases=sum(p["increases"] or 0 for p in value_proofs),
        decreases=sum(p["decreases"] or 0 for p in value_proofs), closing=summary["in_transit_value"], missing=missing,
        source_ids=[source_id for p in value_proofs for source_id in p["source_ids"]])
    result = report("Transfer " + view.replace("-", " ").title(), source["start"], source["end"], summary,
        basis="Dated carrying-value movements. Dispatch − receipt − return = goods in transit. Internal asset relocation is not company income/expense. Quantities grouped only by item/unit; restricted-site balances excluded.",
        breakdown=data, positions=positions, item_lines=lines, sources=moves, reconciliation=[total_proof, *proofs], missing_history=missing)
    return {**result, "tiles": summary, "data": data}