"""Total Party Dues: card → party type → individual → site. Website: Company Insights card "Total Dues (All Party Types)".
Every figure is the party's own ledger as the website's endpoint gives it; a searched group is added by the website's own server sum (party_dues_card.jod)."""
import party_dues_card

from . import kit
from .kit import F, b, cols, open_link

DUES = "/api/simple-reports/company/total-party-dues"
M = "money2"
LOAN = (("principal_due", "Loan principal due"), ("interest_due", "Loan interest due"), ("other_due", "Other due (opening / other payments)"))
HOW = ["Every figure is the party's own ledger, from the beginning to today — same as his Ledger and the Dues & Advance Book.",
       "Status = Paid − (Bill − TDS) · minus = DUE (we have to pay) · plus = ADVANCE (they hold our money)",
       "Bill = bills + challans not yet billed (maal aaya, bill baaki) + opening due + salary earned + loan principal + loan interest. Paid = money paid + advance + salary recovery + opening advance.",
       "TDS (to Govt) = Individual TDS cut on a bill, a payment or a salary. It goes to the Govt, not to the party, so it is not owed to him.",
       "Lender: Due = loan principal due + loan interest due (+ other). Totals add dues and advance separately, never netted — Total Dues is the card.", "Party Summary / Credit Analysis are a different basis: gross bill-wise payables (no un-billed challans, advance shown apart) — so their totals differ."]


def words(count, one="party", more="parties"):
    return f"{count} {one if count == 1 else more}"


async def load(ask, party_types=None):
    """The website's own answer for the chosen sites / types; then the search box, exactly as the screen narrows it."""
    types = party_types if party_types is not None else ask["party_types"]
    data = await ask.reader.get(DUES, {"sites": ",".join(ask["sites"]), "party_types": ",".join(types)})
    ask.period = kit.as_of_words(data["as_of"])
    word = (ask.chosen.get("q") or "").lower()
    kinds = data["party_types"]
    if word or ask["sites"]:
        kept = []
        for kind in kinds:
            people = [p for p in kind["individuals"] if word in p["party_name"].lower()]
            if people:   # the screen drops a type that has nobody left
                kept.append({**kind, "individuals": people, "subtotal": party_dues_card.jod([p["subtotal"] for p in people]) if word else kind["subtotal"]})
        kinds = kept
    grand = party_dues_card.jod([p["subtotal"] for k in kinds for p in k["individuals"]]) if word else data["grand_total"]
    return data, kinds, grand


async def say(ask):
    await ask.say("party_types", "All Party Types")
    await ask.say("sites", "All Sites")
    if ask.chosen.get("q"):
        await ask.say("q")


def passing(ask, **more):
    return {"sites": ",".join(ask["sites"]), "q": ask.chosen.get("q"), **more}


def grand_tiles(total):
    items = [b.tile(f"Total Dues · {words(total['dues_count'])}", total["dues"], M, "rose"),
             b.tile(f"Advance with them · {total['advance_count']} (not netted)", total["advance"], M, "green"),
             b.tile("TDS (to Govt)", total["tds_total"], M, "gold")]
    if "principal_due" in total:
        items += [b.tile("Loan principal due", total["principal_due"], M, "teal"), b.tile("Loan interest due", total["interest_due"], M, "teal")]
    return b.tiles(items)


def how(data, tds):
    unread = ", ".join(u["party_name"] for u in data.get("unread") or [])
    return [b.heading("How this is counted"), b.bullets([*HOW, f"TDS in this view: {kit.rupees(tds)}.",
                                                         f"Not counted, ledger could not be read: {unread}" if unread else None])]


