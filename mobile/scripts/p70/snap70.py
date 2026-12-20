"""Phase 70 (test-side only, never shipped): catalogue → 4 review groups, and the recorded answer of each screen.
Groups come from the catalogue's own sections; a section that mixes topics is split by the report's own name/id.
usage: python3 scripts/p70/snap70.py → writes /app/mobile/REPORT-GROUPS.md
"""
import json
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
SNAP = os.path.join(ROOT, ".snapshot", os.environ.get("SNAPCO", "ST7301"), "owner")  # F-80: SNAPCO=WA2606 = the second company
NAMES = {70: "Finance", 71: "Bills / Payments / Parties", 72: "Sites / Projects / Stock", 73: "Labour / Salary / Wallet / Kharch / P2 / Govt"}

# whole catalogue sections
SECTION = {"current-status": 70, "total-party-dues": 70, "company-insights": 70, "universal-report": 70, "ledgers": 70,
           "fd-bg-reports": 70, "p2": 73, "pc": 73, "subcontract": 71, "work-programme": 72, "govt-money": 73,
           "checking": 71, "expense-reports": 73, "inventory-reports": 72, "site-transfer-reports": 72,
           "roznamcha-reports": 73, "salary-reports": 73, "wp-reports": 72}
# mixed sections (books, registers, full, quick, outstanding): by the report's own id
BY_ID = {
    70: ["dues-advance-book", "bank-book", "loan-interest", "cash-day-book", "audit-book", "register.fd-bg",
         "full.financial.profitability", "full.financial.bank-reconciliation", "quick.company.", "outstanding.payables"],
    71: ["register.bills", "register.payments", "register.challans", "register.other-income", "full.financial.bills-analysis",
         "full.financial.payments-analysis", "full.parties.", "full.operations.", "quick.suppliers.",
         "quick.people.party-summary", "quick.people.transactions", "owner-alerts", "audit-trail"],
    72: ["site-cost", "stock-ledger", "register.site-transfers", "register.inventory-transactions", "full.projects.",
         "quick.sites.", "market-rates"],
    73: ["register.govt-receipts", "register.daily-kharch", "register.salary", "register.labour", "register.fee",
         "register.kiraya", "register.trip", "register.other-expenses", "register.roznamcha", "register.p2-deals",
         "full.financial.receipts-analysis", "quick.people.staff-advance", "category-kharch", "wallet-ledger", "staff-ledger"],
}


def catalog():
    return json.load(open(os.path.join(SNAP, "catalog.json")))["body"]


def group_of(section, rid):
    if section in SECTION:
        return SECTION[section]
    hits = [g for g, ids in BY_ID.items() for p in ids if rid == p or (p.endswith(".") and rid.startswith(p))]
    if len(hits) != 1:
        raise SystemExit(f"unmapped or doubly mapped: {section} {rid} {hits}")
    return hits[0]


def screens():
    """Every main report + its दिखाओ views (a view goes with its main report): [(group, section name, id, name, kind, parent)]."""
    out = []
    for sec in catalog()["groups"]:
        for r in sec["reports"]:
            if r.get("level_of"):
                continue
            g = group_of(sec["key"], r["id"])
            out.append((g, sec["name"], r["id"], r["name"], "main", None))
            for v in r.get("dikhao") or []:
                vid = v.get("id") if isinstance(v, dict) else v
                out.append((g, sec["name"], vid, (v.get("name") if isinstance(v, dict) else None) or vid, "view", r["id"]))
    return out


def levels():
    return {r["level_of"]: [] for s in catalog()["groups"] for r in s["reports"] if r.get("level_of")}


MANIFEST = None


def answer(rid):
    """The recorded default answer: `/reports/<id>` itself, else the shortest recorded query (a choice-first report) that is not a next page."""
    global MANIFEST
    MANIFEST = MANIFEST or json.load(open(os.path.join(SNAP, "manifest.json")))["answers"]
    base = f"/reports/{rid}"
    keys = [k for k, v in MANIFEST.items() if v["status"] == 200 and (k == base or k.startswith(base + "?")) and "offset=" not in k]
    if not keys:
        return None, None
    k = base if base in keys else sorted(keys, key=len)[0]
    return k, json.load(open(os.path.join(SNAP, MANIFEST[k]["file"])))["body"]


def page_of(key, table, offset):
    """A recorded next page of one table, if any."""
    sep = "&" if "?" in key else "?"
    k = f"{key}{sep}table={table}&offset={offset}"
    if k not in MANIFEST or MANIFEST[k]["status"] != 200:
        return None
    return json.load(open(os.path.join(SNAP, MANIFEST[k]["file"])))["body"]


def write_groups():
    sc = screens()
    lv = {}
    for s in catalog()["groups"]:
        for r in s["reports"]:
            if r.get("level_of"):
                lv[r["level_of"]] = lv.get(r["level_of"], 0) + 1
    main = sum(1 for x in sc if x[4] == "main")
    lines = ["# REPORT-GROUPS — Phase 70", "",
             f"Catalogue (snapshot ST7301 owner, guide {catalog()['guide_version']}): **{main} main reports + {len(sc) - main} दिखाओ views = {len(sc)} screens**. "
             "Levels (drill pages) travel with their main report and are not counted separately. A view goes with its main report. "
             "Groups follow the catalogue's own sections; the mixed sections (Books, Registers, Full Reports, Quick Reports, Outstanding) are split by each report's own name.",
             "", "Placement notes: Government money (TDS Register, Salary TDS, Tax Summary GST + TDS) and Wallet ledger / Roznamcha go to 73 (Govt, Wallet), "
             "as the phase split names them; the Dues reports (Total Party Dues, Dues & Advance Book, Outstanding Payables / Receivables) and Company Insights are money "
             "reports, so Finance 70; Checking, Owner Alerts, Audit Trail and the Full › Operations reports are about bills / payments entries, so 71; PC (officer cash) is Wallet / Kharch, so 73.",
             "", "| Group | Phase | Main | Views | Screens |", "|---|---|---|---|---|"]
    for g in NAMES:
        m = sum(1 for x in sc if x[0] == g and x[4] == "main")
        v = sum(1 for x in sc if x[0] == g and x[4] == "view")
        lines.append(f"| {NAMES[g]} | {g} | {m} | {v} | {m + v} |")
    lines.append(f"| **Total** | | **{main}** | **{len(sc) - main}** | **{len(sc)}** |")
    for g in NAMES:
        lines += ["", f"## {g} · {NAMES[g]}", "", "| # | Catalogue section | Report id | Name | Kind | Levels |", "|---|---|---|---|---|---|"]
        for i, x in enumerate([x for x in sc if x[0] == g], 1):
            kind = "main" if x[4] == "main" else f"view of `{x[5]}`"
            lines.append(f"| {i} | {x[1]} | `{x[2]}` | {x[3]} | {kind} | {lv.get(x[2], '') if x[4] == 'main' else ''} |")
    open(os.path.join(ROOT, "REPORT-GROUPS.md"), "w").write("\n".join(lines) + "\n")
    print({NAMES[g]: sum(1 for x in sc if x[0] == g) for g in NAMES}, "total", len(sc))


if __name__ == "__main__":
    write_groups()
