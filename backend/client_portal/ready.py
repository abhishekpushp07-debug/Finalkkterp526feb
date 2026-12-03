"""Which pipeline reports are client-ready (built and checked for a client), and their client shape.
A client shape only takes things away (FD / BG, company-only tiles, wallet balances); it never adds or works out a figure."""
from owner_app import registry

from .people import OURS_ONLY

READY = {
    "current-status": {"levels": ["current-status.entries"], "reads": ["reports.simple_reports.view"],   # the entries level reads the drill-down
                       "about": "Aapki sites ka poora haal ek card me: kitna bill, kitna kharcha, kitna aaya, aur ant me Status (income − expense)."},
    "site-cost": {"levels": []},
    "cash-day-book": {"levels": ["cash-day-book.site"],
                      "about": "Din bhar ka cash, sirf aapki sites ka: kis wallet se, kisko, kis kaam ke liye. Wallet ka opening / closing yahan nahi (ek wallet kai sites ka hota hai)."},
    "subcontract.report": {"levels": ["subcontract.contractor"], "file": "subcontract-statement",
                           "extra": ["operations.ledgers.view", "operations.labour_register.export"]},   # the statement PDF, website rule
    "subcontract.cards": {"levels": []},
    # Phase 2 (owner rule 2026-12-03): Individuals and their money come only from the client's sites (people.py).
    "total-party-dues": {"levels": ["total-party-dues.type", "total-party-dues.party"],
                         "about": "Aapki sites par har individual ka hisaab: kitna bill, kitna diya, aaj kitna dena (dues) ya unke paas (advance). Sirf aapki sites ki entries."},
    "dues-advance-book": {"levels": ["dues-advance-book.type", "dues-advance-book.party"],
                          "about": "Dues aur Advance alag-alag, type-wise aur individual-wise, sirf aapki sites ki entries se."},
    "ledger": {"levels": [],
               "about": "Ek individual ka khata: aapki sites ke har bill aur payment, running balance ke saath."},
    # Client Stock View (owner rule 2026-12-03): quantity and value like everyone; plan dates of the Work Programme too.
    "real-stock-status": {"levels": [], "about": "Aapki sites par abhi kitna maal hai, uski keemat, kitna kharida aur kitna aaya-gaya."},
    "work-programme": {"levels": [], "about": "Aapki site ke har kaam (stage) ki plan ki tarikhen, ab tak ka plan aur kaam, gap aur status."},
    # Client Site Insights (owner rule 2026-12-03): Company Insights' site-wise and party-wise popups, only from the client's sites.
    "company-insights.site-suppliers": {"levels": [], "own": True,
                                        "about": "Site-wise: aapki har site par kaam kar rahe suppliers / contractors ka bill, diya, aur baaki ya advance."},
    "company-insights.site-parties": {"levels": [], "own": True,
                                      "about": "Site-wise: aapki sites par har party (har type) ka hisaab, aur us ke andar site-wise."},
    "company-insights.suppliers": {"levels": [], "own": True,
                                   "about": "Party-wise: har supplier / contractor ka hisaab aapki sites par, kholne par site-wise."},
    "company-insights.parties": {"levels": [], "own": True,
                                 "about": "Party-wise: supplier ke alawa har party (type-wise) ka hisaab aapki sites par."},
}
INSIGHTS = {"company-insights.site-suppliers", "company-insights.site-parties", "company-insights.suppliers", "company-insights.parties"}
PARTY_REPORTS = {"total-party-dues", "total-party-dues.type", "total-party-dues.party", "dues-advance-book", "dues-advance-book.type",
                 "dues-advance-book.party", "ledger"}   # Phase 2: Individuals only from the client's sites, only client types
LIST_RIGHTS = {"sites": "masters.site.view", "site-cost-sites": "reports.site_cost.view", "parties": "masters.party.view",
               "party-types": "masters.party_type.view"}   # a filter's own list
WRITE = (".create", ".edit", ".delete", ".approve", ".manage", ".update", ".reject", ".reopen")
MONEY_VIEW = {"finance.bill.create"}   # the website's own sign of "sees subcontract money"; every client call is a GET, so it only reads
COMPANY_ONLY_TILES = {"p2_receivables", "bg_amount", "total_interest_accrued"}
CASH_GONE_TILES = {"Opening (wallets)", "Closing (wallets)"}


def top_of(rid):
    """The report a level belongs to (an "own" one stands by itself in the client's list)."""
    return rid if READY.get(rid, {}).get("own") else registry.REPORTS[rid].get("child_of") or rid


