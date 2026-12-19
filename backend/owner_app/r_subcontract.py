"""Subcontract (S9, owner 2026-12-03), read only: the Subcontract Report (/labour-register/subcontract-report) and the Subcontract cards of
Labour Register → Subcontract. Every figure is the website endpoint's own; who sees money is the website's own rule (the endpoint decides)."""
from . import kit
from .kit import F, b, cols, open_link

W = "money2"
BASE = "/api/labour-register/subcontracts"
STATUS = {"active": "Chalu", "closed": "Band"}
TYPE = {"labour_contractor": "Labour Contractor", "subcontractor": "Subcontractor"}
OVER = {"warn": "Chetavni", "block": "Rokna", "none": "Kuch nahi"}
EMPTY = "In filters me koi subcontract nahi mila."


def query(ask, party=None):
    return {"date_from": ask["date_from"], "date_to": ask["date_to"] or kit.today().isoformat(), "site_ids": ",".join(ask["sites"]),
            "party_ids": party or ",".join(ask["parties"]), "work_ids": ",".join(ask["works"]), "status": None if ask["status"] == "all" else ask["status"]}


async def load(ask, party=None):
    await ask.say("sites", "Sab sites")
    q = query(ask, party)
    data = await ask.reader.get(f"{BASE}/report", q)
    p, o = data["period"], data["options"]
    ask.period = kit.period_words(p["from"], p["to"]) if p["from"] else kit.as_of_words(p["to"])
    await ask.say("parties", "Sab subcontractors", ask.offer("parties", o["parties"]))
    await ask.say("works", "Sab works", ask.offer("works", [{"id": w["id"], "name": f"{w['site_name']} · {w['name']}"} for w in o["works"]]))
    await ask.say("status", "Sab")
    return data, q


def unbilled(thekas):
    return sum(t["unbilled"]["count"] for t in thekas)


def top(ask, s, thekas):
    r, span, to = kit.rupees, ask.period["text"], ask.period["to"]
    return [b.tiles([b.tile("Subcontract ki kimat", s["kimat"], W, "navy", f"{s['thekas']} subcontracts · {s['contractors']} subcontractor"),
                     b.tile("Bill (net)", s["bill_net"], W, "teal", f"Kaam + Fixed {r(s['billed_gross'])} · {span}"),
                     b.tile("Retention roka", s["retention_held"], W, "gold", f"{kit.day_text(to)} tak · abhi dena nahi"),
                     b.tile("Baaki (kimat − ab tak gross bill)", s["baaki"], W, "green", f"Bina-bill entries {r(s['unbilled'])} ({unbilled(thekas)})")]),
            b.tiles([b.tile("Katauti", s["katauti"], W, "slate", f"GST {r(s['gst'])}"),
                     b.tile("Subcontractor paid", s["ledger_paid"], W, "blue", f"{span} · ledger se"),
                     b.tile("Payable now", s["ledger_payable_now"], W, "rose", f"Advance {r(s['ledger_advance'])}"),
                     b.tile("Subcontractor balance", s["ledger_balance"], W, "purple", f"Sab bills {r(s['ledger_billed'])} · {kit.day_text(to)} tak")])]


