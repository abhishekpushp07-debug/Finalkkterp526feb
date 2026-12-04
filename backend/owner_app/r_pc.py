"""PC reports (/pc/reports): Register, Site-wise, Officer-wise, Summary. Every figure is the website endpoint's own; the PC right is the website's own (given by name)."""
from . import kit
from .kit import F, b, cols, open_link

W = "money2"   # this screen writes money to the paisa (owner rule 2026-12-01)
BASE = "/api/pc/reports"
STATUS = {"checked": "Checked", "rejected": "Rejected", "flagged": "2nd Opinion"}
EMPTY = "Is period me koi PC entry nahi."
ENTRY = [("date", "Date", "date"), ("pc_no", "PC No"), ("site", "Site"), ("officer", "Officer"), ("amount", "Amount", W), ("cash", "Cash"), ("given_by", "Given by"),
         ("remarks", "Remarks"), ("checking", "Checking"), ("by", "Kisne bhari")]


def query(ask):
    day = kit.today()
    return {"date_from": ask["date_from"] or kit.fy_start(day).isoformat(), "date_to": ask["date_to"] or day.isoformat(), "site_ids": ",".join(ask["sites"]),
            "officer_id": ask["officer"]}


async def load(ask, kind):
    await ask.say("sites", "Sab sites")
    q = query(ask)
    ask.period = kit.period_words(q["date_from"], q["date_to"])
    data = await ask.reader.get(f"{BASE}/{kind}", q)
    if ask["officer"]:
        ask.words.append({"key": "officer", "label": "Officer", "value": ask["officer"], "text": ask["officer"]})
    else:
        await ask.say("officer", "Sab officers")
    return data


def top(totals):
    return b.tiles([b.tile("PC total", totals.get("total") or 0, W, "teal"), b.tile("Cash", totals.get("cash") or 0, W, "green"), b.tile("Cash nahi", totals.get("non_cash") or 0, W),
                    b.tile("Entries", totals.get("entries"), "count", sub=f"{totals['rejected']} reject (total me nahi)" if totals.get("rejected") else "")])


def entry(r):
    return {"date": r["pc_date"], "pc_no": r.get("pc_no"), "site": r.get("site_name"), "officer": r.get("officer_name"), "amount": r["amount"],
            "cash": "Cash" if r.get("is_cash") else "Cash nahi", "given_by": r.get("given_by") or "—", "remarks": r.get("remarks") or "—",
            "checking": STATUS.get(r.get("checked_status"), "Unchecked"), "by": r.get("created_by_name") or "—"}


def entries(ask, rows, hide=()):
    lines = [entry(r) for r in rows]
    shown, page = ask.page(lines)
    table = b.table(f"{len(rows)} entries", cols(*[col for col in ENTRY if col[1] not in hide]), [{k: v for k, v in line.items() if k not in {c[0] for c in ENTRY if c[1] in hide}} for line in shown])
    table["page"] = page
    return table


async def register(ask):
    data = await load(ask, "register")
    return b.section("pc.register", "PC Register", "Har entry poori detail ke saath.", [top(data["totals"]), entries(ask, data["rows"]) if data["rows"] else b.note(EMPTY)])


def group_reader(kind, report_id, title, hint, inner_label):
    async def read(ask):
        data = await load(ask, kind)
        carry = ask.carry()
        rows = [{"name": g["name"], "entries": g["entries"], "inner": g["inner_count"], "last": g["last_date"], "total": g["total"], "cash": g["cash"], "non_cash": g["non_cash"],
                 "_open": open_link("pc.group", g["name"], **carry, kind=kind, group=g["id"] or "none")} for g in data["groups"]]
        return b.section(report_id, title, hint, [top(data["totals"]), b.table(title, cols(
            ("name", "Site" if kind == "site-wise" else "Officer"), ("entries", "Entries", "count"), ("inner", inner_label.title(), "count"), ("last", "Aakhri baar", "date"),
            ("total", "Total", W), ("cash", "Cash", W), ("non_cash", "Cash nahi", W)), rows) if rows else b.note(EMPTY)])
    return read


