"""Inventory views over the same complete source ledger, without mixed-unit totals."""
from collections import defaultdict
from datetime import date, timedelta
from fastapi import HTTPException
from financial_report_common import complete, report, inside
from material_report_sources import material_sources, ids, stock_key
from report_row_filters import matches
from reconciliation_proof import balance_proof
from supplier_settlement import money
from challan_numbers import refs_of, joined


async def purchase_rows(user, source, filters):
    rows = [r for r in source["movements"] if r["txn_type"] in ("grn_receive", "bill_receive") and inside(r["date"], source["start"], source["end"])]
    parent_ids = {kind: [r["source_" + kind + "_id"] for r in rows if r.get("source_" + kind + "_id")] for kind in ("bill", "challan")}
    parents = {}
    for kind, values in parent_ids.items():
        parents.update({r["id"]: r for r in await complete(kind + "s", {"company_id": user["company_id"], "id": {"$in": values}})})
    result = []
    parties = set(ids(filters.get("parties")))
    # A direct GRN has no parent document; its own supplier is the source party.
    party_of = {r["source_id"]: parents.get(r.get("source_bill_id") or r.get("source_challan_id"), {}).get("party_id") or r.get("party_id") for r in rows}
    names = {p["id"]: p["name"] for p in await complete("parties", {"company_id": user["company_id"],
        "id": {"$in": [x for x in set(party_of.values()) if x]}}, projection={"_id": 0, "id": 1, "name": 1})}
    for r in rows:
        parent = parents.get(r.get("source_bill_id") or r.get("source_challan_id"), {})
        if parent.get("transfer_id") or parent.get("document_type") == "site_to_site" or parent.get("bill_type") == "site_transfer_bill":
            continue
        party_id = party_of[r["source_id"]]
        if parties and party_id not in parties:
            continue
        numbers = joined(refs_of(parent, parent if r.get("source_challan_id") else None)) if parent else {}
        result.append({**r, "party_id": party_id, "party": names.get(party_id) or parent.get("party_name") or "Unallocated",
            "company_challan_no": numbers.get("company_challan_nos", ""), "vehicle_no": numbers.get("vehicle_nos", ""),
            "rate": round(r["value"] / r["quantity"], 8) if r["quantity"] and r["value"] is not None else None})
    return result