async def report(ask):
    data, _ = await load(ask)
    s, contractors = data["summary"], data["contractors"]
    if not contractors:
        return b.section("subcontract.report", "Subcontract Report", EMPTY, [b.note(EMPTY)])
    carry = {k: v for k, v in ask.carry().items() if k != "q"}
    rows = []
    for c in contractors:
        led, t = c["ledger"] or {}, c["totals"]
        rows.append({"name": c["party_name"], "type": TYPE.get(c["party_type"], kit.human(c["party_type"])), "thekas": len(c["thekas"]),
                     "sites": len({x["site_id"] for x in c["thekas"]}), "billed": led.get("billed"), "paid": led.get("paid"), "held": led.get("retention_held"),
                     "payable": led.get("payable_now"), "advance": led.get("advance"), "balance": led.get("balance"), "kimat": t["kimat"], "net": t["bill_net"],
                     "baaki": t["baaki"], "_open": open_link("subcontract.contractor", c["party_name"], **carry, party=c["party_id"])})
    shown, page = ask.page(rows)
    table = b.table(f"{len(contractors)} subcontractor", cols(
        ("name", "Subcontractor"), ("type", "Type"), ("thekas", "Subcontracts", "count"), ("sites", "Sites", "count"), ("billed", "Bills (ledger)", W), ("paid", "Paid", W),
        ("held", "Retention roka", W), ("payable", "Payable now", W), ("advance", "Advance", W), ("balance", "Balance", W), ("kimat", "Subcontract ki kimat", W),
        ("net", "Subcontract bills (net)", W), ("baaki", "Baaki", W)), shown,
        {"name": "TOTAL", "thekas": s["thekas"], "billed": s["ledger_billed"], "paid": s["ledger_paid"], "held": s["ledger_retention_held"], "payable": s["ledger_payable_now"],
         "advance": s["ledger_advance"], "balance": s["ledger_balance"], "kimat": s["kimat"], "net": s["bill_net"], "baaki": s["baaki"]})
    table["page"] = page
    return b.section("subcontract.report", "Subcontract Report", "Har subcontractor ke subcontracts: kimat, kaam, bill, katauti, retention, baaki · subcontractor ka paid aur balance",
                     [*top(ask, s, [t for c in contractors for t in c["thekas"]]), table, b.note(data["basis"])])


def statement_file(ask, party_id, q):
    """The website's Subcontractor Statement PDF, for whoever may make it there (Ledger view + Labour Register export)."""
    if not (ask.can("operations.ledgers.view") and ask.can("operations.labour_register.export")):
        return None
    params = {k: q[k] for k in ("date_from", "date_to") if q.get(k)} | ({"sites": ",".join(ask["sites"])} if ask["sites"] else {})
    return {"type": "file", "title": "Subcontractor Statement PDF", "format": "pdf", "path": f"/files/subcontract-statement/{party_id}", "params": params,
            "about": "Total paid, har subcontract, subcontract bills aur poora ledger running balance ke saath. Checking, remarks aur Fixed ka plan nahi chhapta."}


def kaam_rows(t):
    rows = [{"kind": "Kaam", "name": k["item_name"], "qty": k["qty"], "unit": k.get("unit") or "", "to_date": k["qty_to_date"], "plan": k["plan_pct"],
             "over": "Plan se zyada" if k["over"] else ""} for k in t["kaam"]]
    return rows + [{"kind": "Haazri", "name": h["item_name"], "qty": h["days"], "unit": "din" + (f" + OT {h['overtime']:g}" if h["overtime"] else ""), "to_date": None,
                    "plan": None, "over": ""} for h in t["haazri"]]


def bill_note(x):
    return " · ".join(w for w in ("" if x["in_period"] else "period se pehle", "kai subcontracts (hissa)" if x["shared"] else "",
                                  "" if x.get("checked_status") == "checked" else "Checking baaki") if w)


def report_card(t):
    m, kimat = t["money"], t["kimat"]
    blocks = [b.facts([("Site", t["site_name"]), ("Work", t["work_name"]), ("Status", STATUS.get(t["status"], t["status"])),
                       ("Kab se", kit.day_text(t["start_date"]) if t.get("start_date") else "—"),
                       ("Kimat", f"{kit.rupees(kimat['total'])} (Fixed {kit.rupees(kimat['fixed'])} + plan {kit.rupees(kimat['by_plan'])})")]),
              b.table("Kaam aur haazri (is period)", cols(("kind", "Kind"), ("name", "Service"), ("qty", "Is period", "qty"), ("unit", "Unit"), ("to_date", "Ab tak", "qty"),
                                                          ("plan", "Plan %", "pct"), ("over", "")), kaam_rows(t), note="" if t["kaam"] or t["haazri"] else "Is period me koi entry nahi."),
              b.tiles([b.tile("Bill (kaam + Fixed)", m["billed_gross"], W, "slate"), b.tile("Katauti", m["katauti"], W, "rose"), b.tile("GST", m["gst"], W, "slate"),
                       b.tile("Bill (net)", m["bill_net"], W, "teal"), b.tile("Retention roka", m["retention_held"], W, "gold"), b.tile("Ab tak bill", m["billed_gross_to_date"], W, "slate"),
                       b.tile("Baaki", m["baaki"], W, "green"), b.tile("Bina-bill entries", t["unbilled"]["amount"], W, "gold", f"{t['unbilled']['count']} entries")]),
              b.table(f"{len(t['bills'])} bills", cols(("bill_no", "Bill no"), ("date", "Date", "date"), ("net", "Bill (net)", W), ("held", "Retention roka", W), ("note", "")),
                      [{"bill_no": x["bill_no"], "date": x["bill_date"], "net": x["bill_net"], "held": x["retention_held"], "note": bill_note(x)} for x in t["bills"]],
                      note="" if t["bills"] else "Abhi tak koi bill nahi.")]
    if t["entries"]:
        blocks.append(b.note(f"{t['entries']} entries · Haazri {kit.rupees(t['entry_amount']['haazri'])} · Kaam {kit.rupees(t['entry_amount']['kaam'])}"))
    start = f" · {kit.day_text(t['start_date'])} se" if t.get("start_date") else ""
    return b.entity(t["id"], t["work_name"], f"{t['site_name']}{start}", blocks, STATUS.get(t["status"], t["status"]))


