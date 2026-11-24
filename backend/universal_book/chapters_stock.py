"""Chapters about material: Stock status, item pages, Work Programme and party-wise purchases."""
import asyncio
from collections import defaultdict

from deps import db

from . import blocks as b
from .filters import day_text, describe
from .wp_spec import REPORTS, pivot_columns


def site_values(cards):
    totals = defaultdict(float)
    for card in cards:
        for row in card["sites_value"]:
            totals[row["site"]] += row["value"] or 0
    return sorted(totals.items(), key=lambda kv: -kv[1])


async def stock(ctx):
    rs, low, value, masters = await asyncio.gather(ctx.stock(), ctx.valuation("low-stock"), ctx.valuation(), ctx.masters())
    cards, moves = rs["item_cards"], rs.get("kpi_movement") or []
    by_site = site_values(cards)
    items = [{"item": c["item"], "unit": c["unit"], "qty": c["total_qty"], "rate": c["avg_rate"], "value": c["total_value"], "sites": len(c["sites_qty"]),
              "bought_qty": c["total_bought_qty"], "bought_value": c["total_bought_value"]} for c in sorted(cards, key=lambda c: -(c["total_value"] or 0))]
    places = [{"site": p["site"], "item": p["item"], "unit": p["unit"], "qty": p["quantity"], "rate": p.get("avg_rate"), "value": p.get("value"),
               "reorder": p.get("reorder_level") or None, "moved": p.get("last_movement")} for p in sorted(value["data"], key=lambda p: (p["site"] or "", p["item"] or ""))]
    short = [{"site": p["site"], "item": p["item"], "unit": p["unit"], "qty": p["quantity"], "reorder": p.get("reorder_level"), "deficit": p.get("deficit")} for p in low["data"]]
    summary = low["summary"]
    return b.section("stock", "Stock status", "What is on hand now, where it lies and how it moved in the period.", [
        b.headline("Stock on hand", rs["total_stock_value"], sub=f"{b.many(rs['total_items'], 'item')} at {b.many(len(by_site), 'site')} · as of {day_text(ctx.end)}"),
        b.tiles([b.tile("Stock value", rs["total_stock_value"], tone="teal"), b.tile("Items", rs["total_items"], "count", "navy"),
                 b.tile("Sites with stock", len(by_site), "count", "blue"), b.tile("Bought in the period", sum(c["total_bought_value"] or 0 for c in cards), tone="green"),
                 b.tile("Inward in the period", sum(m["inward_value"] or 0 for m in moves), tone="purple"),
                 b.tile("Outward in the period", sum(m["outward_value"] or 0 for m in moves), tone="gold"),
                 b.tile("Low stock", summary.get("low_stock"), "count", "rose"), b.tile("Zero stock", summary.get("zero_stock"), "count", "slate"),
                 b.tile("Negative stock", summary.get("negative_stock"), "count", "rose")]),
        b.bars("Stock value by site", by_site), b.bars("Top items by value", [(f"{r['item']} ({r['unit']})", r["value"]) for r in items]),
        b.table("Present stock by item", [b.col("item", "Item"), b.col("unit", "Unit"), b.col("qty", "On hand", "qty"), b.col("rate", "Avg rate", "money"),
                                           b.col("value", "Value", "money"), b.col("sites", "Sites", "count"), b.col("bought_qty", "Bought qty", "qty"),
                                           b.col("bought_value", "Bought value", "money")], items, {"item": "Total", "value": rs["total_stock_value"]}),
        b.table("Movement in the period", [b.col("item", "Item"), b.col("unit", "Unit"), b.col("inward_qty", "Inward qty", "qty"), b.col("inward_value", "Inward value", "money"),
                                            b.col("outward_qty", "Outward qty", "qty"), b.col("outward_value", "Outward value", "money"), b.col("net_qty", "Net qty", "qty")], moves),
        b.table("Stock by site and item", [b.col("site", "Site"), b.col("item", "Item"), b.col("unit", "Unit"), b.col("qty", "Qty", "qty"), b.col("rate", "Avg rate", "money"),
                                            b.col("value", "Value", "money"), b.col("reorder", "Reorder level", "qty"), b.col("moved", "Last movement", "date")], places,
                note=value.get("basis") or ""),
        short and b.table("Low, zero and negative stock", [b.col("site", "Site"), b.col("item", "Item"), b.col("unit", "Unit"), b.col("qty", "Qty", "qty"),
                                                           b.col("reorder", "Reorder level", "qty"), b.col("deficit", "Short by", "qty")], short)],
        used=describe(ctx.state, masters, ("sites", "items", "period")))


