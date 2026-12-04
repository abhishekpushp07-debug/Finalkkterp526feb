"""Material vs work programme: WPM1 Target vs Executed, WPM2 Material by Stage, WPM3 Monthly Trend, WPS1–WPS5 stock vs plan, J30.

Two "executed" figures side by side (owner's choice): WP executed = what the work programme holds per stage item (auto from net
stock use, or manual where no movement exists); Stock used = net consumption from inventory movements (issues − linked returns)
up to the as-of date. Any difference between them is highlighted. Purchases / receipts are never consumption.
"""
from collections import defaultdict
from datetime import date, timedelta

from financial_report_common import complete, report
from supplier_settlement import money
from wp_sources import (as_of_month, load_wp, material_key, month_bounds, month_key, need_left, on_hand, pct, q3,
                        stage_name, stock_use, today, wp_sites)
from rejected_rule import counting

BASIS = ("WP executed = the work programme's executed qty / value per stage item (auto from net stock use, manual only where no movement "
         "exists). Stock used = net consumption from inventory (issues − linked unused returns) up to the as-of date. Variance = WP executed − "
         "target. Purchases and transfers are not consumption.")


async def context(user, site_ids=None, as_of=None, start=None):
    as_of = as_of or today()
    sites, configs, missing = await wp_sites(user, site_ids)
    ids = [s["id"] for s in sites]
    wp = await load_wp(user["company_id"], ids)
    use = await stock_use(user["company_id"], ids, wp["default"], start, as_of)
    stock = await on_hand(user["company_id"], ids)
    return {"as_of": as_of, "sites": sites, "configs": configs, "missing": missing, "wp": wp, "use": use, "stock": stock,
            "names": {s["id"]: s["name"] for s in sites}, "stages": {s["id"]: s for s in wp["stages"]}}


def qty_status(target, done):
    if not target and done:
        return "unplanned"
    return "excess" if done > target else "short" if done < target else "on target"


def amt_status(target, value, qty):
    if qty and not value:
        return "no value"
    if not target and value:
        return "unplanned"
    return "over budget" if value > target else "under budget" if value < target else "on target"


def effects(tq, ta, eq, ea):
    """Price / quantity split of the value variance, only when both sides have quantity and value."""
    if not (tq and ta and eq and ea):
        return None, None
    tr, er = ta / tq, ea / eq
    return money((eq - tq) * tr), money((er - tr) * eq)


def stage_items(c):
    """One row per site / stage / item: target, WP executed, stock used (union of the three sources)."""
    wp, rows = c["wp"], {}
    blank = lambda site_id, stage_id, key, name, unit: {"site_id": site_id, "stage_id": stage_id, "item": key, "item_name": name, "unit": unit,
                                                       "planned_qty": 0.0, "target_qty": 0.0, "target_amt": 0.0, "stock_qty": 0.0, "stock_amt": 0.0}
    for m in wp["materials"]:
        if m["stage_id"] not in c["stages"]:
            continue
        r = rows.setdefault((m["stage_id"], material_key(m)), blank(m["site_id"], m["stage_id"], material_key(m), m.get("item_name", ""), m.get("uom", "")))
        r["planned_qty"] += m.get("planned_qty") or 0
        r["target_qty"] += m.get("target_qty") or 0
        r["target_amt"] += m.get("target_amt") or 0
    for (sid, key), e in wp["exec"].items():
        if sid in c["stages"]:
            rows.setdefault((sid, key), blank(c["stages"][sid]["site_id"], sid, key, e.get("item_name", ""), e.get("uom", "")))
    for u in c["use"]:
        if u["stage_id"] in c["stages"]:
            r = rows.setdefault((u["stage_id"], u["item"]), blank(u["site_id"], u["stage_id"], u["item"], u["item_name"], u["unit"]))
            r["stock_qty"] += u["qty"]
            r["stock_amt"] += u["value"]
            r["unit"] = r["unit"] or u["unit"]
    out = []
    for (sid, key), r in rows.items():
        e = wp["exec"].get((sid, key)) or {}
        wq, wa = e.get("executed_qty") or 0, e.get("executed_amt") or 0
        qe, pe = effects(r["target_qty"], r["target_amt"], wq, wa)
        dq, da = q3(wq - r["stock_qty"]), money(wa - r["stock_amt"])
        out.append({"site": c["names"][r["site_id"]], "site_id": r["site_id"], "stage": stage_name(c["stages"][sid]), "stage_id": sid,
                    "item": key, "item_name": r["item_name"], "unit": r["unit"], "planned_qty": q3(r["planned_qty"]),
                    "target_qty": q3(r["target_qty"]), "target_amt": money(r["target_amt"]), "wp_qty": q3(wq), "wp_amt": money(wa),
                    "stock_qty": q3(r["stock_qty"]), "stock_amt": money(r["stock_amt"]), "var_qty": q3(wq - r["target_qty"]),
                    "var_amt": money(wa - r["target_amt"]), "qty_effect": qe, "price_effect": pe, "wp_vs_stock_qty": dq, "wp_vs_stock_amt": da,
                    "wp_source": {"net_consumption": "from stock", "manual": "manual"}.get(e.get("source"), "none"),
                    "qty_status": qty_status(r["target_qty"], wq), "amt_status": amt_status(r["target_amt"], wa, wq),
                    "entry": "differs" if dq or da else "same"})
    return sorted(out, key=lambda r: (r["site"], c["stages"][r["stage_id"]].get("seq_no", 0), r["item_name"]))


