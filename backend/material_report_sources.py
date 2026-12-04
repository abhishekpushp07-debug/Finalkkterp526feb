"""Dated stock positions from posted movements, grouped by immutable identity/unit/stage."""
import asyncio
from collections import defaultdict
from fastapi import HTTPException
from financial_report_common import complete, scoped, period_bounds, inside
from stock_periods import IN_TYPES, OUT_TYPES
from supplier_settlement import money
from reconciliation_proof import balance_proof
from rejected_rule import counting


def ids(value):
    return list(dict.fromkeys(x.strip() for x in (value or "").split(",") if x.strip()))


def stock_key(row):
    return (row.get("site_id"), row.get("item_id"), row.get("unit", ""), row.get("wp_stage_id"))


async def material_sources(user, filters):
    end, _ = period_bounds(filters.get("date_from"), filters.get("date_to"))
    start = filters.get("date_from")
    scope = scoped(user, filters.get("sites") or filters.get("site_ids"))
    query = {**scope, "txn_date": {"$lte": end}}
    wanted = ids(filters.get("items"))
    if wanted:
        query["items.item_id"] = {"$in": wanted}
    docs, masters = await asyncio.gather(complete("stock_transactions", counting(query)),
        complete("inventory_stock", {**scope, **({"item_id": {"$in": wanted}} if wanted else {})}))
    site_ids = list({d.get("site_id") for d in docs + masters})
    site_map = {s["id"]: s["name"] for s in await complete("sites", {"company_id": user["company_id"], "id": {"$in": site_ids}})}
    rows, groups, missing = [], defaultdict(list), []
    for doc in sorted(docs, key=lambda d: (d["txn_date"], d.get("created_at") or "", d["id"])):
        kind = doc.get("txn_type")
        for index, line in enumerate(doc.get("items", [])):
            iid = line.get("item_id") or f"__unidentified__{doc['id']}:{index}"
            if wanted and iid not in wanted:
                continue
            direction = 1 if kind in IN_TYPES else -1 if kind in OUT_TYPES else 0
            value = line.get("amount")
            if value is None and line.get("rate") is not None:
                value = line.get("quantity", 0) * line["rate"]
            row = {"source_id": doc["id"], "source_type": "stock_movement", "line_index": index,
                "source_created_at": doc.get("created_at"),
                "date": doc["txn_date"], "txn_type": kind, "txn_no": doc.get("txn_no"),
                "site_id": doc.get("site_id"), "site": site_map.get(doc.get("site_id"), "Unallocated"),
                "item_id": iid, "item": line.get("item_name", ""), "unit": line.get("unit", ""),
                # Stock leaves/returns to its stock stage; a consumption's work stage is only where it was used.
                "wp_stage_id": line.get("stock_wp_stage_id", line.get("wp_stage_id")), "use_stage_id": line.get("wp_stage_id"),
                "quantity": line.get("quantity", 0),
                "value": money(value) if value is not None else None, "direction": direction,
                "is_opening": kind == "opening_stock", "transfer_id": doc.get("transfer_id"),
                "party_id": doc.get("party_id"), "remarks": doc.get("remarks") or "",
                "source_bill_id": doc.get("source_bill_id"), "source_challan_id": doc.get("source_challan_id"),
                "source_consumption_id": doc.get("source_consumption_id"),
                "source_opening_balance_id": doc.get("source_opening_balance_id"),
                "checked_status": doc.get("checked_status", "unchecked")}
            for field, source_type in (("source_bill_id", "bill"), ("source_challan_id", "challan"),
                ("transfer_id", "transfer"), ("source_consumption_id", "consumption"), ("source_opening_balance_id", "opening")):
                if doc.get(field):
                    row.update(original_source_id=doc[field], original_source_type=source_type)
                    break
            if direction == 0 or value is None:
                missing.append({"source_id": doc["id"], "status": "Movement direction/value unavailable", "key": stock_key(row)})
            if not line.get("item_id"):
                missing.append({"source_id": doc["id"], "status": "Original item identity unavailable; name not used as a substitute", "key": stock_key(row)})
            groups[stock_key(row)].append(row)
            rows.append(row)
    if len(rows) > 30000:
        raise HTTPException(409, "Narrow stock report filters; no partial line total returned")
    master_map = {stock_key({**m, "item": m.get("item_name")}): m for m in masters}
    positions, proofs = [], []
    for key, sources in groups.items():
        sample = sources[0]
        prior = [r for r in sources if start and r["date"] < start]
        period = [r for r in sources if inside(r["date"], start, end)]
        unknown = [m for m in missing if m["key"] == key]
        def quantity(seq):
            return round(sum(r["quantity"] * r["direction"] for r in seq), 4)
        def value(seq):
            return money(sum((r["value"] or 0) * r["direction"] for r in seq))
        introduction = [r for r in period if r["is_opening"]]
        incoming = [r for r in period if not r["is_opening"] and r["direction"] > 0]
        outgoing = [r for r in period if r["direction"] < 0]
        qty, val = quantity(sources), value(sources)
        positions.append({"site_id": key[0], "item_id": key[1], "unit": key[2], "wp_stage_id": key[3],
            "site": sample["site"], "item": sample["item"], "quantity": qty, "value": None if unknown else val,
            "known_value": val, "avg_rate": round(val / qty, 8) if qty and not unknown else None,
            "reorder_level": master_map.get(key, {}).get("reorder_level", 0), "min_stock": master_map.get(key, {}).get("min_stock", 0),
            "last_movement": sources[-1]["date"], "source_count": len(sources)})
        entity = "|".join(str(v or "") for v in key)
        for unit, precision, fn, close in ((key[2] or "quantity", 4, quantity, qty), ("INR", 2, value, None if unknown else val)):
            proofs.append(balance_proof(entity, sample["item"] + " · " + sample["site"], opening=fn(prior),
                introduced=fn(introduction), increases=fn(incoming), decreases=-fn(outgoing), closing=close,
                unit=unit, precision=precision, missing=[m["status"] for m in unknown], source_ids=[r["source_id"] for r in sources]))
    # A nonzero cache with no source history is an actual gap, not a clean zero.
    # Future-dated source records are not missing historical transactions.
    absent = [m for k, m in master_map.items() if k not in groups and (m.get("quantity") or m.get("value"))]
    if absent:
        future = await complete("stock_transactions", counting({**scope, "txn_date": {"$gt": end},
            "items.item_id": {"$in": [m.get("item_id") for m in absent]}}))
        future_keys = {stock_key({**line, "site_id": doc.get("site_id")}) for doc in future for line in doc.get("items", [])}
        for m in absent:
            if stock_key(m) not in future_keys:
                missing.append({"source_id": m.get("id"), "status": "Nonzero stock cache lacks dated source history", "key": stock_key(m)})
    return {"positions": positions, "movements": rows, "documents": docs, "proofs": proofs,
        "missing": [{k: v for k, v in m.items() if k != "key"} for m in missing], "start": start, "end": end}