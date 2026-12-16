"""Company Insights: every KPI card and the popup behind every card. Website: Home → Company Insights.
Every figure is the website endpoint's own figure. Where the website's popup adds the rows it shows (a picked supplier / site / search),
the same rows are added here in the same order; nothing else is calculated."""
from . import kit
from .kit import F, b, cols, open_link

ANALYSIS = "/api/simple-reports/company/detailed-analysis"
DRILL = "/api/simple-reports/kpi-drilldown"
M = "money2"
TABS = [("Financials", ["Revenue", "Current Reports", "Payments", "Cost"]), ("Status", ["Profit", "Dues", "Salary", "Analysis"]),
        ("Ad-Hoc", ["Finance", "Income", "Materials", "Loans"]), ("Cumulative", ["Cumulative"])]
MERGED = ("Suppliers", "Parties", "Expense", "Bills")   # the page shows these four groups together as "Current Reports", in this order
DEDICATED = ["revenue_gross", "revenue_retention", "revenue_net", "revenue_gst", "revenue_tds", "revenue_other_ded", "cost_dk", "cost_wallet", "cost_salary",
             "cost_p2", "cost_other", "cost_total_expense", "profit_gross", "profit_gross_pct", "profit_net", "profit_net_pct", "payment_by_type", "payment_all",
             "dues_by_type", "finance_fd", "finance_bg", "finance_interest", "analysis_bill_pct", "income_total", "income_by_source", "material_rates", "salary_all"]
OWN = {"supplier_aggregate": "company-insights.suppliers", "party_individual_aggregate": "company-insights.parties",
       "concurrent_suppliers": "company-insights.site-suppliers", "concurrent_parties": "company-insights.site-parties"}
BILL = {"bills": "Bills", "challans": "Bina-bill challan", "opening": "Opening due", "salary": "Salary earned", "loan": "Loan principal", "interest": "Interest", "other": "Other"}
PAY = {"cash": "Cash/Bank paid", "tds": "Individual TDS (your entry)", "advance": "Advance (net)", "recovery": "Salary recovery", "opening_advance": "Opening advance",
       "other": "Other"}
# (number on the popup, field, label, what is counted, shown only when it carries an amount)
HEADS = [
    ("2", "bills", "Bills (Excl. Transfer)", "Site-to-site transfer bills excluded · all active sites", False),
    ("2a", "supplier_advance_in_total", "Advance to Supplier (Not Yet Adjusted)", "Supplier ko bill aur challan se zyada diya paisa · bill aane par yeh advance hat jata hai", True),
    ("2b", "transfer_kharcha", "Site Transfer Kharcha",
     "Chuni hui sites ke bahar ki site se aaya maal (net) · do chuni hui sites ke beech ka transfer barabar ho jata hai", True),
    ("3", "payments_non_supplier", "Non-supplier payments", "Supplier ke alawa individuals ko payment (bank, cash, wallet) · supplier ka payment kharcha nahi", False),
    ("3a", "advance", "Staff Advances (Not Yet Adjusted)", "Staff advance given in the period, not yet adjusted against salary", True),
    ("3b", "pc", "PC", "PC entries of the sites (sirf total) · rejected entries excluded", True),
    ("4", "p2_commission", "P2 Commission", "P2 deals ka commission · cancel hui deal ka minus bhi isi me", False),
    ("5", "interest", "Interest Accrued", "Har loan par is period me din-ba-din bana interest · chalu aur band dono loan", False),
    ("6", "daily_kharch", "Daily Kharch", "Daily expense entries · non-salary · all active sites", False),
    ("7", "wallet", "Wallet Kharch (Category)", "Wallet ka category kharch · wallet se party ko diya paisa payment hai, yahan nahi", False),
    ("8", "salary", "Salary Expense", "Is period me bani (earned) salary · salary ka payment yahan dobara nahi ginta", False),
    ("8a", "bg_charges", "BG Charges", "Bank guarantee charges in the period", True),
    ("8b", "fd_loss", "FD Principal Loss", "Principal lost on FD closure in the period", True),
    ("9", "govt_expense", "Govt Expense (TDS+GST+Other)", "", False),
]
r = kit.rupees


def expense_heads():
    """The popup rows; the salary / staff advance / interest words follow the kharcha rule in force (Pockets 4 and 5)."""
    from expense_interest_rows import interest_paid_rule
    from profit_rules import staff_paid_rule
    words = {}
    if staff_paid_rule():
        words["advance"] = ("Staff Advance (Diya − Wapsi)", "Staff ko diya advance usi din kharcha · wapas aaya usi din minus · salary se kata hissa salary me pehle se kam")
        words["salary"] = ("Salary Kharcha (Paid + TDS Jama)", "Is period me di gayi salary + Salary TDS jo Govt ko jama hua · bani (earned) salary sirf baaki hai, kharcha nahi")
    if interest_paid_rule():
        words["interest"] = ("Interest Paid (Byaaj Diya)", "Loan payment ka byaaj hissa · reversal / lender refund minus · mool kabhi kharcha nahi")
    return [(no, key, *words.get(key, (label, sub)), optional) for no, key, label, sub, optional in HEADS]


def remark(value):
    whole = kit.js_round(value or 0)
    return "DUE" if whole < 0 else "ADVANCE" if whole > 0 else "SETTLED"


def add(rows):
    """The popup's own sum of the positions it shows (sumPositions on the website), in the same order."""
    total = {"bill_total": 0, "pay_total": 0, "before_balance": 0, "bill_parts": {}, "pay_parts": {}}
    for p in rows:
        for key in ("bill_total", "pay_total", "before_balance"):
            total[key] += p.get(key) or 0
        for side in ("bill_parts", "pay_parts"):
            for key, value in (p.get(side) or {}).items():
                total[side][key] = (total[side].get(key) or 0) + value
    total["status"] = total["pay_total"] - total["bill_total"]
    total["balance"] = total["before_balance"] + total["status"]
    return {**total, "remarks": remark(total["status"]), "balance_remarks": remark(total["balance"])}


async def analysis(ask):
    """The page's own answer. Both dates or none: none = the period the page always opens with (decided by the server)."""
    start, end = ask["date_from"], ask["date_to"]
    if bool(start) != bool(end):
        raise kit.HTTPException(400, "From / To: choose both dates, or leave both empty.")
    data = await ask.reader.get(ANALYSIS, {"date_from": start, "date_to": end} if start else {})
    ask.period = kit.period_words(data["period"]["from"], data["period"]["to"])
    return data


