"""Q08 site material bridge and I23 site stock from dated stock movements; transit is a separate state."""
from collections import defaultdict

from financial_report_common import complete, inside, report, scoped
from material_report_sources import material_sources, stock_key
from supplier_settlement import money
from rejected_rule import counting

FAMILY = {"opening_stock": "opening_introduced", "bill_receive": "purchased", "grn_receive": "purchased",
          "transfer_in": "transfer_received", "adjustment_plus": "adjusted_up", "consumption": "consumed",
          "issue": "consumed", "transfer_out": "transfer_dispatched", "adjustment_minus": "adjusted_down",
          "return_out": "returned_to_supplier"}
FAMILIES = ("opening_introduced", "purchased", "transfer_received", "transit_returned", "consumption_returned", "adjusted_up",
            "consumed", "transfer_dispatched", "adjusted_down", "returned_to_supplier")


def family(row):
    if row["txn_type"] == "return_in":
        return "transit_returned" if row.get("transfer_id") else "consumption_returned"
    return FAMILY.get(row["txn_type"], "unclassified")


def signed(rows):
    return round(sum(r["quantity"] * r["direction"] for r in rows), 4), money(sum((r["value"] or 0) * r["direction"] for r in rows))


async def transit_lines(user, site_ids, end):
    """Dispatched minus received minus returned-to-source, per transfer line, at the cutoff."""
    selected = scoped(user, site_ids).get("site_id", {}).get("$in")
    query = {"company_id": user["company_id"], "transfer_date": {"$lte": end}}
    if selected:
        query["$or"] = [{"source_site_id": {"$in": selected}}, {"destination_site_id": {"$in": selected}}]
    transfers = await complete("site_transfers_v2", counting(query))
    legs = await complete("stock_transactions", counting({"company_id": user["company_id"], "txn_date": {"$lte": end},
                                                 "transfer_id": {"$in": [t["id"] for t in transfers]}}))
    moved = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))
    for leg in legs:
        kind = {"transfer_out": "dispatched", "transfer_in": "received", "return_in": "returned"}.get(leg["txn_type"])
        for index, line in enumerate(leg.get("items", [])):
            if kind:
                slot = moved[(leg["transfer_id"], line.get("transfer_line_index", index) if kind != "dispatched" else index)][kind]
                slot[0] += line.get("quantity", 0)
                slot[1] += line.get("amount") or 0
    rows = []
    for t in transfers:
        for index, line in enumerate(t.get("line_items", [])):
            m = moved.get((t["id"], index))
            if not m:
                continue
            qty = round(m["dispatched"][0] - m["received"][0] - m["returned"][0], 4)
            value = money(m["dispatched"][1] - m["received"][1] - m["returned"][1])
            rows.append({"transfer_no": t.get("transfer_no"), "source_type": "transfer", "source_id": t["id"], "date": t["transfer_date"],
                "source_site_id": t["source_site_id"], "source_site": t.get("source_site_name"),
                "destination_site_id": t["destination_site_id"], "destination_site": t.get("destination_site_name"),
                "item_id": line.get("item_id"), "item": line.get("item_name"), "unit": line.get("unit"),
                "dispatched_qty": round(m["dispatched"][0], 4), "dispatched_value": money(m["dispatched"][1]),
                "received_qty": round(m["received"][0], 4), "received_value": money(m["received"][1]),
                "returned_qty": round(m["returned"][0], 4), "returned_value": money(m["returned"][1]),
                "in_transit_qty": qty, "in_transit_value": value,
                "current_disputed_qty": line.get("disputed_quantity", 0) if qty else 0, "status_now": t.get("status")})
    return rows


