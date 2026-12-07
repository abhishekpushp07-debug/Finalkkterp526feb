"""Current Status: the company card, every site's card, all sites side by side, and the entries behind every tab.
Website: /company-report. Every figure is the website endpoint's own figure; only the two screen sums the website itself adds are added here."""
from datetime import date

from kharcha_live import advance_in_total
from . import kit
from .kit import F, b, cols, open_link

STATUS = "/api/dashboard/company-report/current_status_v1"
DRILL = "/api/simple-reports/company/partb-drilldown"
FDBG = "/api/fd-bg/card-blocks"
M = "money2"   # this screen writes money to the paisa
INFO = "Sirf jaankari: kisi total, Status ya profit me nahi judta"

# (label on the card, field in the answer, drill field, zero when empty, role, only on the company card)
TABS = [
    ("Bill Value", "total_bill_value", "bill_value", False, None, False),
    ("Advance to Supplier", "advance_to_supplier", "advance_to_supplier", True, None, False),
    ("Non-supplier payments", "non_supplier_cost", "non_supplier_cost", False, None, False),
    ("Other cost", "other_cost", "other_cost", False, None, False),
    ("PC", "pc_cost", "pc_cost", True, None, False),
    ("Total expense excl suppl", "total_cost", "total_cost", True, "sum", False),
    ("Site transfer kharcha", "transfer_kharcha", "transfer_kharcha", True, None, False),
    ("Total Expense", "total_expense", "total_expense", True, None, False),
    ("Site transfer income", "transfer_income", "transfer_income", True, None, False),
    ("Gross Received", "gross_received", "gross_received", False, None, False),
    ("Income from Source", "income_from_source", "income_from_source", False, None, False),
    ("Cheque Received", "cheque_received", "cheque_received", False, None, False),
    ("Retention Money", "retention_money", "retention_money", False, None, False),
    ("Retention Outstanding", "retention_outstanding", "retention_outstanding", False, None, False),
    ("Jama (wapas lena hai)", "jama_outstanding", "jama_outstanding", True, "info", False),   # Phase 2.1c: sirf jaankari
    ("P2 Receivables", "p2_receivables", "p2_receivables", False, None, True),
    ("BG Amount", "bg_amount", "bg_amount", False, None, True),
    ("Interest Accrued", "total_interest_accrued", "interest_accrued", False, "info", True),
    ("Supplier payment", "supplier_payment", "supplier_payment", True, "info", False),
]
COVERAGE = {"retention_outstanding": "retention_outstanding_coverage", "total_interest_accrued": "interest_accrued_coverage"}
FIELDS = [t[2] for t in TABS] + ["transfer_net"]
TONE = {"kharcha": "Kharcha", "income": "Income", "barabar": "Barabar"}


rupees = kit.rupees


def day(text):
    return date.fromisoformat(text[:10]).strftime("%d %b %Y") if text else "-"


def role_of(field, role):
    """Owner 2026-12-07: Advance to Supplier is information only, like Supplier payment."""
    return "info" if field == "advance_to_supplier" and not advance_in_total() else role


def card(row, company, span, site_id, can_pc):
    """The tabs of one card, in the screen's order. Tapping a tab opens the entries behind it."""
    out = []
    for label, field, drill, zero, role, only_company in TABS:
        role = role_of(field, role)
        if only_company and not company:
            continue
        value = (row.get("company_other_cost") or row.get("other_cost")) if company and field == "other_cost" else row.get(field)
        if zero:
            value = value or 0
        cover = row.get(COVERAGE.get(field) or "") or {}
        tile = b.tile(label, value, M, sub=(f"{rupees(cover.get('verified_amount'))} verified · {cover['missing_history_count']} sources with missing history"
                                             if cover.get("missing_history_count") else ""))
        lock = field == "pc_cost" and not can_pc   # the website's small lock: "Sirf total", the entries behind it need the PC right
        tile.update({"key": field, "role": role, "lock": lock,
                     "open": None if lock else open_link("current-status.entries", label, field=drill, site=site_id, date_from=span[0], date_to=span[1])})
        out.append(tile)
    return b.tiles(out)