async def contractor(ask):
    """One subcontractor: own ledger position (paid lives only here), subcontract totals, the statement PDF, then a card for every subcontract."""
    data, q = await load(ask, ask["party"])
    c = next((x for x in data["contractors"] if x["party_id"] == ask["party"]), None)
    if not c:
        return b.section("subcontract.contractor", "Subcontractor", EMPTY, [b.note(EMPTY)])
    led, t, ranged = c["ledger"] or {}, c["totals"], bool(data["period"]["from"])
    blocks = [b.tiles([b.tile("Bills (is period)" if ranged else "Sab bills (ledger)", led.get("billed"), W, "slate"), b.tile("Paid (is period)" if ranged else "Paid", led.get("paid"), W, "green"),
                       b.tile("Retention roka", led.get("retention_held"), W, "gold"), b.tile("Payable now", led.get("payable_now"), W, "rose"),
                       b.tile("Advance", led.get("advance"), W, "slate"), b.tile("Balance", led.get("balance"), W, "navy")], "Subcontractor ka ledger"),
              b.tiles([b.tile("Subcontract ki kimat", t["kimat"], W, "navy"), b.tile("Subcontract bills (net)", t["bill_net"], W, "teal"), b.tile("Katauti", t["katauti"], W, "rose"),
                       b.tile("Subcontract retention roka", t["retention_held"], W, "gold"), b.tile("Baaki (kimat − gross bill)", t["baaki"], W, "green"),
                       b.tile("Bina-bill entries", t["unbilled"], W, "gold", f"{unbilled(c['thekas'])} entries")], "Subcontracts")]
    file = statement_file(ask, c["party_id"], q)
    if file:
        blocks.append(file)
    rows = [{"site": x["site_name"], "work": x["work_name"], "status": STATUS.get(x["status"], x["status"]), "kimat": x["kimat"]["total"], "net": x["money"]["bill_net"],
             "katauti": x["money"]["katauti"], "held": x["money"]["retention_held"], "baaki": x["money"]["baaki"], "unbilled": x["unbilled"]["amount"]} for x in c["thekas"]]
    blocks.append(b.table(f"{len(rows)} subcontracts", cols(("site", "Site"), ("work", "Work"), ("status", "Status"), ("kimat", "Kimat", W), ("net", "Bill (net)", W),
                                                            ("katauti", "Katauti", W), ("held", "Retention roka", W), ("baaki", "Baaki", W), ("unbilled", "Bina-bill", W)), rows,
                          {"site": "TOTAL", "kimat": t["kimat"], "net": t["bill_net"], "katauti": t["katauti"], "held": t["retention_held"], "baaki": t["baaki"], "unbilled": t["unbilled"]}))
    sites = len({x["site_id"] for x in c["thekas"]})
    return b.section("subcontract.contractor", c["party_name"], f"{TYPE.get(c['party_type'], kit.human(c['party_type']))} · {len(c['thekas'])} subcontracts · {sites} site",
                     blocks, [report_card(x) for x in c["thekas"]], "Subcontract")


