"""Books: Dues & Advance Book, Bank Book, Loan & Interest, Site Cost, Cash Day Book, Audit (CA) with the CA Master Book.
Every figure is the website endpoint's own figure; the labels and the order are the website screen's."""
from fastapi import HTTPException

from . import kit, views
from .kit import F, b, cols, open_link
from .views import chip, count, money

M = W = "money2"   # every screen writes money to the paisa (owner rule 2026-12-01)
DUES = "/api/dues-advance-book"
SOURCE = "/api/source-reports"
CASH = "/api/reports/cash-day-book"
AUDIT = "/api/audit-book"
CA = "/api/ca-book/reports"
SHOW = [{"id": "all", "name": "Sab"}, {"id": "dues", "name": "Sirf Dues"}, {"id": "advance", "name": "Sirf Advance"}]
SORT = [{"id": "amount", "name": "Badi rakam pehle"}, {"id": "name", "name": "Naam se"}]
LEGEND = "DUES = humein dena hai · ADVANCE = unse lena hai (hamara paisa unke paas hai) · SETTLED = hisaab barabar"


def people(count_):
    return f"{b.fmt(count_, 'count')} {'individual' if count_ == 1 else 'individuals'}"


def before_text(value):
    """'Pehle ka baaki' carries its side in words: minus = dues, plus = advance."""
    return f"{b.money_text(abs(value), 'exact')} {'dues' if value < 0 else 'advance'}" if b.half_up(value or 0) else "—"


# ── Dues & Advance Book ──

def dues_query(ask, **over):
    q = {"date_from": ask["date_from"], "date_to": ask["date_to"], "site_ids": ",".join(ask["sites"]), "party_types": ",".join(ask.chosen.get("party_types") or []),
         "party_ids": ",".join(ask["parties"]), "show": ask["show"], "hide_settled": "true" if ask["hide_settled"] else None, "sort": ask["sort"]}
    return {**q, **over}


async def dues_say(ask, options=None):
    options = options or await ask.reader.get(f"{DUES}/options")
    types = ask.offer("party_types", options["party_types"])
    await ask.say("party_types", "Sab types", own=types)
    await ask.say("parties", "Sab individuals", own={p["id"]: p["name"] for p in options["parties"]})
    await ask.say("sites", "Aapki sab sites" if options.get("site_limited") else "Sab sites", own={s["id"]: s["name"] for s in options["sites"]})
    await ask.say("show")
    if ask["hide_settled"]:
        ask.words.append({"key": "hide_settled", "label": "Settled chhupao", "value": True, "text": "Haan"})
    await ask.say("sort")


def dues_period(ask, book):
    period = book["period"]
    text = f"Shuru se {b.fmt(period['to'], 'date')} tak" if period["whole"] else f"{b.fmt(period['from'], 'date')} se {b.fmt(period['to'], 'date')} tak"
    ask.period = {"kind": "as_of" if period["whole"] else "range", "from": period["from"], "to": period["to"], "text": text}
    return text, not period["whole"]


def dues_line(row, ranged):
    return {**({"before": before_text(row["before"])} if ranged else {}), "billed": row["billed"], "paid": row["paid"]}


async def dues_book(ask):
    await dues_say(ask)
    book = await ask.reader.get(DUES, dues_query(ask))
    text, ranged = dues_period(ask, book)
    total, carry = book["summary"], ask.carry()
    head = cols(("type", "Individual type"), ("count", "Individuals", "count"), *([("before", "Pehle ka baaki")] if ranged else []), ("billed", "Bill bana", W), ("paid", "Payment hua", W),
                ("dues", "Dues (dena hai)", W), ("advance", "Advance (lena hai)", W))
    rows = [{"type": t["label"], "count": t["total"]["count"], **dues_line(t["total"], ranged), "dues": t["total"]["dues"], "advance": t["total"]["advance"],
             "_open": open_link("dues-advance-book.type", t["label"], **{**carry, "party_types": None, "type": t["type"]})} for t in book["types"]]
    unread = book.get("unread") or []
    return b.section("dues-advance-book", "Dues & Advance Book", f"{book['first_line']} · {text} · {people(total['count'])}", [
        b.note(LEGEND),
        b.note(f"{len(unread)} individual ki ledger padhi nahi ja saki, isliye woh is book me nahi hain: " + "; ".join(f"{u['party_name']}: {u['reason']}" for u in unread)) if unread else None,
        b.heading("Saar"),
        b.tiles([b.tile("Kul Dues · humein dena hai", total["dues"], W, "rose", f"{people(total['dues_count'])} ko"),
                 b.tile("Kul Advance · unse lena hai", total["advance"], W, "teal", f"{people(total['advance_count'])} ke paas"),
                 b.tile("Kitne individuals par dues", total["dues_count"], "count", "navy", f"kul {people(total['count'])} me se"),
                 b.tile("Settled · hisaab barabar", total["settled_count"], "count", "slate", "individuals")]),
        b.table("Type-wise", head, rows, {"type": "Kul jod", "count": total["count"], **dues_line(total, ranged), "dues": total["dues"], "advance": total["advance"]})
        if rows else b.note("In filters me koi individual nahi mila."),
        b.heading("Kya ginta hai"), b.note("Wahi jo us individual ki ledger ginti hai. Is book ka apna koi alag niyam nahi."),
        b.facts([("Bill bana", " · ".join(book["basis"]["billed"])), ("Payment hua", " · ".join(book["basis"]["paid"]))]),
        b.note("Ledger ke note: " + " · ".join(book["notes"])) if book.get("notes") else None])


