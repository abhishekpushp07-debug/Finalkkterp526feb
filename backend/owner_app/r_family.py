"""The website's report families that have a catalog: Expense Reports, Inventory Reports (also Low Stock and Stock Table of Insights),
Site to Site, FD & BG, Roznamcha Reports and Full Reports (Material Rates of Insights is one of them). Every report of the website's catalog
(website_catalogs.json, made by tools/export_report_catalogs.py) is a pipeline report with that page's own filters, drawn by webshape the way
the website's screen draws it. The Report check also says when the website's catalog has a report this list does not."""
import json
from pathlib import Path

from fastapi import HTTPException

from . import kit, regkit as rk, rowcheck, webshape
from .kit import F, b

CATALOGS = json.loads(Path(__file__).with_name("website_catalogs.json").read_text())
POLICIES = json.loads((Path(__file__).parent.parent / "access_control" / "route_policies.json").read_text())
SITES = F("sites", "Sites", "multi", "sites", "Khaali = har site.")
DATES = [F("date_from", "From", "date", about="Khaali = website ka apna shuru."), F("date_to", "To", "date", about="Khaali = aaj.")]
BOX = {"period": "period", "site": "site_id", "date_from": "from_date", "date_to": "to_date"}   # 5.5.1: Full Report box -> the website query it fills
AMOUNT = [F("amount_min", "Amount Min", "number"), F("amount_max", "Amount Max", "number")]
KEYWORD = F("keyword", "Keyword", "text", about="Website ka Keyword dabba (server par dhoondhta hai).")
PURPOSES = F("purposes", "BG purpose", "multi", about="Website ki BG purpose list (`/api/fd-bg/purposes`) + 'No purpose (old BG)' = `none`.")
STAFF = F("staff", "Staff", "one", "parties", "Website is filter me sirf Staff type ke naam dikhati hai: list `parties` ko `type=staff` ke saath maango.")
PARTY = F("party", "Party", "one", "parties")
PERIOD = F("period", "Period", "choice", choices=[{"id": i, "name": n} for i, n in (("fy", "Financial Year"), ("year", "Calendar Year"), ("quarter", "Quarter"),
           ("month", "This Month"), ("week", "Last 7 Days"), ("today", "Today"))], default="fy", about="From / To bharne par Period nahi bheja jata (website jaisa).")
TRANSFER = [{"id": "pending", "name": "Requested / Approved"}, {"id": "in_transit", "name": "In Transit"}, {"id": "received", "name": "Received"},
            {"id": "cancelled", "name": "Cancelled"}]


def n(value):
    return None if value is None else int(value) if float(value).is_integer() else value


def ids(value):
    return ",".join(value) if value else None


def common(ask):
    return {"date_from": ask["date_from"], "date_to": ask["date_to"], "amount_min": n(ask.chosen.get("amount_min")), "amount_max": n(ask.chosen.get("amount_max")),
            "keyword": ask.chosen.get("keyword")}