def target(kpi, span):
    kind = kpi.get("drilldown_type")
    dates = {"date_from": span["from"], "date_to": span["to"]}
    if kind == "total_party_dues":
        return open_link("total-party-dues", kpi["label"])
    if kind in OWN:
        return open_link(OWN[kind], kpi["label"], **dates)
    if kind in ("loan_aggregate", "expense_aggregate"):
        return open_link("company-insights.loans" if kind == "loan_aggregate" else "company-insights.expenses", kpi["label"], no=kpi["no"], **dates)
    if kind in DEDICATED:
        return open_link("company-insights.drill", kpi["label"], type=kind, party_type=kpi.get("drilldown_party_type"), source_key=kpi.get("drilldown_source_key"), **dates)
    return open_link("company-insights.kpi", kpi["label"], no=kpi["no"], **dates)


async def page(ask):
    data = await analysis(ask)
    span, kpis = data["period"], data.get("kpis") or []
    groups = {}
    for kpi in kpis:
        groups.setdefault(kpi.get("group") or "Other", []).append(kpi)
    groups["Current Reports"] = [k for name in MERGED for k in groups.pop(name, [])]
    blocks = []
    for tab, names in TABS:
        count = sum(len(groups.get(name) or []) for name in names)
        blocks.append(b.heading(f"{tab} · {count}"))
        for name in names:
            if groups.get(name):
                tiles = []
                for kpi in groups[name]:
                    tile = b.tile(kpi["label"], kpi.get("value"), kit.kind_of(kpi.get("type")))
                    tile.update({"key": kpi["no"], "open": target(kpi, span)})
                    tiles.append(tile)
                blocks.append(b.tiles(tiles, name))
    return b.section("company-insights", "Company Insights", f"{len(kpis)} KPIs · {len(TABS)} Tabs · Live Data · {span['from']} to {span['to']}", blocks)


async def one_kpi(ask):
    """The card's own popup: what it is, its formula, where it comes from, and its site-wise breakdown."""
    data = await analysis(ask)
    kpi = next((k for k in data.get("kpis") or [] if str(k["no"]) == str(int(ask["no"] or 0))), None)
    if not kpi:
        raise kit.HTTPException(400, "This report could not be read: this card is not on the page for these dates.")
    d = kpi.get("details") or {}
    blocks = [b.headline(kpi["label"], kpi.get("value"), kit.kind_of(kpi.get("type")), f"#{kpi['no']} · {kpi.get('group') or ''}"),
              b.facts([("What is this?", d.get("note")), ("Formula", d.get("formula")), ("Data Source", d.get("data_source"))])]
    for extra in d.get("extra_sections") or []:
        rows = [{"label": (row.get("label") or "").removeprefix("= "), "value": row.get("value") if isinstance(row.get("value"), (int, float)) else None,
                 "text": "" if isinstance(row.get("value"), (int, float)) else str(row.get("value") if row.get("value") is not None else "")} for row in extra.get("rows") or []]
        blocks.append(b.table(extra.get("title") or "", cols(("label", ""), ("value", "Amount", M), ("text", "")), rows))
    sites = d.get("site_breakdown") or []
    if sites:
        total = sum(abs(s.get("value") or 0) for s in sites)   # the popup's own share bar: each site out of the sum of sizes
        blocks.append(b.table("Site-wise Breakdown", cols(("site", "Site"), ("value", "Value", kit.kind_of(kpi.get("type"))), ("share", "Share")),
                              [{"site": s.get("site"), "value": s.get("value") or 0,
                                "share": f"{abs(kit.js_round((s.get('value') or 0) / total * 100)) if total else 0}%"} for s in sites]))
    return b.section("company-insights.kpi", kpi["label"], f"KPI #{kpi['no']} · {data['period']['from']} → {data['period']['to']}", blocks)


async def span_of(ask):
    """A popup always opens with the page's period; when the dates did not come with the tap, the page's own period is read."""
    if ask["date_from"] and ask["date_to"]:
        return ask["date_from"], ask["date_to"]
    data = await ask.reader.get(ANALYSIS, {})
    return ask["date_from"] or data["period"]["from"], ask["date_to"] or data["period"]["to"]


async def drill(ask):
    """The popup behind a card (one address for 27 kinds of card): its totals, its groups, and the rows of one group."""
    start, end = await span_of(ask)
    sites = ask["sites"]
    data = await ask.reader.get(DRILL, {"type": ask["type"], "date_from": start, "date_to": end, "site_ids": ",".join(sites),
                                        "party_type": ask["party_type"], "source_key": ask["source_key"]})
    if data.get("error"):
        raise kit.HTTPException(400, f"This report could not be read: {data['error']}")
    ask.period = kit.as_of_words(data["as_of"]) if data.get("as_of") else kit.period_words(data["period"]["from"], data["period"]["to"])
    site_names = ask.offer("sites", data["filters"]["sites"])
    await ask.say("sites", "All Sites", site_names)
    config, columns = data.get("config") or {}, data.get("columns") or []
    kinds = {c["key"]: kit.kind_of(c.get("type")) for c in columns}
    labels = {c["key"]: c["label"] for c in columns}
    word = (ask.chosen.get("q") or "").lower()
    groups = [g for g in data.get("groups") or [] if not word or word in (g.get("label") or "").lower()
              or any(word in str(v).lower() for row in g.get("rows") or [] for v in row.values())]
    head = b.tiles([b.tile(t["label"], t["value"], kit.kind_of(t.get("type"))) for t in data.get("grand_totals") or []])
    unread = ", ".join(u["party_name"] for u in data.get("unread") or [])
    extra = [b.note(f"Not counted, ledger could not be read: {unread}") if unread else None]
    title = config.get("title") or ask["type"]
    if ask["group"]:
        group = next((g for g in data.get("groups") or [] if str(g.get("key")) == ask["group"]), None)
        if not group:
            raise kit.HTTPException(400, "This report could not be read: this line is not in the popup for these filters.")
        rows, pg = ask.rows(group.get("rows") or [])
        subtotal = group.get("subtotals") or {}
        table = b.table(f"{group.get('label')} · {b.many(len(group.get('rows') or []), 'row')}", [b.col(c["key"], c["label"], kinds[c["key"]]) for c in columns], rows,
                        {k: v for k, v in subtotal.items() if k in kinds} or None)
        table["page"] = pg
        facts = b.facts([(labels.get(k) or k.replace("_", " ").title(), kit.rupees(v) if kinds.get(k) == M and isinstance(v, (int, float)) else v)
                         for k, v in subtotal.items()] + [("Status", group.get("status_label"))], "Subtotal")
        return b.section("company-insights.drill", group.get("label") or title, title, [facts, table])
    keys = list(dict.fromkeys(k for g in groups for k in (g.get("subtotals") or {})))
    tagged = any(g.get("status_label") for g in groups)
    lines = [{"no": i + 1, "name": g.get("label"), **{k: (g.get("subtotals") or {}).get(k) for k in keys}, "status": g.get("status_label") or "",
              "rows": len(g.get("rows") or []),
              "_open": open_link("company-insights.drill", g.get("label") or "", type=ask["type"], party_type=ask["party_type"], source_key=ask["source_key"],
                                 date_from=start, date_to=end, sites=",".join(sites), group=str(g.get("key")))} for i, g in enumerate(groups)]
    lines, pg = ask.rows(lines)
    table = b.table(b.many(len(groups), "line"), cols(("no", "#", "count"), ("name", "Name"),
                                                      *[(k, labels.get(k) or k.replace("_", " ").title(), kinds.get(k) or ("count" if k == "count" else M)) for k in keys],
                                                      *([("status", "Status")] if tagged else []), ("rows", "Rows", "count")), lines)
    table["page"] = pg
    return b.section("company-insights.drill", title, f"{start} → {end}", [head, *extra, table])


