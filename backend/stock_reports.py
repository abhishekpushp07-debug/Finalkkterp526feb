"""I13–I24 stock reports over the same dated source ledger as N01–N09 (never the current stock cache)."""
from collections import defaultdict
from datetime import date, timedelta

from financial_report_common import report
from inventory_report_views import inventory_view
from supplier_settlement import money

LABELS = {"opening_stock": "Opening stock", "grn_receive": "Challan / GRN receipt", "bill_receive": "Bill receipt",
    "transfer_in": "Transfer received", "adjustment_plus": "Adjustment (+)", "consumption": "Consumption", "issue": "Issue",
    "transfer_out": "Transfer dispatched", "adjustment_minus": "Adjustment (−)", "return_out": "Returned to supplier"}
POSITION = ("site_id", "site", "item_id", "item", "unit", "quantity", "value", "avg_rate", "reorder_level", "min_stock", "last_movement")
BASIS = "Dated posted stock movements at carrying value (same ledger as Inventory Reports N01–N09). Quantities are never added across different units."


def label(row):
    if row["txn_type"] == "return_in":
        return "Transit returned to source" if row.get("transfer_id") else "Unused material returned"
    return LABELS.get(row["txn_type"], str(row["txn_type"]).replace("_", " ").title())


def query(site_id, start, end, **extra):
    return {"sites": site_id or None, "site_ids": None, "items": None, "parties": None, "txn_types": None, "date_from": start,
        "date_to": end, "days": 90, "keyword": None, "amount_min": None, "amount_max": None, **extra}


def total(rows, key="value"):
    return None if any(r.get(key) is None for r in rows) else money(sum(r[key] for r in rows))


def positions(rows):
    return [{k: p.get(k) for k in POSITION} for p in sorted(rows, key=lambda p: (p["site"], p["item"], p["unit"]))]


def by_site(rows):
    groups = defaultdict(list)
    for p in rows:
        groups[p["site_id"]].append(p)
    return sorted(({"site_id": k, "site": v[0]["site"], "stock_positions": len(v), "distinct_items": len({p["item_id"] for p in v}),
        "stock_value": total(v), "known_value": money(sum(p["known_value"] for p in v))} for k, v in groups.items()), key=lambda r: r["site"])


def done(name, view, start, summary, basis=BASIS, **sections):
    return report(name, start, view["period"]["to"], summary, basis=basis, **sections, missing_history=view["sections"]["missing_history"])


async def stock_summary(user, site_id, start, end):
    v = await inventory_view("valuation", user, query(site_id, start, end))
    rows = v["data"]
    live = [p for p in rows if p["quantity"] or p["known_value"]]
    low = [p for p in rows if 0 < p["quantity"] <= p["reorder_level"]]
    summary = {"as_of": v["period"]["to"], "stock_positions": len(live), "distinct_items": len({p["item_id"] for p in live}),
        "total_value": v["total_value"], "known_value": v["summary"]["known_value"], "low_stock": len(low),
        "zero_stock": sum(p["quantity"] == 0 for p in rows), "negative_stock": sum(p["quantity"] < 0 for p in rows),
        "missing_history_count": v["summary"]["missing_history_count"]}
    return done("Stock Summary", v, start, summary, by_site=by_site(live), low_stock_items=positions(low),
        zero_stock_items=positions([p for p in rows if p["quantity"] == 0]),
        top_value_positions=positions(sorted(live, key=lambda p: -p["known_value"])[:10]), positions=positions(live),
        value_bridge=v["sections"]["reconciliation"][0])


async def movement_summary(user, site_id, start, end):
    v = await inventory_view("movement", user, query(site_id, start, end))
    lines, bridge = v["sections"]["sources"], v["sections"]["reconciliation"][0]
    inward, outward = [r for r in lines if r["direction"] > 0], [r for r in lines if r["direction"] < 0]
    types, months, items = defaultdict(list), defaultdict(lambda: [0, 0]), defaultdict(list)
    for r in lines:
        types[(label(r), r["direction"])].append(r)
        months[r["date"][:7]][0 if r["direction"] > 0 else 1] += r["value"] or 0
        items[(r["item_id"], r["unit"])].append(r)
    def side(rows, sign, field):
        return sum(r[field] or 0 for r in rows if r["direction"] == sign)
    by_item = [{"item_id": k[0], "item": rows[0]["item"], "unit": k[1], "inward_quantity": round(side(rows, 1, "quantity"), 4),
        "outward_quantity": round(side(rows, -1, "quantity"), 4), "net_quantity": round(side(rows, 1, "quantity") - side(rows, -1, "quantity"), 4),
        "inward_value": money(side(rows, 1, "value")), "outward_value": money(side(rows, -1, "value")),
        "net_value": money(side(rows, 1, "value") - side(rows, -1, "value"))} for k, rows in items.items()]
    value = lambda rows: money(sum(r["value"] or 0 for r in rows))
    summary = {"total_transactions": len({r["source_id"] for r in lines}), "inward_transactions": len({r["source_id"] for r in inward}),
        "outward_transactions": len({r["source_id"] for r in outward}), "opening_value": bridge["opening"], "inward_value": value(inward),
        "outward_value": value(outward), "net_value_change": money(value(inward) - value(outward)), "closing_value": bridge["closing"]}
    return done("Stock Movement Summary", v, start, summary,
        by_type=[{"type": k[0], "direction": "Inward" if k[1] > 0 else "Outward", "transactions": len({r["source_id"] for r in rows}),
            "lines": len(rows), "value": value(rows)} for k, rows in sorted(types.items(), key=lambda kv: (-kv[0][1], kv[0][0]))],
        by_item=sorted(by_item, key=lambda r: (r["item"], r["unit"])),
        monthly_trend=[{"month": m, "inward_value": money(a), "outward_value": money(b)} for m, (a, b) in sorted(months.items())],
        transactions=sorted(v["data"], key=lambda r: (r["date"], r["txn_no"] or "")), value_bridge=bridge)


