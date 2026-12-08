"""Batch14 shared sources: work programme (stages, month plan %, achieved %, stage materials, WP executed) per site,
programme-month calendar, dated net stock use (consumption − linked returns, same rule as WP auto-executed) and usable stock."""
import asyncio
import calendar
from collections import defaultdict
from datetime import date, datetime
from zoneinfo import ZoneInfo

from financial_report_common import complete, requested_sites
from transaction_queries import site_scope
from rejected_rule import counting


def q3(value):
    return round(value or 0, 3)


def pct(value):
    return round(value or 0, 2)


def today():
    return datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()   # 1F.2 the India date


def month_key(config, n):
    start = date.fromisoformat(config["start_date"])
    i = start.year * 12 + start.month - 1 + n - 1
    return f"{i // 12:04d}-{i % 12 + 1:02d}"


def month_no(config, when):
    start, w = date.fromisoformat(config["start_date"]), date.fromisoformat(when)
    return (w.year - start.year) * 12 + w.month - start.month + 1


def month_bounds(key):
    y, m = int(key[:4]), int(key[5:7])
    return f"{key}-01", f"{key}-{calendar.monthrange(y, m)[1]:02d}"


def as_of_month(config, as_of):
    """Programme month that contains as_of, clipped to 0 (not started) .. total months."""
    return max(0, min(month_no(config, as_of), int(config.get("total_months") or 0)))


async def wp_sites(user, site_ids=None):
    """Sites in the user's scope with their WP config; sites without a dated programme are reported, never guessed."""
    cid = user["company_id"]
    scope = site_scope(user, requested_sites(site_ids))
    query = {"company_id": cid, "is_office": {"$ne": True}, **({"id": scope["site_id"]} if scope else {})}
    sites = await complete("sites", query, projection={"_id": 0, "id": 1, "name": 1, "project_id": 1})
    configs = {c["site_id"]: c for c in await complete("wp_site_config", {"company_id": cid, "site_id": {"$in": [s["id"] for s in sites]}})}
    dated = [s for s in sites if configs.get(s["id"], {}).get("start_date")]
    explicit = bool(scope) and bool(requested_sites(site_ids))
    missing = [{"site": s["name"], "source_id": s["id"], "reason": "No work programme start date set"} for s in sites
               if s not in dated and (explicit or s["id"] in configs)]
    return dated, configs, missing


async def load_wp(cid, ids):
    q = {"company_id": cid, "site_id": {"$in": ids}}
    stages, plans, achieved, materials, executed = await asyncio.gather(
        complete("wp_stage", {**q, "is_active": True}), complete("wp_stage_plan_monthly", q), complete("wp_stage_achieved_monthly", q),
        complete("wp_stage_material_plan", q), complete("wp_stage_material_exec", q))
    plan, ach = defaultdict(dict), defaultdict(dict)
    for p in plans:
        plan[p["stage_id"]][p["month_no"]] = plan[p["stage_id"]].get(p["month_no"], 0) + (p.get("planned_pct") or 0)
    for a in achieved:
        ach[a["stage_id"]][a["month_no"]] = ach[a["stage_id"]].get(a["month_no"], 0) + (a.get("achieved_pct") or 0)
    stages.sort(key=lambda s: (s["site_id"], s.get("seq_no", 0), s["stage_name"]))
    exec_map = {(e["stage_id"], e.get("item_id") or e.get("item_name")): e for e in executed}
    return {"stages": stages, "plan": plan, "ach": ach, "materials": materials, "exec": exec_map,
            "default": {s["site_id"]: s["id"] for s in stages if s.get("is_default") or s.get("is_system")}}


def stage_name(stage):
    return "Unstaged (no stage)" if stage.get("is_system") else stage["stage_name"]


async def stock_use(cid, ids, defaults, start=None, end=None):
    """Dated net material use: consumption + / linked unused-material return −. Untagged lines sit on the site's Unstaged stage."""
    query = {"company_id": cid, "site_id": {"$in": ids}, "$or": [{"txn_type": "consumption"},
             {"txn_type": "return_in", "source_consumption_id": {"$exists": True}}]}
    if start or end:
        query["txn_date"] = {**({"$gte": start} if start else {}), **({"$lte": end} if end else {})}
    rows = []
    for t in await complete("stock_transactions", counting(query)):
        sign = 1 if t["txn_type"] == "consumption" else -1
        for line in t.get("items") or []:
            value = line.get("amount")
            value = line.get("quantity", 0) * line.get("rate", 0) if value is None else value
            rows.append({"site_id": t["site_id"], "date": t["txn_date"], "stage_id": line.get("wp_stage_id") or defaults.get(t["site_id"]),
                         "item": line.get("item_id") or line.get("item_name"), "item_name": line.get("item_name", ""), "unit": line.get("unit", ""),
                         "qty": sign * (line.get("quantity") or 0), "value": sign * value, "source_id": t["id"], "source_type": "stock"})
    return rows


async def on_hand(cid, ids):
    """Usable stock now per site + item (all stage buckets of the item added), with carrying rate."""
    out = defaultdict(lambda: {"qty": 0.0, "value": 0.0, "unit": "", "item_name": ""})
    for s in await complete("inventory_stock", {"company_id": cid, "site_id": {"$in": ids}}):
        row = out[(s["site_id"], s.get("item_id") or s.get("item_name"))]
        row["qty"] += s.get("quantity") or 0
        row["value"] += s.get("value") if s.get("value") is not None else (s.get("quantity") or 0) * (s.get("avg_rate") or 0)
        row["unit"], row["item_name"] = s.get("unit") or row["unit"], s.get("item_name") or row["item_name"]
    for row in out.values():
        row["rate"] = row["value"] / row["qty"] if row["qty"] else 0
    return out


def material_key(m):
    return m.get("item_id") or m.get("item_name")


def need_left(m, wp):
    """Unfinished target of one stage item: target − WP executed, never below zero."""
    done = (wp["exec"].get((m["stage_id"], material_key(m))) or {}).get("executed_qty") or 0
    return max((m.get("target_qty") or 0) - done, 0)