async def dues_type(ask):
    """One Individual type of the book: every individual, 100 at a time, then the type's sum."""
    book = await ask.reader.get(DUES, dues_query(ask, party_types=ask["type"]))
    text, ranged = dues_period(ask, book)
    await ask.say("type", own={t["type"]: t["label"] for t in book["types"]} or {ask["type"]: ask["type"]})
    if not book["types"]:
        return b.section("dues-advance-book.type", ask.words[0]["text"], text, [b.note("In filters me koi individual nahi mila.")])
    kind = book["types"][0]
    total, carry = kind["total"], {k: v for k, v in ask.carry().items() if k in ("sites", "date_from", "date_to")}
    everyone = [{"name": p["name"], **dues_line(p, ranged), "baaki": p["baaki"], "status": p["status"], "sites": len(p["sites"]),
                 "_open": open_link("dues-advance-book.party", p["name"], **carry, party=p["id"])} for p in kind["parties"]]
    rows, page = ask.page(everyone)
    table = b.table(kind["label"], cols(("name", "Individual"), *([("before", "Pehle ka baaki")] if ranged else []), ("billed", "Bill bana", W), ("paid", "Payment hua", W),
                                        ("baaki", "Baaki", W), ("status", "Status"), ("sites", "Sites", "count")), rows,
                    {"name": f"{kind['label']} ka jod", **dues_line(total, ranged)}, "Dues aur Advance do alag number hain (upar ke tiles); kabhi aapas me ghataye nahi jaate.")
    table["page"] = page
    return b.section("dues-advance-book.type", kind["label"],
                     f"{people(total['count'])} · {total['dues_count']} par dues · {total['advance_count']} ke paas advance · {total['settled_count']} settled · {text}",
                     [b.note(LEGEND), b.tiles([b.tile("Dues", total["dues"], W, "rose", f"{people(total['dues_count'])} ko"),
                                               b.tile("Advance", total["advance"], W, "teal", f"{people(total['advance_count'])} ke paas")]), table])


async def dues_party(ask):
    """One individual of the book: his line, then each of his sites. A site opens his ledger for that site and the book's dates."""
    if not ask["party"]:   # left empty: a note, like Total Party Dues
        return b.section("dues-advance-book.party", "Dues & Advance Book", "Select a party", [b.note("Pehle Individual chuniye")])
    book = await ask.reader.get(DUES, {"date_from": ask["date_from"], "date_to": ask["date_to"], "site_ids": ",".join(ask["sites"]), "party_ids": ask["party"]})
    text, ranged = dues_period(ask, book)
    party = next((p for t in book["types"] for p in t["parties"] if p["id"] == ask["party"]), None)
    if not party:
        raise HTTPException(400, "This report could not be read: this individual is not in the book for these filters.")
    may = ask.can("operations.ledgers.view")
    link = lambda site: open_link("ledger", f"{party['name']} · {site['site_name']}", party=party["id"], sites=site["site_id"], date_from=book["period"]["from"],
                                  date_to=book["period"]["to"], all_time="1" if book["period"]["whole"] else None) if may else None
    line = lambda r: {**dues_line(r, ranged), "baaki": r["baaki"], "status": r["status"]}
    sites = [{"site": s["site_name"], **line(s), "_open": link(s)} for s in party["sites"]]
    return b.section("dues-advance-book.party", party["name"], f"{book['first_line']} · {len(party['sites'])} {'site' if len(party['sites']) == 1 else 'sites'} · {text}", [
        b.note(LEGEND),
        b.tiles([*([b.tile("Pehle ka baaki", before_text(party["before"]), "text")] if ranged else []), b.tile("Bill bana", party["billed"], W), b.tile("Payment hua", party["paid"], W),
                 b.tile("Baaki", party["baaki"], W, "rose" if party["status"] == "DUES" else "teal"), b.tile("Status", party["status"], "text")]),
        b.table("Site-wise", cols(("site", "Site"), *([("before", "Pehle ka baaki")] if ranged else []), ("billed", "Bill bana", W), ("paid", "Payment hua", W), ("baaki", "Baaki", W),
                                  ("status", "Status")), sites, note="Site par tap = us site ki ledger." if may else "")])


# ── Bank Book, Loan & Interest, Site Cost (/reports/bank-book, /reports/loan-interest, /reports/site-cost) ──

def span(ask):
    """The page's own first dates: 1 January of this year to today."""
    day = kit.today()
    return ask["date_from"] or f"{day.year}-01-01", ask["date_to"] or day.isoformat()


BANK_VIEW = {
    "tiles": [("closing_balance", "Closing balance"), ("opening_balance", "Opening balance"), ("opening_introduced", "Opening added in period"), ("total_credit", "Money in"),
              ("total_debit", "Money out"), ("entry_count", "Entries", "count"), ("reversal_count", "Reversals / refunds", "count"), ("bank_count", "Banks", "count")],
    "tables": ["entries", "by_bank", "by_source"],
    "titles": {"entries": "Bank book — every entry with running balance (minus rows = reversals / refunds)", "by_bank": "By bank", "by_source": "By entry type"},
    "columns": {
        "entries": [views.c("date", "Date", "date"), views.c("bank", "Bank"), views.c("source", "Entry"), views.c("reference", "Ref / doc no."), views.c("party", "Party"),
                    views.c("detail", "Details"), money("credit", "Money in"), money("debit", "Money out"), views.c("balance", "Balance", M), chip("entry", "Type")],
        "by_bank": [views.c("bank", "Bank"), views.c("account_no", "A/c no."), money("opening", "Opening"), money("opening_introduced", "Opening added"), money("credit", "Money in"),
                    money("debit", "Money out"), money("closing", "Closing"), count("count", "Entries")],
        "by_source": [views.c("source", "Entry type"), count("count", "Entries"), money("credit", "Money in"), money("debit", "Money out")]},
}
SITE_NET = "site_allocated_movements_not_bank_balance"


def bank_view(data):
    """A site-limited person sees only the entries of his sites, so the running column is a net, not a bank balance (the website renames it)."""
    if data.get("bank_basis") != SITE_NET:
        return BANK_VIEW
    rename = lambda col: {**col, "label": "Net (your sites)"} if col["key"] == "balance" else col
    return {**BANK_VIEW, "tiles": [("closing_balance", "Net (your sites)") if t[0] == "closing_balance" else t for t in BANK_VIEW["tiles"]],
            "columns": {**BANK_VIEW["columns"], "entries": [rename(col) for col in BANK_VIEW["columns"]["entries"]]}}


async def bank_book(ask):
    start, end = span(ask)
    ask.period = kit.period_words(start, end)
    if not ask["bank"]:
        return b.section("bank-book", "Company bank book", "Select bank account", [b.note("Select bank account")])
    data = await ask.reader.get(f"{SOURCE}/bank-book", {"bank_account_id": ask["bank"], "from_date": start, "to_date": end})
    name = (data["banks"][0]["bank_name"] if data.get("banks") else "") or ask["bank"]
    ask.words.append({"key": "bank", "label": "Bank account", "value": ask["bank"], "text": name})
    return b.section("bank-book", "Company bank book", f"{name} · {data['scope']}", [*views.blocks(ask, data, bank_view(data)), None if ask.chosen.get("table") else b.note(data["basis"])])