def by_item(rows):
    groups = {}
    for r in rows:
        g = groups.setdefault((r["site_id"], r["item"]), {"site": r["site"], "site_id": r["site_id"], "item": r["item"], "item_name": r["item_name"],
                              "unit": r["unit"], "stages": 0, **{k: 0.0 for k in ("planned_qty", "target_qty", "target_amt", "wp_qty", "wp_amt", "stock_qty", "stock_amt")}})
        g["stages"] += 1
        for k in ("planned_qty", "target_qty", "target_amt", "wp_qty", "wp_amt", "stock_qty", "stock_amt"):
            g[k] += r[k]
    for g in groups.values():
        for k in ("planned_qty", "target_qty", "wp_qty", "stock_qty"):
            g[k] = q3(g[k])
        for k in ("target_amt", "wp_amt", "stock_amt"):
            g[k] = money(g[k])
        g.update({"var_qty": q3(g["wp_qty"] - g["target_qty"]), "var_amt": money(g["wp_amt"] - g["target_amt"]),
                  "wp_vs_stock_qty": q3(g["wp_qty"] - g["stock_qty"]), "wp_vs_stock_amt": money(g["wp_amt"] - g["stock_amt"]),
                  "qty_status": qty_status(g["target_qty"], g["wp_qty"]), "amt_status": amt_status(g["target_amt"], g["wp_amt"], g["wp_qty"])})
        g["qty_effect"], g["price_effect"] = effects(g["target_qty"], g["target_amt"], g["wp_qty"], g["wp_amt"])
        g["entry"] = "differs" if g["wp_vs_stock_qty"] or g["wp_vs_stock_amt"] else "same"
    return sorted(groups.values(), key=lambda g: (g["site"], g["item_name"]))


def totals(rows):
    t = {k: money(sum(r[k] for r in rows)) for k in ("target_amt", "wp_amt", "stock_amt")}
    return {"target_value": t["target_amt"], "wp_executed_value": t["wp_amt"], "stock_used_value": t["stock_amt"],
            "variance_value": money(t["wp_amt"] - t["target_amt"]), "wp_vs_stock_value": money(t["wp_amt"] - t["stock_amt"]),
            "differing_rows": sum(r["entry"] == "differs" for r in rows), "unplanned_rows": sum(r["qty_status"] == "unplanned" for r in rows)}