def cells(pos):
    return {"bill": pos["bill_total"], "paid": pos["pay_total"], "status": pos["status"], "balance": pos["balance"],
            "earlier": pos.get("before_balance") or 0, "remark": pos.get("balance_remarks") or remark(pos["balance"])}


POS_COLS = [("bill", "Bill Value", M), ("paid", "Paid", M), ("status", "Period Status", M), ("balance", "Balance till end", M),
            ("earlier", "incl. earlier", M), ("remark", "Remark")]


def detail(pos, span):
    """One position opened: the bill side and the paid side of the party's ledger, and the final balance."""
    out = []
    for title, side, names, total in (("Bill side · what the party earned", "bill_parts", BILL, "bill_total"),
                                      ("Paid side · what the party received", "pay_parts", PAY, "pay_total")):
        rows = [{"part": names.get(k) or k, "amount": v} for k, v in (pos.get(side) or {}).items() if kit.js_round((v or 0) * 100) != 0]
        out.append(b.table(title, cols(("part", "Part"), ("amount", "Amount", M)), rows, {"part": "Total", "amount": pos[total]}))
    out.append(final(pos, span))
    return out


def final(pos, span):
    return b.facts([(f"This period ({span['from']} → {span['to']})", f"Paid {r(pos['pay_total'])} − Bill {r(pos['bill_total'])} = {r(pos['status'])} {remark(pos['status'])}"),
                    (f"Carried from before {span['from']}", r(pos.get("before_balance") or 0)),
                    (f"Final balance till {span['to']}", f"{r(pos['balance'])} {remark(pos['balance'])}")], "Final summary")


def incomplete(data):
    bad = data.get("incomplete_parties") or []
    return b.bullets([f"{len(bad)} party ledger(s) could not be built — not included in totals", *[f"{p['party_name']}: {p['reason']}" for p in bad]]) if bad else None


def has(text, word):
    return not word or word in str(text or "").lower()


def type_name(value):
    return str(value or "party").replace("_", " ")


def shape_positions(ask, key, title, tagline, grand, caption, name_col, lines, span, foot, opened, data):
    """lines = [(id, name, tag, position, rows[(name, position)])]. With `opened`, one line and its rows; otherwise the list."""
    if opened:
        line = next((x for x in lines if str(x[0]) == opened), None)
        if not line:
            raise kit.HTTPException(400, "This report could not be read: this line is not in the report for these filters.")
        pages = [b.entity(str(i), name, line[1], detail(pos, span), pos.get("balance_remarks") or remark(pos["balance"])) for i, (name, pos) in enumerate(line[4])]
        return b.section(key, line[1], f"{line[2] + ' · ' if line[2] else ''}{span['from']} → {span['to']}", detail(line[3], span), pages, name_col[1])
    rows = [{"no": i + 1, "name": name, "tag": tag or "", **cells(pos), "inside": len(inner),
             "_open": open_link(key, name, **ask.carry(), open=str(ident))} for i, (ident, name, tag, pos, inner) in enumerate(lines)]
    rows, pg = ask.rows(rows)
    table = b.table(b.many(len(lines), name_col[0].lower()), cols(("no", "#", "count"), ("name", name_col[0]), ("tag", "Type"), *POS_COLS, ("inside", name_col[1] + "s", "count")),
                    rows, {"name": caption, **cells(grand)}, foot)
    table["page"] = pg
    return b.section(key, title, tagline, [incomplete(data), b.heading("Grand Total"), b.tiles([b.tile(label, cells(grand)[k], kind) for k, label, kind in POS_COLS[:4]]),
                                           final(grand, span), table])


async def positions(ask, path, extra=None):
    start, end = await span_of(ask)
    data = await ask.reader.get(f"/api/simple-reports/company/{path}", {"date_from": start, "date_to": end, **(extra or {})})
    ask.period = kit.period_words(data["period"]["from"], data["period"]["to"])
    return data, (ask.chosen.get("q") or "").strip().lower()


def narrowed(rows, sites):
    """A party's site rows for the picked sites, and their sum (None when none of its sites is picked)."""
    kept = [x for x in rows if (x.get("site_id") or "unassigned") in sites] if sites else rows
    return kept, add(kept) if sites and kept else None


def site_choices(rows):
    return list({x.get("site_id"): {"id": x.get("site_id") or "unassigned", "name": x.get("site_name") or "Unassigned"} for x in rows}.values())


async def site_offer(ask, rows):
    """The report's own sites; a chosen site of the reader with nothing in the report stays chosen (it simply has no line)."""
    own = site_choices(rows)
    if extra := [v for v in ask["sites"] if v not in {o["id"] for o in own}]:
        own += [{"id": v, "name": names[v]} for names in [await ask.names("sites")] for v in extra if v in names]
    return ask.offer("sites", own)


async def suppliers(ask):
    """Concurrent Supplier Report: each supplier with its sites."""
    data, word = await positions(ask, "supplier-aggregate")
    everyone = data.get("suppliers") or []
    names = ask.offer("suppliers", [{"id": s["supplier_id"], "name": s["supplier_name"]} for s in everyone])
    sites = await site_offer(ask, [x for s in everyone for x in s.get("rows") or []])
    await ask.say("suppliers", "All Suppliers", names)
    await ask.say("sites", "All Sites", sites)
    lines = []
    for s in everyone:
        if has(s["supplier_name"], word) and (not ask["suppliers"] or s["supplier_id"] in ask["suppliers"]):
            rows, total = narrowed(s.get("rows") or [], ask["sites"])
            if rows:
                lines.append((s["supplier_id"], s["supplier_name"], type_name(s.get("party_type")) if s.get("party_type") else "", total or s["subtotal"],
                              [(x.get("site_name") or "Unassigned", x) for x in rows]))
    grand = add([x[3] for x in lines])
    out = shape_positions(ask, "company-insights.suppliers", "Concurrent Supplier Report",
                          f"{b.many(len(lines), 'supplier')} with entries · {data['period']['from']} → {data['period']['to']}", grand,
                          "All Selected Suppliers · All Selected Sites", ("Supplier", "Site"), lines, data["period"],
                          "Status = Paid − Bill · Balance till end = party ledger closing · Excludes internal transfers", ask["open"], data)
    parts = {} if ask["open"] else grand["bill_parts"]   # W-32: the card "Total Supplier Bills" = bills + bina-bill challan; opening due is only in this report
    out["blocks"][-1:-1] = [b.facts([(BILL.get(k, k), r(v)) for k, v in parts.items()] + [("Card 'Total Supplier Bills' (opening due ke bina)", r(
        (parts.get("bills") or 0) + (parts.get("challans") or 0)))], "Bill Value ka hissa")] if parts else []
    return out