LOAN_VIEW = {
    "tiles": [("period_interest_cost", "Interest earned (cost) · this page"), ("period_interest_cash", "Interest cash paid · this page"), ("closing_principal", "Closing principal · this page"),
              ("closing_prepaid", "Prepaid · this page"), ("closing_accrued_unpaid", "Accrued unpaid · this page"), ("excluded_legacy_count", "Legacy loans not included", "count")],   # NC-5: page totals (25 loans)
    "columns": [views.c("loan_name", "Loan"), chip("status", "Status"), money("opening_principal", "Opening principal"), money("closing_principal", "Closing principal"),
                money("period_interest_cost", "Interest earned (cost)"), money("period_interest_cash", "Interest cash paid"), money("closing_prepaid", "Prepaid"),
                money("closing_accrued_unpaid", "Accrued unpaid"), money("closing_due", "Due now")],
}


async def loan_interest(ask):
    """A page of 25 loans, as on the website; the tiles are the totals of the page on screen."""
    start, end = span(ask)
    ask.period = kit.period_words(start, end)
    data = await ask.reader.get(f"{SOURCE}/loan-interest", {"from_date": start, "to_date": end, "loan_id": ask["loan"], "after": ask["after"]})
    if ask["loan"]:
        ask.words.append({"key": "loan", "label": "Loan", "value": ask["loan"], "text": data["rows"][0]["loan_name"] if data["rows"] else ask["loan"]})
    else:
        await ask.say("loan", "All loans")
    table = views.table(ask, "rows", "Loans on this page", LOAN_VIEW["columns"], data["rows"], paged=False)
    table["page"] = {"after": data["next_cursor"], "more": data["has_more"], "limit": 25}
    return b.section("loan-interest", "Earned loan interest", data["basis"], [
        views.tiles({**data["page_totals"], "excluded_legacy_count": data["excluded_legacy_count"]}, LOAN_VIEW["tiles"]), table, b.note(data["basis"])])


async def site_cost(ask):
    start, end = span(ask)
    ask.period = kit.period_words(start, end)
    if not ask["site"]:
        return b.section("site-cost", "Purchase & fuel allocation", "Select site", [b.note("Select site")])
    data = await ask.reader.get(f"{SOURCE}/site-cost", {"site_id": ask["site"], "from_date": start, "to_date": end})
    ask.words.append({"key": "site", "label": "Site", "value": ask["site"], "text": data["site"]["name"]})
    return b.section("site-cost", "Purchase & fuel allocation", f"{data['site']['name']} · Purchase recognition; usage allocation is not an additional expense.", [
        b.tiles([b.tile("External bill purchase cost", data.get("purchase_cost") or 0, M), b.tile("Closing stock value", data.get("closing_stock_value") or 0, M),
                 b.tile("Fuel allocation · already included", data.get("fuel_allocation") or 0, M), b.tile("Net fuel litres", data.get("fuel_net_litres") or 0, "qty")]),
        b.note(data["basis"])])


# ── Cash Day Book (/reports/cash-day-book) ──

def cash_query(ask):
    day = kit.today().isoformat()
    return {"date_from": ask["date_from"] or day, "date_to": ask["date_to"] or day, "site_ids": ",".join(ask["sites"])}


def cash_period(ask, data):
    p = data["period"]
    ask.period = kit.as_of_words(p["to"], f"Shuru se — {p['to']}") if p["from"] == "0001-01-01" else kit.period_words(p["from"], p["to"])


def scope_note(scope):
    if scope["all_wallets"] and scope["cheques"] and scope["p2_bank"]:
        return None
    return b.note("Aapko sirf wahi dikh raha hai jo aapko diya gaya hai" + ("" if scope["all_wallets"] else ": aapke wallet") + ("" if scope["cheques"] else ", Govt receipt cheque nahi")
                  + ("" if scope["p2_bank"] else ", P2 bank collection nahi") + ".")


async def cash_book(ask):
    await ask.say("sites", "All Sites")
    data = await ask.reader.get(CASH, cash_query(ask))
    cash_period(ask, data)
    s, carry = data["summary"], ask.carry()
    off = lambda key: f"Disabled wallets: {b.money_text(s[f'disabled_{key}'], 'exact')} (not in total)" if s.get(f"disabled_{key}") is not None else ""
    tiles = b.tiles([b.tile("Cash aaya", s["cash_in"], W, "green"), b.tile("Cash gaya", s["cash_out"], W, "rose"), b.tile("Net cash", s["net_cash"], W, "teal"),
                     b.tile("Cheque / bank aaya", s["cheque_in"], W, "purple"), b.tile("Transfers", s["transfers"], W, "gold", f"{s['transfer_count']} transfer · kharch nahi"),
                     b.tile("Opening (wallets)", s.get("opening"), W, "slate", off("opening")), b.tile("Closing (wallets)", s.get("closing"), W, "navy", off("closing"))])
    sites = b.table("Site-wise", cols(("site", "Site"), ("cash_in", "Cash aaya", W), ("cash_out", "Cash gaya", W), ("net_cash", "Net cash", W), ("cheque_in", "Cheque / bank aaya", W),
                                      ("entries", "Entries", "count")),
                    [{"site": seg["site"] + (" (Inactive)" if seg.get("site_status") == "inactive" else ""), **{k: seg[k] for k in ("cash_in", "cash_out", "net_cash", "cheque_in", "entries")},
                      "_open": open_link("cash-day-book.site", seg["site"], **carry, segment=seg["site_id"] or "company")} for seg in data["segments"]])
    moves = b.table("Wallet se wallet transfer (kharch nahi, sirf haath badla)", cols(("date", "Date"), ("from_wallet", "Se"), ("to_wallet", "Ko"), ("site", "Site"), ("narration", "Narration"),
                                                                                    ("amount", "Amount", W), ("entry_no", "Ref")),
                    [{k: t.get(k) for k in ("date", "from_wallet", "to_wallet", "site", "narration", "amount", "entry_no")} for t in data["transfers"]]) if data["transfers"] else None
    wallet = lambda w: {"wallet": w["wallet"] + (" (Disabled · not in total)" if w.get("disabled") else ""), "type": w.get("wallet_type"),
                        **{k: w.get(k) for k in ("opening", "cash_in", "cash_out", "transfer_in", "transfer_out", "closing")}}
    live, disabled = [w for w in data["wallets"] if not w.get("disabled")], [w for w in data["wallets"] if w.get("disabled")]
    wallets = b.table("Wallet-wise hisaab" + (" (poore wallet ka balance; site filter sirf upar ki entries par)" if data["scope"]["site_filter"] else ""),
                      cols(("wallet", "Wallet"), ("type", "Type"), ("opening", "Opening", W), ("cash_in", "Cash aaya", W), ("cash_out", "Cash gaya", W), ("transfer_in", "Transfer aaya", W),
                           ("transfer_out", "Transfer gaya", W), ("closing", "Closing", W)), [wallet(w) for w in [*live, *disabled]]) if data["wallets"] else None
    empty = b.note("Is samay mein koi cash entry nahi hai.") if not data["segments"] and not data["transfers"] else None
    return b.section("cash-day-book", "Cash Day Book", "Din bhar ka saara cash: kis wallet se, kisko, kis kaam ke liye — site-wise. Transfer alag, kharch nahi.",
                     [scope_note(data["scope"]), tiles, empty, sites if data["segments"] else None, moves, wallets])