def salary_bridge(row):
    if row.get("calculation_basis") != "earned_source_cost_v162" and row.get("salary_earned") is None:
        return []
    facts = b.tiles([b.tile("Salary earned (sirf baaki)", row.get("salary_earned") or 0, M), b.tile("Salary paid", row.get("salary_paid") or 0, M),
                     b.tile("Salary TDS jama (kharcha − paid)", row.get("salary_basis_difference") or 0, M),
                     b.tile("Status · cash-salary comparison", row.get("cash_salary_status_value") or 0, M)], "Current Status · salary kharcha = paid + TDS jama")
    unresolved = (row.get("salary_coverage") or {}).get("unresolved_source_count")
    return [facts, b.note(f"Included legacy cash-basis payroll: {rupees(row['salary_legacy_cash'])}") if row.get("salary_legacy_cash") else None,
            b.note(f"Payroll source coverage incomplete · {unresolved} unresolved record(s)") if unresolved else None]


def fdbg_tiles(info, site_id=None):
    block = info and (info["sites"].get(site_id) if site_id else info["company"])
    if not block or block["fd"]["count"] + block["bg"]["count"] == 0:
        return None
    fd, pair = block["fd"], lambda v: f"FD {v['fd']} · BG {v['bg']}"
    held = "Roki / khuli: is login ko nahi dikhti" if fd["held"] is None else f"Roki {rupees(fd['held'])} · Khuli {rupees(fd['free'])}"
    record = f"{fd['record_only']} sirf record: rakam jod me nahi" if fd["record_only"] else ""
    items = [b.tile("Chalu FD", f"{fd['count']} · {rupees(fd['amount'])}", "text", sub=" · ".join(x for x in (held, record) if x)),
             b.tile("Chalu BG", f"{block['bg']['count']} · {rupees(block['bg']['amount'])}", "text"),
             b.tile("To be broken", pair(block["to_be_broken"]), "text"),
             b.tile(f"Agle {info['soon_days']} din me poori / khatm", pair(block["soon"]), "text")]
    if block["overdue"]["fd"] + block["overdue"]["bg"]:
        items.append(b.tile("Tareekh nikal chuki", pair(block["overdue"]), "text"))
    out = b.tiles(items, f"FD / BG · Sirf jaankari · Aaj ki sthiti · {day(info['as_of'])}")
    out.update({"role": "info", "note": INFO, "open": open_link("current-status.fdbg", "FD / BG", site=site_id)})
    return out


def transfers(row):
    pairs = row.get("transfer_pairs") or []
    if not pairs:
        return None
    return b.table("Site transfer · har site ke saath", cols(("site", "Site"), ("received", "Aaya", M), ("sent", "Bheja", M), ("counted", "Counted as"), ("net", "Net", M)),
                   [{"site": p["site"], "received": p["received"], "sent": p["sent"], "counted": TONE.get(p["counted_as"], "Barabar"), "net": p["net"]} for p in pairs])