async def parties(ask):
    """Concurrent Party (Except Suppliers): every non-supplier party, by party type."""
    data, word = await positions(ask, "party-individual-aggregate")
    kinds = [k for k in data.get("party_types") or [] if k["party_type"] != "supplier"]   # R-BUG-244: the website leaves out only the Supplier type
    kinds = [k for k in kinds if k["party_type"] not in ask["types_out"]]
    type_names = ask.offer("party_types", [{"id": k["party_type"], "name": type_name(k["party_type"])} for k in kinds])
    in_type = [k for k in kinds if not ask["party_types"] or k["party_type"] in ask["party_types"]]
    people = ask.offer("individuals", [{"id": i["party_id"], "name": i["party_name"]} for k in in_type for i in k["individuals"]])
    sites = await site_offer(ask, [x for k in kinds for i in k["individuals"] for x in i.get("rows") or []])
    await ask.say("party_types", "All Party Types", type_names)
    await ask.say("individuals", "All Individuals", people)
    await ask.say("sites", "All Sites", sites)
    lines, type_totals = [], []
    for k in in_type:
        kept = []
        for i in k["individuals"]:
            if has(i["party_name"], word) and (not ask["individuals"] or i["party_id"] in ask["individuals"]):
                rows, total = narrowed(i.get("rows") or [], ask["sites"])
                if rows:
                    name = i["party_name"] + (f" · Ledger error: {i['ledger_error']}" if i.get("ledger_error") else "")
                    kept.append((i["party_id"], name, type_name(k["party_type"]), total or i["subtotal"], [(x.get("site_name") or "Unassigned", x) for x in rows]))
        if kept:
            lines += kept
            type_totals.append((type_name(k["party_type"]), len(kept), add([x[3] for x in kept])))
    grand = add([t[2] for t in type_totals])
    out = shape_positions(ask, "company-insights.parties", "Concurrent Party (Except Suppliers)",
                          f"{b.many(len(type_totals), 'type')} · {data['period']['from']} → {data['period']['to']}", grand, "All Selected Types · All Individuals",
                          ("Individual", "Site"), lines, data["period"],
                          "Status = Paid − Bill · Lender: loan principal + interest vs repayments · Staff: salary earned vs salary paid + advance", ask["open"], data)
    if not ask["open"]:
        out["blocks"].insert(-1, b.table("Party types", cols(("type", "Party Type"), ("people", "Individuals", "count"), *POS_COLS),
                                         [{"type": name, "people": count, **cells(total)} for name, count, total in type_totals]))
    return out


async def site_suppliers(ask):
    """Concurrent Site Report: each site with the suppliers working on it."""
    data, word = await positions(ask, "concurrent-suppliers")
    everyone = data.get("suppliers") or []
    unassigned = any(not x.get("site_id") for s in everyone for x in s.get("site_breakdown") or [])
    all_sites = [*(data.get("all_sites") or []), *([{"id": None, "name": "Unassigned"}] if unassigned else [])]
    names = ask.offer("suppliers", [{"id": s["supplier_id"], "name": s["supplier_name"]} for s in everyone])
    sites = ask.offer("sites", [{"id": s["id"] or "unassigned", "name": s["name"]} for s in all_sites])
    await ask.say("suppliers", "All Suppliers", names)
    await ask.say("sites", "All Sites", sites)
    lines = []
    for site in all_sites:
        if (not ask["sites"] or (site["id"] or "unassigned") in ask["sites"]) and has(site["name"], word):
            rows = [(s["supplier_name"], x) for s in everyone if not ask["suppliers"] or s["supplier_id"] in ask["suppliers"]
                    for x in [y for y in s.get("site_breakdown") or [] if (y.get("site_id") or None) == site["id"]][:1]]
            if rows:
                tag = site.get("status") if site.get("status") and site.get("status") != "active" else ""
                lines.append((site["id"] or "unassigned", site["name"], tag, add([x[1] for x in rows]), rows))
    grand = add([x[3] for x in lines])
    return shape_positions(ask, "company-insights.site-suppliers", "Concurrent Site Report",
                           f"Site-wise · {b.many(len(lines), 'site')} · {data['period']['from']} → {data['period']['to']}", grand,
                           "All Selected Sites · All Selected Suppliers", ("Site", "Supplier"), lines, data["period"],
                           "Status = Paid − Bill · Balance till end = party ledger closing · Excludes transfer bills", ask["open"], data)


async def site_parties(ask):
    """Concurrent Party (site-wise): every party with its site-wise position; the site filter is applied by the server."""
    await ask.say("sites", "All Sites")
    data, word = await positions(ask, "concurrent-parties", {"site_ids": ",".join(ask["sites"]) or "all"})
    shown = [p for p in data.get("parties") or [] if has(p["party_name"], word) and (p.get("party_type") or "other") not in ask["types_out"]]
    lines = [(p["party_id"], p["party_name"] + (f" · Ledger error: {p['ledger_error']}" if p.get("ledger_error") else ""), type_name(p.get("party_type")), p,
              [(x.get("site_name") or "Unassigned", x) for x in p.get("site_breakdown") or []]) for p in shown]
    grand = add(shown) if word or ask["types_out"] else data["grand_total"]
    return shape_positions(ask, "company-insights.site-parties", "Concurrent Party",
                           f"Site-wise · {data['period']['from']} → {data['period']['to']} · {b.many(len(shown), 'party', 'parties')}", grand,
                           ("Matching “" + (ask.chosen.get("q") or "").strip() + "”" if word else "All") + " · " + (b.many(len(ask["sites"]), "site") if ask["sites"] else "All Sites"),
                           ("Name", "Site"), lines, data["period"], "Status = Paid − Bill · Balance till end = party ledger closing · Excludes transfer bills", ask["open"], data)