async def cash_site(ask):
    """The entries of one site of the Cash Day Book, 100 at a time."""
    data = await ask.reader.get(CASH, cash_query(ask))
    cash_period(ask, data)
    seg = next((x for x in data["segments"] if (x["site_id"] or "company") == ask["segment"]), None)
    if not seg:
        return b.section("cash-day-book.site", "Cash Day Book", "No entries", [b.note("Is samay mein koi cash entry nahi hai.")])
    lines = [{"date": r["date"], "wallet": r["wallet"] + (f" · {r['mode']}" if r["mode"] != "Cash" else ""), "kind": r["kind"], "whom": r["whom"], "purpose": r["purpose"],
              "in": r["amount"] if r["direction"] == "in" else None, "out": r["amount"] if r["direction"] == "out" else None, "ref": r.get("ref")} for r in seg["rows"]]
    rows, page = ask.page(lines)
    table = b.table(f"{seg['entries']} entries", cols(("date", "Date"), ("wallet", "Wallet / Bank"), ("kind", "Kya"), ("whom", "Kisko / Kisse"), ("purpose", "Kis kaam ke liye"),
                                                    ("in", "Aaya", W), ("out", "Gaya", W), ("ref", "Ref")), rows)
    table["page"] = page
    return b.section("cash-day-book.site", seg["site"], f"{seg['entries']} entries" + (" · Inactive" if seg.get("site_status") == "inactive" else ""), [
        b.tiles([b.tile("Aaya", seg["cash_in"], W, "green"), b.tile("Gaya", seg["cash_out"], W, "rose"), b.tile("Net", seg["net_cash"], W, "teal"),
                 *([b.tile("Cheque", seg["cheque_in"], W, "purple")] if seg["cheque_in"] else [])]), table])


# ── Audit (CA) (/audit-book) ──

GROUPS = [("documents", "Bills"), ("paid", "Money paid"), ("received", "Money received"), ("left_only", "Never in Audit")]
EXTRA = {"taxable": "Before GST", "gst": "GST", "principal": "Principal", "interest": "Interest", "base": "Charge", "gross": "Gross", "tds": "Govt TDS", "retention": "Retention",
         "other": "Other deduction"}
KIND = {"money": M, "date": "date"}


def audit_query(ask):
    day = kit.today()
    return {"date_from": ask["date_from"] or kit.fy_start(day).isoformat(), "date_to": ask["date_to"] or day.isoformat(), "site_ids": ",".join(ask["sites"])}


def tally_words(tally):
    extras = [f"{label} {kit.rupees(tally[key])}" for key, label in EXTRA.items() if key in tally]
    kinds = [f"{k['kind']} · {k['count']} · {kit.rupees(k['total'])}" for k in tally.get("by_kind", [])[:6]] if len(tally.get("by_kind", [])) > 1 else []
    return " · ".join(extras + kinds)


def audit_table(ask, data, part, title, carry):
    rows = []
    for group, label in GROUPS:
        for s in data["sections"]:
            if s["group"] != group or (part == "in" and group == "left_only"):
                continue
            tally = s.get(part) or {"count": 0, "total": 0, "by_kind": []}
            rows.append({"group": label, "section": s["title"], "rule": s["rule"], "count": tally["count"], "total": tally["total"], "parts": tally_words(tally) if tally["count"] else "",
                         "_open": open_link("audit-book.section", s["title"], **carry, section=s["key"], part=part) if tally["count"] else None})
    return b.table(title, cols(("group", "Group"), ("section", "Section"), ("rule", "Rule"), ("count", "Entries", "count"), ("total", "Total", M), ("parts", "Break-up")), rows)