async def status(ask):
    sites, start, end = ask["sites"], ask["date_from"], ask["date_to"]
    await ask.say("sites", "All Sites")
    data = await ask.reader.get(STATUS, {"site_id": ",".join(sites) if sites else "all", "from_date": start, "to_date": end})
    span = (data["filters"]["from_date"], data["filters"]["to_date"])
    ask.period = kit.period_words(*span)
    user = ask.user
    can_pc = bool(user.get("is_owner") or user.get("is_super_admin") or "finance.pc.view" in user.get("permission_keys", []))
    can_fdbg = bool(user.get("is_owner") or user.get("is_super_admin") or "finance.fd_bg.view" in user.get("permission_keys", []))
    info = await ask.reader.maybe(FDBG, {"site_id": ",".join(sites)}) if can_fdbg else None
    g, rows = data["company_totals"], data["site_table"]
    head = b.tiles([
        # The website adds these two on the screen: Recognised Income = recognised govt revenue + income from other source.
        b.tile("Recognised Income", round((g.get("effective_revenue") or 0) + (g.get("income_from_source") or 0), 2), M, "green"),
        b.tile("Total Expense", g.get("total_expense") or 0, M, "rose", "Bills + payments + other + transfer kharcha (supplier advance sirf jaankari)"),
        b.tile("Current Status", g.get("status_value") or 0, M, "navy", "Recognised income + transfer income − expense"),
        b.tile("Active Sites", len(rows), "count", "blue")])   # the website counts the site cards on screen here
    grand = [b.heading(f"Grand Total · {len(rows)} sites"), b.headline("Net Status", g.get("status_value") or 0, M), card(g, True, span, None, can_pc),
             fdbg_tiles(info), *salary_bridge(g)]
    segments = g.get("status_segments")
    inactive = [b.tiles([b.tile("Active sites status", segments["active"]["status_value"], M, "teal"),
                         b.tile("+ Inactive sites status", segments["inactive"]["status_value"], M, "slate"),
                         b.tile("= Company status", g.get("status_value"), M, "green")],
                        "Inactive sites · closed for new photos · every rupee still counted")] if segments and any(r.get("site_status") == "inactive" for r in rows) else []
    with_salary = g.get("calculation_basis") == "earned_source_cost_v162" or g.get("salary_earned") is not None
    lines = [("status_value", "Status", False), *[(field, label + (" (sirf jaankari)" if role_of(field, role) == "info" else ""), only) for label, field, _, _, role, only in TABS],
             *([("salary_earned", "Salary earned (sirf baaki)", False), ("salary_paid", "Salary paid", False), ("salary_basis_difference", "Salary TDS jama (kharcha − paid)", False),
                ("cash_salary_status_value", "Status · cash-salary comparison", False)] if with_salary else [])]

    def side_row(no, name, row, company):
        pick = lambda field: (row.get("company_other_cost") or row.get("other_cost")) if company and field == "other_cost" else row.get(field)
        return {"no": no, "card": name, **{field: (pick(field) if company or not only else None) for field, _, only in lines}}

    side = b.table("All cards side by side", cols(("no", "#"), ("card", "Card"), *[(field, label, M) for field, label, _ in lines]),
                   [side_row("", f"Grand Total · {len(rows)} sites", g, True),
                    *[{**side_row(i + 1, r["site_name"] + (" (Office)" if r.get("is_office") else "") + (" (Inactive)" if r.get("site_status") == "inactive" else ""), r, False),
                       "_open": open_link("current-status", r["site_name"], sites=r["site_id"], date_from=span[0], date_to=span[1])} for i, r in enumerate(rows)]],
                   note="Same lines as the website's Excel: the Grand Total card first, then every site card. Transfers between the shown sites cancel on the Grand Total card.")
    formula = [b.heading("Status Formula"),
               b.facts([("Status", "Status = Recognised Govt Revenue + Other Income + Site transfer income − Total Expense"),
                        ("Total Expense", "Bill Value + Total expense excl suppl + Site transfer kharcha · Advance to Supplier sirf jaankari")]),
               b.note("Site transfer har site ke saath alag ginta hai: zyada aaya = kharcha, zyada bheja = Site transfer income (Income from Source nahi). "
                      "Company card par dikhayi gayi sites ke beech ka transfer cancel hota hai.")]
    pages = []
    for index, r in enumerate(rows):
        tag = " · ".join(x for x in ("Inactive" if r.get("site_status") == "inactive" else "", "Office" if r.get("is_office") else "") if x)
        pages.append(b.entity(r["site_id"], r["site_name"], f"Site {index + 1} of {len(rows)}",
                              [b.headline("Status", r.get("status_value") if r.get("status_value") is not None else 0, M), *salary_bridge(r),
                               card(r, False, span, r["site_id"], can_pc), transfers(r), fdbg_tiles(info, r["site_id"])], tag))
    return b.section("current-status", "Current Status", f"{span[0]} → {span[1]}", [head, *grand, *inactive, side, *formula], pages, "Site")