FAMILIES = {
    "expense-reports": {"short": "expense", "group": "expense-reports", "page": "/reports/expenses", "title": "Expense Reports",
                        "filters": lambda r: [SITES, F("categories", "Categories", "multi", about="Website ki Categories (naam), catalog se."), PARTY, *DATES,
                                              F("checked_status", "Check Status", "choice", choices=[{"id": "checked", "name": "Checked"}, {"id": "unchecked", "name": "Unchecked"}]),
                                              *AMOUNT, KEYWORD],
                        "params": lambda a, r: {**common(a), "sites": ids(a["sites"]), "categories": ids(a["categories"]), "party_id": a["party"], "checked_status": a["checked_status"]}},
    "inventory-reports": {"short": "inventory", "group": "inventory-reports", "page": "/reports/inventory", "title": "Inventory Reports",
                          "filters": lambda r: [SITES, F("items", "Items", "multi", "items"), F("parties", "Suppliers", "multi", "parties"), *DATES,
                                                F("amount_min", "Closing Value Min", "number"), F("amount_max", "Closing Value Max", "number"),
                                                F("keyword", "Item / Keyword", "text", about="Website ka 'Search item...' dabba.")],
                          "params": lambda a, r: {**common(a), "sites": ids(a["sites"]), "items": ids(a["items"]), "parties": ids(a["parties"])}},
    "site-transfer-reports": {"short": "transfer", "group": "site-transfer-reports", "page": "/reports/site-transfers", "title": "Site to Site Reports",
                              "filters": lambda r: [*DATES, SITES, F("checked_status", "Status", "choice", choices=TRANSFER),
                                                    F("keyword", "Keyword", "text", about="Transfer no ya site."),
                                                    F("source_sites", "From sites", "multi", "sites", hidden=True), F("dest_sites", "To sites", "multi", "sites", hidden=True)],
                              "params": lambda a, r: {"date_from": a["date_from"], "date_to": a["date_to"], "site_ids": ids(a["sites"]), "checked_status": a["checked_status"],
                                                      "keyword": a["keyword"], "source_sites": ids(a["source_sites"]), "dest_sites": ids(a["dest_sites"])}},
    "fd-bg-reports": {"short": "fdbg", "group": "fd-bg-reports", "page": "/reports/fd-bg", "title": "FD & BG Reports",
                      "filters": lambda r: [*DATES, SITES, *AMOUNT, KEYWORD, *([PURPOSES] if int(r["id"]) >= 4 else [])],
                      "params": lambda a, r: {**common(a), "site_ids": ids(a["sites"]), "purpose_ids": ids(a.chosen.get("purposes"))}},
    "roznamcha-reports": {"short": "roznamcha", "group": "roznamcha-reports", "page": "/reports/roznamcha", "title": "Roznamcha Reports",
                          "filters": lambda r: [*DATES, SITES, *([STAFF] if r.get("code") == "Z04" else []), *AMOUNT, KEYWORD],
                          "params": lambda a, r: {**common(a), "site_ids": ids(a["sites"]), "staff_ids": a.chosen.get("staff")}},
    "reports": {"short": "full", "group": "full-reports", "page": "/reports/advanced", "title": "Full Reports",
                "filters": lambda r: [f for f in [PERIOD, F("site", "Sites", "multi", "sites", "Koi site na chuno = sab sites."), *DATES]   # R-BUG-612: From / Period only where read; 5.6: many sites
                                      if f["key"] == "site" or (BOX[f["key"]] in r["takes"] and not (f["key"] == "date_from" and r.get("as_of")))] + (   # Sites always: the guard narrows every read
                                      [kit.need(PARTY)] if r.get("requires_party") or "{party_id}" in r["endpoint"] else [PARTY] if r.get("party_optional") else []),
                "params": lambda a, r: {"period": None if a.chosen.get("date_from") or a.chosen.get("date_to") else a.chosen.get("period"), **({"site_id": s[0]} if len(s := a.chosen.get("site") or []) == 1 else {"site_ids": ",".join(s) or None}),
                                        "from_date": a.chosen.get("date_from"), "to_date": a.chosen.get("date_to"), **({"party_id": a.chosen.get("party")} if "{party_id}" not in r["endpoint"] else {})}},
}
def salary_label(code, key):
    """The website's own words for the Salary Reports date filters (salaryReportConfig.filterLabels)."""
    return {"month": "Position at end of month" if code == "S03" else "Status at end of month" if code == "S04" else "Earning month",
            "date_from": "From" if code == "S03" else "Earned from",
            "date_to": "Position as at" if code == "S03" else "Status as at" if code == "S04" else "Earned up to" if code.startswith("CTC") else "Up to (cash too)"}[key]


def salary_filters(r):
    if r["endpoint"] == "/total-report":   # Total Report: its own panel (sites + staff, many each)
        return [F("sites", "Sites", "multi", "sites"), F("staff", "Staff", "multi", about="Website ki staff list (`/api/salary-v2/dropdown/staff`), sites ke hisaab se."),
                F("date_from", "From", "date"), F("date_to", "To", "date")]
    code, out = r.get("code") or "", []
    for key in r.get("filters") or []:
        out.append({"month": F("month", salary_label(code, "month"), "text", about="YYYY-MM (website ka month box)."),
                    "date_from": F("date_from", salary_label(code, "date_from"), "date"), "date_to": F("date_to", salary_label(code, "date_to"), "date"),
                    "site_id": F("site", "Site", "one", "sites", "Khaali = All Sites."),
                    "staff_id": F("staff", "Staff", "multi", about="Website ki staff list (`/api/salary-v2/dropdown/staff`)."),
                    "designation": F("designation", "Designation", "text"),
                    "payment_status": F("payment_status", "Payment Status", "choice", choices=[{"id": "paid", "name": "Paid"}, {"id": "partial", "name": "Partial"},
                                                                                               {"id": "unpaid", "name": "Unpaid"}]),
                    "search": F("search", "Search", "text", about="Website ka search dabba (server par).")}[key])
    return out


