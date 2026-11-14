"""Batch2 · Materials step — Q08 Site Material Summary, I23 Site-wise Stock, N04 Item-wise, N05 Site-wise (FU1750, GET-only).

Independent expectations come from raw stock_transactions / site_transfers_v2 rows (never from the report code), checked for
several windows and site scopes, plus the hand-computed B2Mat journal figures, the stock cache at today and company
conservation (site stock + transit = all external in − all out). Quantity tolerance 0.0001, value paise.
"""
import asyncio
import json
import sys
from collections import defaultdict
from datetime import date

sys.path.insert(0, '/app/backend/tests')
sys.path.insert(0, '/app/tests/batch2')
from auth_session_helper import login_session, BASE_URL  # noqa: E402
from dbq import db  # noqa: E402
from site_tie import A, B, OFFICE  # noqa: E402

TODAY = date.today().isoformat()
IN = {"grn_receive", "transfer_in", "adjustment_plus", "opening_stock", "return_in", "bill_receive"}
OUT = {"consumption", "transfer_out", "adjustment_minus", "return_out", "issue"}
FAMILY = {"opening_stock": "opening_introduced", "bill_receive": "purchased", "grn_receive": "purchased", "transfer_in": "transfer_received",
          "adjustment_plus": "adjusted_up", "consumption": "consumed", "issue": "consumed", "transfer_out": "transfer_dispatched",
          "adjustment_minus": "adjusted_down", "return_out": "returned_to_supplier"}
WINDOWS = [("2000-01-01", TODAY), ("2026-07-01", "2026-07-31"), ("2026-03-01", "2026-03-31"), ("2026-07-21", "2026-08-04"),
           ("2026-08-01", TODAY), ("2026-06-30", "2026-06-30"), ("2025-04-01", "2026-03-31")]
SCOPES = [None, A, B, f"{A},{B}"]
J = json.load(open('/app/test_reports/batch2/material_journey.json'))


def lines(docs):
    for d in docs:
        sign = 1 if d["txn_type"] in IN else -1
        fam = ("transit_returned" if d.get("transfer_id") else "consumption_returned") if d["txn_type"] == "return_in" else FAMILY[d["txn_type"]]
        for i in d.get("items", []):
            stage = i.get("stock_wp_stage_id", i.get("wp_stage_id"))
            yield (d["site_id"], i["item_id"], i.get("unit", ""), stage), d["txn_date"], sign, fam, i["quantity"], i.get("amount") or 0


def expected(docs, start, end, scope_ids):
    rows = defaultdict(lambda: defaultdict(float))
    for key, day, sign, fam, qty, value in lines(docs):
        if scope_ids and key[0] not in scope_ids or day > end:
            continue
        r = rows[key]
        if day < start:
            r["opening_qty"] += sign * qty
            r["opening_value"] += sign * value
        else:
            r[fam + "_qty"] += qty
            r[fam + "_value"] += value
            r["moved"] += 1
        r["closing_qty"] += sign * qty
        r["closing_value"] += sign * value
    return {k: v for k, v in rows.items() if v["moved"] or abs(v["opening_qty"]) > 1e-9 or abs(v["opening_value"]) > 0.004}


def transit(transfers, docs, end, scope_ids):
    legs = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0]))
    for d in docs:
        if d.get("transfer_id") and d["txn_date"] <= end:
            kind = {"transfer_out": "out", "transfer_in": "in", "return_in": "back"}[d["txn_type"]]
            for idx, i in enumerate(d["items"]):
                slot = legs[(d["transfer_id"], idx if kind == "out" else i["transfer_line_index"])][kind]
                slot[0] += i["quantity"]
                slot[1] += i["amount"]
    out = []
    for t in transfers:
        if t["transfer_date"] > end or (scope_ids and not {t["source_site_id"], t["destination_site_id"]} & set(scope_ids)):
            continue
        for idx, line in enumerate(t.get("line_items", [])):
            m = legs.get((t["id"], idx))
            if m:
                q = round(m["out"][0] - m["in"][0] - m["back"][0], 4)
                if q:
                    out.append({"id": t["id"], "item_id": line["item_id"], "unit": line["unit"], "src": t["source_site_id"],
                                "dst": t["destination_site_id"], "qty": q, "value": round(m["out"][1] - m["in"][1] - m["back"][1], 2)})
    return out