# ── Subcontract cards (Labour Register → Subcontract): one site's works and every subcontract card on them ──

def since(line):
    """The date today's rate started (the website's own versions), or the first date when the rate starts later."""
    day = kit.today().isoformat()
    dates = [v["from_date"] for v in line.get("versions") or [] if v.get("from_date") and v["from_date"] <= day]
    return max(dates) if dates else line.get("starts_on")


def rate_rows(lines):
    return [{"kind": "Kaam rate" if x["kind"] == "work" else "Haazri rate", "name": x["item_name"], "unit": x.get("unit") or "", "rate": x.get("rate_now"),
             "from": since(x), "versions": len(x.get("versions") or []),
             "state": "Band" if x.get("status") != "active" else (f"{kit.day_text(x['starts_on'])} se lagega" if x.get("starts_on") else "")} for x in lines]


def card(t, money):
    p = t.get("progress") or {}
    blocks = [b.facts([("Subcontractor", t.get("party_name") or ""), ("Work", t.get("work_name") or ""), ("Status", STATUS.get(t.get("status"), t.get("status"))),
                       ("Kab se", kit.day_text(t["start_date"]) if t.get("start_date") else "Shuruaat ki tareekh nahi"), ("Plan se zyada par", OVER.get(t.get("over_plan_used"), "")),
                       *([("Note", t["note"])] if t.get("note") else [])]),
              b.table("Rates", cols(("kind", "Kind"), ("name", "Service"), ("unit", "Unit"), ("rate", "Rate aaj", W), ("from", "Kab se", "date"), ("versions", "Badlav", "count"),
                                    ("state", "")), rate_rows(t.get("lines") or []), note="" if t.get("lines") else "Abhi koi rate nahi."),
              b.table("Ab tak", cols(("kind", "Kind"), ("name", "Service"), ("qty", "Matra", "qty"), ("unit", "Unit"), ("plan", "Plan %", "pct")),
                      [{"kind": "Kaam", "name": w["item_name"], "qty": w["quantity"], "unit": w.get("unit") or "", "plan": w.get("plan_pct")} for w in p.get("work") or []]
                      + [{"kind": "Haazri", "name": a["item_name"], "qty": a["days"], "unit": "din" + (f" + OT {a['overtime']:g}" if a["overtime"] else ""), "plan": None}
                         for a in p.get("attendance") or []],
                      note=f"{p.get('entries', 0)} entries" + (f" · aakhri {kit.day_text(p['last_date'])}" if p.get("last_date") else "") if p.get("entries") else "Abhi koi entry nahi")]
    if money and t.get("worth"):
        w = t["worth"]
        blocks.insert(1, b.tiles([b.tile("Kimat", w["total"], W, "navy", f"Fixed {kit.rupees(w['fixed'])} + plan {kit.rupees(w['by_plan'])}")]))
    billing = t.get("billing") if money else None
    if billing:
        fixed = billing.get("fixed") or {}
        if fixed.get("amount"):
            kist = fixed.get("kist") or {}
            blocks.append(b.table(f"Fixed {kit.rupees(fixed['amount'])}", cols(("name", "Milestone / kist"), ("pct", "%", "pct"), ("amount", "Rakam", W), ("billed", "Bill hua", W), ("left", "Baaki", W)),
                                  [{"name": m["name"], "pct": m["percent"], "amount": m["amount"], "billed": m["billed"], "left": m["left"]} for m in fixed.get("milestones") or []]
                                  + ([{"name": "Kist", "pct": None, "amount": kist["total"], "billed": kist["billed"], "left": kist["left"]}] if kist.get("total") else [])))
        blocks.append(b.table(f"{len(billing.get('bills') or [])} bills", cols(("bill_no", "Bill no"), ("date", "Date", "date"), ("share", "Is subcontract ka hissa", W),
                                                                              ("total", "Bill total", W), ("held", "Retention roka", W), ("payable", "Payable now", W), ("checking", "Checking")),
                              [{"bill_no": x["bill_no"], "date": x["bill_date"], "share": x["share"], "total": x["grand_total"], "held": x["retention_held"], "payable": x["payable_now"],
                                "checking": "Checked" if x.get("checked_status") == "checked" else "Checking baaki"} for x in billing.get("bills") or []],
                              note="" if billing.get("bills") else "Abhi tak koi bill nahi."))
    start = f" · {kit.day_text(t['start_date'])} se" if t.get("start_date") else ""
    return b.entity(t["id"], f"{t.get('work_name') or ''} · {t.get('party_name') or ''}", f"{STATUS.get(t.get('status'), t.get('status'))}{start}", blocks,
                    STATUS.get(t.get("status"), ""))