def salary_params(a, r):
    if r["endpoint"] == "/total-report":
        return {"site_id": ids(a["sites"]), "staff_id": ids(a["staff"]), "date_from": a["date_from"], "date_to": a["date_to"]}
    names = {"site": "site_id", "staff": "staff_id"}
    return {names.get(k, k): (ids(v) if isinstance(v, list) else v) for k, v in a.chosen.items() if k not in ("table", "offset", "limit")}


FAMILIES["salary-v2/reports"] = {"short": "salary", "group": "salary-reports", "page": "/salary/reports", "title": "Salary Reports",
                                 "filters": salary_filters, "params": salary_params}
# ── Quick Reports (/reports): the website's section filters (SimpleReportsPage.getFiltersForSection) ──
SHOW_ROWS = [{"id": str(x), "name": str(x)} for x in (100, 200, 500)]
CHECK3 = F("checked", "Status", "choice", choices=[{"id": "checked", "name": "Checked"}, {"id": "unchecked", "name": "Unchecked"}], about="Khaali = All.")
HIDDEN_KEY = {"items": "items", "checked": "checked", "party_type": "party_types"}


def quick_filters(r):
    sid, hidden = r.get("section_id"), {HIDDEN_KEY.get(x, x) for x in r.get("hidden_filters") or []}
    items, kinds = F("items", "Items", "multi", "items"), F("party_types", "Party Type", "multi", "party-types")
    parties = F("parties", "Parties", "multi", "parties")
    extra = {"suppliers": [F("suppliers", "Suppliers", "multi", "parties", "Website is list me sirf Supplier / Subcontractor / Labour contractor dikhati hai."), items],
             "sites": [items], "people": [kinds, parties], "company": [],
             "payments": [F("payment_types", "Payment Types", "multi", about="Website ki Payment Types list (`/api/payment-types`, code)."), kinds, parties,
                          F("banks", "Banks", "multi", "bank-accounts"), *([F("show", "Show", "choice", choices=SHOW_ROWS, about="Khaali = 50.")] if r["id"] == "recent" else [])]}
    return [f for f in [*DATES, SITES, *extra.get(sid, []), CHECK3] if f["key"] not in hidden]


def quick_params(a, r):
    got = lambda key: ids(a.chosen.get(key))  # noqa: E731
    return {"date_from": a["date_from"], "date_to": a["date_to"], "site_ids": got("sites"), "supplier_ids": got("suppliers"), "party_ids": got("parties"),
            "item_ids": got("items"), "party_type": got("party_types"), "party_types": got("party_types"), "payment_types": got("payment_types"),
            "bank_ids": got("banks"), "checked": a.chosen.get("checked"), "limit": a.chosen.get("show"), **dict(x.split("=", 1) for x in r["endpoint"].split("?")[1:])}


FAMILIES["simple-reports"] = {"short": "quick", "group": "quick-reports", "page": "/reports", "title": "Quick Reports", "filters": quick_filters, "params": quick_params}

# ── WP Reports (/work-programme/reports): the website's date box per report (DATE_KIND); R1-R3 run one site at a time ──
WP_DATE = {"S1": "as_of", "S3": "as_of", "S5": "as_of", "T1": "as_of", "T2": "as_of", "M1": "as_of", "M2": "as_of", "S2": "start", "S4": "range", "M3": "range"}


def wp_filters(r):
    kind = WP_DATE.get(r["id"])
    sites = F("sites", "Sites", "multi", "sites", "Khaali = aapki saari sites jinka programme hai.") if kind else \
        kit.need(F("sites", "Sites", "multi", "sites", "Zaroori: kam se kam ek site (website: 'Select at least one site'); har site alag padhi jaati hai."))
    date = DATES if kind == "range" else [F(kind, "As of" if kind == "as_of" else "Need from", "date", about="Khaali = aaj (website jaisa).")] if kind else []
    return [sites, *date]