def fixed(rid, query):
    """Insights for a client: always with dates (the page's own period otherwise needs company-wide access) and never our own money's types."""
    if rid not in INSIGHTS:
        return query
    from current_status_comparisons import period_of
    start, end = period_of(query.get("date_from") or None, query.get("date_to") or None)
    out = {**query, "date_from": start, "date_to": end}
    if any(f["key"] == "types_out" for f in registry.REPORTS[rid]["filters"]):
        out["types_out"] = ",".join(sorted(OURS_ONLY))
    return out


def state(spec):
    """For the tick list: ready / company-wide / not ready yet."""
    if spec["id"] in READY:
        return "ready"
    return "company" if spec.get("wide") or spec.get("boss") else "not_ready"


def tickable():
    return [rid for rid in READY if rid in registry.REPORTS]


# Role-wise reports (owner rule 2026-12-03): the client's own website admin decides each role's reports; these are only a starting point.
ROLE_EXAMPLES = {
    "Director": "all",
    "Super Admin": "all",
    "Accountant": ["current-status", "site-cost", "cash-day-book", "subcontract.report", "total-party-dues", "dues-advance-book", "ledger",
                   "company-insights.suppliers", "company-insights.parties", "company-insights.site-parties", "universal-book"],
    "Project Manager": ["current-status", "site-cost", "real-stock-status", "work-programme", "subcontract.report", "subcontract.cards",
                        "company-insights.site-suppliers"],
}


BOOK_ID = "universal-book"   # not a report page: the client's monthly Universal Book (PDF); a role gets it only when its list names it


def catalog():
    """Every client-ready report for the client's website admin: id, name, group, what it shows, and the pages inside it."""
    groups = dict(registry.GROUPS)
    out = []
    for rid in tickable():
        spec = registry.REPORTS[rid]
        inside = [registry.REPORTS[x]["name"] for x in sorted(opened([rid]) - {rid}) if x in registry.REPORTS]
        out.append({"id": rid, "name": spec["name"], "group": groups.get(spec["group"], spec["group"]), "about": READY[rid].get("about") or spec.get("meaning") or "",
                    "inside": inside})
    out.append({"id": BOOK_ID, "name": "Universal Book (monthly PDF)", "group": "Monthly files",
                "about": "Har mahine pichhle mahine ki Universal Report book, sirf aapki sites ki (jab SitePe owner ise On rakhe).", "inside": []})
    return out


def opened(ticks):
    """Every report id a client may open: the ticked ones and their own levels."""
    out = set()
    for rid in ticks:
        if rid in READY:
            out.add(rid)
            out.update(READY[rid]["levels"])
    return out


def rights(ticks, downloads):
    """The read rights of the client's reader: the website page rights of the ticked reports, nothing else."""
    keys = set()
    for rid in opened(ticks):
        spec = registry.REPORTS[rid]
        keys.update(spec["rights"])
        keys.update(spec.get("also") or [])
        keys.update(LIST_RIGHTS[f["list"]] for f in spec["filters"] if f.get("list") in LIST_RIGHTS)
    for rid in ticks:
        keys.update(READY.get(rid, {}).get("reads") or [])
        if downloads and READY.get(rid, {}).get("file"):
            keys.update(READY[rid].get("extra") or [])
    return sorted(k for k in keys if not k.endswith(WRITE) or k in MONEY_VIEW)


def _status(section):
    keep = []
    for blk in section.get("blocks") or []:
        if not blk:
            continue
        if blk.get("type") == "tiles":
            if (blk.get("title") or "").startswith("FD / BG"):
                continue
            blk = {**blk, "items": [t for t in blk["items"] if t.get("key") not in COMPANY_ONLY_TILES]}
        if blk.get("type") == "table":
            blk = {**blk, "columns": [c for c in blk["columns"] if c["key"] not in COMPANY_ONLY_TILES]}
        keep.append(blk)
    pages = [{**e, "blocks": [x for x in e["blocks"] if not (x and x.get("type") == "tiles" and (x.get("title") or "").startswith("FD / BG"))]}
             for e in section.get("entities") or []]
    return {**section, "blocks": keep, **({"entities": pages} if section.get("entities") is not None else {})}


def _cash(section):
    keep = []
    for blk in section.get("blocks") or []:
        if not blk or (blk.get("type") == "note" and (blk.get("text") or "").startswith("Aapko sirf wahi")):
            continue
        if blk.get("type") == "table" and (blk.get("title") or "").startswith("Wallet-wise"):
            continue
        if blk.get("type") == "tiles":
            blk = {**blk, "items": [t for t in blk["items"] if t.get("label") not in CASH_GONE_TILES]}
        keep.append(blk)
    return {**section, "blocks": keep}


SHAPES = {"current-status": _status, "cash-day-book": _cash}


def shape(report_id, section):
    fn = SHAPES.get(report_id)
    return fn(section) if fn else section