async def entries(ask):
    """The entries behind one tab of a card (the website's own drill-down)."""
    field, site = ask["field"], ask["site"]
    data = await ask.reader.get(DRILL, {"field": field, "site_id": site, "date_from": ask["date_from"], "date_to": ask["date_to"]})
    if data.get("error"):
        raise kit.HTTPException(400, f"This report could not be read: {data['error']}")
    meta = data.get("meta") or {}
    span = meta.get("period") or {}
    if span.get("from") and span.get("to"):
        ask.period = kit.period_words(span["from"], span["to"])
    if site:
        await ask.say("site")
    money = {"amount", "gross", "net", "tds", "gst", "retention", "sent", "received", "total_value", "total_paid", "total_amount", "interest", "paid", "bill",
             "commission", "net_receivable", "pending", "received_total", "given", "returned"}
    # The website hides raw ids in this table; so does the pipeline.
    keys = [c for c in (meta.get("columns") or []) if not (c == "id" or c.endswith("_id"))]
    rows, page = ask.page([{k: r.get(k) for k in keys} for r in data.get("rows") or []])
    first = meta.get("total_column") or next((k for k in keys if k in money), None)
    total = {keys[0]: "GRAND TOTAL", first: meta["total"]} if keys and first and meta.get("total") is not None else None
    table = b.table(f"{data.get('count') or 0} entries", [b.col(k, k.replace("_", " "), M if k in money else "text") for k in keys], rows, total)
    table["page"] = page
    side = [b.tile(x["label"], x["amount"], M) for x in meta.get("side_lines") or []]   # Jama: Retention / FD alag, jod mein nahi
    return b.section("current-status.entries", meta.get("label") or field, meta.get("formula") or "",
                     [b.note(INFO) if meta.get("info_only") else None,
                      b.headline("Total", meta["total"], M, f"{data.get('count') or 0} entries") if meta.get("total") is not None else None, table,
                      b.tiles(side, "Saath mein, alag (is jod mein nahi)") if side else None])