async def target_vs_executed(user, site_ids=None, as_of=None):
    c = await context(user, site_ids, as_of)
    rows = stage_items(c)
    return report("Target vs Executed", None, c["as_of"], {"as_of": c["as_of"], "row_count": len(rows), **totals(rows)}, basis=BASIS +
                  " Price / qty effect: qty effect = (executed − target qty) × target rate; price effect = (executed rate − target rate) × executed qty.",
                  stage_items=rows, items=by_item(rows), missing_programme=c["missing"])


async def material_by_stage(user, site_ids=None, as_of=None):
    c = await context(user, site_ids, as_of)
    rows, many = stage_items(c), len(c["sites"]) > 1
    columns, pivot = {}, {}
    for r in rows:
        key = f"st_{r['stage_id'][:8]}"
        if r["wp_qty"] or r["stock_qty"]:
            columns[key] = f"{r['stage']} · {r['site']}" if many else r["stage"]
        p = pivot.setdefault((r["site_id"], r["item"]), {"site": r["site"], "item_name": r["item_name"], "unit": r["unit"],
                             "wp_qty": 0.0, "wp_amt": 0.0, "stock_qty": 0.0, "stock_amt": 0.0})
        p[key] = q3(p.get(key, 0) + r["wp_qty"])
        for k in ("wp_qty", "wp_amt", "stock_qty", "stock_amt"):
            p[k] += r[k]
    out = []
    for p in pivot.values():
        p.update({"wp_qty": q3(p["wp_qty"]), "stock_qty": q3(p["stock_qty"]), "wp_amt": money(p["wp_amt"]), "stock_amt": money(p["stock_amt"])})
        p["wp_vs_stock_qty"] = q3(p["wp_qty"] - p["stock_qty"])
        p["entry"] = "differs" if p["wp_vs_stock_qty"] or money(p["wp_amt"] - p["stock_amt"]) else "same"
        out.append(p)
    out.sort(key=lambda p: (p["site"], p["item_name"]))
    summary = {"as_of": c["as_of"], "item_count": len(out), "stage_count": len(columns), **{k: v for k, v in totals(rows).items() if "value" in k},
               "differing_rows": sum(p["entry"] == "differs" for p in out)}
    return report("Material by Stage", None, c["as_of"], summary, pivot=out, stage_columns=[{"key": k, "label": v} for k, v in columns.items()],
                  missing_programme=c["missing"], basis=BASIS + " Stage cells = WP executed qty; same-named stages of different sites stay separate. "
                  "Unstaged = stock used without a stage.")


def month_targets(c, by):
    """Whole-month targets: stage item target × that month's planned %. by(m) gives the grouping key."""
    out = defaultdict(lambda: {"qty": 0.0, "value": 0.0})
    for m in c["wp"]["materials"]:
        if m["stage_id"] not in c["stages"]:
            continue
        for n, p in c["wp"]["plan"].get(m["stage_id"], {}).items():
            cell = out[(m["site_id"], n, by(m))]
            cell["qty"] += (m.get("target_qty") or 0) * p / 100
            cell["value"] += (m.get("target_amt") or 0) * p / 100
    return out


def trend_status(target, actual):
    if target and not actual:
        return "no use recorded"
    if actual and not target:
        return "unplanned use"
    return "over" if actual > target else "under" if actual < target else "on target"


def window_months(c, site, date_from, date_to):
    cfg = c["configs"][site["id"]]
    last = as_of_month(cfg, c["as_of"])
    return [(n, month_key(cfg, n)) for n in range(1, last + 1) if (not date_from or month_key(cfg, n) >= date_from[:7])]


def month_actual(c, site_id, key, by, date_from):
    lo, hi = month_bounds(key)
    out = defaultdict(lambda: {"qty": 0.0, "value": 0.0})
    for u in c["use"]:
        if u["site_id"] == site_id and lo <= u["date"] <= hi and (not date_from or u["date"] >= date_from):
            out[by(u)]["qty"] += u["qty"]
            out[by(u)]["value"] += u["value"]
    return out


def coverage(key, date_from, date_to):
    lo, hi = month_bounds(key)
    return "part month" if (date_from and date_from > lo) or (date_to and date_to < hi) else "full month"