async def cards(ask):
    if not ask["site"]:
        return b.section("subcontract.cards", "Subcontract", "Select site", [b.note("Select site")])
    await ask.say("site")
    data = await ask.reader.get(f"{BASE}/site/{ask['site']}")
    works, thekas, money = data["works"], data["thekas"], bool(data.get("sees_money"))
    per = {}
    for t in thekas:
        per.setdefault(t["work_id"], []).append(t)
    chalu = sum(t.get("status") == "active" for t in thekas)
    rows = [{"name": w["name"], "plan": w.get("planned_qty"), "unit": w.get("unit_symbol") or "", "status": "Band" if w.get("status") != "active" else "Chalu",
             "thekas": len(per.get(w["id"], []))} for w in works]
    blocks = [b.tiles([b.tile("Works", len(works), "count", "navy"), b.tile("Subcontracts", len(thekas), "count", "teal", f"{chalu} chalu · {len(thekas) - chalu} band"),
                       b.tile("Subcontractors", len({t["party_id"] for t in thekas}), "count", "slate")]),
              b.table("Works", cols(("name", "Work"), ("plan", "Plan matra", "qty"), ("unit", "Unit"), ("status", "Status"), ("thekas", "Subcontracts", "count")), rows,
                      note="" if works else "Is site par abhi koi Work nahi (Data Masters → Site Works).")]
    if not money:
        blocks.append(b.note("Rakam (Fixed, kimat, bills) sirf Owner, Super Admin aur bill banane walon ko dikhti hai."))
    order = {w["id"]: i for i, w in enumerate(works)}
    entities = [card(t, money) for t in sorted(thekas, key=lambda t: (order.get(t["work_id"], len(order)), t.get("party_name") or ""))]
    return b.section("subcontract.cards", "Subcontract", f"{data['site']['name']} · har Work par har subcontractor ka subcontract", blocks, entities, "Subcontract")


DATES = [F("date_from", "From", "date", about="Khaali = shuru se."), F("date_to", "To", "date", about="Khaali = aaj.")]
FILTERS = [*DATES, F("sites", "Sites", "multi", "sites", "Koi site na chuno = sab sites."),
           F("parties", "Subcontractors", "multi", about="Naam report khud deti hai (applied.choices). Khaali = sab.", web="report ki apni list: jin ke subcontract hain"),
           F("works", "Works", "multi", about="Naam report khud deti hai (applied.choices). Khaali = sab.", web="report ki apni list: jin works par subcontract hain"),
           F("status", "Status", "choice", choices=[{"id": "all", "name": "Sab"}, {"id": "active", "name": "Chalu"}, {"id": "closed", "name": "Band"}], default="all")]
MONEY = {"rights": ["operations.labour_register.view"], "also": ["finance.bill.create"]}   # the website's page right, and its money view (bill makers)
UNDERSTAND = ("Bill / katauti / GST / kaam / haazri: chuni tareekhon ke beech. Retention roka, baaki, bina-bill entries aur ledger: 'To' tareekh par. "
              "Paid sirf subcontractor ka (payment subcontractor ko hota hai, subcontract ko nahi). Kimat = Fixed + plan matra × aaj ka rate.")