async def fdbg(ask):
    """The running FD / BG behind a card's information block, as they stand today."""
    site = ask["site"]
    info = await ask.reader.get(FDBG, {"site_id": site})
    ask.period = kit.as_of_words(info["as_of"], f"Aaj ki sthiti · {day(info['as_of'])}")
    if site:
        await ask.say("site")
    block = info["sites"].get(site) if site else info["company"]
    if not block:
        return b.section("current-status.fdbg", "FD / BG", INFO, [b.note("Koi chalu FD / BG nahi")])
    days = lambda h: "-" if h.get("days") is None else f"{-h['days']} din pehle nikli" if h["days"] < 0 else "Aaj" if h["days"] == 0 else f"{h['days']} din"

    def haal(h):
        if not h:
            return "-"
        if h["state"] == "closed":
            return f"Band: {h.get('word')}" + (f" · {day(h['date'])}" if h.get("date") else "")
        if h["state"] == "overdue":
            return f"Tareekh nikal gayi · {-h['days']} din"
        left = "" if h.get("days") is None else " · aaj aakhri din" if h["days"] == 0 else f" · {h['days']} din baaki"
        if h["state"] == "to_be_broken":
            return "To be broken" + (f" · {day(h['date'])}" if h.get("date") else left)
        return f"Ongoing{left}"

    fds = [f for f in info["fds"] if not site or f["site_id"] == site]
    bgs = [g for g in info["bgs"] if not site or g["site_id"] == site]
    fd_rows = [{"no": f["fd_number"], "site": f["site_name"], "bank": f.get("bank_name") or "-",
                "amount": f["principal_amount"] if f.get("funding_basis") == "record_only" else f.get("principal_remaining", f["principal_amount"]),
                "note": "Sirf record" if f.get("funding_basis") == "record_only" else "", "held": f["haal"].get("held"), "free": f["haal"].get("free"),
                "start": f.get("start_date"), "end": f.get("maturity_date"), "left": days(f["haal"]), "haal": haal(f["haal"]),
                "linked": ", ".join(f.get("active_bg_numbers") or []) or "Koi BG nahi"} for f in fds]
    bg_rows = [{"no": g["bg_number"], "site": g["site_name"], "bank": g.get("bank_name") or "-", "amount": g["bg_amount"], "start": g.get("issue_date"),
                "end": g.get("expiry_date"), "left": days(g["haal"]), "haal": haal(g["haal"]),
                "linked": (g.get("linked_fd_number") or "FD") if g.get("linked_fd_id") else "FD nahi: seedhi"} for g in bgs]
    return b.section("current-status.fdbg", "FD / BG", f"{INFO} · Aaj ki sthiti · {day(info['as_of'])}", [
        {k: v for k, v in fdbg_tiles(info, site).items() if k != "open"} if fdbg_tiles(info, site) else None,
        b.table(f"Chalu FD · {block['fd']['count']}", cols(("no", "FD No"), ("site", "Site"), ("bank", "Bank"), ("amount", "Rakam", M), ("note", "Note"), ("held", "Roki", M),
                                                         ("free", "Khuli", M), ("start", "Shuru", "date"), ("end", "Maturity", "date"), ("left", "Din baaki"),
                                                         ("haal", "Haal"), ("linked", "Judi BG")), fd_rows,
                {"no": "Jod", "amount": block["fd"]["amount"], "held": block["fd"]["held"], "free": block["fd"]["free"]},
                f"{block['fd']['record_only']} FD sirf record hai: ginti me hai, rakam ke jod me nahi." if block["fd"]["record_only"] else ""),
        b.table(f"Chalu BG · {block['bg']['count']}", cols(("no", "BG No"), ("site", "Site"), ("bank", "Bank"), ("amount", "Rakam", M), ("start", "Shuru", "date"),
                                                         ("end", "Expiry", "date"), ("left", "Din baaki"), ("haal", "Haal"), ("linked", "Judi FD")), bg_rows,
                {"no": "Jod", "amount": block["bg"]["amount"]}),
        b.note("Yahan sirf chalu FD / BG hain. Band ho chuki FD / BG aur unka poora hisaab FD aur BG ki apni screen par hai.")])


SITES = F("sites", "Site Filter", "multi", "sites", "Koi site na chuno = All Sites.")
DATES = [F("date_from", "From", "date", about="Khaali = is financial year ka 1 April."), F("date_to", "To", "date", about="Khaali = aaj.")]
SITE = F("site", "Site", "one", "sites", hidden=True)

