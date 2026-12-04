"""Invoice item spend and comparable rates, without counting the receipt twice."""
from collections import defaultdict
from financial_report_common import complete, scoped, period_bounds, report, known_sum
from supplier_settlement import external_bill_query, money
from rejected_rule import counting


async def item_purchase_report(user, start=None, end=None, site_ids=None, supplier_ids=None, item_ids=None, rates=False):
    end, _ = period_bounds(start, end)
    base = scoped(user, site_ids)
    if supplier_ids:
        base["party_id"] = {"$in": supplier_ids.split(",") if isinstance(supplier_ids, str) else supplier_ids}
    dates = {"$lte": end, **({"$gte": start} if start else {})}
    bills = await complete("bills", {**base, **external_bill_query(), "bill_date": dates})
    pending = await complete("challans", counting({**base, "challan_date": dates}))
    # The reverse link is authoritative even if an old conversion flag is absent.
    linked = await complete("bills", counting({**base, "source_challan_id": {"$in": [c["id"] for c in pending]}}), projection={"_id": 0, "source_challan_id": 1, "bill_date": 1})
    converted = {b["source_challan_id"] for b in linked if b.get("bill_date") and b["bill_date"] <= end}
    linked_ids = {b["source_challan_id"] for b in linked if b.get("bill_date")}
    unresolved = [c for c in pending if (c.get("is_converted") or c.get("converted_bill_id")) and c["id"] not in linked_ids]
    unresolved_ids = {c["id"] for c in unresolved}
    pending = [c for c in pending if c["id"] not in converted | unresolved_ids]
    party_ids = {b.get("party_id") for b in bills + pending}
    parties = await complete("parties", {"company_id": user["company_id"], "id": {"$in": list(party_ids)}}, projection={"_id": 0, "id": 1, "name": 1})
    names = {p["id"]: p["name"] for p in parties}
    selected = set(item_ids.split(",") if isinstance(item_ids, str) else item_ids or [])
    observations, headers, unbilled = [], [], []
    missing = [{"source_id": c["id"], "status": "Conversion date/source unavailable; not assumed to be an unbilled purchase"} for c in unresolved]
    for doc, billed in [(b, True) for b in bills] + [(c, False) for c in pending]:
        lines = doc.get("line_items", [])
        if billed:
            face = doc.get("grand_total", doc.get("total_amount"))
            values = [line.get("amount") for line in lines]
            known = money(sum(v for v in values if v is not None))
            headers.append({"source_type": "bill", "source_id": doc["id"], "date": doc["bill_date"], "bill_no": doc.get("bill_no", ""),
                "invoice_face": face, "verified_all_line_value": known,
                "header_or_unallocated_difference": money(face - known) if face is not None and all(v is not None for v in values) else None})
        for index, line in enumerate(lines):
            iid = line.get("item_id") or line.get("item_name")
            if selected and iid not in selected and line.get("item_name") not in selected:
                continue
            qty, value = line.get("quantity"), line.get("amount")
            unit = line.get("unit")
            if qty is None or value is None or not unit:
                missing.append({"source_id": doc["id"], "line": index + 1, "status": "Quantity, value or unit missing; rate not inferred"})
            row = {"source_type": "bill" if billed else "challan", "source_id": doc["id"], "line": index + 1,
                "supplier_id": doc.get("party_id"), "supplier": names.get(doc.get("party_id"), "Unavailable party"),
                "site_id": doc.get("site_id"), "item_id": iid, "item": line.get("item_name", iid), "unit": unit,
                "date": doc.get("bill_date") if billed else doc.get("challan_date"), "quantity": qty, "line_value": value,
                "rate_basis": line.get("rate_basis") or "recorded invoice line value / quantity",
                "recorded_rate": line.get("rate"),
                "effective_unit_rate": round(value / qty, 6) if value is not None and qty and unit else None}
            (observations if billed else unbilled).append(row)
    buckets = defaultdict(list)
    for row in observations:
        buckets[(row["supplier_id"], row["item_id"], row["unit"], row["rate_basis"])].append(row)
    aggregates = []
    for (supplier_id, item_id, unit, basis), rows in buckets.items():
        usable = [r for r in rows if r["effective_unit_rate"] is not None]
        qty = sum(r["quantity"] for r in usable)
        amount = money(sum(r["line_value"] for r in usable))
        latest = max(usable, key=lambda r: (r["date"], r["source_id"], r["line"])) if usable else None
        aggregates.append({"supplier_id": supplier_id, "item_id": item_id, "supplier": rows[0]["supplier"], "item": rows[0]["item"], "unit": unit, "rate_basis": basis,
            "quantity": None if any(r["quantity"] is None for r in rows) else sum(r["quantity"] for r in rows),
            "verified_line_value": known_sum(rows, "line_value"), "weighted_rate": round(amount / qty, 6) if qty else None,
            "min_rate": min((r["effective_unit_rate"] for r in usable), default=None), "max_rate": max((r["effective_unit_rate"] for r in usable), default=None),
            "latest_rate": latest["effective_unit_rate"] if latest else None, "latest_date": latest["date"] if latest else None,
            "source_count": len({r["source_id"] for r in rows}), "incomplete_lines": len(rows) - len(usable),
            "sources": [{"source_id": sid, "source_type": "bill"} for sid in sorted({r["source_id"] for r in rows})]})
    return report("Supplier Comparable Purchase Rates" if rates else "Supplier Invoice Item Spend", start, end,
        {"verified_selected_line_value": known_sum(observations, "line_value"), "invoice_count": len(bills),
            "unbilled_receipt_count": len(pending), "missing_history_count": len(missing)},
        basis="External billed line values only. Unbilled receipts separate. Different items/units/rate bases not pooled; weighted rate uses compatible quantity. Header bridge covers full invoices, not an arbitrary allocation to filtered items.",
        by_supplier_item=aggregates, billed_line_sources=observations, invoice_header_bridge=headers, unbilled_receipt_lines=unbilled, missing_history=missing)