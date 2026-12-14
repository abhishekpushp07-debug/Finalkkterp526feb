"""
Real Stock Status Report — Premium card-based report for Work Programme.
One endpoint returns everything: KPI blocks + item cards.
"""
from fastapi import APIRouter, Depends
from typing import Optional
from collections import defaultdict

from deps import db, get_current_user
from rejected_rule import counting

router = APIRouter(prefix="/api/wp-reports", tags=["WP Reports - Real Stock"])


@router.get("/real-stock-status")
async def real_stock_status(
    site_ids: Optional[str] = None,
    item_ids: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    movement_types: Optional[str] = None,
    only_positive: bool = True,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]

    # Parse filters
    s_ids = [s.strip() for s in site_ids.split(",") if s.strip()] if site_ids else []
    i_ids = [i.strip() for i in item_ids.split(",") if i.strip()] if item_ids else []
    m_types = [m.strip() for m in movement_types.split(",") if m.strip()] if movement_types else []

    # Get all sites
    all_sites = await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)
    site_map = {s["id"]: s["name"] for s in all_sites}
    filter_site_ids = s_ids if s_ids else [s["id"] for s in all_sites]
    single_site = len(s_ids) == 1

    # Get all items
    all_items = await db.items.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1, "unit": 1, "code": 1}).to_list(None)
    item_map = {i["id"]: i for i in all_items}
    name_count = defaultdict(int)
    for i in all_items:
        name_count[(i.get("name") or "").strip().lower()] += 1
    # An old line without an item id counts for a picked item only when no other item has that name; a shared name never pulls in the other items.
    chosen_names = {(item_map[x].get("name") or "").strip().lower() for x in i_ids if x in item_map} - {""}
    chosen_names = {n for n in chosen_names if name_count[n] == 1}

    def name_of(row: dict) -> str:
        """R-BUG-465/440: a line with an item id is shown under the item's name today (a renamed item keeps its old lines); an id-less line keeps its saved name."""
        return (item_map.get(row.get("item_id")) or {}).get("name") or row.get("item_name") or ""

    def picked(row_item_id, row_name):
        """The Items filter: a line with an item id must be that very item; an old line without an id only by a name no other item has."""
        return not i_ids or (row_item_id in i_ids if row_item_id else (row_name or "").strip().lower() in chosen_names)

    # ═══ STOCK DATA ═══
    stock_q = {"company_id": cid, "site_id": {"$in": filter_site_ids}}
    stocks = await db.inventory_stock.find(stock_q, {"_id": 0}).to_list(None)

    # A material stocked in more than one unit (kg and pieces) is shown as one line per unit; quantities are never mixed.
    _units_seen = defaultdict(set)
    for s in stocks:
        _units_seen[name_of(s) or s.get("item_id", "")].add((s.get("unit") or "").strip().lower())
    _multi_unit = {name for name, seen in _units_seen.items() if len(seen) > 1}

    def unit_label(name, unit, item_id=None):
        """One line per item (and unit): two items that share a name stay two lines, each marked with its own code."""
        label = f"{name} ({unit})" if name in _multi_unit and unit else name
        if item_id and name_count[(name or "").strip().lower()] > 1:
            label += f" · #{item_map.get(item_id, {}).get('code') or item_id[:6]}"
        return label

    # Aggregate stock by item
    item_stock = defaultdict(lambda: {"total_qty": 0, "total_value": 0, "unit": "nos", "sites": {}})
    for s in stocks:
        iid = s.get("item_id") or s.get("item_name", "")
        iname = name_of(s)
        if not picked(s.get("item_id"), iname):
            continue
        qty = s.get("quantity", 0)
        val = s.get("value", 0)
        if only_positive and qty <= 0:
            continue
        key = unit_label(iname or iid, s.get("unit"), s.get("item_id"))
        item_stock[key]["total_qty"] += qty
        item_stock[key]["total_value"] += val
        item_stock[key]["unit"] = s.get("unit", "nos")
        item_stock[key]["item_id"] = iid
        sid = s.get("site_id", "")
        sname = site_map.get(sid, sid)
        if sname not in item_stock[key]["sites"]:
            item_stock[key]["sites"][sname] = {"qty": 0, "value": 0}
        item_stock[key]["sites"][sname]["qty"] += qty
        item_stock[key]["sites"][sname]["value"] += val

    # ═══ STOCK TRANSACTIONS (movement) ═══
    txn_q = {"company_id": cid, "site_id": {"$in": filter_site_ids}}
    if date_from or date_to:
        txn_q["txn_date"] = {op: day for op, day in (("$gte", date_from), ("$lte", date_to)) if day}
    if m_types:
        txn_q["txn_type"] = {"$in": m_types}
    txns = await db.stock_transactions.find(counting(txn_q), {"_id": 0}).to_list(None)

    # Aggregate movements by item
    IN_TYPES = {"bill_receive", "grn_receive", "transfer_in", "adjustment_plus", "opening_stock", "return_in"}
    OUT_TYPES = {"consumption", "transfer_out", "adjustment_minus", "return_out", "issue"}

    item_movement = defaultdict(lambda: {"inward_qty": 0, "inward_value": 0, "outward_qty": 0, "outward_value": 0, "purchase_qty": 0, "purchase_value": 0, "unit": "nos"})
    PURCHASE_TYPES = {"bill_receive", "grn_receive"}
    for t in txns:
        for li in t.get("items", []):
            iname = name_of(li)
            iid_check = li.get("item_id", "")
            if not picked(iid_check, iname):
                continue
            key = unit_label(iname or iid_check, li.get("unit"), iid_check)
            qty = abs(li.get("quantity", 0))
            rate = li.get("rate", 0)
            val = qty * rate
            item_movement[key]["unit"] = li.get("unit", "nos")
            if t["txn_type"] in IN_TYPES:
                item_movement[key]["inward_qty"] += qty
                item_movement[key]["inward_value"] += val
                if t["txn_type"] in PURCHASE_TYPES:
                    item_movement[key]["purchase_qty"] += qty
                    item_movement[key]["purchase_value"] += val
            elif t["txn_type"] in OUT_TYPES:
                item_movement[key]["outward_qty"] += qty
                item_movement[key]["outward_value"] += val

    # ═══ SITE TRANSFERS (for single-site KPIs) ═══
    transfer_sent = defaultdict(lambda: {"qty": 0, "value": 0, "to_sites": defaultdict(lambda: {"qty": 0, "value": 0})})
    transfer_received = defaultdict(lambda: {"qty": 0, "value": 0, "from_sites": defaultdict(lambda: {"qty": 0, "value": 0})})

    if single_site:
        selected_site_id = s_ids[0]
        tr_q = {"company_id": cid}
        if date_from or date_to:
            tr_q["transfer_date"] = {op: day for op, day in (("$gte", date_from), ("$lte", date_to)) if day}

        # Sent FROM this site
        sent_q = {**tr_q, "source_site_id": selected_site_id}
        sent_transfers = await db.site_transfers_v2.find(counting(sent_q), {"_id": 0}).to_list(None)
        for t in sent_transfers:
            dest_name = t.get("destination_site_name", site_map.get(t.get("destination_site_id", ""), "?"))
            for li in t.get("line_items", []):
                iname = name_of(li)
                if not picked(li.get("item_id", ""), iname):
                    continue
                iname = unit_label(iname, li.get("unit"), li.get("item_id"))
                transfer_sent[iname]["qty"] += li.get("quantity", 0)
                transfer_sent[iname]["value"] += li.get("amount", 0)
                transfer_sent[iname]["to_sites"][dest_name]["qty"] += li.get("quantity", 0)
                transfer_sent[iname]["to_sites"][dest_name]["value"] += li.get("amount", 0)

        # Received TO this site
        recv_q = {**tr_q, "destination_site_id": selected_site_id}
        recv_transfers = await db.site_transfers_v2.find(counting(recv_q), {"_id": 0}).to_list(None)
        for t in recv_transfers:
            src_name = t.get("source_site_name", site_map.get(t.get("source_site_id", ""), "?"))
            for li in t.get("line_items", []):
                iname = name_of(li)
                if not picked(li.get("item_id", ""), iname):
                    continue
                iname = unit_label(iname, li.get("unit"), li.get("item_id"))
                transfer_received[iname]["qty"] += li.get("quantity", 0)
                transfer_received[iname]["value"] += li.get("amount", 0)
                transfer_received[iname]["from_sites"][src_name]["qty"] += li.get("quantity", 0)
                transfer_received[iname]["from_sites"][src_name]["value"] += li.get("amount", 0)

    # ═══ BUILD RESPONSE ═══

    # KPI 1: Stock Quantity
    kpi_quantity = []
    for iname, data in sorted(item_stock.items(), key=lambda x: x[1]["total_qty"], reverse=True):
        sites_list = [{"site": sn, "qty": round(sv["qty"], 3)} for sn, sv in sorted(data["sites"].items())]
        kpi_quantity.append({"item": iname, "unit": data["unit"], "total_qty": round(data["total_qty"], 3), "sites": sites_list})

    # KPI 2: Stock Value
    kpi_value = []
    for iname, data in sorted(item_stock.items(), key=lambda x: x[1]["total_value"], reverse=True):
        sites_list = [{"site": sn, "value": round(sv["value"], 2)} for sn, sv in sorted(data["sites"].items())]
        kpi_value.append({"item": iname, "unit": data["unit"], "total_value": round(data["total_value"], 2), "sites": sites_list})

    # KPI 3: Transfer Sent (single-site only) — with destination site breakdown
    kpi_sent = None
    if single_site and transfer_sent:
        items_sent = []
        for k, v in sorted(transfer_sent.items(), key=lambda x: x[1]["value"], reverse=True):
            to_sites = [{"site": s, "qty": round(d["qty"], 3), "value": round(d["value"], 2)} for s, d in sorted(v["to_sites"].items())]
            items_sent.append({"item": k, "qty": round(v["qty"], 3), "value": round(v["value"], 2), "to_sites": to_sites})
        total_sent = round(sum(v["value"] for v in transfer_sent.values()), 2)
        kpi_sent = {"items": items_sent, "total_value": total_sent}

    # KPI 4: Transfer Received (single-site only) — with source site breakdown
    kpi_received = None
    if single_site and transfer_received:
        items_recv = []
        for k, v in sorted(transfer_received.items(), key=lambda x: x[1]["value"], reverse=True):
            from_sites = [{"site": s, "qty": round(d["qty"], 3), "value": round(d["value"], 2)} for s, d in sorted(v["from_sites"].items())]
            items_recv.append({"item": k, "qty": round(v["qty"], 3), "value": round(v["value"], 2), "from_sites": from_sites})
        total_recv = round(sum(v["value"] for v in transfer_received.values()), 2)
        kpi_received = {"items": items_recv, "total_value": total_recv}

    # KPI 5: Net Transfer Effect (single-site only)
    kpi_net_effect = None
    if single_site:
        all_transfer_items = set(list(transfer_sent.keys()) + list(transfer_received.keys()))
        if all_transfer_items:
            effects = []
            total_s = 0
            total_r = 0
            for iname in sorted(all_transfer_items):
                sent_val = transfer_sent.get(iname, {}).get("value", 0)
                recv_val = transfer_received.get(iname, {}).get("value", 0)
                net = round(sent_val - recv_val, 2)
                total_s += sent_val
                total_r += recv_val
                effects.append({"item": iname, "sent_value": round(sent_val, 2), "received_value": round(recv_val, 2), "net": net, "effect": "Income" if net > 0 else "Expense" if net < 0 else "Neutral"})
            total_net = round(total_s - total_r, 2)
            effects.append({"item": "Total Net Effect", "sent_value": round(total_s, 2), "received_value": round(total_r, 2), "net": total_net, "effect": "Income" if total_net > 0 else "Expense" if total_net < 0 else "Neutral", "is_total": True})
            kpi_net_effect = {"items": effects}

    # KPI 6: Stock Movement Summary
    kpi_movement = []
    for iname, data in sorted(item_movement.items(), key=lambda x: x[1]["inward_value"], reverse=True):
        kpi_movement.append({
            "item": iname, "unit": data["unit"],
            "inward_qty": round(data["inward_qty"], 3), "inward_value": round(data["inward_value"], 2),
            "outward_qty": round(data["outward_qty"], 3), "outward_value": round(data["outward_value"], 2),
            "net_qty": round(data["inward_qty"] - data["outward_qty"], 3),
        })

    # Item Cards
    item_cards = []
    for iname, data in sorted(item_stock.items(), key=lambda x: x[1]["total_value"], reverse=True):
        if only_positive and data["total_qty"] <= 0:
            continue
        mov = item_movement.get(iname, {})
        sites_qty = [{"site": sn, "qty": round(sv["qty"], 3)} for sn, sv in sorted(data["sites"].items())]
        sites_val = [{"site": sn, "value": round(sv["value"], 2)} for sn, sv in sorted(data["sites"].items())]
        avg_rate = round(data["total_value"] / data["total_qty"], 2) if data["total_qty"] > 0 else 0
        item_cards.append({
            "item": iname, "unit": data["unit"], "item_id": data.get("item_id", ""),
            "total_qty": round(data["total_qty"], 3), "total_value": round(data["total_value"], 2),
            "avg_rate": avg_rate,
            "total_bought_qty": round(mov.get("purchase_qty", 0), 3),
            "total_bought_value": round(mov.get("purchase_value", 0), 2),
            "sites_qty": sites_qty, "sites_value": sites_val,
        })

    return {
        "report_name": "Real Stock Status",
        "filters_applied": {
            "sites": [site_map.get(s, s) for s in filter_site_ids],
            "site_count": len(filter_site_ids),
            "single_site": single_site,
            "single_site_name": site_map.get(s_ids[0], "") if single_site else None,
            "items": "All" if not i_ids else [item_map.get(i, {}).get("name", i) for i in i_ids],
            "date_from": date_from, "date_to": date_to,
        },
        "kpi_quantity": kpi_quantity,
        "kpi_value": kpi_value,
        "kpi_transfer_sent": kpi_sent,
        "kpi_transfer_received": kpi_received,
        "kpi_net_effect": kpi_net_effect,
        "kpi_movement": kpi_movement,
        "item_cards": item_cards,
        "total_stock_value": round(sum(d["total_value"] for d in item_stock.values()), 2),
        "total_items": len(item_cards),
    }