def near(a, b, tol):
    return abs((a or 0) - (b or 0)) <= tol


def check_window(s, raw, start, end, scope, failures, counters):
    ids = scope.split(",") if scope else None
    tag = f"{start}..{end} scope={scope and '+'.join(x[:4] for x in ids)}"
    want = expected(raw["docs"], start, end, ids)
    moving = transit(raw["transfers"], raw["docs"], end, ids)
    p = {"date_from": start, "date_to": end, **({"site_ids": scope} if scope else {})}
    q08 = s.get(f"{BASE_URL}/api/simple-reports/sites/material-summary", params=p, timeout=180)
    if q08.status_code != 200:
        failures.append(f"Q08 {tag} HTTP {q08.status_code} {q08.text[:200]}")
        return
    sec = q08.json()["sections"]
    got = {(r["site_id"], r["item_id"], r["unit"], r["wp_stage_id"]): r for r in sec["positions"]}
    if set(got) != set(want):
        failures.append(f"Q08 {tag} position keys differ: missing {set(want) - set(got)} extra {set(got) - set(want)}")
    for key, w in want.items():
        g = got.get(key, {})
        for field, value in w.items():
            if field == "moved":
                continue
            counters["checks"] += 1
            if not near(value, g.get(field), 0.0001 if field.endswith("_qty") else 0.011):
                failures.append(f"Q08 {tag} {key[0][:4]}/{g.get('item', key[1][:6])} {field}: expected {round(value, 4)} got {g.get(field)}")
        counters["checks"] += 1
        bridge = sum(g.get(f + "_qty", 0) * (1 if f in ("opening_introduced", "purchased", "transfer_received", "transit_returned", "consumption_returned", "adjusted_up") else -1)
                     for f in ("opening_introduced", "purchased", "transfer_received", "transit_returned", "consumption_returned", "adjusted_up",
                               "consumed", "transfer_dispatched", "adjusted_down", "returned_to_supplier"))
        if not near(g.get("opening_qty", 0) + bridge, g.get("closing_qty"), 0.0001):
            failures.append(f"Q08 {tag} {key} bridge opening+movements != closing")
    gt = {(t["source_id"], t["item_id"]): t for t in sec["in_transit"]}
    for t in moving:
        counters["checks"] += 2
        g = gt.get((t["id"], t["item_id"]), {})
        if not near(t["qty"], g.get("in_transit_qty"), 0.0001) or not near(t["value"], g.get("in_transit_value"), 0.011):
            failures.append(f"Q08 {tag} transit {t['id'][:6]} expected {t['qty']}/{t['value']} got {g.get('in_transit_qty')}/{g.get('in_transit_value')}")
    if len(gt) != len(moving):
        failures.append(f"Q08 {tag} transit rows {len(gt)} vs expected {len(moving)}")
    # I23 + N05 by site, N04 by item at the cutoff.
    i23 = s.get(f"{BASE_URL}/api/reports/inventory/site-wise-stock", params={"from_date": start, "to_date": end, **({"site_id": scope} if scope else {})}, timeout=180).json()["sections"]
    n05 = s.get(f"{BASE_URL}/api/inventory-reports/by-site", params={"date_from": start, "date_to": end, **({"sites": scope} if scope else {})}, timeout=180).json()
    n04 = s.get(f"{BASE_URL}/api/inventory-reports/by-item", params={"date_from": start, "date_to": end, **({"sites": scope} if scope else {})}, timeout=180).json()
    by_site, items = defaultdict(lambda: [0.0, set()]), defaultdict(lambda: [0.0, 0.0])
    for key, w in want.items():
        if abs(w["closing_qty"]) > 1e-9 or abs(w["closing_value"]) > 0.004:
            by_site[key[0]][0] += w["closing_value"]
            by_site[key[0]][1].add(key[1])
        items[(key[1], key[2])][0] += w["closing_qty"]
        items[(key[1], key[2])][1] += w["closing_value"]
    i23_rows = {r["site_id"]: r for r in i23["by_site"]}
    n05_rows = {r["identity"]: r for r in n05["data"]}
    for sid, (value, distinct) in by_site.items():
        counters["checks"] += 4
        r, n = i23_rows.get(sid, {}), n05_rows.get(sid, {})
        if not near(value, r.get("closing_value"), 0.011) or len(distinct) != r.get("distinct_items"):
            failures.append(f"I23 {tag} {sid[:4]} expected {round(value, 2)}/{len(distinct)} items got {r.get('closing_value')}/{r.get('distinct_items')}")
        if not near(value, n.get("value"), 0.011) or len(distinct) != n.get("distinct_items"):
            failures.append(f"N05 {tag} {sid[:4]} expected {round(value, 2)}/{len(distinct)} got {n.get('value')}/{n.get('distinct_items')}")
        out_v = round(sum(t["value"] for t in moving if t["src"] == sid), 2)
        in_v = round(sum(t["value"] for t in moving if t["dst"] == sid), 2)
        if not near(out_v, r.get("in_transit_out_value"), 0.011) or not near(in_v, r.get("in_transit_in_value"), 0.011):
            failures.append(f"I23 {tag} {sid[:4]} transit out/in expected {out_v}/{in_v} got {r.get('in_transit_out_value')}/{r.get('in_transit_in_value')}")
        if not near(out_v, n.get("in_transit_out_value"), 0.011) or not near(in_v, n.get("in_transit_in_value"), 0.011):
            failures.append(f"N05 {tag} {sid[:4]} transit out/in mismatch {n.get('in_transit_out_value')}/{n.get('in_transit_in_value')}")
    all_items = {p["item_id"] for k, p in [(k, {"item_id": k[1]}) for k, w in want.items() if abs(w["closing_qty"]) > 1e-9 or abs(w["closing_value"]) > 0.004]}
    counters["checks"] += 2
    if len(all_items) != i23["summary"]["distinct_items"]:
        failures.append(f"I23 {tag} company distinct items expected {len(all_items)} got {i23['summary']['distinct_items']} (must not add site counts)")
    total = round(sum(v[0] for v in by_site.values()) + sum(t["value"] for t in moving), 2)
    if not near(total, i23["summary"]["total_stock_value"], 0.011):
        failures.append(f"I23 {tag} total stock+transit expected {total} got {i23['summary']['total_stock_value']}")
    n04_rows = {tuple(r["identity"]): r for r in n04["data"]}
    for (iid, unit), (qty, value) in items.items():
        r = n04_rows.get((iid, unit), {})
        tq = round(sum(t["qty"] for t in moving if (t["item_id"], t["unit"]) == (iid, unit)), 4)
        tv = round(sum(t["value"] for t in moving if (t["item_id"], t["unit"]) == (iid, unit)), 2)
        counters["checks"] += 4
        if not near(qty, r.get("quantity"), 0.0001) or not near(value, r.get("value"), 0.011):
            failures.append(f"N04 {tag} {iid[:6]} {unit} expected {round(qty, 4)}/{round(value, 2)} got {r.get('quantity')}/{r.get('value')}")
        if not near(tq, r.get("in_transit_qty"), 0.0001) or not near(qty + tq, r.get("company_qty"), 0.0001):
            failures.append(f"N04 {tag} {iid[:6]} transit/company qty expected {tq}/{qty + tq} got {r.get('in_transit_qty')}/{r.get('company_qty')}")
        if qty and r.get("weighted_rate") is not None and not near(round(value / qty, 4), r["weighted_rate"], 0.0001):
            failures.append(f"N04 {tag} {iid[:6]} weighted rate expected {round(value / qty, 4)} got {r['weighted_rate']}")
        if not near(value + tv, r.get("company_value"), 0.011):
            failures.append(f"N04 {tag} {iid[:6]} company value expected {round(value + tv, 2)} got {r.get('company_value')}")