async def monthly_trend(user, site_ids=None, date_from=None, date_to=None):
    c = await context(user, site_ids, date_to)
    targets = month_targets(c, lambda m: m["stage_id"])
    months, stage_months = [], []
    for site in c["sites"]:
        cum_t = cum_a = 0.0
        all_use = defaultdict(float)
        for u in c["use"]:
            if u["site_id"] == site["id"]:
                all_use[u["date"][:7]] += u["value"]
        cfg = c["configs"][site["id"]]
        for n in range(1, as_of_month(cfg, c["as_of"]) + 1):
            key = month_key(cfg, n)
            t = sum(v["value"] for (s, mn, _), v in targets.items() if s == site["id"] and mn == n)
            cum_t, cum_a = cum_t + t, cum_a + all_use[key]
            if date_from and key < date_from[:7]:
                continue
            actual = month_actual(c, site["id"], key, lambda u: u["stage_id"], date_from)
            a = sum(v["value"] for v in actual.values())
            months.append({"site": site["name"], "month_no": n, "month": key, "target_value": money(t), "actual_value": money(a),
                           "variance": money(a - t), "cum_target": money(cum_t), "cum_actual": money(cum_a), "cum_variance": money(cum_a - cum_t),
                           "status": trend_status(money(t), money(a)), "coverage": coverage(key, date_from, date_to)})
            for sid in {k[2] for k in targets if k[0] == site["id"] and k[1] == n} | set(actual):
                st, tv, av = c["stages"].get(sid), targets.get((site["id"], n, sid), {}).get("value", 0), actual.get(sid, {}).get("value", 0)
                if st and (money(tv) or money(av)):
                    stage_months.append({"site": site["name"], "month": key, "stage": stage_name(st), "target_value": money(tv), "actual_value": money(av),
                                         "variance": money(av - tv), "status": trend_status(money(tv), money(av))})
    summary = {"as_of": c["as_of"], "target_value": money(sum(r["target_value"] for r in months)), "actual_value": money(sum(r["actual_value"] for r in months)),
               "month_count": len(months), "no_use_months": sum(r["status"] == "no use recorded" for r in months)}
    summary["variance_value"] = money(summary["actual_value"] - summary["target_value"])
    return report("Monthly Trend vs Target", date_from, c["as_of"], summary, months=months, stage_months=stage_months, missing_programme=c["missing"],
                  basis="Target = stage item target value × that month's planned % (whole programme months). Actual = net stock use dated in the month "
                  "(and inside the selected dates; cut months are marked part month). Cumulative columns run from programme month 1. A month with a "
                  "target but no recorded use shows 'no use recorded', never 'under budget'.")


async def movement_vs_plan(user, site_ids=None, date_from=None, date_to=None):
    c = await context(user, site_ids, date_to)
    targets = month_targets(c, material_key)
    rows, months = [], []
    names = {material_key(m): (m.get("item_name", ""), m.get("uom", "")) for m in c["wp"]["materials"]}
    names.update({u["item"]: (u["item_name"], u["unit"]) for u in c["use"]})
    for site in c["sites"]:
        for n, key in window_months(c, site, date_from, date_to):
            actual = month_actual(c, site["id"], key, lambda u: u["item"], date_from)
            items = {k[2] for k in targets if k[0] == site["id"] and k[1] == n} | set(actual)
            month_rows = []
            for item in items:
                t, a = targets.get((site["id"], n, item), {"qty": 0, "value": 0}), actual.get(item, {"qty": 0, "value": 0})
                if not (q3(t["qty"]) or q3(a["qty"]) or money(t["value"]) or money(a["value"])):
                    continue
                month_rows.append({"site": site["name"], "month": key, "item_name": names.get(item, ("", ""))[0], "unit": names.get(item, ("", ""))[1],
                                   "target_qty": q3(t["qty"]), "actual_qty": q3(a["qty"]), "var_qty": q3(a["qty"] - t["qty"]),
                                   "target_value": money(t["value"]), "actual_value": money(a["value"]), "var_value": money(a["value"] - t["value"]),
                                   "status": trend_status(q3(t["qty"]), q3(a["qty"]))})
            rows += sorted(month_rows, key=lambda r: r["item_name"])
            tv, av = money(sum(r["target_value"] for r in month_rows)), money(sum(r["actual_value"] for r in month_rows))
            months.append({"site": site["name"], "month": key, "target_value": tv, "actual_value": av, "var_value": money(av - tv),
                           "coverage": coverage(key, date_from, date_to), "status": trend_status(tv, av)})
    summary = {"as_of": c["as_of"], "target_value": money(sum(m["target_value"] for m in months)), "actual_value": money(sum(m["actual_value"] for m in months))}
    summary["var_value"] = money(summary["actual_value"] - summary["target_value"])
    return report("Monthly Movement vs Plan", date_from, c["as_of"], summary, items=rows, months=months, missing_programme=c["missing"],
                  basis="Month target qty / value = stage item target × planned % of that month; actual = net stock use in the month (issues − linked "
                  "returns on their own dates). Material bought or received is not use.")


