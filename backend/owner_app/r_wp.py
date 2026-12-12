"""Work Programme reports (owner plan 2026-12-03): Real Stock Status and the Work Programme of one site, for the Android app and the
Client Portal. Both read the website's own answers (/api/wp-reports/real-stock-status, /api/work-programme/*); nothing is worked out
again except the calendar month of a plan month (the site's WP start date + month number), which the website's grid shows the same way.
The website's screens open any site; here a site-limited person always reads only the sites in their list."""
from datetime import date

from fastapi import HTTPException

from transaction_queries import site_scope

from . import kit, lists
from .kit import TABLE, F, b
from .views import c, money, table

STOCK = "/api/wp-reports/real-stock-status"
WP = "/api/work-programme"
GROUP = {"group": "work-programme"}
SITES = F("sites", "Sites", "multi", "sites", "Khaali = aapki saari sites.")
SITE = kit.need(F("site", "Site", "one", "sites", "Zaroori: ek site."))
Q = "qty"


def my_sites(ask):
    """The chosen sites; nothing chosen = every site of a site-limited person (an Owner: the whole company)."""
    return ask["sites"] or (site_scope(ask.user).get("site_id") or {}).get("$in", [])


async def one_site(ask):
    """A single chosen site must be in the person's own list (the list of a site-limited person has only their sites)."""
    names = await ask.names("sites")
    if ask["site"] not in names:
        raise HTTPException(400, "Site: yeh site aapki list me nahi hai. Dobara chuniye.")
    await ask.say("site")
    return names[ask["site"]]


# ── Real Stock Status (/work-programme/reports/real-stock-status) ──

async def real_stock(ask):
    await ask.say("sites", "All Sites")
    sites = my_sites(ask)
    query = {"site_ids": ",".join(sites), "date_from": ask["date_from"], "date_to": ask["date_to"], "item_ids": ",".join(ask["items"])}
    data = await ask.reader.get(STOCK, {k: v for k, v in query.items() if v})
    ask.period = kit.period_words(ask["date_from"], ask["date_to"]) if ask["date_from"] and ask["date_to"] else None
    cards, moves = data["item_cards"], data["kpi_movement"]
    tiles = b.tiles([b.tile("Stock value", data["total_stock_value"], "money2", "teal"), b.tile("Items in stock", data["total_items"], "count"),
                     b.tile("Aaya maal (value)", kit.paise_sum(moves, "inward_value"), "money2", "green", "is samay me"),
                     b.tile("Gaya maal (value)", kit.paise_sum(moves, "outward_value"), "money2", "rose", "is samay me")])
    items = table(ask, "items", "Stock", [c("item", "Item"), c("unit", "Unit"), c("total_qty", "Quantity", Q), money("total_value", "Value"),
                                          c("avg_rate", "Avg rate", "money2"), c("total_bought_qty", "Bought qty", Q), money("total_bought_value", "Bought value")], cards)
    by_site = [{"item": r["item"], "unit": r["unit"], "site": q["site"], "qty": q["qty"], "value": v["value"]}
               for r in cards for q, v in zip(r["sites_qty"], r["sites_value"])]
    sites_table = table(ask, "sites", "Site-wise stock", [c("site", "Site"), c("item", "Item"), c("unit", "Unit"), c("qty", "Quantity", Q), money("value", "Value")], by_site) \
        if len({r["site"] for r in by_site}) > 1 else None
    movement = table(ask, "movement", "Stock movement", [c("item", "Item"), c("unit", "Unit"), c("inward_qty", "Aaya qty", Q), money("inward_value", "Aaya value"),
                                                         c("outward_qty", "Gaya qty", Q), money("outward_value", "Gaya value"), c("net_qty", "Net qty", Q)], moves)
    out = [tiles, items, sites_table, movement]
    for key, word, side in (("kpi_transfer_sent", "sent", "to_sites"), ("kpi_transfer_received", "received", "from_sites")):
        part = data.get(key)
        if part:
            lines = [{"item": r["item"], "site": s["site"], "qty": s["qty"], "value": s["value"]} for r in part["items"] for s in r[side]]
            out.append(table(ask, word, f"Site transfer · {word}", [c("item", "Item"), c("site", "To site" if word == "sent" else "From site"), c("qty", "Quantity", Q),
                                                                    money("value", "Value")], lines))
    if data.get("kpi_net_effect"):
        rows = [r for r in data["kpi_net_effect"]["items"] if not r.get("is_total")]
        out.append(table(ask, "net", "Site transfer · net effect", [c("item", "Item"), money("sent_value", "Sent"), money("received_value", "Received"),
                                                                    money("net", "Net"), c("effect", "Effect")], rows))
    if not cards and not moves:
        out.append(b.note("In sites par abhi koi stock nahi hai."))
    return b.section("real-stock-status", "Real Stock Status", "Site par abhi kitna maal hai, uski keemat, aur kitna aaya-gaya.", [x for x in out if x])