async def audit_book(ask):
    await ask.say("sites", "All sites")
    query = audit_query(ask)
    data = await ask.reader.get(AUDIT, query)
    ask.period = kit.period_words(query["date_from"], query["date_to"])
    s, rights, check, r, carry = data["summary"], data.get("rights") or {}, data.get("bank_check"), kit.rupees, ask.carry()
    seal = None
    if check:
        detail = (f"Bank received {r(check['received'])} − paid {r(check['paid'])} = {r(check['audit_net'])}; Bank Book says {r(check['book_net'])}."
                  if rights.get("left_out") and "book_net" in check else "")
        seal = b.tile("Bank Book check", "Matches the Bank Book" if check["matches"] else "Differs from the Bank Book", "text", "green" if check["matches"] else "rose", detail)
    tiles = b.tiles([
        b.tile("Money paid (in Audit)", s["paid"], M, "teal", f"Bank {r(s['paid_bank'])} · Cash {r(s['paid_cash'])} · Wallet {r(s['paid_wallet'])}"),
        b.tile("Money received (in Audit)", s["received"], M, "green",
               f"Govt gross {r(s['govt_gross'])} · Govt TDS {r(s['govt_tds'])} · GST {r(s['govt_gst'])} · Retention {r(s['govt_retention'])}"),
        b.tile("Bills with GST", s["bills"], M, "navy", f"{s['bills_count']} bills · GST {r(s['bills_gst'])}"), b.tile("Interest paid from account", s["interest"], M, "gold"),
        *([seal] if seal else [])])
    out = [tiles, audit_table(ask, data, "in", "In Audit", carry)]
    if rights.get("left_out"):
        out += [b.note("Left out of Audit, section by section. Only the Owner and the Super Admin see this list. It is never printed in the PDF or Excel."),
                audit_table(ask, data, "out", "Left out", carry)]
    out += [b.tiles([b.tile("CA Master Book", "10 chapters", "text", "purple", "Summary, GST, TDS with Govt, payments, salary, Govt receipts, bank, loans")], "More")]
    out[-1]["items"][0]["open"] = open_link("audit-book.master", "CA Master Book", **carry)
    return b.section("audit-book", "Audit (CA)", "Only what is shown to the government. This page only reads; it never changes an entry.", [*out, b.note(data["basis"])])


async def audit_section(ask):
    """The entries of one Audit section, with the website's own columns, search and 100 rows at a time."""
    query = audit_query(ask)
    ask.period = kit.period_words(query["date_from"], query["date_to"])
    data = await ask.reader.get(f"{AUDIT}/sections/{ask['section']}", {**query, "part": ask["part"]})
    columns = list(data["columns"])
    if ask["part"] == "out" and not any(col[0] == "reason" for col in columns):
        columns.append(["reason", "Why left out", "text"])
    lines = [{col[0]: row.get(col[0]) for col in columns} for row in data["rows"]]
    rows, page = ask.page(lines)
    tally = data["totals"]
    table = b.table(f"{tally['count']} {'entry' if tally['count'] == 1 else 'entries'}", [b.col(key, label, KIND.get(kind, "text")) for key, label, kind in columns], rows)
    table["page"] = page
    return b.section("audit-book.section", data["title"], "Left out of Audit" if ask["part"] == "out" else "In Audit", [
        b.tiles([b.tile("Total", tally["total"], M), b.tile("Entries", tally["count"], "count"), *[b.tile(label, tally[key], M) for key, label in EXTRA.items() if key in tally]]),
        b.table("By kind", cols(("kind", "Kind"), ("count", "Entries", "count"), ("total", "Total", M)), tally["by_kind"]) if len(tally.get("by_kind", [])) > 1 else None, table])


def paged_blocks(ask, blocks):
    """A chapter that is already in block words: a long table goes 100 rows at a time."""
    out = []
    for index, block in enumerate(blocks):
        name = f"t{index}"
        if block.get("type") != "table":
            if not ask.chosen.get("table"):
                out.append(block)
            continue
        if not ask.wants(name):
            continue
        rows, page = ask.table_page(name, block["rows"])
        out.append({**block, "rows": rows, "name": name, "page": page} if len(block["rows"]) > page["limit"] or ask.chosen.get("table") else {**block, "name": name})
    return out


async def ca_book(ask, report_id="audit-book.master", only=None):
    """The CA Master Book: the website's own chapters, already in block words. Without a chapter: the list of chapters."""
    await ask.say("sites", "All sites")
    query = audit_query(ask)
    ask.period = kit.period_words(query["date_from"], query["date_to"])
    data = await ask.reader.get(CA, query)
    meta, carry = data["meta"], ask.carry()
    key = only or ask.chosen.get("chapter")
    if key:
        chapter = next((s for s in data["sections"] if s["key"] == key), None)
        if not chapter:
            raise HTTPException(404, "This chapter is not in the book")
        return {**b.section(report_id, chapter["title"], chapter["tagline"], paged_blocks(ask, chapter["blocks"]), chapter.get("entities"), chapter.get("entity_label", "")),
                "used": chapter.get("used", "")}
    rows = [{"segment": s.get("segment"), "chapter": s["title"], "about": s["tagline"], "_open": open_link(report_id, s["title"], **carry, chapter=s["key"])} for s in data["sections"]]
    return b.section(report_id, meta["title"], f"{meta['company']} · {meta['scope']} · {meta['period']['text']}", [
        b.facts([("Company", meta["company"]), ("GSTIN", meta.get("gstin")), ("Sites", meta["scope"]), ("Period", meta["period"]["text"]),
                 ("Bank Book check", "Matches the Bank Book" if meta.get("bank_matches") else "Differs from the Bank Book")]),
        b.table("Chapters", cols(("segment", "Part"), ("chapter", "Chapter"), ("about", "What it shows")), rows)])


# ── The report list ──

DATES = [F("date_from", "From", "date"), F("date_to", "To", "date")]
SITES = F("sites", "Sites", "multi", "sites", "Koi site na chuno = sab sites.")
D_TYPES = F("party_types", "Individual type", "multi", None, "Book ki apni list (sirf woh types jinme individuals hain); koi na chuno = sab types.",
            web="haan — is company ke saare types, ginti ke saath")
D_PARTIES = F("parties", "Individual", "multi", "parties", "Koi na chuno = sab individuals.", web="haan — saare individuals ek saath (search ke saath)")
D_FILTERS = [D_TYPES, D_PARTIES, SITES, *DATES, F("show", "Dikhana", "choice", choices=SHOW, default="all"), F("hide_settled", "Settled chhupao", "flag", default=False),
             F("sort", "Kram", "choice", choices=SORT, default="amount")]
D_GROUP = {"group": "books", "website": "/dues-advance-book", "rights": ["reports.dues_advance_book.view"], "source": [DUES, f"{DUES}/options"]}
SRC_DATES = [F("date_from", "From", "date", about="Khaali = is saal ki 1 January (website jaisa)."), F("date_to", "To", "date", about="Khaali = aaj.")]
A_GROUP = {"group": "books", "website": "/audit-book", "rights": ["finance.audit_book.view"]}
A_DATES = [F("date_from", "From", "date", about="Khaali = is financial year ki 1 April ('Is saal')."), F("date_to", "To", "date", about="Khaali = aaj.")]
CHAPTER = [F("chapter", "Chapter", "text", hidden=True), *kit.TABLE]