def item_need(c, finished=frozenset()):
    rows = defaultdict(lambda: {"planned": 0.0, "target": 0.0, "done": 0.0, "need": 0.0, "stages": set(), "name": "", "unit": ""})
    for m in c["wp"]["materials"]:
        if m["stage_id"] not in c["stages"]:
            continue
        r = rows[(m["site_id"], material_key(m))]
        r["planned"] += m.get("planned_qty") or 0
        r["target"] += m.get("target_qty") or 0
        r["done"] += (c["wp"]["exec"].get((m["stage_id"], material_key(m))) or {}).get("executed_qty") or 0
        left = 0 if m["stage_id"] in finished else need_left(m, c["wp"])
        r["need"] += left
        if left:
            r["stages"].add(m["stage_id"])
        r["name"], r["unit"] = m.get("item_name") or r["name"], m.get("uom") or r["unit"]
    return rows


def used_by_item(c):
    out = defaultdict(float)
    for u in c["use"]:
        out[(u["site_id"], u["item"])] += u["qty"]
    return out


async def stock_vs_planned(user, site_ids=None, as_of=None):
    c = await context(user, site_ids, as_of)
    used, rows = used_by_item(c), []
    for (sid, item), r in item_need(c).items():
        if not (r["target"] or r["planned"]):
            continue
        have = c["stock"].get((sid, item), {}).get("qty", 0)
        remaining = max(r["target"] - r["done"], 0)
        diff = q3(r["done"] - used[(sid, item)])
        rows.append({"site": c["names"][sid], "item_name": r["name"], "unit": r["unit"], "planned_qty": q3(r["planned"]), "target_qty": q3(r["target"]),
                     "wp_qty": q3(r["done"]), "stock_qty": q3(used[(sid, item)]), "wp_vs_stock_qty": diff, "remaining_qty": q3(remaining),
                     "on_hand": q3(have), "gap_qty": q3(have - remaining), "baseline_gap_qty": q3(have - r["target"]),
                     "status": "short" if have < remaining else "enough", "entry": "differs" if diff else "same"})
    rows.sort(key=lambda r: (r["site"], r["gap_qty"]))
    summary = {"as_of": c["as_of"], "item_count": len(rows), "short_count": sum(r["status"] == "short" for r in rows),
               "differing_rows": sum(r["entry"] == "differs" for r in rows)}
    return report("Stock vs Planned Requirement", None, c["as_of"], summary, items=rows, missing_programme=c["missing"],
                  basis="Remaining = max(target − WP executed, 0); gap = usable stock on hand now − remaining (minus = short). Baseline gap = on hand − "
                  "full target, shown separately. Stock used (inventory) is shown beside WP executed; a difference is highlighted.")


