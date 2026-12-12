"""Plan 12 Dec C: Create Site Transfer (request) (/site-transfers/new, SiteTransferFormPage): the website form's own boxes, rules and
words. Lines are picked from the source site's stock; a blank rate is the company's latest purchase-bill rate with the chosen
depreciation / appreciation (the website form's prefill). A transfer request moves no stock; its value comes back from Jaanch."""
from decimal import ROUND_HALF_UP, Decimal

from routers.site_transfers import available_stock, latest_rate
from routers.work_programme import check_stage_material

from .create import Refuse, can, doc, field, line, register
from .forms_goods import stages

ADJUST = [{"id": "none", "name": "Koi nahi"}, {"id": "depreciation", "name": "Depreciation (kam)"}, {"id": "appreciation", "name": "Appreciation (zyada)"}]


def r2(x):
    return float(Decimal(str(x or 0)).quantize(Decimal("0.01"), ROUND_HALF_UP))


async def stock(user, site_id) -> dict:
    if not site_id:
        return {}
    return {s["stock_position_id"]: s for s in (await available_stock(site_id, user))["items"]}


async def options(reader, user: dict, values: dict, name: str) -> list[dict]:
    if name == "destinations":
        return [{"id": s["id"], "name": s["name"]} for s in (await reader.get("/api/sites", {"transfer_targets": "true"})).get("sites") or []
                if s["id"] != values.get("source_site_id")]
    if name == "stages":
        return await stages(user, {"site_id": values.get("destination_site_id")})
    sees = can(user, "operations.site_transfer.view") or can(user, "operations.inventory.view")
    return [{"id": k, "name": s["item_name"], "unit": s["unit"], "available": s["available_quantity"] if sees else None}
            for k, s in (await stock(user, values.get("source_site_id"))).items()]


def check(v):
    if v.get("source_site_id") == v.get("destination_site_id"):
        return ["Source and destination cannot be the same"]
    return []


async def line_of(user, v, i, ln, have, default_stage):
    s = have.get(ln["stock_id"])
    if not s:
        raise Refuse(f"Line {i + 1}: yeh maal source site ke stock me nahi")
    if ln["quantity"] > s["available_quantity"]:
        raise Refuse(f"{s['item_name']}: requested {ln['quantity']:g} but only {s['available_quantity']:g} available")
    found = await latest_rate(s["item_id"], None, user)
    base = found["latest_rate"] if found.get("found") else 0
    kind, pct = ln.get("adjustment_type") or "none", ln.get("adjustment_pct") or 0
    typed = ln.get("rate") is not None   # the website's manual final rate (no adjustment on it)
    final = r2(ln["rate"] if typed else base * (1 - pct / 100) if kind == "depreciation" else base * (1 + pct / 100) if kind == "appreciation" else base)
    if final <= 0:
        raise Refuse(f"{s['item_name']}: rate must be > 0 (koi purchase bill nahi mila: rate likhiye)")
    stage = ln.get("wp_stage_id") or default_stage
    if ln.get("wp_stage_id") and not (await check_stage_material(v["destination_site_id"], stage, s["item_id"], user))["exists"]:
        raise Refuse(f"{s['item_name']} is stage ke material plan me nahi: website par stage me jodiye, ya stage khaali chhodiye")
    return {"item_id": s["item_id"], "item_name": s["item_name"], "unit": s["unit"], "quantity": float(ln["quantity"]), "base_rate": float(base),
            "adjustment_type": kind, "adjustment_pct": float(pct), "final_rate": final, "amount": r2(ln["quantity"] * final), "wp_stage_id": stage,
            "source_wp_stage_id": s.get("source_wp_stage_id"), "base_rate_source": "company_latest_bill",
            "final_rate_source": "manual_override" if typed else "auto_adjusted", "rate": final}


async def body(reader, user, v):
    have = await stock(user, v["source_site_id"])
    default_stage = next((s["id"] for s in await stages(user, {"site_id": v["destination_site_id"]}) if s["default"]), None)
    lines = [await line_of(user, v, i, ln, have, default_stage) for i, ln in enumerate(v["line_items"])]
    return {"transfer_date": v["transfer_date"], "source_site_id": v["source_site_id"], "destination_site_id": v["destination_site_id"],
            "vehicle_no": str(v.get("vehicle_no") or ""), "remarks": str(v.get("remarks") or ""), "line_items": lines}


def preview(saved, v):
    t = doc(saved, "site_transfers_v2") or {}
    rows = t.get("line_items") or []
    return [line("Transfer number (save par yahi ya agla)", t.get("transfer_no"), "text"),
            line("Kahan se → kahan", f"{t.get('source_site_name')} → {t.get('destination_site_name')}", "text"),
            *[line(f"{r.get('item_name')}: {r.get('quantity'):g} {r.get('unit')} × {r.get('final_rate'):g}", r.get("amount")) for r in rows],
            line("Kul value", r2(sum(r.get("amount") or 0 for r in rows))), line("Halat", "Requested (abhi stock nahi hila)", "text"), line("Checking", "Unchecked", "text")]


register({
    "key": "site-transfer", "name": "Site Transfer", "about": "Ek site se doosri site maal bhejne ki request (stock dispatch par hilta hai).",
    "website": "/site-transfers/new", "path": "/api/site-transfers", "right": "operations.site_transfer.create", "module": "site_transfers_v2",
    "fields": [field("transfer_date", "Transfer date", "date", True, default="today"), field("source_site_id", "Source site (kahan se)", "list", True, lst="sites"),
               field("destination_site_id", "Destination site (kahan)", "option", True, option="destinations"),
               field("line_items", "Maal ki lines (source site ke stock se)", "lines", True, most=100, columns=[
                   field("stock_id", "Maal (stock se)", "option", True, option="stock"), field("quantity", "Quantity", "number", True),
                   field("rate", "Final rate (khaali = latest purchase bill rate, adjust ke baad)", "money"),
                   field("adjustment_type", "Rate adjust", "choice", choices=ADJUST, default="none"), field("adjustment_pct", "Adjust %", "number", default=0),
                   field("wp_stage_id", "Destination ka stage (khaali = Unstaged)", "option", option="stages")]),
               field("vehicle_no", "Vehicle no", "text"), field("remarks", "Remarks", "text")],
    "options": options, "check": check, "build": body, "preview": preview,
    "entry": lambda r: (r["transfer"]["id"], r["transfer"].get("transfer_no")),
})