async def group(ask):
    """One site (or one officer) of a PC report: its officers (or sites), then the entries of one of them."""
    kind = ask["kind"]
    data = await load(ask, kind)
    site = kind == "site-wise"
    found = next((g for g in data["groups"] if (g["id"] or "none") == ask["group"]), None)
    if not found:
        return b.section("pc.group", "PC", EMPTY, [b.note(EMPTY)])
    carry = {k: v for k, v in ask.carry().items() if k != "inner"}
    head = b.tiles([b.tile("Total", found["total"], W, "teal"), b.tile("Cash", found["cash"], W, "green"), b.tile("Cash nahi", found["non_cash"], W),
                    b.tile("Entries", found["entries"], "count", sub=f"aakhri baar {b.fmt(found['last_date'], 'date')}")])
    if ask["inner"]:
        item = next((i for i in found["inner"] if (i["id"] or "none") == ask["inner"]), None)
        if not item:
            return b.section("pc.group", found["name"], EMPTY, [b.note(EMPTY)])
        return b.section("pc.group", f"{found['name']} · {item['name']}", f"{item['entries']} entries", [
            b.tiles([b.tile("Total", item["total"], W, "teal"), b.tile("Entries", item["entries"], "count")]), entries(ask, item["rows"], ("Site", "Officer"))])
    rows = [{"name": i["name"], "entries": i["entries"], "total": i["total"], "_open": open_link("pc.group", i["name"], **carry, group=ask["group"], inner=i["id"] or "none")}
            for i in found["inner"]]
    return b.section("pc.group", found["name"], f"{found['entries']} entries · {found['inner_count']} {'officers' if site else 'sites'}", [
        head, b.table("Officers" if site else "Sites", cols(("name", "Officer" if site else "Site"), ("entries", "Entries", "count"), ("total", "Total", W)), rows)])


def split(title, rows, head="Naam"):
    return b.table(title, cols(("name", head), ("entries", "Entries", "count"), ("total", "Amount", W)), [{k: r.get(k) for k in ("name", "entries", "total")} for r in rows],
                   note="" if rows else "Koi entry nahi.")


async def summary(ask):
    data = await load(ask, "summary")
    months = data["months"]
    matrix = b.table("Site × Mahina", cols(("site", "Site"), *[(m, m, W) for m in months], ("total", "Total", W)),
                     [{"site": s["site"], **{m: s["months"].get(m) or None for m in months}, "total": s["total"]} for s in data["site_month"]],
                     {"site": "TOTAL", **{m: data["month_totals"].get(m) or 0 for m in months}, "total": data["totals"]["total"]}) if data["site_month"] else b.note(EMPTY)
    return b.section("pc.summary", "PC Summary", "Site × mahina, top officers, cash, given by, checking.", [
        top(data["totals"]), matrix, split("Sabse zyada rakam wale officers", data["top_officers"], "Officer"), split("Cash vs Cash nahi", data["cash_split"]),
        split("Given by ke hisaab se", data["given_by"], "Given by"), split("Checked vs Unchecked", data["checking"], "Status")])


DATES = [F("date_from", "From", "date", about="Khaali = is financial year ki 1 April ('Is saal')."), F("date_to", "To", "date", about="Khaali = aaj.")]
FILTERS = [*DATES, F("sites", "Sites", "multi", "sites", "Koi site na chuno = sab sites."),
           F("officer", "Govt officer", "one", "pc-officers", "Khaali = sab officers.", web="haan — saare officers (band kiye hue bhi)")]
GROUP = {"group": "pc", "website": "/pc/reports", "rights": ["finance.pc.view"]}
UNDERSTAND = ("PC total = Cash + Cash nahi. Reject hui entry total me nahi judti (alag ginti dikhti hai). PC ka haq website par naam se diya jaata hai; jis user ko nahi mila use yeh reports nahi dikhtin "
              "(Current Status me woh sirf PC ka total dekhta hai, taale ke saath).")
ERRORS = "Entry na ho to 'Is period me koi PC entry nahi.' Report check: PC total = Cash + Cash nahi; register ki lines ka jod = PC total; site-wise ka jod = officer-wise ka jod = PC total."
REPORTS = [
    {**GROUP, "id": "pc.register", "name": "PC Register", "read": register, "source": [f"{BASE}/register"], "filters": [*FILTERS, *kit.PAGING], "levels": ["Company", "Entry"],
     "meaning": "Har PC entry poori detail ke saath: Date, PC No, Site, Officer, Amount, Cash, Given by, Remarks, Checking, Kisne bhari.", "intent": "PC ki har entry dekhna.",
     "understand": UNDERSTAND, "errors": ERRORS},
    {**GROUP, "id": "pc.site-wise", "name": "Site-wise PC", "read": group_reader("site-wise", "pc.site-wise", "Site-wise PC", "Site kholiye → us site ke officers → unki entries.", "officers"),
     "source": [f"{BASE}/site-wise"], "filters": FILTERS, "levels": ["Company", "Site", "Officer", "Entry"], "meaning": "Site ke hisaab se PC: har site ka total, cash, cash nahi; phir us site ke officers.",
     "intent": "Kis site par kitna PC gaya.", "understand": UNDERSTAND, "errors": ERRORS},
    {**GROUP, "id": "pc.officer-wise", "name": "Officer-wise PC", "read": group_reader("officer-wise", "pc.officer-wise", "Officer-wise PC", "Officer kholiye → site-wise bantwara → entries.", "sites"),
     "source": [f"{BASE}/officer-wise"], "filters": FILTERS, "levels": ["Company", "Officer", "Site", "Entry"], "meaning": "Officer ke hisaab se PC: har officer ka total; phir site-wise bantwara.",
     "intent": "Kis officer ko kitna PC gaya.", "understand": UNDERSTAND, "errors": ERRORS},
    {**GROUP, "id": "pc.summary", "name": "PC Summary", "read": summary, "source": [f"{BASE}/summary"], "filters": FILTERS, "levels": ["Company"],
     "meaning": "Site × mahina ki table, sabse zyada rakam wale officers, Cash vs Cash nahi, Given by, Checked vs Unchecked.", "intent": "PC ka poora saar ek panne par.",
     "understand": UNDERSTAND, "errors": ERRORS},
    {**GROUP, "id": "pc.group", "name": "PC · one site / officer", "read": group, "source": [f"{BASE}/site-wise", f"{BASE}/officer-wise"], "child_of": "pc.site-wise",
     "filters": [F("kind", "Report", "choice", choices=[{"id": "site-wise", "name": "Site-wise"}, {"id": "officer-wise", "name": "Officer-wise"}], default="site-wise", hidden=True),
                 F("group", "Site / Officer", "text", hidden=True), F("inner", "Officer / Site", "text", hidden=True), *FILTERS, *kit.PAGING], "levels": ["Site / Officer", "Officer / Site", "Entry"],
     "meaning": "Ek site (ya ek officer) ka PC: andar ke officers (ya sites), phir entries.", "intent": "Neeche tak utarna.", "understand": "Andar ke jod = upar ka total.",
     "errors": "Na mile to saaf line."},
]