def window_need(c, start, days):
    end = date.fromisoformat(start) + timedelta(days=days - 1)
    need = defaultdict(float)
    for m in c["wp"]["materials"]:
        if m["stage_id"] not in c["stages"] or not m.get("target_qty"):
            continue
        cfg = c["configs"][m["site_id"]]
        for n, p in c["wp"]["plan"].get(m["stage_id"], {}).items():
            lo, hi = (date.fromisoformat(d) for d in month_bounds(month_key(cfg, n)))
            overlap = (min(hi, end) - max(lo, date.fromisoformat(start))).days + 1
            if overlap > 0:
                need[(m["site_id"], material_key(m))] += m["target_qty"] * p / 100 * overlap / ((hi - lo).days + 1)
    return need


async def upcoming_need(user, site_ids=None, start=None):
    start = start or today()
    c = await context(user, site_ids, start)
    windows = {d: window_need(c, start, d) for d in (30, 60, 90)}
    names = item_need(c)
    rows = []
    for key in set(windows[90]) | set(windows[30]):
        n30, n60, n90 = (windows[d].get(key, 0) for d in (30, 60, 90))
        if not q3(n90):
            continue
        have = c["stock"].get(key, {}).get("qty", 0)
        short = {d: q3(max(n - have, 0)) for d, n in ((30, n30), (60, n60), (90, n90))}
        first = next((d for d in (30, 60, 90) if short[d] > 0), None)
        rows.append({"site": c["names"][key[0]], "item_name": names[key]["name"], "unit": names[key]["unit"], "need_30": q3(n30), "need_60": q3(n60),
                     "need_90": q3(n90), "on_hand": q3(have), "short_30": short[30], "short_60": short[60], "short_90": short[90],
                     "status": f"short in {first} days" if first else "enough"})
    rows.sort(key=lambda r: (r["site"], -r["short_90"], r["item_name"]))
    summary = {"start": start, "item_count": len(rows), "short_30_count": sum(r["short_30"] > 0 for r in rows),
               "short_90_count": sum(r["short_90"] > 0 for r in rows)}
    return report("Next 30/60/90 Day Need", start, (date.fromisoformat(start) + timedelta(days=89)).isoformat(), summary, items=rows,
                  missing_programme=c["missing"], basis="Need = stage item target × planned % of each programme month, for the days of that month inside "
                  "the window (part months pro-rata by days). Windows are cumulative from the start date (90 includes 30 and 60). On hand = usable stock now; "
                  "orders not yet received are not counted.")


def risk(short_pct):
    return "high" if short_pct > 20 else "medium" if short_pct > 0 else "low"


async def availability_risk(user, site_ids=None, as_of=None):
    c = await context(user, site_ids, as_of)
    items, item_rows = item_need(c), {}
    for key, r in items.items():
        if not r["need"]:
            continue
        have = c["stock"].get(key, {}).get("qty", 0)
        short = max(r["need"] - have, 0)
        share = pct(short * 100 / r["need"])
        item_rows[key] = {"site": c["names"][key[0]], "item_name": r["name"], "unit": r["unit"], "joint_need": q3(r["need"]), "on_hand": q3(have),
                          "joint_short": q3(short), "short_pct": share, "stages_needing": len(r["stages"]), "risk": risk(share)}
    stages = []
    for st in c["wp"]["stages"]:
        mine = [item_rows[(m["site_id"], material_key(m))] for m in c["wp"]["materials"]
                if m["stage_id"] == st["id"] and need_left(m, c["wp"]) and (m["site_id"], material_key(m)) in item_rows]
        if mine:
            worst = max(r["short_pct"] for r in mine)
            stages.append({"site": c["names"][st["site_id"]], "stage": stage_name(st), "items_needed": len(mine),
                           "items_short": sum(r["joint_short"] > 0 for r in mine), "worst_short_pct": worst, "risk": risk(worst)})
    order = {"high": 0, "medium": 1, "low": 2}
    stages.sort(key=lambda r: (order[r["risk"]], -r["worst_short_pct"]))
    rows = sorted(item_rows.values(), key=lambda r: (order[r["risk"]], -r["short_pct"]))
    summary = {"as_of": c["as_of"], "high_risk_stages": sum(r["risk"] == "high" for r in stages), "medium_risk_stages": sum(r["risk"] == "medium" for r in stages),
               "short_item_count": sum(r["joint_short"] > 0 for r in rows), "stage_count": len(stages)}
    return report("Stage Availability Risk", None, c["as_of"], summary, stages=stages, items=rows, missing_programme=c["missing"],
                  basis="Each stage's remaining need (target − WP executed) is added per item; site stock is one shared pool, never given in full to every "
                  "stage — joint short = total need − on hand. Risk: high > 20% of need short, medium any shortage, low none.")