async def card(ask):
    await say(ask)
    data, kinds, grand = await load(ask)
    people = sum(len(k["individuals"]) for k in kinds)
    lender = any("principal_due" in k["subtotal"] for k in kinds)
    head = cols(("type", "Party Type"), ("parties", "Parties", "count"), ("bill", "Bill", M), ("tds", "TDS (to Govt)", M), ("paid", "Paid", M),
                ("dues", "Dues", M), ("advance", "Advance", M), *([("principal", "Loan principal due", M), ("interest", "Loan interest due", M)] if lender else []))
    line = lambda t: {"bill": t["bill_total"], "tds": t["tds_total"], "paid": t["pay_total"], "dues": t["dues"], "advance": t["advance"],
                      **({"principal": t.get("principal_due"), "interest": t.get("interest_due")} if lender else {})}
    rows = [{"type": k["label"], "parties": len(k["individuals"]), **line(k["subtotal"]),
             "_open": open_link("total-party-dues.type", k["label"], **passing(ask, type=k["party_type"]))} for k in kinds]
    title = "Grand Total — " + (", ".join(k["label"] for k in kinds) if ask["party_types"] else "All Party Types")
    return b.section("total-party-dues", "Total Party Dues — All Types", f"{words(people)} across {words(len(kinds), 'type', 'types')} · as of {data['as_of']}, from the beginning", [
        b.heading(title), grand_tiles(grand),
        b.table("Party types", head, rows, {"type": f"{words(len(kinds), 'Type', 'Types')} · {words(people, 'Party', 'Parties')}", "parties": people, **line(grand)},
                "Dues and advance are two figures, never netted."),
        *how(data, grand["tds_total"])])


def person_row(p, no, lender):
    s = p["subtotal"]
    return {"no": no, "party": p["party_name"], "bill": s["bill_total"], "tds": s["tds_total"], "paid": s["pay_total"], "status": s["status"], "remark": s["remarks"],
            "sites": len(p["rows"]), **({"principal": s.get("principal_due"), "interest": s.get("interest_due"), "other": s.get("other_due")} if lender else {})}


async def kind(ask):
    """One party type: every individual of it, 100 at a time."""
    if not ask["type"]:   # opened without a type: say so (as the ledger does without a party), never a server error
        return b.section("total-party-dues.type", "Total Party Dues", "Select a party type", [b.note("Select a party type")])
    data, kinds, _ = await load(ask, [ask["type"]])
    # The type's name from the website's own answer (like its screen): no Party Types master right is needed to open a type.
    await ask.say("type", own={k["party_type"]: k["label"] for k in kinds})
    await ask.say("sites", "All Sites")
    if ask.chosen.get("q"):
        await ask.say("q")
    if not kinds:
        return b.section("total-party-dues.type", ask.words[0]["text"], "No data found", [b.note("No data found")])
    k = kinds[0]
    total, lender = k["subtotal"], "principal_due" in k["subtotal"]
    everyone = [{**person_row(p, i + 1, lender), "_open": open_link("total-party-dues.party", p["party_name"], type=k["party_type"], party=p["party_id"],
                                                                    sites=",".join(ask["sites"]))} for i, p in enumerate(k["individuals"])]
    rows, page = ask.rows(everyone)   # the search was already applied to the people, not to the cells
    table = b.table(f"{k['label']} · {words(len(everyone))}", cols(
        ("no", "#", "count"), ("party", "Party"), ("bill", "Bill", M), ("tds", "TDS (to Govt)", M), ("paid", "Paid", M), ("status", "Status", M), ("remark", "Remark"),
        *([("principal", "Loan principal due", M), ("interest", "Loan interest due", M), ("other", "Other due", M)] if lender else []), ("sites", "Sites", "count")), rows,
        {"party": "Total", "bill": total["bill_total"], "tds": total["tds_total"], "paid": total["pay_total"],
         **({"principal": total.get("principal_due"), "interest": total.get("interest_due"), "other": total.get("other_due")} if lender else {})},
        "Status: minus = DUE (we have to pay), plus = ADVANCE (they hold our money). The type's Dues and Advance are in the tiles above; they are never netted.")
    table["page"] = page
    tiles = [b.tile(f"Dues · {words(total['dues_count'])}", total["dues"], M, "rose"), b.tile(f"Advance · {total['advance_count']} (not netted)", total["advance"], M, "green"),
             b.tile("TDS (to Govt)", total["tds_total"], M, "gold")]
    if lender:
        tiles += [b.tile("Principal due", total["principal_due"], M, "teal"), b.tile("Interest due", total["interest_due"], M, "teal")]
    return b.section("total-party-dues.type", k["label"], f"{words(len(everyone))} · as of {data['as_of']}, from the beginning", [b.tiles(tiles), table])