async def material_summary_report(user, site_ids=None, item_ids=None, date_from=None, date_to=None):
    source = await material_sources(user, {"sites": site_ids, "items": item_ids, "date_from": date_from, "date_to": date_to})
    start, end = source["start"], source["end"]
    groups = defaultdict(list)
    for row in source["movements"]:
        groups[stock_key(row)].append(row)
    rows = []
    for key, moves in groups.items():
        before = [r for r in moves if start and r["date"] < start]
        period = [r for r in moves if inside(r["date"], start, end)]
        if not period and not any(signed(before)):
            continue
        opening_qty, opening_value = signed(before)
        closing_qty, closing_value = signed(before + period)
        row = {"site": moves[0]["site"], "item": moves[0]["item"], "unit": moves[0]["unit"], "site_id": key[0], "item_id": key[1],
               "wp_stage_id": key[3], "opening_qty": opening_qty, "opening_value": opening_value}
        for name in FAMILIES:
            picked = [r for r in period if family(r) == name]
            row[name + "_qty"] = round(sum(r["quantity"] for r in picked), 4)
            row[name + "_value"] = money(sum(r["value"] or 0 for r in picked))
        row.update(closing_qty=closing_qty, closing_value=closing_value, movement_count=len(period))
        rows.append(row)
    rows.sort(key=lambda r: (r["site"], r["item"], r["unit"]))
    keys = {"|".join(str(v or "") for v in (r["site_id"], r["item_id"], r["unit"], r["wp_stage_id"])) for r in rows}
    transit = [t for t in await transit_lines(user, site_ids, end) if (not item_ids or t["item_id"] in item_ids.split(",")) and t["in_transit_qty"]]
    summary = {"positions": len(rows), "distinct_items": len({r["item_id"] for r in rows}),
               "opening_value": money(sum(r["opening_value"] for r in rows)),
               "closing_site_value": money(sum(r["closing_value"] for r in rows)),
               "in_transit_value": money(sum(t["in_transit_value"] for t in transit)),
               "missing_history_count": len(source["missing"])}
    for name in ("purchased", "consumed"):
        summary[name + "_value"] = money(sum(r[name + "_value"] for r in rows))
    return report("Site Material Summary", start, end, summary,
        basis="Per site, item, unit and stage: opening + received (opening stock, purchases, transfers in, returns, increases) "
              "− issued (consumption, transfers out, decreases) = closing, for quantity and carrying value. Quantities of different "
              "units are never added. Goods in transit belong to no site until received and are listed separately; disputed "
              "quantity is the transfer's current recorded state.",
        positions=rows, in_transit=transit, reconciliation=[p for p in source["proofs"] if p["entity_id"] in keys],
        missing_history=source["missing"])


async def site_stock_report(user, site_ids=None, date_from=None, date_to=None):
    source = await material_sources(user, {"sites": site_ids, "date_from": date_from, "date_to": date_to})
    held = [p for p in source["positions"] if p["quantity"] or p["known_value"]]
    transit = [t for t in await transit_lines(user, site_ids, source["end"]) if t["in_transit_qty"]]
    sites = defaultdict(list)
    for p in held:
        sites[p["site_id"]].append(p)
    rows = []
    for sid, positions in sites.items():
        units = defaultdict(float)
        for p in positions:
            units[p["unit"]] += p["quantity"]
        rows.append({"site": positions[0]["site"], "site_id": sid, "distinct_items": len({p["item_id"] for p in positions}),
            "positions": len(positions), "closing_value": money(sum(p["known_value"] for p in positions)),
            "quantity_by_unit": ", ".join(f"{round(q, 4):g} {u}" for u, q in sorted(units.items())),
            "in_transit_out_value": money(sum(t["in_transit_value"] for t in transit if t["source_site_id"] == sid)),
            "in_transit_in_value": money(sum(t["in_transit_value"] for t in transit if t["destination_site_id"] == sid))})
    rows.sort(key=lambda r: r["site"])
    site_value = money(sum(r["closing_value"] for r in rows))
    transit_value = money(sum(t["in_transit_value"] for t in transit))
    summary = {"sites_with_stock": len(rows), "distinct_items": len({p["item_id"] for p in held}), "positions": len(held),
               "site_stock_value": site_value, "in_transit_value": transit_value,
               "total_stock_value": money(site_value + transit_value), "missing_history_count": len(source["missing"])}
    return report("Site-wise Stock", source["start"], source["end"], summary,
        basis="Stock held at each site on the end date from dated movements at carrying value. Distinct items are counted once "
              "for the company even when several sites hold them. Goods in transit are owned by the company, not by either site, "
              "and are added once to the total.",
        by_site=rows, in_transit=transit, positions=held, missing_history=source["missing"])