def wp_params(a, r):
    kind = WP_DATE.get(r["id"])
    dates = {"date_from": a["date_from"], "date_to": a["date_to"]} if kind == "range" else {kind: a.chosen.get(kind) or kit.today().isoformat()} if kind else {}
    return {"site_id": ids(a["sites"]), **dates}


async def wp_fetch(reader, ask, report, path, params):
    if WP_DATE.get(report["id"]):
        return await reader.get(path, params)
    names = await ask.names("sites")
    parts = [{"id": sid, **(await reader.get(path, {**params, "site_id": sid}))} for sid in ask["sites"]]
    return {**parts[0], "data": [{"site_name": names.get(x["id"], x["id"]), **row} for x in parts for row in x.get("data") or []]}


FAMILIES["wp-reports"] = {"short": "wp", "group": "wp-reports", "page": "/work-programme/reports", "title": "WP Reports", "filters": wp_filters, "params": wp_params,
                          "fetch": wp_fetch}
GROUPS = [("expense-reports", "Expense Reports"), ("inventory-reports", "Inventory Reports"), ("site-transfer-reports", "Site to Site Reports"),
          ("fd-bg-reports", "FD & BG Reports"), ("roznamcha-reports", "Roznamcha Reports"), ("full-reports", "Full Reports"),
          ("salary-reports", "Salary Reports"), ("quick-reports", "Quick Reports"), ("wp-reports", "WP Reports")]


def path_of(family, report):
    return report.get("api_path") or f"/api/{family}{report['endpoint']}"


def right(path):
    policy = POLICIES.get(f"GET {path}") or {}
    return [policy["permission"]] if policy.get("permission") else []


def report_id(family, report):
    return f"{FAMILIES[family]['short']}.{report['endpoint'].split('?')[0].strip('/').replace('{party_id}', 'party').replace('/', '.')}"


def address(family, report, endpoint):
    return path_of(family, {**report, "endpoint": endpoint.split("?")[0]})


async def fetch(reader, ask, family, report, endpoint):
    path, params = address(family, report, endpoint), FAMILIES[family]["params"](ask, report)
    if FAMILIES[family].get("fetch"):
        return await FAMILIES[family]["fetch"](reader, ask, report, path, params)
    return await reader.get(path, params)


async def purposes(ask):
    rows = (await ask.reader.get("/api/fd-bg/purposes")).get("purposes") or []
    return ask.offer("purposes", [{"id": p["id"], "name": p["name"]} for p in rows] + [{"id": "none", "name": "No purpose (old BG)"}])


def reader_for(family, report):
    rid = report_id(family, report)

    async def read(ask):
        missing = [f["label"] for f in ask.spec["filters"] if f.get("required") and ask.chosen.get(f["key"]) in (None, "", [])]
        missing += [" ya ".join(f["label"] for f in ask.spec["filters"] if f["key"] in ask.spec["either"])] if ask.spec["either"] and not any(ask.chosen.get(k) for k in ask.spec["either"]) else []
        if missing:
            raise HTTPException(400, f"{missing[0]}: choose first (the website also asks for it before opening the report).")
        endpoint = report["endpoint"].replace("{party_id}", ask["party"]) if "{party_id}" in report["endpoint"] else report["endpoint"]
        data = await fetch(ask.reader, ask, family, report, endpoint)
        if family == "simple-reports" and any(f["key"] == "payment_types" for f in ask.spec["filters"]):
            types = (await ask.reader.get("/api/payment-types")).get("payment_types") or []
            ask.offer("payment_types", [{"id": x["code"], "name": x["name"]} for x in types if x.get("code")])
        if family == "salary-v2/reports" and any(f["key"] == "staff" for f in ask.spec["filters"]):
            staff = (await ask.reader.get("/api/salary-v2/dropdown/staff", {"site_id": ids(ask.chosen.get("sites"))})).get("staff") or []
            ask.offer("staff", [{"id": s["id"], "name": f"{s['name']} ({s.get('designation') or ''})" if s.get("designation") else s["name"]} for s in staff])
        if family == "expense-reports":
            catalog = await ask.reader.get("/api/expense-reports/catalog")
            ask.offer("categories", [{"id": c["name"], "name": c["name"]} for c in catalog.get("categories") or [] if c.get("name")])
        own = await purposes(ask) if any(f["key"] == "purposes" for f in ask.spec["filters"]) else None
        for f in ask.spec["filters"]:
            if not f["hidden"] and f["key"] not in ("offset", "limit", "table") and ask.chosen.get(f["key"]) not in (None, "", []):
                mine = own if f["key"] == "purposes" else {x: x for x in ask["categories"]} if f["key"] == "categories" else \
                    {c["id"]: c["name"] for c in ask.choices.get(f["key"], [])} if f["key"] in ("staff", "payment_types") and ask.choices.get(f["key"]) else None
                await ask.say(f["key"], own=mine)
        return b.section(rid, report["name"], report.get("description") or "", webshape.blocks(ask, data, report.get("code") if family == "salary-v2/reports" else None))
    return read