async def check(run, reader):
    day = kit.today()
    q = {"date_from": kit.fy_start(day).isoformat(), "date_to": day.isoformat()}
    section = await run("pc.register", {})
    site, c = await reader.get(f"{BASE}/register", q), kit.checked
    by_site, by_officer = await reader.get(f"{BASE}/site-wise", q), await reader.get(f"{BASE}/officer-wise", q)
    t = site["totals"]
    shown = {x["label"]: x["value"] for x in section["blocks"][0]["items"]}
    return [c("PC total: pipeline = website", shown["PC total"], t["total"]), c("PC total = Cash + Cash nahi", round(t["cash"] + t["non_cash"], 2), t["total"]),
            c("PC total: register lines (not rejected) added = total", round(sum(r["amount"] for r in site["rows"] if r.get("checked_status") != "rejected"), 2), t["total"]),
            c("PC total: sites added = total", round(sum(g["total"] for g in by_site["groups"]), 2), t["total"]),
            c("PC total: officers added = total", round(sum(g["total"] for g in by_officer["groups"]), 2), t["total"])]


def check_groups(report_id, kind):
    async def run_check(run, reader):
        day = kit.today()
        q = {"date_from": kit.fy_start(day).isoformat(), "date_to": day.isoformat()}
        section = await run(report_id, {})
        site, c = await reader.get(f"{BASE}/{kind}", q), kit.checked
        shown = {x["label"]: x["value"] for x in section["blocks"][0]["items"]}
        table = next((x for x in section["blocks"] if x["type"] == "table"), None)
        rows, t = (table or {}).get("rows", []), site["totals"]
        return [c("PC total: pipeline = website", shown["PC total"], t["total"]), c("Cash: pipeline = website", shown["Cash"], t["cash"]),
                c("Lines: pipeline = website", len(rows), len(site["groups"])), c("PC total: every line on the pipeline added = total", round(sum(r["total"] for r in rows), 2), t["total"]),
                c("Entries: every line added = entries (rejected apart)", sum(r["entries"] for r in rows), sum(g["entries"] for g in site["groups"]))]
    return run_check


async def check_summary(run, reader):
    day = kit.today()
    q = {"date_from": kit.fy_start(day).isoformat(), "date_to": day.isoformat()}
    section = await run("pc.summary", {})
    site, c = await reader.get(f"{BASE}/summary", q), kit.checked
    shown = {x["label"]: x["value"] for x in section["blocks"][0]["items"]}
    matrix = next((x for x in section["blocks"] if x["type"] == "table" and x["title"] == "Site × Mahina"), None)
    t = site["totals"]
    return [c("PC total: pipeline = website", shown["PC total"], t["total"]),
            c("Site × Mahina: footer total = PC total", matrix["total"]["total"] if matrix else 0, t["total"]),
            c("Site × Mahina: every site added = PC total", round(sum(s["total"] for s in site["site_month"]), 2), t["total"]),
            c("Site × Mahina: every month added = PC total", round(sum(site["month_totals"].values()), 2), t["total"]),
            c("Cash vs Cash nahi: both added = PC total", round(sum(r["total"] for r in site["cash_split"]), 2), t["total"])]


CHECKS = {"pc.register": check, "pc.site-wise": check_groups("pc.site-wise", "site-wise"), "pc.officer-wise": check_groups("pc.officer-wise", "officer-wise"), "pc.summary": check_summary}