REPORTS = [
    {**D_GROUP, "id": "dues-advance-book", "name": "Dues & Advance Book", "read": dues_book, "filters": D_FILTERS, "levels": ["Company (Saar)", "Individual type", "Individual", "Site"],
     "meaning": "Har individual ka hisaab, site-wise: kis ko dena hai (DUES), kis ke paas hamara advance hai (ADVANCE), kis ka hisaab barabar (SETTLED).",
     "intent": "Ek click me dekhna ki kisko dena hai aur kisse lena hai; bill ya payment ki list nahi, sirf yeh ki hisaab kahan khada hai.",
     "understand": "Dues aur Advance do alag number hain, kabhi netted nahi. Tareekh chuno to 'Pehle ka baaki' ka column aata hai (us tareekh se pehle ka hisaab). "
                   "Baaki = us individual ki ledger ka balance. Saar = types ka jod = individuals ka jod. Shuru se aaj tak ka Kul Dues = Total Party Dues card.",
     "errors": "Jis individual ki ledger na padhi ja sake uska naam upar ki line me aata hai aur woh book me nahi hota. Report check: Saar = types ka jod = individuals ka jod = website."},
    {**D_GROUP, "id": "dues-advance-book.type", "name": "Dues & Advance Book · one Individual type", "read": dues_type, "child_of": "dues-advance-book",
     "filters": [F("type", "Individual type", "one", hidden=True), *D_FILTERS[1:], *[f for f in kit.PAGING if f["key"] != "q"]], "levels": ["Individual type", "Individual"],
     "meaning": "Ek type ka chapter: us type ke har individual ki line (Bill bana, Payment hua, Baaki, Status) aur type ka jod.",
     "intent": "Ek type me kaun DUES me hai aur kaun ADVANCE me.", "understand": "Type ka Dues = sirf DUES walon ka jod; Advance = sirf ADVANCE walon ka jod.",
     "errors": "Type me koi na ho to 'In filters me koi individual nahi mila.'"},
    {**D_GROUP, "id": "dues-advance-book.party", "name": "Dues & Advance Book · one Individual", "read": dues_party, "child_of": "dues-advance-book.type",
     "filters": [F("party", "Individual", "one", "parties", hidden=True), SITES, *DATES], "levels": ["Individual", "Site", "Ledger"],
     "meaning": "Ek individual ki line aur uski har site ki line.", "intent": "Ek party ka hisaab site-wise; site par tap se us site ki ledger.",
     "understand": "Sites ka jod = individual ki line. Site ki line se ledger usi tareekh aur usi site par khulti hai (jis user ko Ledgers ka haq hai).",
     "errors": "Individual in filters me na mile to saaf line."},
    {"id": "bank-book", "group": "books", "name": "Bank Book", "website": "/reports/bank-book", "rights": ["reports.bank_book.view"], "read": bank_book,
     "source": [f"{SOURCE}/bank-book", f"{SOURCE}/bank-book/options"],
     "filters": [kit.need(F("bank", "Bank account", "one", "bank-book-banks", "Zaroori. Website ki apni list: 25 naam, naam ke pehle akshar se search.",
                            web="nahi — ek baar me 25 naam; baaki naam ke pehle akshar likhne par (F5)")), *SRC_DATES, *kit.TABLE],
     "levels": ["Bank account", "Entry"],
     "meaning": "Ek bank account ki kitaab: opening, har aana (Money in), har jaana (Money out), chalta balance, closing; bank-wise aur entry-type-wise jod.",
     "intent": "Bank ka balance aur us tak pahunchne wali har entry dekhna.",
     "understand": "Opening + Money in − Money out = Closing. Minus wali line = reversal / refund. Cash ki entries is book me nahi hain. Site-limited user ko sirf apni sites ki entries dikhti hain; "
                   "tab 'Closing balance' ki jagah 'Net (your sites)' likha aata hai (bank ka balance nahi).",
     "errors": "Bank na chuna ho to 'Select bank account'. Report check: opening + in − out = closing; tiles = website."},
    {"id": "loan-interest", "group": "books", "name": "Loan & Interest", "website": "/reports/loan-interest", "rights": ["reports.loan_interest.view"], "read": loan_interest,
     "source": [f"{SOURCE}/loan-interest", f"{SOURCE}/loan-interest/options"],
     "filters": [F("loan", "Loan", "one", "loan-interest-loans", "Khaali = saare loans, 25-25 karke.", web="nahi — ek baar me 25 naam; baaki naam ke pehle akshar likhne par (F5)"), *SRC_DATES,
                 F("after", "Next page", "text", hidden=True)], "levels": ["Loans (25 per page)"],
     "meaning": "Har loan ka opening aur closing principal, is period me bana byaaj (cost), diya gaya byaaj (cash), prepaid, accrued unpaid aur abhi due.",
     "intent": "Loan ka byaaj kitna bana aur kitna diya gaya.",
     "understand": "Upar ke tiles sirf is panne (25 loans) ka jod hain — website par bhi aisa hi ('totals on this page only'). Agla panna: table ke `page.after` ko `after` me bhejo. "
                   "'Legacy loans not included' = purane loans jo is report me nahi ginte.",
     "errors": "Purana (legacy) loan chunne par website saaf mana karti hai; wahi line dikhti hai. Report check: tiles = website; panne ke har loan ka jod = tile."},
    {"id": "site-cost", "group": "books", "name": "Site Cost", "website": "/reports/site-cost", "rights": ["reports.site_cost.view"], "read": site_cost,
     "source": [f"{SOURCE}/site-cost", f"{SOURCE}/site-cost/options"],
     "filters": [kit.need(F("site", "Site", "one", "site-cost-sites", "Zaroori. Website ki apni list: 25 naam, naam ke pehle akshar se search.",
                            web="nahi — ek baar me 25 naam; baaki naam ke pehle akshar likhne par (F5)")), *SRC_DATES], "levels": ["Site"],
     "meaning": "Ek site ki kharid ka kharcha (bahar ke bills), closing stock ki keemat, fuel allocation aur net fuel litre.", "intent": "Site par maal ka kharcha aur bacha stock.",
     "understand": "Fuel allocation pehle se purchase cost me shaamil hai; dobara nahi judta.", "errors": "Site na chuni ho to 'Select site'. Report check: chaaron tiles = website."},
    {"id": "cash-day-book", "group": "books", "name": "Cash Day Book", "website": "/reports/cash-day-book", "rights": ["reports.cash_day_book.view"], "read": cash_book, "source": [CASH],
     "filters": [F("date_from", "From", "date", about="Khaali = aaj. 'All Time' ke liye 0001-01-01 bhejo (website jaisa)."), F("date_to", "To", "date", about="Khaali = aaj."), SITES],
     "levels": ["Company", "Site", "Entry"],
     "meaning": "Din bhar ka saara cash: kis wallet se, kisko, kis kaam ke liye — site-wise. Wallet se wallet transfer alag (kharch nahi). Wallet ka opening aur closing.",
     "intent": "Roz ke cash par nazar.",
     "understand": "Net cash = Cash aaya − Cash gaya. Transfers kisi total me kharch nahi. Opening / Closing (wallets) me disabled wallets nahi judte. Site filter sirf entries par lagta hai; "
                   "wallet ka balance poore wallet ka hota hai.",
     "errors": "Entries na hon to 'Is samay mein koi cash entry nahi hai.' Report check: sites ka jod = upar ke tiles = website."},
    {"id": "cash-day-book.site", "group": "books", "name": "Cash Day Book · one site", "website": "/reports/cash-day-book", "rights": ["reports.cash_day_book.view"], "read": cash_site,
     "source": [CASH], "child_of": "cash-day-book", "filters": [F("segment", "Site", "text", hidden=True), F("date_from", "From", "date"), F("date_to", "To", "date"), SITES, *kit.PAGING],
     "levels": ["Site", "Entry"], "meaning": "Ek site ki cash entries: Date, Wallet / Bank, Kya, Kisko / Kisse, Kis kaam ke liye, Aaya, Gaya, Ref.", "intent": "Us site ka har cash len-den.",
     "understand": "Aaya − Gaya = Net.", "errors": "Entries na hon to saaf line."},
    {**A_GROUP, "id": "audit-book", "name": "Audit (CA)", "read": audit_book, "source": [AUDIT], "filters": [*A_DATES, SITES], "levels": ["Company", "Section", "Entry"],
     "meaning": "Sirf wahi jo sarkar ko dikhaya jaata hai: GST wale bills, bank se diya paisa, aaya paisa — section-wise; aur Bank Book se milaan.",
     "intent": "CA ko dene se pehle khud dekhna ki Audit me kya hai aur kya chhoota (Left out — sirf Owner / Super Admin).",
     "understand": "'Bank Book check' batata hai ki Audit ka bank ka jod Bank Book se milta hai ya nahi. 'Left out' ki list sirf Owner aur Super Admin ko dikhti hai. "
                   "Tally export aur 'Share with CA' kaam ke button hain, report nahi — app me nahi hain.",
     "errors": "Haq na ho to 403. Report check: tiles = website; sections ke jod = section ke andar ka jod."},
    {**A_GROUP, "id": "audit-book.section", "name": "Audit (CA) · one section", "read": audit_section, "source": [f"{AUDIT}/sections/{{key}}"], "child_of": "audit-book",
     "filters": [F("section", "Section", "text", hidden=True), F("part", "In Audit / Left out", "choice", choices=[{"id": "in", "name": "In Audit"}, {"id": "out", "name": "Left out"}],
                                                                default="in", hidden=True), *A_DATES, SITES, *kit.PAGING], "levels": ["Section", "Entry"],
     "meaning": "Ek section ki entries, website ke apne columns ke saath.", "intent": "Us section ki har entry dekhna.", "understand": "Total = entries ka jod.",
     "errors": "'Left out' sirf Owner / Super Admin ko; baaki ko 403."},
    {**A_GROUP, "id": "audit-book.master", "name": "CA Master Book", "read": ca_book, "source": [CA], "child_of": "audit-book", "filters": [*A_DATES, SITES, *CHAPTER],
     "levels": ["Book", "Chapter"], "meaning": "CA ke liye poori kitaab, 10 chapters: Summary, GST Purchase Register, GST with Govt, TDS with Govt, Party-wise payments, Expenses, Salary, "
                                             "Govt receipts, Bank summary, Loans / BG / FD.",
     "intent": "CA ko jo kitaab jaati hai wahi phone par padhna.", "understand": "Chapter website ke apne block words me aata hai; lambi table 100-100 (`table` + `offset`).",
     "errors": "Chapter na mile to 404."},
]