async def loans(ask):
    """Loan Aggregate: every active loan with its position today. The list is the one the tapped card carries."""
    data = await analysis(ask)
    kpi = next((k for k in data.get("kpis") or [] if str(k["no"]) == str(int(ask["no"] or 0))), None) if ask["no"] else \
        next((k for k in data.get("kpis") or [] if k.get("loan_summaries") is not None), None)
    everyone = (kpi or {}).get("loan_summaries") or []
    ask.period = kit.as_of_words(data["period"]["to"], "Position as on today")
    word = (ask.chosen.get("q") or "").strip().lower()
    shown = [x for x in everyone if not word or word in x["loan_name"].lower() or word in x["lender_name"].lower()]
    total = lambda key: sum(x.get(key) or 0 for x in everyone)
    share = lambda x: f"{kit.fixed(x['interest_paid_total'] / x['total_interest_accrued'] * 100)}%" if (x.get("total_interest_accrued") or 0) > 0 else "—"
    rows, pg = ask.rows([{"no": x.get("loan_no"), "loan": x["loan_name"], "lender": x["lender_name"], "lender_type": x.get("lender_type"), "start": x.get("start_date"),
                          "rate": f"{x.get('interest_rate')}% p.a.", "frequency": x.get("interest_frequency"), "principal": x.get("principal_amount"),
                          "disbursed": x.get("principal_disbursed"), "outstanding": x.get("principal_outstanding"), "accrued": x.get("total_interest_accrued"),
                          "due": x.get("interest_due_unpaid"), "paid": x.get("interest_paid_total"), "next": x.get("next_due_date") or "—",
                          "status": (x.get("status") or "").upper(), "flag": "INTEREST DUE" if (x.get("interest_due_unpaid") or 0) > 0 else "", "share": share(x)} for x in shown])
    table = b.table(b.many(len(shown), "loan"), cols(
        ("no", "Loan No."), ("loan", "Loan"), ("lender", "Lender"), ("lender_type", "Lender type"), ("start", "Start Date", "date"), ("rate", "Interest Rate"),
        ("frequency", "Frequency"), ("principal", "Principal", M), ("disbursed", "Disbursed", M), ("outstanding", "Outstanding", M), ("accrued", "Interest Accrued", M),
        ("due", "Interest Due", M), ("paid", "Interest Paid", M), ("next", "Next Due Date"), ("status", "Status"), ("flag", ""), ("share", "Interest paid vs accrued")),
        rows, None, "Active loans · Loan Module v2")
    table["page"] = pg
    return b.section("company-insights.loans", "Loan Aggregate Report", f"KPI #{(kpi or {}).get('no', '')} · {b.many(len(shown), 'active loan')}", [
        b.tiles([b.tile("Total Loans", len(everyone), "count"), b.tile("Total Principal", total("principal_amount"), M), b.tile("Outstanding", total("principal_outstanding"), M), b.tile("Interest Due", total("interest_due_unpaid"), M)]),
        b.note("Position as on today"), table if shown else b.note("No loans found")])


async def expenses(ask):
    """Aggregate All Expense: every expense head of the period, adding up to Total Expense."""
    data = await analysis(ask)
    kpi = next((k for k in data.get("kpis") or [] if k.get("drilldown_type") == "expense_aggregate"), None)
    eb = (kpi or {}).get("expense_breakdown")
    if not eb:
        raise kit.HTTPException(400, "This report could not be read: Is period ka data load nahi hua. Taarikh badal kar dobara dekhiye.")
    total = eb.get("total") or 0
    pct = lambda v: kit.fixed(v / total * 100) if total > 0 else "0.0"
    govt = f"Govt TDS: {r(eb.get('govt_expense_tds') or 0)} · GST: {r(eb.get('govt_expense_gst') or 0)} · Other: {r(eb.get('govt_expense_other') or 0)} · Retention excluded"
    heads = [(no, label, sub or govt, eb.get(key) or 0) for no, key, label, sub, optional in expense_heads() if not optional or eb.get(key)]
    added = sum(h[3] for h in heads)
    blocks = [b.headline("1. Total Expense (Sum of 2 to 9)", total, M, "Bills + Payments + P2 + Interest + Kharch + Wallet + Salary + Govt Expense"),
              b.table(b.many(len(heads), "expense head"), cols(("no", "No"), ("head", "Expense head"), ("what", "What is counted"), ("amount", "Amount", M), ("share", "% of total")),
                      [{"no": no, "head": label, "what": sub, "amount": value, "share": f"{pct(value)}%"} for no, label, sub, value in heads],
                      {"no": "1", "head": "TOTAL EXPENSE", "amount": total, "share": "100%"}),
              b.facts([("Sum(2→9)", r(added)), ("Reconciliation Check", "MATCHES TOTAL" if abs(added - total) < 1 else "MISMATCH")], "Reconciliation Check")]
    if "special_expense" in eb:
        blocks += [b.heading("Special Expense (Budget, alag se)"), b.note("Budget page par haath se dala kharcha. Total Expense mein nahi juda."),
                   b.table("", cols(("head", "Head"), ("amount", "Amount", M)), [{"head": h["name"], "amount": h["amount"]} for h in eb.get("special_heads") or []],
                           {"head": "Special Expense", "amount": eb["special_expense"]}),
                   b.headline("Total Expense + Special Expense", eb.get("total_with_special"), M, "Sirf dekhne ke liye")]
    if (eb.get("supplier_payments_excl") or 0) > 0:
        blocks.append(b.headline("Supplier Payments (Info Only)", eb["supplier_payments_excl"], M, "Excluded from Total — already counted in Bills"))
    return b.section("company-insights.expenses", "Aggregate All Expense", f"KPI #{kpi['no']} · {data['period']['from']} → {data['period']['to']}", blocks)


DATES = [F("date_from", "From", "date", about="Khaali = page ka apna period (server tay karta hai: is financial year ka 1 April se aaj)."),
         F("date_to", "To", "date", about="From ke saath hi bharein: dono ya koi nahi.")]
NO = F("no", "Card number", "number", hidden=True)
OPEN = F("open", "Opened line", "text", hidden=True)
Q = F("q", "Search", "text", about="Popup ka apna search box.")
PAGE = [f for f in kit.PAGING if f["key"] != "q"]
OUT = F("types_out", "Types left out", "multi", None, "Yeh party types report me nahi aate (client portal: lender / bank / government); total dikhayi gayi parties ka jod.",
        hidden=True)