async def consumption_analysis(user, site_id, start, end):
    v = await inventory_view("consumption", user, query(site_id, start, end))
    rows, s = v["data"], v["summary"]
    def roll(key, fields, quantities):
        groups, out = defaultdict(list), []
        for r in rows:
            groups[key(r)].append(r)
        for g in groups.values():
            row = {f: g[0][f] for f in fields}
            for k in ("issued_quantity", "returned_quantity", "net_quantity") if quantities else ():
                row[k] = round(sum(r[k] for r in g), 4)
            for k in ("issued_value", "returned_value", "net_value"):
                row[k] = money(sum(r[k] for r in g))
            out.append(row)
        return out
    months = defaultdict(float)
    for r in v["sections"]["sources"]:
        months[r["date"][:7]] += (r["value"] or 0) * (-1 if r["txn_type"] == "return_in" else 1)
    summary = {"issue_transactions": s["issue_transactions"], "return_transactions": s["return_transactions"], "issued_value": s["issued_value"],
        "returned_value": s["returned_value"], "net_consumed_value": s["consumed_value"]}
    return done("Consumption Analysis", v, start, summary, by_site=sorted(roll(lambda r: r["site_id"], ("site_id", "site"), False), key=lambda r: r["site"]),
        by_item=sorted(roll(lambda r: (r["item_id"], r["unit"]), ("item_id", "item", "unit"), True), key=lambda r: (r["item"], r["unit"])),
        monthly_trend=[{"month": m, "net_consumed_value": money(x)} for m, x in sorted(months.items())],
        lines=sorted(rows, key=lambda r: (r["site"], r["item"])),
        basis=BASIS + " Consumption is shown issued, returned unused, and net (issued minus linked returns).")


async def reorder_analysis(user, site_id, start, end):
    v = await inventory_view("valuation", user, query(site_id, start, end))
    watched = [p for p in v["data"] if p["reorder_level"] > 0 or p["min_stock"] > 0]
    unwatched = [p for p in v["data"] if not (p["reorder_level"] > 0 or p["min_stock"] > 0) and (p["quantity"] or p["known_value"])]
    due = []
    for p in watched:
        if p["quantity"] > p["reorder_level"] and p["quantity"] >= p["min_stock"]:
            continue
        need = round(max(p["reorder_level"], p["min_stock"]) - p["quantity"], 4)
        due.append({**{k: p.get(k) for k in POSITION}, "status": "Below minimum stock" if p["quantity"] < p["min_stock"] else "At or below reorder level",
            "order_quantity": need, "estimated_cost": money(need * p["avg_rate"]) if p["avg_rate"] is not None else None})
    summary = {"as_of": v["period"]["to"], "watched_positions": len(watched), "needs_reorder": len(due),
        "below_minimum": sum(r["status"] == "Below minimum stock" for r in due), "estimated_reorder_cost": total(due, "estimated_cost"),
        "positions_without_reorder_level": len(unwatched)}
    return done("Reorder Analysis", v, start, summary, items_to_reorder=sorted(due, key=lambda r: (r["site"], r["item"])),
        watched_positions=positions(watched),
        basis=BASIS + " Reorder when quantity is at or below the reorder level or under minimum stock; order quantity brings stock back to the higher of the two levels; estimated cost uses the current average carrying rate.")


async def abc_analysis(user, site_id, start, end):
    v = await inventory_view("valuation", user, query(site_id, start, end))
    groups = defaultdict(list)
    for p in v["data"]:
        if p["quantity"] > 0:
            groups[(p["item_id"], p["unit"])].append(p)
    items = [{"item_id": k[0], "item": g[0]["item"], "unit": k[1], "quantity": round(sum(p["quantity"] for p in g), 4), "value": total(g)} for k, g in groups.items()]
    valued = sorted((i for i in items if i["value"] is not None), key=lambda i: (-i["value"], i["item"]))
    grand, running, rows = sum(i["value"] for i in valued), 0.0, []
    for i in valued:
        before = running / grand * 100 if grand else 0
        running += i["value"]
        rows.append({**i, "share_pct": round(i["value"] / grand * 100, 2) if grand else 0, "cumulative_pct": round(running / grand * 100, 2) if grand else 0,
            "category": "A" if before < 70 else "B" if before < 90 else "C"})
    cat = lambda c: [r for r in rows if r["category"] == c]
    summary = {"as_of": v["period"]["to"], "total_value": money(grand), **{f"{c.lower()}_{k}": f(cat(c)) for c in "ABC"
        for k, f in (("items", len), ("value", lambda x: money(sum(r["value"] for r in x))))}, "unvalued_items": len(items) - len(valued)}
    return done("ABC Analysis", v, start, summary, items=rows, unvalued=[i for i in items if i["value"] is None],
        basis=BASIS + " Items ranked by stock value: A until 70% of value is reached, B until 90%, C the rest (an item's class uses the share before it).")