# ── Work Programme of one site (/work-programme) ──

def month_of(start, number):
    """Plan month 1 = the WP start month."""
    first = date.fromisoformat(start[:10])
    index = first.month - 1 + number - 1
    return date(first.year + index // 12, index % 12 + 1, 1)


def now_month(start, total):
    first, today = date.fromisoformat(start[:10]), kit.today()
    return max(0, min(total, (today.year - first.year) * 12 + today.month - first.month + 1))


async def programme(ask):
    if not ask["site"]:
        return b.section("work-programme", "Work Programme", "Select site", [b.note("Site chuniye")])
    name = await one_site(ask)
    config = (await ask.reader.get(f"{WP}/site-config", {"site_id": ask["site"]})).get("config") or {}
    grid = await ask.reader.get(f"{WP}/sites/{ask['site']}/timeline-grid")
    if not grid["stages"]:
        return b.section("work-programme", "Work Programme", name, [b.note("Is site ka Work Programme abhi bana nahi hai.")])
    start, total = config.get("start_date"), grid["total_months"]
    upto = now_month(start, total) if start else total
    snap = await ask.reader.get(f"{WP}/sites/{ask['site']}/progress-snapshot", {"as_of_month": upto} if upto else {})
    till = {r["stage_id"]: r for r in snap["stages"]}
    label = (lambda m: month_of(start, m).strftime("%b %Y")) if start else (lambda m: f"Month {m}")
    rows = []
    for s in grid["stages"]:
        planned = [int(m) for m, cell in s["cells"].items() if cell["planned_pct"]]
        done = s["total_achieved_pct"]
        t = till.get(s["stage_id"], {})
        rows.append({"seq": s["seq_no"], "stage": s["stage_name"], "plan_start": label(min(planned)) if planned else "—", "plan_end": label(max(planned)) if planned else "—",
                     "planned_till": t.get("planned_till_pct"), "achieved_till": t.get("achieved_till_pct"), "gap": t.get("gap_pct"),
                     "status": "Completed" if done >= 100 else "In progress" if done > 0 else "Not started", "track": t.get("status") or ""})
    span = f"{label(1)} → {label(total)}" if start else f"{total} months"
    ask.period = None
    tiles = b.tiles([b.tile("Stages", len(rows), "count"), b.tile("Completed", sum(r["status"] == "Completed" for r in rows), "count", "green"),
                     b.tile("In progress", sum(r["status"] == "In progress" for r in rows), "count", "gold"),
                     b.tile("Not started", sum(r["status"] == "Not started" for r in rows), "count", "slate"),
                     b.tile("Plan till now", snap["overall_planned_pct"], "pct", "navy", label(upto) if start and upto else ""),
                     b.tile("Achieved till now", snap["overall_achieved_pct"], "pct", "teal"), b.tile("Gap", snap["overall_gap_pct"], "pct", "rose" if snap["overall_gap_pct"] < 0 else "green")])
    stages = table(ask, "stages", "Stages", [c("seq", "#", "count"), c("stage", "Stage"), c("plan_start", "Plan start"), c("plan_end", "Plan end"),
                                             c("planned_till", "Plan till now %", "pct"), c("achieved_till", "Achieved %", "pct"), c("gap", "Gap %", "pct"),
                                             c("status", "Status"), c("track", "On track?")], rows)
    return b.section("work-programme", "Work Programme", f"{name} · {span}",
                     [b.facts([("Programme", span), ("As of", label(upto) if start and upto else "—")]), tiles, stages])


async def check_stock(run, reader):
    section = await run("real-stock-status", {})
    mine = [r["id"] for r in (await lists.read(reader, "sites", {"limit": "200"}))["items"]]
    site = await reader.get(STOCK, {"site_ids": ",".join(mine)})
    tiles = {t["label"]: t["value"] for t in section["blocks"][0]["items"]}
    return [kit.checked("Stock value: pipeline = website", tiles["Stock value"], site["total_stock_value"]),
            kit.checked("Items in stock: pipeline = website", tiles["Items in stock"], site["total_items"])]


REPORTS = [
    {**GROUP, "id": "real-stock-status", "name": "Real Stock Status", "website": "/work-programme/reports/real-stock-status", "rights": ["reports.wp_reports.view"],
     "read": real_stock, "source": [STOCK],
     "filters": [SITES, F("date_from", "Movement from", "date", about="Aaya-gaya maal is din se (stock aaj tak ka)."), F("date_to", "Movement to", "date"),
                 F("items", "Items", "multi", "items", "Guide 5.0 parity: website ki Items chhanni (khaali = saare items)."), *TABLE],
     "levels": ["Sites"],
     "meaning": "Site par abhi kitna maal hai (quantity aur keemat), kitna kharida, kitna aaya-gaya, aur ek site chunne par site transfer.",
     "intent": "Site ke stock par nazar.",
     "understand": "Stock value = abhi pada maal × uska rate. Aaya / Gaya = chune samay ki movement. Site transfer sirf ek site chunne par.",
     "errors": "Report check: Stock value aur Items in stock = website."},
    {**GROUP, "id": "work-programme", "name": "Work Programme", "website": "/work-programme", "rights": ["operations.work_programme.view"], "read": programme,
     "source": [f"{WP}/site-config", f"{WP}/sites/{{site_id}}/timeline-grid", f"{WP}/sites/{{site_id}}/progress-snapshot"],
     "filters": [SITE, *TABLE], "levels": ["Site", "Stage"],
     "meaning": "Ek site ke har kaam (stage) ki plan ki tarikhen, ab tak ka plan aur kaam, gap aur status.",
     "intent": "Kaam samay par chal raha hai ya nahi.",
     "understand": "Plan start / end = plan ke pehle aur aakhri mahine (WP start date se). Plan till now / Achieved = is mahine tak. Gap = Achieved − Plan.",
     "errors": "Site na chuni ho to 'Site chuniye'. WP na bana ho to saaf likha aata hai."},
]
async def check_wp(run, reader):
    """The first site (of the reader's own) that has a programme: the pipeline's stages = the website's timeline."""
    for s in (await lists.read(reader, "sites", {"limit": "200"}))["items"][:30]:
        grid = await reader.get(f"{WP}/sites/{s['id']}/timeline-grid")
        if grid["stages"]:
            section = await run("work-programme", {"site": s["id"]})
            tiles = {t["label"]: t["value"] for blk in section["blocks"] if blk and blk["type"] == "tiles" for t in blk["items"]}
            return [kit.checked(f"{s['name']}: stages = website", tiles["Stages"], len(grid["stages"]))]
    return [kit.checked("Work Programme: kisi site ka programme nahi (0 = 0)", 0, 0)]


CHECKS = {"real-stock-status": check_stock, "work-programme": check_wp}