def journal_checks(s, failures, counters):
    e = J["expected_today"]
    steel, sand = J["ids"]["steel"], J["ids"]["sand"]
    q = s.get(f"{BASE_URL}/api/simple-reports/sites/material-summary", params={"item_ids": f"{steel},{sand}"}, timeout=180).json()["sections"]
    got = {(r["site_id"], r["item_id"]): r for r in q["positions"]}
    for (sid, iid, name) in ((A, steel, "steel_A"), (B, steel, "steel_B"), (B, sand, "sand_B")):
        counters["checks"] += 2
        r = got.get((sid, iid), {})
        if not near(e[name]["qty"], r.get("closing_qty"), 0.0001) or not near(e[name]["value"], r.get("closing_value"), 0.011):
            failures.append(f"journal {name} expected {e[name]} got {r.get('closing_qty')}/{r.get('closing_value')}")
    tr = {t["item_id"]: t for t in q["in_transit"]}
    counters["checks"] += 3
    if not near(tr.get(sand, {}).get("in_transit_qty"), 50, 0.0001) or not near(tr.get(steel, {}).get("in_transit_value"), 121.33, 0.011):
        failures.append(f"journal transit today mismatch {tr}")
    if tr.get(steel, {}).get("current_disputed_qty") != 2:
        failures.append("journal disputed 2 kg not shown")
    july = s.get(f"{BASE_URL}/api/simple-reports/sites/material-summary", params={"item_ids": steel, "date_to": "2026-07-31"}, timeout=180).json()["sections"]["in_transit"]
    counters["checks"] += 1
    if len(july) != 1 or not near(july[0]["in_transit_qty"], 40, 0.0001) or not near(july[0]["in_transit_value"], 2426.67, 0.011):
        failures.append(f"journal July31 transit expected 40/2426.67 got {july}")
    n04 = {r["identity"][0]: r for r in s.get(f"{BASE_URL}/api/inventory-reports/by-item", params={"items": f"{steel},{sand}"}, timeout=180).json()["data"]}
    counters["checks"] += 2
    if not near(n04[steel]["company_qty"], e["steel_company_qty"], 0.0001) or not near(n04[steel]["company_value"], e["steel_company_value"], 0.011):
        failures.append(f"journal steel conservation expected {e['steel_company_qty']}/{e['steel_company_value']} got {n04[steel]['company_qty']}/{n04[steel]['company_value']}")
    if not near(n04[sand]["company_qty"], e["sand_company_qty"], 0.0001) or not near(n04[sand]["company_value"], e["sand_company_value"], 0.011):
        failures.append("journal sand conservation mismatch")