REPORTS = [
    {"id": "current-status", "group": "current-status", "name": "Current Status", "website": "/company-report", "rights": ["reports.dashboard.view"],
     "read": status, "source": [STATUS, FDBG], "filters": [SITES, *DATES], "levels": ["Company", "Site", "Tab (entries)", "Entry"],
     "meaning": "Company aur har site ka poora haal ek card me: kitna bill, kitna kharcha, kitna aaya, aur ant me Status (income − expense).",
     "intent": "Roz subah ek nazar me dekhna ki company aur har site fayde me hai ya ghaate me, aur paisa kis tab me ja raha hai.",
     "understand": "Status = Recognised Govt Revenue + Other Income + Site transfer income − Total Expense. Total Expense = Bill Value + "
                   "Total expense excl suppl + Site transfer kharcha. 'Supplier payment', 'Advance to Supplier' aur 'FD / BG' sirf jaankari hain, kisi jod me nahi. Har site card ka jod "
                   "Company card se milta hai, sirf site transfer ko chhod kar (dikhayi gayi sites ke beech ka transfer company card par cancel hota hai). "
                   "'Recognised Income' = Recognised Govt Revenue + Income from Source (yeh jod website ki screen khud lagati hai; pipeline wahi jod deta hai).",
     "errors": "Website ka address 200 na de to saaf line aati hai. 'Report check' me: company card ka Status = Active + Inactive segment; "
               "har site ke Bill Value / Gross Received ka jod = company card."},
    {"id": "current-status.entries", "group": "current-status", "name": "Current Status · entries behind a tab", "website": "/company-report (tab par click)",
     "rights": ["reports.dashboard.view"], "read": entries, "source": [DRILL], "child_of": "current-status",
     "filters": [F("field", "Tab", "choice", choices=[{"id": f, "name": f.replace("_", " ")} for f in FIELDS], default="bill_value", hidden=True), SITE,
                 *[{**d, "hidden": True} for d in DATES], *kit.PAGING],
     "levels": ["Entry"],
     "meaning": "Card ke kisi ek tab (jaise Bill Value, Other cost) ke peeche ki har entry, uske formula aur total ke saath.",
     "intent": "Number par shak ho to turant dekhna ki woh kin entries se bana hai.",
     "understand": "Upar likha Total hi us tab ka number hai. Table ke rows us Total ko banate hain. 'Sirf jaankari' wale tab kisi jod me nahi jaate.",
     "errors": "Galat tab ka naam aaye to saaf error. 'Report check' me: Total = card ka wahi tab."},
    {"id": "current-status.fdbg", "group": "current-status", "name": "Current Status · FD / BG (sirf jaankari)", "website": "/company-report (FD / BG block par click)",
     "rights": ["finance.fd_bg.view"], "read": fdbg, "source": [FDBG], "child_of": "current-status", "filters": [SITE], "levels": ["FD / BG"],
     "meaning": "Card par dikhne wali chalu FD aur BG ki list, aaj ki sthiti me: rakam, roki / khuli, maturity / expiry, din baaki.",
     "intent": "Dekhna ki kaun si FD / BG jaldi poori ya khatm ho rahi hai.",
     "understand": "Yeh sirf jaankari hai: kisi total, Status ya profit me nahi judti. 'Jod' line card ke block ke number se milti hai.",
     "errors": "FD & BG dekhne ka haq na ho to yeh block app me dikhta hi nahi (website jaisa)."},
]


def _tiles(section, index=0):
    return {t["label"]: t["value"] for t in section["blocks"][index]["items"]}


async def check(run, reader):
    """Pipeline = website, and the levels add up the way the website itself says they do."""
    section = await run("current-status", {})
    site = await reader.get(STATUS, {"site_id": "all"})
    g, head, c = site["company_totals"], _tiles(section), kit.checked
    out = [c("Current Status: pipeline = website", head["Current Status"], g.get("status_value") or 0),
           c("Total Expense: pipeline = website", head["Total Expense"], g.get("total_expense") or 0),
           c("Recognised Income: pipeline = website (recognised govt revenue + income from source)", head["Recognised Income"],
             round((g.get("effective_revenue") or 0) + (g.get("income_from_source") or 0), 2)),
           c("Site cards on the pipeline = site cards on the website", len(section["entities"]), len(site["site_table"]))]
    segments = g.get("status_segments")
    if segments:
        out.append(c("Active sites status + Inactive sites status = Company status", round(segments["active"]["status_value"] + segments["inactive"]["status_value"], 2),
                     g.get("status_value")))
    for field, label in (("total_bill_value", "Bill Value"), ("gross_received", "Gross Received"), ("cheque_received", "Cheque Received")):
        out.append(c(f"{label}: every site card added = company card", round(sum(r.get(field) or 0 for r in site["site_table"]), 2), g.get(field) or 0))
    drill = await run("current-status.entries", {"field": "bill_value"})
    total = next((x["value"] for x in drill["blocks"] if x["type"] == "headline"), None)
    out.append(c("Bill Value: entries behind the tab = the tab", total, g.get("total_bill_value") or 0))
    return out


CHECKS = {"current-status": check}