async def items(ctx):
    rs, buys, plan, masters = await asyncio.gather(ctx.stock(), ctx.purchases(), ctx.wp("stock_vs_planned"), ctx.masters())
    moves = {(m["item"], m["unit"]): m for m in rs.get("kpi_movement") or []}
    needs, pages = defaultdict(list), []
    for row in plan["sections"].get("items") or []:
        needs[row["item_name"]].append(row)
    category = {i["name"]: i.get("category") for i in masters["items"]}
    for card in rs["item_cards"]:
        name, unit = card["item"], card["unit"]
        move = moves.get((name, unit)) or {}
        qty = {r["site"]: r["qty"] for r in card["sites_qty"]}
        places = [{"site": r["site"], "qty": qty.get(r["site"]), "value": r["value"]} for r in sorted(card["sites_value"], key=lambda r: -(r["value"] or 0))]
        suppliers = [{"party": p["party_name"], "qty": i["qty"], "value": i["value"], "sites": ", ".join(s["site"] for s in i["sites"]), "docs": i["doc_count"]}
                     for p in buys["parties"] for i in p["items"] if i["item"] == name and i["unit"] == unit]
        pages.append(b.entity(card.get("item_id") or name, name, " · ".join(x for x in (category.get(name), unit) if x), [
            b.tiles([b.tile("On hand", card["total_qty"], "qty", "navy", sub=unit), b.tile("Value", card["total_value"], tone="teal"),
                     b.tile("Avg rate", card["avg_rate"], tone="blue"), b.tile("Sites", len(places), "count", "slate"),
                     b.tile("Bought qty", card["total_bought_qty"], "qty", "green", sub="in the period"), b.tile("Bought value", card["total_bought_value"], tone="green"),
                     b.tile("Inward qty", move.get("inward_qty"), "qty", "purple"), b.tile("Outward qty", move.get("outward_qty"), "qty", "gold")]),
            b.bars("Value by site", [(r["site"], r["value"]) for r in places]),
            b.table("Where it lies", [b.col("site", "Site"), b.col("qty", "Qty", "qty"), b.col("value", "Value", "money")], places,
                    {"site": "Total", "qty": card["total_qty"], "value": card["total_value"]}),
            suppliers and b.table("Who supplied it in the period", [b.col("party", "Party"), b.col("qty", "Qty", "qty"), b.col("value", "Value", "money"), b.col("sites", "Sites"),
                                                                    b.col("docs", "Challans / bills", "count")], sorted(suppliers, key=lambda r: -r["value"])),
            needs.get(name) and b.table("Work Programme need vs stock", [b.col("site", "Site"), b.col("target_qty", "Target", "qty"), b.col("wp_qty", "WP executed", "qty"),
                                        b.col("remaining_qty", "Remaining need", "qty"), b.col("on_hand", "On hand", "qty"), b.col("gap_qty", "Gap", "qty"),
                                        b.col("status", "Status")], needs[name])]))
    return b.section("items", "Stock item pages", "One page per item: where it lies, how it moved and who supplied it.", [
        b.headline("Items with stock", len(pages), "count", sub="items of the Real Stock Status screen")], pages, "Item", describe(ctx.state, masters, ("sites", "items", "period")))


async def stage_stock(ctx, masters):
    """R1 and R3 are single-site reports: read each chosen site and put the site name on every row."""
    from routers.work_programme_reports import r1_stage_stock_summary, r3_stage_consumption_vs_target
    chosen = [s for s in masters["sites"] if not ctx.state.site_ids or s["id"] in set(ctx.state.site_ids)]
    staged = set(await db.wp_stage.distinct("site_id", {"company_id": ctx.cid}))
    stock_rows, target_rows = [], []
    for site in [s for s in chosen if s["id"] in staged]:
        one, three = await asyncio.gather(r1_stage_stock_summary(site["id"], ctx.user), r3_stage_consumption_vs_target(site["id"], ctx.user))
        stock_rows += [{"site": site["name"], **r} for r in one["data"]]
        target_rows += [{"site": site["name"], **r} for r in three["data"]]
    return stock_rows, target_rows