ERRORS = "Subcontract na ho to 'In filters me koi subcontract nahi mila.' Report check: tiles = website; har subcontract ka Bill (net) jod = total; har subcontractor ka balance jod = total."
REPORTS = [
    {**MONEY, "group": "subcontract", "id": "subcontract.report", "name": "Subcontract Report", "website": "/labour-register/subcontract-report", "read": report,
     "source": [f"{BASE}/report"], "filters": [*FILTERS, *kit.PAGING], "levels": ["Company", "Subcontractor", "Subcontract"],
     "meaning": "Har subcontractor: ledger (bills, paid, retention roka, payable now, advance, balance) aur uske subcontracts ki kimat, bill, katauti, baaki.",
     "intent": "Kis subcontractor ka kitna bana, kitna diya, kitna baaki.", "understand": UNDERSTAND, "errors": ERRORS},
    {**MONEY, "group": "subcontract", "id": "subcontract.contractor", "name": "Subcontract Report · one subcontractor", "website": "/labour-register/subcontract-report",
     "read": contractor, "source": [f"{BASE}/report", f"{BASE}/statement/{{party_id}}"], "child_of": "subcontract.report",
     "filters": [F("party", "Subcontractor", "text", hidden=True), *FILTERS], "levels": ["Subcontractor", "Subcontract"],
     "meaning": "Ek subcontractor: ledger, subcontracts ke total, Subcontractor Statement PDF (block `file`), phir har subcontract ka card (kaam, haazri, bills).",
     "intent": "Ek subcontractor ka poora hisaab aur statement.", "understand": UNDERSTAND, "errors": "Na mile to saaf line."},
    {"group": "subcontract", "id": "subcontract.cards", "name": "Subcontract cards", "website": "/labour-register?tab=subcontract", "rights": ["operations.labour_register.view"],
     "read": cards, "source": [f"{BASE}/site/{{site_id}}"], "filters": [kit.need(F("site", "Site", "one", "sites", "Zaroori. Website par bhi pehle site chunte hain."))],
     "levels": ["Site", "Subcontract"],
     "meaning": "Ek site ke Works aur har subcontract ka card: subcontractor, rates (aaj ka rate, kab se), ab tak kaam / haazri, plan %; rakam dekhne walon ko Fixed, kimat aur bills bhi.",
     "intent": "Kis Work par kaun kis rate par kaam kar raha hai.", "understand": "Rakam ka haq website jaisa: Owner, Super Admin, bill banane wale.",
     "errors": "Site na chuni ho to 'Select site'."},
]


async def check_report(run, reader):
    c = kit.checked
    section = await run("subcontract.report", {})
    site = await reader.get(f"{BASE}/report", {"date_to": kit.today().isoformat()})
    s, people = site["summary"], site["contractors"]
    tiles = {x["label"]: x["value"] for blk in section["blocks"] if blk["type"] == "tiles" for x in blk["items"]}
    table = next((x for x in section["blocks"] if x["type"] == "table"), {"rows": [], "page": {"total": 0}})
    thekas = [t["money"] for p in people for t in p["thekas"]]
    if not people:
        return [c("Subcontractors: pipeline = website", table["page"]["total"], 0)]
    return [c("Bill (net): pipeline = website", tiles["Bill (net)"], s["bill_net"]), c("Subcontract ki kimat: pipeline = website", tiles["Subcontract ki kimat"], s["kimat"]),
            c("Subcontractor balance: pipeline = website", tiles["Subcontractor balance"], s["ledger_balance"]),
            c("Subcontractor paid: pipeline = website", tiles["Subcontractor paid"], s["ledger_paid"]),
            c("Bill (net): every subcontract added = total", kit.paise_sum(thekas, "bill_net"), s["bill_net"]),
            c("Balance: every subcontractor added = total", kit.paise_sum([p["ledger"] or {"balance": 0} for p in people], "balance"), s["ledger_balance"]),
            c("Subcontractors: pipeline lines = website", table["page"]["total"], len(people))]


async def check_cards(run, reader):
    from . import lists
    first = (await lists.read(reader, "sites", {"limit": "1"}))["items"]
    if not first:
        return []
    section = await run("subcontract.cards", {"site": first[0]["id"]})
    site, c = await reader.get(f"{BASE}/site/{first[0]['id']}"), kit.checked
    works = next(x for x in section["blocks"] if x["type"] == "table")
    return [c("Subcontract cards: pipeline = website", len(section.get("entities") or []), len(site["thekas"])),
            c("Works: pipeline = website", len(works["rows"]), len(site["works"]))]


CHECKS = {"subcontract.report": check_report, "subcontract.cards": check_cards}