def spec(family, report):
    conf = FAMILIES[family]
    path = address(family, report, report["endpoint"])
    where = f"{conf['page']} → {report.get('section') + ' → ' if report.get('section') else ''}{report['name']}"
    return {"id": report_id(family, report), "group": conf["group"], "name": report["name"], "website": where, "rights": right(path), "read": reader_for(family, report),
            "source": [path], "filters": (boxes := [*conf["filters"](report), *kit.TABLE]), "levels": ["Report", "Tables (100 rows per page)"],
            "quiet": [k for k in BOX if family == "reports" and k not in {f["key"] for f in boxes}],   # 5.5.1: a box taken off (R-BUG-611 / 612), still sent by an old link: left out, no 400
            "meaning": f"{report.get('description') or report['name']} — website ki '{conf['title']}' report, wahi figures.",
            "intent": f"Website ki {report['name']} phone par: wahi tiles, wahi tables, wahi jod.",
            "understand": "Upar tiles = poori filter ki hui report (panne ka nahi). Har table apne naam aur ginti ke saath; footer 'Total' website ke footer jaisa "
                          "(rakam paise tak jodi; alag unit ki quantity kabhi nahi jodi). Kai tables ho to agla panna `table` + `offset` se.",
            "errors": "Kuch na mile to table me 'No entries in this scope.' / 'No sources in this scope.'. Party chahiye wali report bina party = 400 (filter zaroori).",
            "family": family, "endpoint": report["endpoint"], "either": report.get("pick_one") or []}   # W-27: one of these must be chosen first (Party Transactions)


REPORTS = [spec(family, report) for family, rows in CATALOGS.items() for report in rows]


def checker(rid, family, report):
    async def check(run, reader, query):
        """With the filters on the person's screen: the pipeline's tables against the website's own answer for the same filters."""
        c = kit.checked
        section = await run(rid, query)
        live = await reader.get(f"/api/{family}/catalog")
        listed = [r["endpoint"] for r in live["reports"]] if "sections" not in live else [r["endpoint"] for s in live["sections"] for r in s["reports"]]
        out = [{**c("Report is in the website's catalog", 1 if report["endpoint"] in listed else 0, 1), "opens_only": True},   # not a figure: never makes an OK alone
               {**c("Website catalog = pipeline list (reports)", len(listed), len(CATALOGS[family])), "opens_only": True}]
        ask = run.asks[rid]
        endpoint = report["endpoint"].replace("{party_id}", ask.chosen.get("party") or "")
        data = await fetch(reader, ask, family, report, endpoint)
        sections = data.get("sections") if isinstance(data, dict) else None
        view = webshape.view_of(data, report.get("code") if family == "salary-v2/reports" else None) if sections else None
        summary = (sections or {}).get("summary") or {}
        if view and not ask.chosen.get("table"):
            for key, name, *rest in view["tiles"]:
                if (rest or ["money"])[0] in ("money", "count", None) and isinstance(summary.get(key), (int, float)):
                    out.append(c(f"{name}: tile = website", rk.shown(section, name), summary[key]))
        for block in section["blocks"]:
            name = block.get("name")
            if block["type"] != "table" or not name or not isinstance((sections or {}).get(name), list):
                continue
            rows = [r for r in sections[name] if isinstance(r, dict)]
            out.append(c(f"{name}: rows = website", block["page"]["total"], len(rows)))
        # owner 2026-12-14: every table's 1st, every 3rd (4th, 7th …) and last line box by box, and every footer total
        return out + await rowcheck.lines_and_totals(run, rid, query, section, data, view)
    return check


CHECKS = {s["id"]: checker(s["id"], s["family"], next(r for r in CATALOGS[s["family"]] if report_id(s["family"], r) == s["id"])) for s in REPORTS}