async def excess_stock(user, site_ids=None, as_of=None):
    c = await context(user, site_ids, as_of)
    finished = {st["id"] for st in c["wp"]["stages"] if c["wp"]["plan"].get(st["id"]) and sum(c["wp"]["ach"].get(st["id"], {}).values()) >= 100}
    need, last = item_need(c, finished), {}
    for u in c["use"]:
        if u["qty"] > 0:
            k = (u["site_id"], u["item"])
            last[k] = max(last.get(k, ""), u["date"])
    rows = []
    for key, s in c["stock"].items():
        if s["qty"] <= 0 or key[0] not in c["names"]:
            continue
        planned = key in need and (need[key]["target"] or need[key]["planned"])
        future = need[key]["need"] if planned else 0
        excess = max(s["qty"] - future, 0)
        idle = (date.fromisoformat(c["as_of"]) - date.fromisoformat(last[key])).days if key in last else None
        rows.append({"site": c["names"][key[0]], "item_name": s["item_name"], "unit": s["unit"], "on_hand": q3(s["qty"]), "future_need": q3(future),
                     "excess_qty": q3(excess), "rate": money(s["rate"]), "blocked_value": money(excess * s["rate"]), "last_used": last.get(key, "Never"),
                     "days_idle": idle, "status": "not in plan" if not planned else "excess" if excess > 0 else "needed"})
    rows.sort(key=lambda r: -r["blocked_value"])
    summary = {"as_of": c["as_of"], "item_count": len(rows), "excess_count": sum(r["excess_qty"] > 0 for r in rows),
               "blocked_value": money(sum(r["blocked_value"] for r in rows))}
    return report("Excess / Dead Stock vs Plan", None, c["as_of"], summary, items=rows, missing_programme=c["missing"],
                  basis="Excess = usable stock on hand − unfinished need (target − WP executed of stages not yet 100% achieved), never below zero. "
                  "Blocked value = excess × the stock's carrying rate. Days idle = days since the item was last used at the site (context only).")


async def material_vs_budget(user, site_ids=None, as_of=None):
    c = await context(user, site_ids, as_of)
    rows = stage_items(c)
    items = by_item(rows)
    bought = defaultdict(float)
    for b in await complete("bills", counting({"company_id": user["company_id"], "site_id": {"$in": list(c["names"])}, "bill_type": "supplier_bill",
                                      "bill_date": {"$lte": c["as_of"]}}), projection={"_id": 0, "site_id": 1, "grand_total": 1, "total_amount": 1}):
        bought[b["site_id"]] += b.get("grand_total", b.get("total_amount")) or 0
    sites = []
    for s in c["sites"]:
        mine = [r for r in rows if r["site_id"] == s["id"]]
        t = totals(mine)
        sites.append({"site": s["name"], "source_id": s["id"], **t, "bought_value": money(bought[s["id"]]),
                      "entry": "differs" if t["wp_vs_stock_value"] else "same"})
    summary = {"as_of": c["as_of"], **totals(rows), "bought_value": money(sum(bought.values()))}
    return report("Material vs Budget", None, c["as_of"], summary, sites=sites, items=items, missing_programme=c["missing"],
                  basis=BASIS + " Budget = work programme target (qty / value). Material bought = supplier bills raised to date — shown separately, "
                  "never as consumption.")