async def inventory_view(view, user, filters):
    if view == "transfers":
        from transfer_report_views import transfer_view
        return await transfer_view("register", user, filters)
    source = await material_sources(user, filters)
    positions = [p for p in source["positions"] if matches(p, filters, "value", ("item", "site"))]
    selected_keys = {stock_key(p) for p in positions}
    source["movements"] = [r for r in source["movements"] if stock_key(r) in selected_keys]
    proof_ids = {"|".join(str(v or "") for v in key) for key in selected_keys}
    source["proofs"] = [p for p in source["proofs"] if p["entity_id"] in proof_ids]
    period = [r for r in source["movements"] if inside(r["date"], source["start"], source["end"])]
    data, sources, transit = positions, source["movements"], []
    groups = defaultdict(list)
    summary = {"total_positions": len(positions), "known_value": money(sum(r["known_value"] for r in positions)),
        "total_value": None if source["missing"] else money(sum(r["known_value"] for r in positions)),
        "missing_history_count": len(source["missing"])}
    if view == "movement":
        kinds = ids(filters.get("txn_types"))
        sources = [r for r in period if not kinds or r["txn_type"] in kinds]
        for r in sources:
            groups[r["source_id"]].append(r)
        data = [{"source_id": key, "source_type": "stock_movement", "date": rows[0]["date"], "txn_no": rows[0]["txn_no"],
            "type": rows[0]["txn_type"], "site": rows[0]["site"], "items_count": len(rows),
            "total": money(sum(r["value"] or 0 for r in rows))} for key, rows in groups.items()]
        summary.update(total_txns=len(data), inbound=sum(rows[0]["direction"] > 0 for rows in groups.values()),
                       outbound=sum(rows[0]["direction"] < 0 for rows in groups.values()))
    elif view == "low-stock":
        zero = [p for p in positions if p["quantity"] == 0]
        low = [p for p in positions if 0 < p["quantity"] <= p["reorder_level"]]
        negative = [p for p in positions if p["quantity"] < 0]
        data = [{**p, "deficit": round(max(0, p["reorder_level"] - p["quantity"]), 4)} for p in zero + low + negative]
        summary.update(low_stock=len(low), zero_stock=len(zero), negative_stock=len(negative),
                       normal=len(positions) - len(zero) - len(low) - len(negative))
    elif view in ("by-item", "by-site"):
        from material_site_report import transit_lines
        wanted = set(ids(filters.get("items")))
        transit = [t for t in await transit_lines(user, filters.get("sites") or filters.get("site_ids"), source["end"])
                   if t["in_transit_qty"] and (not wanted or t["item_id"] in wanted)]
        for p in positions:
            groups[(p["item_id"], p["unit"]) if view == "by-item" else p["site_id"]].append(p)
        data = []
        for key, rows in groups.items():
            value = None if any(p["value"] is None for p in rows) else money(sum(p["value"] for p in rows))
            row = {"item": rows[0]["item"] if view == "by-item" else None, "site": rows[0]["site"] if view == "by-site" else None,
                "identity": key, "unit": rows[0]["unit"] if view == "by-item" else None,
                "quantity": round(sum(p["quantity"] for p in rows), 4) if view == "by-item" else None,
                "position_count": len(rows), "known_value": money(sum(p["known_value"] for p in rows)), "value": value}
            if view == "by-item":
                moving = [t for t in transit if (t["item_id"], t["unit"]) == key]
                row.update(weighted_rate=round(value / row["quantity"], 4) if value is not None and row["quantity"] else None,
                    in_transit_qty=round(sum(t["in_transit_qty"] for t in moving), 4),
                    in_transit_value=money(sum(t["in_transit_value"] for t in moving)))
                row.update(company_qty=round(row["quantity"] + row["in_transit_qty"], 4),
                    company_value=None if value is None else money(value + row["in_transit_value"]))
            else:
                row.update(distinct_items=len({p["item_id"] for p in rows if p["quantity"] or p["known_value"]}),
                    in_transit_out_value=money(sum(t["in_transit_value"] for t in transit if t["source_site_id"] == key)),
                    in_transit_in_value=money(sum(t["in_transit_value"] for t in transit if t["destination_site_id"] == key)))
            data.append(row)
        summary.update(in_transit_value=money(sum(t["in_transit_value"] for t in transit)),
            distinct_items=len({p["item_id"] for p in positions if p["quantity"] or p["known_value"]}))
    elif view in ("rate-history", "supplier-purchase"):
        sources = await purchase_rows(user, source, filters)
        for r in sources:
            key = (r["item_id"], r["unit"]) if view == "rate-history" else r["party_id"]
            groups[key].append(r)
        data = []
        for key, rows in groups.items():
            quantity = sum(r["quantity"] for r in rows)
            value = money(sum(r["value"] or 0 for r in rows))
            if view == "supplier-purchase":
                data.append({"party_id": key, "party": rows[0]["party"], "receipt_count": len({r["source_id"] for r in rows}), "received_stock_value": value})
            else:
                rates = [r["rate"] for r in rows if r["rate"] is not None]
                latest = max(rows, key=lambda r: (r["date"], r.get("source_created_at") or "", r["source_id"]))
                last_day = [r for r in rows if r["date"] == latest["date"]]
                uncertain_order = len(last_day) > 1 and any(not r.get("source_created_at") for r in last_day)
                data.append({"item_id": key[0], "item": rows[0]["item"], "unit": key[1], "received_quantity": round(quantity, 4),
                    "received_value": value, "weighted_average_rate": round(value / quantity, 8) if quantity else None,
                    "min_rate": min(rates) if rates else None, "max_rate": max(rates) if rates else None,
                    "latest_rate": None if uncertain_order else latest["rate"], "latest_date": latest["date"], "receipt_count": len(rows),
                    "rate_order_status": "Same-day order unavailable" if uncertain_order else "Dated source order"})
        summary.update(received_stock_value=money(sum(r["value"] or 0 for r in sources)))
    elif view == "consumption":
        # Actual use = issues minus their linked unused-material returns (same rule as work-package use).
        issued = [r for r in period if r["txn_type"] in ("consumption", "issue")]
        returned = [r for r in period if r["txn_type"] == "return_in" and r.get("source_consumption_id")]
        sources = issued + returned
        for r in sources:
            groups[(r["site_id"], r["item_id"], r["unit"], r["use_stage_id"])].append(r)
        def qty(seq):
            return round(sum(r["quantity"] for r in seq), 4)
        def val(seq):
            return money(sum(r["value"] or 0 for r in seq))
        data = []
        for key, rows in groups.items():
            out, back = [r for r in rows if r["txn_type"] != "return_in"], [r for r in rows if r["txn_type"] == "return_in"]
            data.append({"site_id": key[0], "site": rows[0]["site"], "item": rows[0]["item"], "item_id": key[1], "unit": key[2], "wp_stage_id": key[3],
                "issued_quantity": qty(out), "returned_quantity": qty(back), "net_quantity": round(qty(out) - qty(back), 4),
                "issued_value": val(out), "returned_value": val(back), "net_value": money(val(out) - val(back))})
        summary.update(issue_transactions=len({r["source_id"] for r in issued}), return_transactions=len({r["source_id"] for r in returned}),
            issued_value=val(issued), returned_value=val(returned), consumed_value=money(val(issued) - val(returned)))
    elif view == "dead-stock":
        days = filters.get("days", 90)
        if not 0 <= days <= 36600:
            raise HTTPException(422, "Days must be between0 and36600")
        cutoff = (date.fromisoformat(source["end"]) - timedelta(days=days)).isoformat()
        data = [p for p in positions if p["quantity"] > 0 and p["last_movement"] < cutoff]
        summary.update(dead_items=len(data), known_dead_value=money(sum(r["known_value"] for r in data)), threshold_days=days)
    value_proofs = [p for p in source["proofs"] if p["unit"] == "INR"]
    total_proof = balance_proof("selected-stock-value", "Selected stock value",
        opening=sum(p["opening"] or 0 for p in value_proofs), introduced=sum(p["opening_introduced"] or 0 for p in value_proofs),
        increases=sum(p["increases"] or 0 for p in value_proofs), decreases=sum(p["decreases"] or 0 for p in value_proofs),
        closing=summary["total_value"], missing=source["missing"], source_ids=[source_id for p in value_proofs for source_id in p["source_ids"]])
    result = report("Inventory " + view.replace("-", " ").title(), source["start"], source["end"], summary,
        basis="Posted stock movements at carrying value, including bill receipts, openings and source returns. Quantity proof is separate for each site/item/unit/stage. Purchase views show external received stock, not duplicate invoice expense. No cached future balance or silent row truncation.",
        breakdown=data, sources=sources, reconciliation=[total_proof, *source["proofs"]], missing_history=source["missing"],
        **({"in_transit": transit} if transit else {}))
    return {**result, "summary": summary, "data": data, "total_value": summary["total_value"], "total_items": len(positions)}