async def wp(ctx):
    masters = await ctx.masters()
    data = await asyncio.gather(*(ctx.wp(name) for name, *_ in REPORTS))
    out, empty = [], []
    for (name, code, tile_spec, tables), report in zip(REPORTS, data):
        sections, summary = report["sections"], report["sections"].get("summary") or {}
        shown = [b.table(title, cols or pivot_columns(report), sections[key]) for key, title, cols in tables if sections.get(key)]
        if not shown:
            empty.append(f"{code} {report['report_name']}")
            continue
        out += [b.heading(f"{code} · {report['report_name']}"), b.tiles([b.tile(label, summary[key], kind) for key, label, kind in tile_spec if summary.get(key) is not None]), *shown, b.note(report.get("basis") or "")]
    stock_rows, target_rows = await stage_stock(ctx, masters)
    if stock_rows:
        out += [b.heading("R1 · Stage-wise Stock Summary"),
                b.table("Stock by stage and item", [b.col("site", "Site"), b.col("stage_name", "Stage"), b.col("item_name", "Item"), b.col("unit", "Unit"),
                                                    b.col("received_qty", "Received", "qty"), b.col("issued_qty", "Issued", "qty"), b.col("available_qty", "Available", "qty"),
                                                    b.col("value", "Value", "money")], stock_rows)]
    if target_rows:
        out += [b.heading("R3 · Stage-wise Consumption vs WP Target"),
                b.table("Target vs achieved by stage and item", [b.col("site", "Site"), b.col("stage_name", "Stage"), b.col("item_name", "Item"), b.col("uom", "Unit"),
                                                                 b.col("target_qty", "Target qty", "qty"), b.col("achieved_qty", "Achieved qty", "qty"),
                                                                 b.col("variance_qty", "Variance qty", "qty"), b.col("target_amt", "Target value", "money"),
                                                                 b.col("achieved_amt", "Achieved value", "money"), b.col("variance_amt", "Variance value", "money"),
                                                                 b.col("qty_status", "Qty"), b.col("amt_status", "Value")], target_rows)]
    if empty:
        out += [b.heading("Reports with nothing to show"), b.note(f"No Work Programme figures at the chosen sites for: {'; '.join(empty)}.")]
    progress = data[[r[0] for r in REPORTS].index("planned_vs_achieved")]["sections"].get("summary") or {}
    staged = progress.get("stage_count") or 0
    return b.section("wp", "Work Programme", "Every Work Programme report: progress, slippage, material against plan.", [
        b.headline("Work done (WP)", progress.get("achieved_cum"), "pct", sub=f"planned {b.fmt(progress.get('planned_cum'), 'pct')} · "
                   f"{b.many(staged, 'stage')} at {b.many(progress.get('site_count', 0), 'site')} · {progress.get('behind_count', 0)} behind")
        if staged else b.note("No Work Programme stages are planned at the chosen sites."), *out],
        used=describe(ctx.state, masters, ("sites", "asof")))


async def purchases(ctx):
    buys, masters = await asyncio.gather(ctx.purchases(), ctx.masters())
    old = {p["party_id"]: p["total_value"] for p in (await ctx.purchases(ctx.was))["parties"]} if ctx.was else {}
    rows, materials = [], set()
    for party in buys["parties"]:
        for item in party["items"]:
            materials.add((item["item"], item["unit"]))
            rows += [{"party": party["party_name"], "item": item["item"], "unit": item["unit"], "site": s["site"], "qty": s["qty"], "value": s["value"]} for s in item["sites"]]
        rows.append({"party": f"{party['party_name']} · total", "item": f"{party['item_count']} materials", "site": ", ".join(party["sites"]), "value": party["total_value"],
                     "docs": party["doc_count"], "was": old.get(party["party_id"]), "_total": True})
    compare = [b.col("was", "Earlier period", "money")] if ctx.was else []
    return b.section("purchases", "Party-wise purchases", "What each party supplied: material, site, quantity and value.", [
        b.headline("Material purchased", buys["total_value"], sub=f"{len(buys['parties'])} parties · {len(materials)} materials · {buys['doc_count']} challans / bills in the period",
                   was=round(sum(old.values()), 2) if ctx.was else None),
        b.bars("Top parties by purchase value", [(p["party_name"], p["total_value"]) for p in buys["parties"]]),
        b.table("Party → material → site", [b.col("party", "Party"), b.col("item", "Material"), b.col("unit", "Unit"), b.col("site", "Site"), b.col("qty", "Qty", "qty"),
                                              b.col("value", "Value", "money"), b.col("docs", "Challans / bills", "count"), *compare], rows,
                {"party": "Grand total", "value": buys["total_value"], "docs": buys["doc_count"]}, note=buys.get("basis") or "")],
        used=describe(ctx.state, masters, ("sites", "items", "party", "period")))