def detail(row, labels):
    """One line of a party (a site, or all his sites): the screen's own detail card."""
    out = [("Bill (ledger bill side)", row["bill_total"]), ("TDS (to Govt)", row.get("tds_total") or 0), ("Paid", row["pay_total"]), ("Status", row["status"])]
    tiles = [b.tile(label, value, M) for label, value in out] + [b.tile("Remark", row["remarks"], "text")]
    if "principal_due" in row:
        tiles += [b.tile(label, row[key], M, "teal") for key, label in LOAN]
    blocks = [b.tiles(tiles)]
    for title, parts, names in (("Bill side, from his ledger", row.get("bill_parts"), labels[0]), ("Paid side, from his ledger", row.get("pay_parts"), labels[1])):
        if parts:
            blocks.append(b.table(title, cols(("part", "Part"), ("amount", "Amount", M)),
                                  [{"part": names.get(key) or key.replace("_", " ").title(), "amount": value} for key, value in parts.items()]))
    r = kit.rupees
    blocks.append(b.facts([("Status = Paid − (Bill − TDS)", f"{r(row['pay_total'])} − ({r(row['bill_total'])} − {r(row.get('tds_total') or 0)}) = {r(row['status'])}"),
                           ("Due = Principal + Interest + Other", f"{r(row['principal_due'])} + {r(row['interest_due'])} + {r(row['other_due'])} = {r(-row['status'])}")
                           if "principal_due" in row else ("", "")], "Reconciliation"))
    if (row.get("tds_total") or 0) > 0:
        blocks.append(b.note(f"{r(row['tds_total'])} TDS was cut for this party at this site. It goes to the Govt (TDS deposit), not to the party."))
    return blocks


async def person(ask):
    """One individual: his total, then each of his sites with the bill side and the paid side of his ledger."""
    await ask.say("sites", "All Sites")
    if not ask["type"] or not ask["party"]:
        return b.section("total-party-dues.party", "Total Party Dues", "Select a party", [b.note("Select a party type and a party")])
    data, kinds, _ = await load(ask, [ask["type"]])
    found = next((p for k in kinds for p in k["individuals"] if p["party_id"] == ask["party"]), None)
    if not found:
        raise kit.HTTPException(400, "This report could not be read: this party is not in the list for these filters.")
    label = kinds[0]["label"]
    labels = (data.get("bill_labels") or {}, data.get("paid_labels") or {})
    pages = [b.entity(r["site_id"] or "none", r["site_name"], f"{found['party_name']} · {label}", detail(r, labels), r["remarks"]) for r in found["rows"]]
    return b.section("total-party-dues.party", found["party_name"], f"{label} · {words(len(found['rows']), 'site', 'sites')} · as of {data['as_of']}, from the beginning",
                     [*detail(found["subtotal"], labels)], pages, "Site")


TYPES = F("party_types", "Types", "multi", "party-types", "Koi type na chuno = All Party Types.")
SITES = F("sites", "Sites", "multi", "sites", "Koi site na chuno = All Sites.")
SEARCH = F("q", "Search party", "text", about="Party ke naam me dhoondhta hai; total bhi usi ke hisaab se aata hai (website jaisa).")
TYPE = F("type", "Party Type", "one", "party-types", hidden=True)
GROUP = {"group": "total-party-dues", "website": "Company Insights → card 'Total Dues (All Party Types)'", "rights": ["reports.simple_reports.view"], "source": [DUES]}