# ── Report check ──

async def check_dues(run, reader):
    section = await run("dues-advance-book", {})
    site, c = await reader.get(DUES, {"show": "all", "sort": "amount"}), kit.checked   # the website defaults, so the read above is reused
    tiles = next(x for x in section["blocks"] if x["type"] == "tiles")["items"]
    table = next((x for x in section["blocks"] if x["type"] == "table"), {"rows": [], "total": {"dues": 0, "advance": 0}})
    people_ = [p for t in site["types"] for p in t["parties"]]
    return [c("Kul Dues: pipeline = website", tiles[0]["value"], site["summary"]["dues"]), c("Kul Advance: pipeline = website", tiles[1]["value"], site["summary"]["advance"]),
            c("Kul Dues: types added = Saar", round(sum(r["dues"] for r in table["rows"]), 2), site["summary"]["dues"]),
            c("Kul Advance: types added = Saar", round(sum(r["advance"] for r in table["rows"]), 2), site["summary"]["advance"]),
            c("Kul Dues: individuals in DUES added = Saar", round(sum(p["baaki"] for p in people_ if p["status"] == "DUES"), 2), site["summary"]["dues"]),
            c("Kul Advance: individuals in ADVANCE added = Saar", round(sum(p["baaki"] for p in people_ if p["status"] == "ADVANCE"), 2), site["summary"]["advance"]),
            c("Individuals: every site line added = his line", round(sum(s["balance"] for p in people_ for s in p["sites"]), 2), round(sum(p["balance"] for p in people_), 2))]