SITES_OK = {"sites_ok": True}   # the website reads this one for the reader's own sites: a client's portal (always site-limited) may open it
GROUP = {"group": "company-insights", "rights": ["reports.simple_reports.view"], "wide": True}   # wide: the website refuses a site-limited person here
SAME = "Website ka address 200 na de to saaf line. 'Report check' me pipeline ka number = website ka number."
REPORTS = [
    {**GROUP, "source": [ANALYSIS], "id": "company-insights", "name": "Company Insights", "website": "Home → Company Insights (/dashboard → Insights)", "read": page, "filters": DATES,
     "levels": ["Company (cards)", "Card popup", "Group (site / party)", "Entry"],
     "meaning": "Company ke saare KPI card ek jagah, 3 tab me: Financials, Status, Ad-Hoc. Har card ek number hai; card par tap se uska popup khulta hai.",
     "intent": "Poori company ka revenue, kharcha, profit, dues, finance ek nazar me; aur kisi bhi number ke peeche jaana.",
     "understand": "Har card ka number us period ka hai jo upar likha hai (khaali = is financial year ka 1 April se aaj). 'Dues' aur 'Total Dues' wale card hamesha "
                   "shuru se aaj tak hain. Card ka formula us ke popup me likha hai. Bills + Suppliers + Parties + Expense wale card website par 'Current Reports' me saath dikhte hain.",
     "errors": "Site-limited user ko yeh report suchi me nahi aati (website bhi mana karti hai: 'Company detailed analysis needs company-wide access'). " + SAME},
    {**GROUP, "source": [ANALYSIS], "id": "company-insights.kpi", "name": "Company Insights · card detail", "website": "Company Insights → card par click (jis card ka alag popup nahi)",
     "read": one_kpi, "child_of": "company-insights", "filters": [NO, *[{**d, "hidden": True} for d in DATES]], "levels": ["Card", "Site"],
     "meaning": "Ek card ka matlab, formula, data source, formula ke tukde aur site-wise breakdown.",
     "intent": "Samajhna ki card ka number kaise bana aur kis site se kitna aaya.",
     "understand": "'Share' har site ka hissa hai (popup ki apni patti). Extra sections me '=' wali line us hisse ka jod hai.",
     "errors": "Card us period me na ho to saaf line."},
    {**GROUP, "source": [DRILL], "id": "company-insights.drill", "name": "Company Insights · card popup (27 cards)", "website": "Company Insights → card par click", "read": drill,
     "child_of": "company-insights",
     "filters": [F("type", "Card kind", "choice", choices=[{"id": t, "name": t.replace("_", " ")} for t in DEDICATED], default="revenue_gross", hidden=True),
                 F("party_type", "Party type of the card", "text", hidden=True), F("source_key", "Income source of the card", "text", hidden=True), *DATES,
                 F("sites", "Sites", "multi", None, "Popup ki apni site list (jawab ke 'choices' me aati hai)."), Q, F("group", "Opened line", "text", hidden=True), *PAGE],
     "levels": ["Popup totals", "Group (site / party / item)", "Entry"],
     "meaning": "Card ke peeche ka popup: upar total, phir groups (site / party / staff / item ke hisaab se), aur group kholne par us ki entries.",
     "intent": "Card ke number ko site, party aur entry tak todna.",
     "understand": "Upar ke tiles popup ke apne total hain (search se nahi badalte). Har group ka subtotal us ki line me hai. 27 tarah ke card isi ek pate se khulte hain: "
                   "Revenue (6), Cost (6), Profit (4), Payments (2), Dues by type, Salary, Finance (FD, BG, Interest), Analysis, Income (2), Material rates.",
     "errors": "Galat card kind par saaf error. Loan ka schedule bahut lamba ho to website khud 409 deti hai: wahi line aati hai. " + SAME},
    {**GROUP, "source": ["/api/simple-reports/company/supplier-aggregate"], "id": "company-insights.suppliers", "name": "Concurrent Supplier Report", "website": "Company Insights → 'Concurrent Supplier Report' / 'Total Supplier Bills' card",
     "read": suppliers, "child_of": "company-insights", **SITES_OK,
     "filters": [*DATES, F("suppliers", "Suppliers", "multi", None, "Report ke apne suppliers (jawab ke 'choices' me)."),
                 F("sites", "Sites", "multi", None, "Report ki apni sites (jawab ke 'choices' me)."), Q, OPEN, *PAGE],
     "levels": ["Company (grand total)", "Supplier", "Site"],
     "meaning": "Har supplier ka period ka hisaab: Bill Value, Paid, Period Status, aur ant tak ka Balance; supplier kholne par site-wise.",
     "intent": "Dekhna ki kis supplier ka kitna maal aaya, kitna diya, aur ant me kis par kitna baaki / advance hai.",
     "understand": "Period Status = Paid − Bill (sirf is period ka). Balance till end = pehle ka balance + Period Status = party ledger ka closing. "
                   "Grand Total dikhaye gaye suppliers ka jod hai (website ki screen khud jodti hai; pipeline wahi jod deta hai).",
     "errors": "Jis party ka ledger na ban sake uska naam 'not included in totals' line me. " + SAME},
    {**GROUP, "source": ["/api/simple-reports/company/party-individual-aggregate"], "id": "company-insights.parties", "name": "Concurrent Party (Except Suppliers)", "website": "Company Insights → 'Concurrent Party (Except Suppliers)' card",
     "read": parties, "child_of": "company-insights", **SITES_OK,
     "filters": [*DATES, F("party_types", "Party Types", "multi", None, "Report ke apne types (supplier ko chhod kar)."),
                 F("individuals", "Individuals", "multi", None, "Chune hue types ke Individuals."), F("sites", "Sites", "multi", None, "Report ki apni sites."), Q, OPEN, OUT, *PAGE],
     "levels": ["Company (grand total)", "Individual type", "Individual", "Site"],
     "meaning": "Supplier ke alawa har party (staff, lender, contractor ...) ka period ka hisaab, type ke hisaab se.",
     "intent": "Dekhna ki staff, lender, contractor me kis ka kitna bana, kitna diya gaya aur kitna baaki hai.",
     "understand": "Lender: loan principal + interest vs repayments. Staff: salary earned vs salary paid + advance. Type ka total us ke Individuals ka jod; "
                   "Grand Total types ka jod (website ki screen khud jodti hai).",
     "errors": "Ledger error wale Individual ke naam ke saath 'Ledger error' likha aata hai. " + SAME},
    {**GROUP, "source": ["/api/simple-reports/company/concurrent-suppliers"], "id": "company-insights.site-suppliers", "name": "Concurrent Site Report", "website": "Company Insights → 'Concurrent Site Report (Site-wise)' card",
     "read": site_suppliers, "child_of": "company-insights", **SITES_OK,
     "filters": [*DATES, F("suppliers", "Suppliers", "multi", None, "Report ke apne suppliers."), F("sites", "Sites", "multi", None, "Report ki apni sites."), Q, OPEN, *PAGE],
     "levels": ["Company (grand total)", "Site", "Supplier"],
     "meaning": "Har site par kaam kar rahe suppliers ka hisaab: site ka total aur us ke andar har supplier.",
     "intent": "Site ke hisaab se dekhna ki kis supplier par kitna baaki hai.",
     "understand": "Site ka total us site ke suppliers ka jod; Grand Total sites ka jod (website ki screen khud jodti hai). Transfer bill isme nahi.",
     "errors": SAME},
    {**GROUP, "source": ["/api/simple-reports/company/concurrent-parties"], "id": "company-insights.site-parties", "name": "Concurrent Party Report (Site-wise)", "website": "Company Insights → 'Concurrent Party Report (Site-wise)' card",
     "read": site_parties, "child_of": "company-insights", **SITES_OK,
     "filters": [*DATES, F("sites", "Sites", "multi", "sites", "Site filter server lagata hai."), Q, OPEN, OUT, *PAGE], "levels": ["Company (grand total)", "Individual", "Site"],
     "meaning": "Har party (har type) ka period ka hisaab, aur us ke andar site-wise.",
     "intent": "Ek hi list me saari parties: kis par kitna baaki, kis ke paas advance.",
     "understand": "Grand Total server ka apna number hai; search karne par dikhayi gayi parties ka jod (website jaisa).",
     "errors": SAME},
    {**GROUP, "source": [ANALYSIS], "id": "company-insights.loans", "name": "Loan Aggregate Report", "website": "Company Insights → 'Loan Aggregate Report' / 'Active Loans' card",
     "read": loans, "child_of": "company-insights", "filters": [NO, *[{**d, "hidden": True} for d in DATES], F("q", "Search loan or lender", "text"), *PAGE],
     "levels": ["Company (totals)", "Loan"],
     "meaning": "Har chalu loan ki aaj ki sthiti: principal, outstanding, interest bana / dena baaki / diya, agli due date.",
     "intent": "Dekhna ki kul kitna loan baaki hai aur kis loan ka interest dena hai.",
     "understand": "Yeh aaj ki sthiti hai, period ki nahi. Upar ke 3 tile popup ke apne jod hain. List wahi hai jo tap kiye gaye card ke saath aati hai.",
     "errors": SAME},
    {**GROUP, "source": [ANALYSIS], "id": "company-insights.expenses", "name": "Aggregate All Expense", "website": "Company Insights → 'Aggregate All Expense Report' card",
     "read": expenses, "child_of": "company-insights", "filters": [F("no", "Card number", "number", hidden=True), *DATES], "levels": ["Company (heads)"],
     "meaning": "Period ka har kharche ka head (Bills, payments, P2, interest, Daily Kharch, wallet, salary, Govt) jo jud kar Total Expense banta hai.",
     "intent": "Dekhna ki paisa kis head me kitna gaya, aur total ka milaan.",
     "understand": "1 = 2 se 9 ka jod. 'Reconciliation Check' me MATCHES TOTAL aana chahiye. Special Expense alag hai, total me nahi. Supplier Payments sirf jaankari.",
     "errors": "Period ka data na aaye to saaf line. " + SAME},
]