REPORTS = [
    {**GROUP, "id": "total-party-dues", "name": "Total Party Dues", "read": card, "filters": [TYPES, SITES, SEARCH],
     "levels": ["Company (card)", "Individual type", "Individual", "Site"],
     "meaning": "Har party ka apna ledger, shuru se aaj tak: kis ko kitna dena baaki hai (Dues) aur kis ke paas hamara kitna advance pada hai (Advance).",
     "intent": "Roz dekhna ki bazaar me kul kitna dena hai, kis type me sabse zyada, aur lender ka principal aur interest kitna baaki hai.",
     "understand": "Dues aur Advance do alag number hain, kabhi aapas me ghataye nahi jaate. Status = Paid − (Bill − TDS): minus = DUE, plus = ADVANCE. "
                   "TDS (to Govt) party ko dena nahi hota, Govt ko jaata hai. Lender ka Due = Loan principal due + Loan interest due (+ Other). "
                   "Yeh card hamesha 'shuru se aaj tak' hai; tareekh ka filter is par nahi lagta (website jaisa). Card = types ka jod = Individuals ka jod = Dues & Advance Book.",
     "errors": "Kisi party ka ledger na padha ja sake to uska naam 'Not counted' line me aata hai. 'Report check' me: card = types ka jod = Individuals ka jod."},
    {**GROUP, "id": "total-party-dues.type", "name": "Total Party Dues · one Individual type", "read": kind, "child_of": "total-party-dues",
     "filters": [TYPE, SITES, SEARCH, *[f for f in kit.PAGING if f["key"] != "q"]], "levels": ["Individual type", "Individual"],
     "meaning": "Ek party type (jaise Supplier, Lender, Staff) ke saare Individuals: Bill, TDS (to Govt), Paid, Status aur Remark.",
     "intent": "Dekhna ki us type me kaun-kaun DUE me hai aur kaun ADVANCE me.",
     "understand": "Har line us party ke apne ledger ka jod hai. Type ka Dues = sirf DUE walon ka jod; Advance = sirf ADVANCE walon ka jod. Lender me principal / interest alag.",
     "errors": "Type me koi na ho to 'No data found'."},
    {**GROUP, "id": "total-party-dues.party", "name": "Total Party Dues · one Individual", "read": person, "child_of": "total-party-dues.type",
     "filters": [TYPE, F("party", "Party", "one", "parties", hidden=True), SITES], "levels": ["Individual", "Site"],
     "meaning": "Ek Individual ka poora haal: uski har site par Bill, TDS, Paid, Status; aur ledger ke bill side aur paid side ke tukde.",
     "intent": "Kisi ek party se baat karne se pehle uska poora hisaab ek jagah dekhna.",
     "understand": "Status = Paid − (Bill − TDS). Lender ke liye Due = Principal + Interest + Other. Site ke lines ka jod = upar ka total.",
     "errors": "Party in filters me na mile to saaf line: 'this party is not in the list for these filters'."},
]


async def check(run, reader):
    """Card = types added = individuals added = Dues & Advance Book, and pipeline = website."""
    section = await run("total-party-dues", {})
    site = await reader.get(DUES, {})
    grand, c = site["grand_total"], kit.checked
    table = next(x for x in section["blocks"] if x["type"] == "table")
    people = [p["subtotal"] for k in site["party_types"] for p in k["individuals"]]
    out = [c("Total Dues: pipeline = website", table["total"]["dues"], grand["dues"]),
           c("Advance: pipeline = website", table["total"]["advance"], grand["advance"]),
           c("Total Dues: party types added = card", round(sum(r["dues"] for r in table["rows"]), 2), grand["dues"]),
           c("Advance: party types added = card", round(sum(r["advance"] for r in table["rows"]), 2), grand["advance"]),
           c("Total Dues: every individual in DUE added = card", round(sum(-p["status"] for p in people if p["remarks"] == "DUE"), 2), grand["dues"]),
           c("Advance: every individual in ADVANCE added = card", round(sum(p["status"] for p in people if p["remarks"] == "ADVANCE"), 2), grand["advance"])]
    if "principal_due" in grand:
        lenders = [p for p in people if "principal_due" in p and p["remarks"] == "DUE"]
        out.append(c("Lenders: principal due + interest due + other due = their dues",
                     round(sum(p["principal_due"] + p["interest_due"] + p["other_due"] for p in lenders), 2), round(sum(-p["status"] for p in lenders), 2)))
    book = await reader.maybe("/api/dues-advance-book", {"show": "all", "sort": "amount"})   # same read as the Dues Book report (website defaults)
    if book:   # only for a person who may open the Dues & Advance Book
        out += [c("Total Dues: card = Dues & Advance Book", grand["dues"], book["summary"]["dues"]),
                c("Advance: card = Dues & Advance Book", grand["advance"], book["summary"]["advance"])]
    return out


CHECKS = {"total-party-dues": check}