async def cache_check(cid, failures, counters, s):
    """Closing at today must equal the live stock cache (one position per site/item/stage)."""
    cache = await db.inventory_stock.find({"company_id": cid}, {"_id": 0}).to_list(None)
    got = {(r["site_id"], r["item_id"], r["wp_stage_id"]): r for r in s.get(f"{BASE_URL}/api/simple-reports/sites/material-summary", timeout=180).json()["sections"]["positions"]}
    for c in cache:
        r = got.get((c["site_id"], c["item_id"], c.get("wp_stage_id")), {})
        counters["checks"] += 2
        if not near(c["quantity"], r.get("closing_qty"), 0.0001) or not near(c["value"], r.get("closing_value"), 0.011):
            failures.append(f"cache {c['site_id'][:4]} {c['item_name']} cache {c['quantity']}/{c['value']} vs report {r.get('closing_qty')}/{r.get('closing_value')}")
    negative = [r for r in got.values() if r["closing_qty"] < 0]
    if negative:
        failures.append(f"negative stock positions shown {[(r['site'], r['item'], r['closing_qty']) for r in negative]}")


def main():
    loop = asyncio.get_event_loop()
    cid = loop.run_until_complete(db.companies.find_one({"code": "FU1750"}, {"_id": 0, "id": 1}))["id"]
    raw = {"docs": loop.run_until_complete(db.stock_transactions.find({"company_id": cid}, {"_id": 0}).to_list(None)),
           "transfers": loop.run_until_complete(db.site_transfers_v2.find({"company_id": cid}, {"_id": 0}).to_list(None))}
    s = login_session("FU1750", "9017532522")
    failures, counters = [], {"checks": 0}
    for start, end in WINDOWS:
        for scope in SCOPES:
            check_window(s, raw, start, end, scope, failures, counters)
        print(start, end, "failures so far", len(failures), flush=True)
    journal_checks(s, failures, counters)
    loop.run_until_complete(cache_check(cid, failures, counters, s))
    json.dump({"windows": WINDOWS, "scopes": SCOPES, "checks": counters["checks"], "failures": failures},
              open('/app/test_reports/batch2/mat_tie.json', 'w'), indent=1)
    print("checks", counters["checks"], "failures", len(failures))
    for f in failures[:60]:
        print("  ", f)


if __name__ == "__main__":
    main()