async def check_bank(run, reader):
    banks = (await reader.get(f"{SOURCE}/bank-book/options"))["banks"]
    if not banks:
        return []
    start, end = f"{kit.today().year}-01-01", kit.today().isoformat()
    section = await run("bank-book", {"bank": banks[0]["id"]})
    site = (await reader.get(f"{SOURCE}/bank-book", {"bank_account_id": banks[0]["id"], "from_date": start, "to_date": end}))["sections"]
    tiles = {t["label"]: t["value"] for t in section["blocks"][0]["items"]}
    table = next(x for x in section["blocks"] if x.get("name") == "entries")
    s, c = site["summary"], kit.checked
    closing = tiles.get("Closing balance", tiles.get("Net (your sites)"))
    return [c("Closing balance: pipeline = website", closing, s["closing_balance"]), c("Money in: pipeline = website", tiles["Money in"], s["total_credit"]),
            c("Money out: pipeline = website", tiles["Money out"], s["total_debit"]),
            c("Opening + Money in − Money out = Closing", round(s["opening_balance"] + s["opening_introduced"] + s["total_credit"] - s["total_debit"], 2), s["closing_balance"]),
            # The website's table lists a dated opening as a line of its own, so its footer can be more than the "Money in" tile (Finding F6).
            c("Money in: every entry added (opening lines apart) = tile", round(sum(e["credit"] for e in site["entries"] if e["entry"] != "opening"), 2), s["total_credit"]),
            c("Money in: table footer = every line of the website's table added", table["total"]["credit"], round(sum(e["credit"] for e in site["entries"]), 2)),
            c("Money out: every entry added = tile", table["total"]["debit"], s["total_debit"])]


async def check_cash(run, reader):
    query = {"date_from": "0001-01-01", "date_to": kit.today().isoformat()}
    section = await run("cash-day-book", query)
    site, c = await reader.get(CASH, query), kit.checked
    tiles = {t["label"]: t["value"] for t in section["blocks"][0]["items"]} if section["blocks"][0]["type"] == "tiles" else {t["label"]: t["value"] for t in section["blocks"][1]["items"]}
    s, segs = site["summary"], site["segments"]
    return [c("Cash aaya: pipeline = website", tiles["Cash aaya"], s["cash_in"]), c("Cash gaya: pipeline = website", tiles["Cash gaya"], s["cash_out"]),
            c("Net cash: pipeline = website", tiles["Net cash"], s["net_cash"]), c("Cash aaya: sites added = tile", round(sum(x["cash_in"] for x in segs), 2), s["cash_in"]),
            c("Cash gaya: sites added = tile", round(sum(x["cash_out"] for x in segs), 2), s["cash_out"]), c("Net cash = Cash aaya − Cash gaya", round(s["cash_in"] - s["cash_out"], 2), s["net_cash"])]


async def check_audit(run, reader):
    section = await run("audit-book", {})
    day = kit.today()
    query = {"date_from": kit.fy_start(day).isoformat(), "date_to": day.isoformat()}
    site, c = await reader.get(AUDIT, query), kit.checked
    tiles = {t["label"]: t["value"] for t in section["blocks"][0]["items"]}
    table = section["blocks"][1]
    out = [c("Money paid (in Audit): pipeline = website", tiles["Money paid (in Audit)"], site["summary"]["paid"]),
           c("Money received (in Audit): pipeline = website", tiles["Money received (in Audit)"], site["summary"]["received"]),
           c("Bills with GST: pipeline = website", tiles["Bills with GST"], site["summary"]["bills"])]
    first = next((s for s in site["sections"] if s["in"]["count"]), None)
    if first:
        inner = await reader.get(f"{AUDIT}/sections/{first['key']}", {**query, "part": "in"})
        line = next(r for r in table["rows"] if r["section"] == first["title"])
        out += [c(f"{first['title']}: section line = the section's own total", line["total"], inner["totals"]["total"]),
                c(f"{first['title']}: entries counted = section line", line["count"], len(inner["rows"]))]
    return out


async def check_loans(run, reader):
    start, end = f"{kit.today().year}-01-01", kit.today().isoformat()
    section = await run("loan-interest", {})
    site, c = await reader.get(f"{SOURCE}/loan-interest", {"from_date": start, "to_date": end}), kit.checked
    tiles = {t["label"].removesuffix(" · this page"): t["value"] for t in section["blocks"][0]["items"]}
    table = next(x for x in section["blocks"] if x["type"] == "table")
    totals, add = site["page_totals"], lambda key: round(sum(r.get(key) or 0 for r in site["rows"]), 2)
    return [c("Interest earned (cost): pipeline = website", tiles["Interest earned (cost)"], totals["period_interest_cost"]),
            c("Interest cash paid: pipeline = website", tiles["Interest cash paid"], totals["period_interest_cash"]),
            c("Closing principal: pipeline = website", tiles["Closing principal"], totals["closing_principal"]),
            c("Loans on this page: pipeline = website", len(table["rows"]), len(site["rows"])),
            c("Interest earned (cost): every loan on the page added = tile", add("period_interest_cost"), totals["period_interest_cost"]),
            c("Closing principal: every loan on the page added = tile", add("closing_principal"), totals["closing_principal"])]


async def check_site_cost(run, reader):
    sites = (await reader.get(f"{SOURCE}/site-cost/options"))["sites"]
    if not sites:
        return []
    start, end = f"{kit.today().year}-01-01", kit.today().isoformat()
    section = await run("site-cost", {"site": sites[0]["id"]})
    site, c = await reader.get(f"{SOURCE}/site-cost", {"site_id": sites[0]["id"], "from_date": start, "to_date": end}), kit.checked
    tiles = {t["label"]: t["value"] for t in section["blocks"][0]["items"]}
    return [c("External bill purchase cost: pipeline = website", tiles["External bill purchase cost"], site.get("purchase_cost") or 0),
            c("Closing stock value: pipeline = website", tiles["Closing stock value"], site.get("closing_stock_value") or 0),
            c("Fuel allocation: pipeline = website", tiles["Fuel allocation · already included"], site.get("fuel_allocation") or 0),
            c("Net fuel litres: pipeline = website", tiles["Net fuel litres"], site.get("fuel_net_litres") or 0)]


CHECKS = {"dues-advance-book": check_dues, "bank-book": check_bank, "loan-interest": check_loans, "site-cost": check_site_cost, "cash-day-book": check_cash, "audit-book": check_audit}