def tile_values(section):
    return {t["key"]: t["value"] for blk in section["blocks"] if blk["type"] == "tiles" for t in blk["items"]}


async def check(run, reader):
    c = kit.checked
    section = await run("company-insights", {})
    site = await reader.get(ANALYSIS, {})
    mine, span = tile_values(section), site["period"]
    dates = {"date_from": span["from"], "date_to": span["to"]}
    out = [c("Cards on the pipeline = cards on the website", len(mine), len(site["kpis"])),
           c("Every card: pipeline = website", sum(1 for k in site["kpis"] if mine.get(k["no"]) == k.get("value")), len(site["kpis"]))]
    by_kind = {}
    for k in site["kpis"]:
        by_kind.setdefault(k.get("drilldown_type"), k)
    for kind, label in (("revenue_gross", "Gross Govt Receipt"), ("payment_all", "Total Payments"), ("cost_p2", "P2 Commission")):
        if kind in by_kind:
            popup = await run("company-insights.drill", {"type": kind, **dates})
            out.append(c(f"{label}: popup total = card", popup["blocks"][0]["items"][0]["value"], by_kind[kind]["value"]))
    for report, path, key in (("company-insights.suppliers", "supplier-aggregate", "bill"), ("company-insights.site-parties", "concurrent-parties", "balance")):
        popup = await run(report, dates)
        web = await reader.get(f"/api/simple-reports/company/{path}", {**dates, **({"site_ids": "all"} if "parties" in path else {})})
        table = next(x for x in popup["blocks"] if x["type"] == "table")
        out.append(c(f"{popup['title']}: grand total = website", table["total"][key], web["grand_total"]["bill_total" if key == "bill" else "balance"]))
    if "expense_aggregate" in by_kind:
        popup = await run("company-insights.expenses", dates)
        out.append(c("Aggregate All Expense: total = card", popup["blocks"][0]["value"], by_kind["expense_aggregate"]["value"]))
        out.append(c("Aggregate All Expense: heads added = total", round(sum(x["amount"] for x in popup["blocks"][1]["rows"]), 2), popup["blocks"][0]["value"]))
    return out


# Real Insights Check (owner 2026-12-10): each of the 4 popups (also what a client gets) against the website's own figures, to the paisa,
# and the three website endpoints against each other (suppliers party-wise = site-wise; suppliers + others = every party).
FIG = (("bill", "bill_total", "Bill Value"), ("paid", "pay_total", "Paid"), ("status", "status", "Period Status"), ("balance", "balance", "Balance till end"))
ALL = {"limit": 500}


def money(rows, key):
    return round(sum((x.get(key) or 0) for x in rows), 2)


def span_now():
    from current_status_comparisons import period_of
    start, end = period_of(None, None)
    return {"date_from": start, "date_to": end}


def main_table(section):
    return [x for x in section["blocks"] if x and x["type"] == "table"][-1]


def opened_id(row):
    return (row.get("_open") or {}).get("params", {}).get("open")


def grand_lines(title, table, tiles, want):
    """Grand total (table and tiles) against the website's own position (want: bill_total, pay_total, status, balance)."""
    c, top = kit.checked, {t["label"]: t["value"] for blk in tiles for t in blk["items"]}
    out = [c(f"{title} · Grand {label}: pipeline = website", table["total"][key], round(want.get(src) or 0, 2)) for key, src, label in FIG]
    out += [c(f"{title} · Grand Total tile {label} = table total", top.get(label), table["total"][key]) for key, _, label in FIG]
    return out


async def full(run, rid, query):
    """The report with every line of its table (500 a page, the pipeline's most)."""
    section = await run(rid, {**query, **ALL})
    table = main_table(section)
    rows, page = list(table["rows"]), table.get("page") or {}
    while page.get("more"):
        nxt = main_table(await run(rid, {**query, **ALL, "offset": page["offset"] + page["limit"]}))
        rows, page = rows + nxt["rows"], nxt.get("page") or {}
    return section, table, rows


SHOW = 12   # Pocket 6: at most this many differing lines are named (party / site and amount)