async def dead_stock(user, site_id, start, end, days=90):
    v = await inventory_view("dead-stock", user, query(site_id, start, end, days=days))
    rows = v["data"]
    summary = {"as_of": v["period"]["to"], "threshold_days": days, "no_movement_since": (date.fromisoformat(v["period"]["to"]) - timedelta(days=days)).isoformat(),
        "dead_positions": len(rows), "dead_items": len({p["item_id"] for p in rows}), "dead_stock_value": total(rows),
        "known_dead_value": v["summary"]["known_dead_value"]}
    return done("Dead Stock", v, start, summary, by_site=by_site(rows), dead_items=positions(rows),
        basis=BASIS + f" Dead = quantity in hand with no stock movement in the last {days} days.")


async def rate_variance(user, site_id, start, end):
    v = await inventory_view("rate-history", user, query(site_id, start, end))
    rows = []
    for r in v["data"]:
        low, high = r["min_rate"], r["max_rate"]
        rows.append({**r, "rate_spread": round(high - low, 6) if low is not None and high is not None else None,
            "variance_pct": round((high - low) / low * 100, 2) if low and high is not None else None})
    rows.sort(key=lambda r: (-(r["variance_pct"] or 0), r["item"]))
    summary = {"items_tracked": len(rows), "items_with_variance": sum(1 for r in rows if (r["rate_spread"] or 0) > 0),
        "receipt_lines": len(v["sections"]["sources"]), "received_value": v["summary"]["received_stock_value"]}
    receipts = [{k: r.get(k) for k in ("date", "txn_no", "site", "party", "item_id", "item", "unit", "quantity", "value", "rate", "source_id",
        "original_source_id", "original_source_type")} for r in sorted(v["sections"]["sources"], key=lambda r: (r["item"], r["date"]))]
    return done("Purchase Rate Variance", v, start, summary, by_item=rows, receipts=receipts,
        basis=BASIS + " Rates = received value / quantity of external supplier receipts (no internal transfers). Variance % = (highest − lowest) / lowest.")


async def supplier_purchase(user, site_id, start, end):
    v = await inventory_view("supplier-purchase", user, query(site_id, start, end))
    lines, groups = v["sections"]["sources"], defaultdict(list)
    for r in lines:
        groups[(r["party_id"], r["item_id"], r["unit"])].append(r)
    detail = [{"party_id": k[0], "party": g[0]["party"], "item_id": k[1], "item": g[0]["item"], "unit": k[2],
        "quantity": round(sum(r["quantity"] for r in g), 4), "value": money(sum(r["value"] or 0 for r in g)),
        "weighted_rate": round(sum(r["value"] or 0 for r in g) / sum(r["quantity"] for r in g), 6) if sum(r["quantity"] for r in g) else None}
        for k, g in groups.items()]
    suppliers = [{**r, "distinct_items": len({d["item_id"] for d in detail if d["party_id"] == r["party_id"]}),
        "sites": ", ".join(sorted({x["site"] for x in lines if x["party_id"] == r["party_id"]}))} for r in v["data"]]
    summary = {"suppliers": len(suppliers), "receipt_count": len({r["source_id"] for r in lines}), "received_stock_value": v["summary"]["received_stock_value"]}
    return done("Supplier-wise Purchase", v, start, summary, by_supplier=sorted(suppliers, key=lambda r: -r["received_stock_value"]),
        supplier_items=sorted(detail, key=lambda r: (r["party"], r["item"])),
        basis=BASIS + " External stock received from each supplier (challan/GRN and bill receipts) at received value; internal transfers excluded.")


async def expiry_tracking(user, site_id, start, end):
    v = await inventory_view("valuation", user, query(site_id, start, end))
    held = [p for p in v["data"] if p["quantity"] > 0]
    rows = [{**r, "expiry_date": None, "status": "Expiry date not recorded on receipt"} for r in positions(held)]
    summary = {"as_of": v["period"]["to"], "positions_in_hand": len(rows), "with_expiry_date": 0, "expired": 0, "expiring_in_30_days": 0,
        "without_expiry_date": len(rows), "stock_value": total(held)}
    return done("Material Expiry Tracking", v, start, summary, positions=rows,
        basis=BASIS + " Receipts in this app do not capture an expiry date, so no expiry is guessed; every position in hand is listed as not recorded.")