def every_line(title, rows, want, names=None):
    """want: id -> website position; every line of the pipeline = the website's line (bill, paid, status, balance).
    Each differing line is named with both amounts (R-BUG-242); a line missing, twice, or not on the website is named too."""
    c, seen, wrong, same = kit.checked, {}, [], 0
    for r in rows:
        seen.setdefault(opened_id(r), []).append(r)
    for ident, w in want.items():
        got = seen.get(ident) or []
        name = (got[0].get("name") if got else None) or (names or {}).get(ident) or ident
        if len(got) != 1:
            wrong.append(c(f"{title} · {name} · lines on the pipeline", len(got), 1, "Website par 1 line; pipeline par itni"))
            continue
        bad = [c(f"{title} · {name} · {label}", got[0][key], round(w.get(src) or 0, 2), "Farak: pipeline (client) vs website")
               for key, src, label in FIG if not kit.near(got[0][key], round(w.get(src) or 0, 2))]
        same += not bad
        wrong += bad
    wrong += [c(f"{title} · {r.get('name')} · line not on the website", 1, 0, "Pipeline par hai, website par nahi") for ident, rs in seen.items() if ident not in want for r in rs]
    return [c(f"{title} · lines: pipeline = website (count)", len(rows), len(want)),
            c(f"{title} · every line: Bill, Paid, Status, Balance = website", same, len(want))] + wrong[:SHOW]


def tiles_of(section):
    return [x for x in section["blocks"] if x and x["type"] == "tiles"]


def position(rows):
    return {"bill_total": money(rows, "bill_total"), "pay_total": money(rows, "pay_total"), "status": money(rows, "status"), "balance": money(rows, "balance")}


async def check_suppliers(run, reader):
    dates = span_now()
    section, table, rows = await full(run, "company-insights.suppliers", dates)
    web = await reader.get("/api/simple-reports/company/supplier-aggregate", dates)
    other = await reader.get("/api/simple-reports/company/concurrent-suppliers", dates)
    shown, c = [s for s in web.get("suppliers") or [] if s.get("rows")], kit.checked
    out = grand_lines("Supplier-wise", table, tiles_of(section), position([s["subtotal"] for s in shown]))
    out.append(c("Supplier-wise · website grand total = its suppliers added", round(web["grand_total"]["bill_total"], 2), money([s["subtotal"] for s in shown], "bill_total")))
    out += every_line("Supplier-wise", rows, {str(s["supplier_id"]): s["subtotal"] for s in shown}, {str(s["supplier_id"]): s["supplier_name"] for s in shown})
    out += [c(f"Suppliers party-wise = site-wise (website) · {label}", round(web["grand_total"][src] or 0, 2), round(other["grand_total"][src] or 0, 2))
            for _, src, label in FIG if src in web["grand_total"] and src in other["grand_total"]]
    return out


def left_out():
    from client_portal.people import OURS_ONLY
    return sorted(OURS_ONLY)


async def check_parties(run, reader):
    dates, out_types = span_now(), left_out()
    section, table, rows = await full(run, "company-insights.parties", {**dates, "types_out": ",".join(out_types)})
    web = await reader.get("/api/simple-reports/company/party-individual-aggregate", dates)
    kinds = [k for k in web.get("party_types") or [] if k["party_type"] != "supplier" and k["party_type"] not in out_types]
    people, c = [i for k in kinds for i in k["individuals"] if i.get("rows")], kit.checked
    out = grand_lines("Party-wise (except suppliers)", table, tiles_of(section), position([i["subtotal"] for i in people]))
    out += every_line("Party-wise (except suppliers)", rows, {str(i["party_id"]): i["subtotal"] for i in people}, {str(i["party_id"]): i["party_name"] for i in people})
    types = next((x for x in section["blocks"] if x and x["type"] == "table" and x.get("title") == "Party types"), None)
    if types:
        want = {}
        for k in kinds:
            mine = [i["subtotal"] for i in k["individuals"] if i.get("rows")]
            if mine:
                want[type_name(k["party_type"])] = position(mine)
        got = {r["type"]: r for r in types["rows"]}
        bad = [c(f"Party types · {name} · {label}", (got.get(name) or {}).get(key), w[src], "Farak: type ka jod vs uske individuals (website)")
               for name, w in want.items() for key, src, label in FIG if not kit.near((got.get(name) or {}).get(key), w[src])]   # R-BUG-246: all four figures
        out.append(c("Party types · every type's Bill, Paid, Status, Balance = its individuals added (website)",
                     sum(1 for name, w in want.items() if all(kit.near((got.get(name) or {}).get(key), w[src]) for key, src, _ in FIG)), len(want)))
        out += bad[:SHOW]
    return out


async def check_site_suppliers(run, reader):
    dates = span_now()
    section, table, rows = await full(run, "company-insights.site-suppliers", dates)
    web = await reader.get("/api/simple-reports/company/concurrent-suppliers", dates)
    by_site = {}
    for s in web.get("suppliers") or []:
        seen = set()
        for row in s.get("site_breakdown") or []:
            site = row.get("site_id") or None
            if site not in seen:   # the website's popup takes a supplier's first line of a site
                seen.add(site)
                by_site.setdefault(site or "unassigned", []).append(row)
    want, c = {k: position(v) for k, v in by_site.items()}, kit.checked
    out = grand_lines("Site-wise suppliers", table, tiles_of(section), position([r for v in by_site.values() for r in v]))
    out.append(c("Site-wise suppliers · website grand total = its sites added", round(web["grand_total"]["bill_total"], 2),
                 money([r for v in by_site.values() for r in v], "bill_total")))
    out += every_line("Site-wise suppliers", rows, want)
    return out


async def check_site_parties(run, reader):
    dates, out_types = span_now(), left_out()
    section, table, rows = await full(run, "company-insights.site-parties", {**dates, "types_out": ",".join(out_types)})
    web = await reader.get("/api/simple-reports/company/concurrent-parties", {**dates, "site_ids": "all"})
    kept = [p for p in web.get("parties") or [] if (p.get("party_type") or "other") not in out_types]
    gone, c = [p for p in web.get("parties") or [] if (p.get("party_type") or "other") in out_types], kit.checked
    out = grand_lines("Site-wise parties", table, tiles_of(section), position(kept))
    out += [c(f"Site-wise parties · website grand {label} − left-out types = pipeline grand", round((web["grand_total"][src] or 0) - money(gone, src), 2), table["total"][key])
            for key, src, label in FIG]   # R-BUG-247: all four figures
    out += every_line("Site-wise parties", rows, {str(p["party_id"]): p for p in kept}, {str(p["party_id"]): p["party_name"] for p in kept})
    sup = await reader.get("/api/simple-reports/company/supplier-aggregate", dates)
    rest = await reader.get("/api/simple-reports/company/party-individual-aggregate", dates)
    for _, src, label in FIG:   # R-BUG-247: Paid and Status too
        out.append(c(f"Every party (website) = suppliers + other parties · {label}", round(web["grand_total"][src] or 0, 2),
                     round((sup["grand_total"][src] or 0) + (rest["grand_total"][src] or 0), 2)))
    return out


CHECKS = {"company-insights": check, "company-insights.suppliers": check_suppliers, "company-insights.parties": check_parties,
          "company-insights.site-suppliers": check_site_suppliers, "company-insights.site-parties": check_site_parties}
