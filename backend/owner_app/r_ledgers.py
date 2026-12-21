"""Individual ledgers: the ledger of one Individual of any type (/ledgers), and the Monthly Lender Statements (/loans/statements).
Every figure is the website endpoint's own figure; the cards, their order and their words are the website screen's."""
from fastapi import HTTPException

from . import kit
from .kit import F, b, cols, open_link

M = "money2"
LEDGER = "/api/ledgers"
LENDER = "/api/lender-statements"
OPENING = {"opening_salary_arrears": "Opening salary arrears", "opening_staff_advance": "Opening staff advance", "opening_loan_principal": "Opening loan principal",
           "opening_loan_interest_due": "Opening interest payable", "opening_loan_interest_credit": "Opening prepaid interest"}
TYPES = {"bill": "Invoice", "payment": "Payment", "payment_reversal": "Payment reversal", "withholding": "Individual TDS withheld · noncash",
         "retention_release": "Retention release · noncash", "tax_remittance": "Individual TDS deposited", "challan": "Challan", "challan_unbilled": "Challan · bill baaki", "salary_due": "Salary entitlement",
         "salary_payment": "Salary payment", "salary_payment_reversal": "Salary payment reversal", "advance": "Advance paid", "advance_refund": "Advance refund",
         "advance_refund_reversal": "Advance refund reversal", "advance_recovery": "Advance recovered · noncash", "advance_recovery_reversal": "Advance recovery reversal · noncash",
         "salary_recovery": "Salary recovery · noncash", "salary_recovery_reversal": "Salary recovery reversal · noncash", "loan_drawdown": "Loan received",
         "loan_drawdown_reversal": "Drawdown reversal", "interest_accrual": "Interest accrued", "loan_payment": "Loan repayment", "loan_payment_reversal": "Repayment reversal",
         "loan_interest_refund": "Interest refund", "payment_tds": "Individual TDS deposited", "payment_tds_reversal": "Individual TDS reversal",
         "salary_tds": "Salary · Individual TDS deposited", "salary_tds_reversal": "Salary · Individual TDS reversal"}
CARDS = [("cash_paid_net", "Net cash paid", "Payments minus refunds"), ("held_retention", "Held retention", "Not a second expense"),
         ("withholding_due", "Tax payable", "Separate from supplier cash"), ("salary_payable", "Salary payable", "Entitlement − recovery − paid"),
         ("advance_outstanding", "Advance outstanding", "Staff owes · asset"), ("salary_entitled", "Salary entitlement", "This period"),
         ("salary_recovered_net", "Recovered from salary", "Advance recovery · noncash"), ("salary_paid_net", "Salary paid", "Net of reversals"),
         ("principal_outstanding", "Principal outstanding", "Loan principal owed"), ("interest_accrued_unpaid", "Interest unpaid", "Earned, not yet paid"),
         ("prepaid_interest", "Prepaid interest", "Interest paid ahead · asset"), ("interest_accrued", "Interest accrued", "This period"),
         ("interest_paid_net", "Interest paid", "Net of refunds/reversals")]


def type_label(kind):
    kind = kind or ""
    return OPENING.get(kind) or ("Opening position" if kind.startswith("opening") else TYPES.get(kind) or kind.replace("_", " "))


def side(value):
    return "Settled" if abs(float(value or 0)) < 0.005 else "Dr — We Owe" if value > 0 else "Cr — They Owe"


def ledger_span(ask):
    """The page opens on 'This FY'; 'All Time' sends no dates."""
    if ask["all_time"]:
        return None, ask["date_to"]
    return ask["date_from"] or kit.fy_start().isoformat(), ask["date_to"] or kit.today().isoformat()


async def ledger(ask):
    start, end = ledger_span(ask)
    ask.period = kit.period_words(start, end) if start and end else {"kind": "as_of", "from": start, "to": end, "text": f"{start or 'All dates'} → {end or 'All dates'}"}
    await ask.say("sites", "All Sites")
    if not ask["party"]:
        return b.section("ledger", "Ledgers", "Select a party", [b.note("Select a party to view the ledger")])
    limit = max(1, min(int(ask["limit"] or kit.PAGE), kit.MOST))
    offset = max(0, int(ask["offset"] or 0)) // limit * limit
    data = await ask.reader.get(f"{LEDGER}/{ask['party']}", {"include_links": "true", "from_date": start, "to_date": end, "site_ids": ",".join(ask["sites"]),
                                                             "page": offset // limit + 1, "page_size": limit, "newest_first": "true" if ask["newest"] else None})
    party, s, r = data["party"], data["summary"], kit.rupees
    ask.words.insert(0, {"key": "party", "label": "Party", "value": ask["party"], "text": party["name"]})
    closing = s.get("closing_balance") or 0
    due, adv = s.get("due_amount", max(closing, 0)), s.get("advance_amount", max(-closing, 0))
    state = s.get("settlement_status") or ("DUE" if closing > 0 else "ADVANCE" if closing < 0 else "SETTLED")
    head = b.headline({"DUE": "Amount Due", "ADVANCE": "Advance Paid"}.get(state, "Status"), due if state == "DUE" else adv if state == "ADVANCE" else 0, M,
                      {"DUE": "▲ We owe them", "ADVANCE": "▼ They owe us"}.get(state, "Net balance zero"))
    tiles = b.tiles([b.tile("Opening Balance", s["opening_balance"], M, sub=side(s["opening_balance"])), b.tile("Debits (Dr)", s["total_debit"], M, sub="Liability increases / contras"),
                     b.tile("Credits (Cr)", s["total_credit"], M, sub="Payments / noncash reductions"),
                     *[b.tile(label, s[key], M, sub=sub) for key, label, sub in CARDS if s.get(key) is not None],
                     b.tile("Closing Balance", abs(closing), M, "rose" if closing >= 0 else "green", side(closing))], "Account Summary")
    sites = f"{len(ask['sites'])} selected site(s)" if ask["sites"] else "All accessible sites"
    facts = [("Displayed", f"{start or 'All dates'} → {end or 'All dates'} · {sites}"),
             ("Balance proof", f"{r(s['opening_balance'])} + {r(s['total_debit'])} − {r(s['total_credit'])} = {r(s['closing_balance'])} · {data['reconciliation']['status']}"
              if data.get("reconciliation") else ""),
             ("Interest accrued to", b.fmt(s["interest_accrued_to"], "date") if s.get("interest_accrued_to") else ""),
             *[(loan["loan_no"], f"principal {r(loan['principal_outstanding'])} + interest {r(loan['interest_accrued_unpaid'])} − prepaid {r(loan['prepaid_interest'])} = "
                                 f"{r(loan['engine_balance'])} · ledger {r(loan['ledger_balance'])}" + (f" · difference {r(loan['difference'])}" if loan.get("difference") else " · matched"))
               for loan in s.get("loan_positions") or []]]
    rows = [{"date": e["date"], "ref": e.get("ref_no"), "type": type_label(e.get("type")), "site": e.get("site_name"),
             "event": (e.get("description") or "") + (f" · {r(e['effect_amount'])}" if e.get("effect_amount") is not None else ""),
             "debit": e["debit"] or None, "credit": e["credit"] or None, "balance": abs(e.get("balance") or 0),
             "side": "Dr" if (e.get("balance") or 0) > 0 else "Cr" if (e.get("balance") or 0) < 0 else "", "remarks": e.get("remarks")} for e in data["entries"]]
    total = data.get("total_entries", len(rows))
    table = b.table(f"Transactions ({total})", cols(("date", "Date", "date"), ("ref", "Reference"), ("type", "Type"), ("site", "Site"), ("event", "Source / event"), ("debit", "Debit", M),
                                                  ("credit", "Credit", M), ("balance", "Balance", M), ("side", "Dr / Cr"), ("remarks", "Remarks")), rows,
                    {"date": "Total", "debit": s["total_debit"], "credit": s["total_credit"]})
    table["page"] = {"offset": offset, "limit": limit, "total": total, "more": bool(data.get("has_more")), "search": ""}
    return b.section("ledger", party["name"], f"{kit.human(party.get('party_type'))} · {total} transactions", [
        head, tiles, b.note(data["basis"]) if data.get("basis") else None, b.facts(facts),
        *[b.note(w["reason"]) for w in data.get("missing_history") or [] if isinstance(w, dict) and w.get("reason")],
        table if rows else b.note("No transactions for these filters.")])


# ── Monthly Lender Statements ──

def banner(data, meta):
    saved, schedule = data.get("saved"), meta.get("schedule") or ""
    if data.get("in_progress"):
        return "This month is still running", f"Figures are up to today. {schedule}."
    if meta.get("full_company") is False:
        return "Live figures for your sites", f"{schedule}. This view always shows today’s figures for the loans of your sites."
    if saved and saved.get("changed_since"):
        made = "automatically" if saved["mode"] == "auto" else f"by {saved['by']}"
        return "Entries changed after this statement was made", f"Made {made} on {saved['generated_at'][:10]} (v{saved['version']}). The figures below are today’s figures."
    if saved:
        made = "automatically on the 1st" if saved["mode"] == "auto" else f"by {saved['by']}"
        return "Up to date ✓", f"Made {made} · {saved['generated_at'][:10]} · v{saved['version']}" + (" · copy saved off-server" if saved.get("off_server") else "") + "."
    return "Not saved yet", f"{schedule}. You can still view this month’s figures now."


async def months(ask):
    """Without a month: the website's own first month (the last finished month when it is in the list, else the newest)."""
    meta = await ask.reader.get(f"{LENDER}/months")
    names = ask.offer("month", [{"id": m["month"], "name": m["label"] + (" · running" if m["in_progress"] else "")} for m in meta["months"]])
    if not meta["months"]:
        return meta, None, names
    auto = meta.get("auto_month")
    return meta, ask["month"] or (auto if any(m["month"] == auto for m in meta["months"]) else meta["months"][0]["month"]), names


def loan_row(loan):
    neg = lambda v: -v if v else 0
    if not loan["verified"]:
        return {"who": loan["lender"], "loan": f"{loan['loan_no']} · {loan['loan_name']}", "check": "Not certified", "note": loan.get("reason")}
    return {"who": loan["lender"], "loan": f"{loan['loan_no']} · {loan['loan_name']}" + (f" · {loan['site']}" if loan.get("site") else ""), "rate": f"{loan['rate']}%",
            "opening": loan["opening"]["owed"], "received": loan["principal_drawn"], "repaid": neg(loan["principal_repaid"]), "interest": loan["interest_for_month"],
            "interest_paid": neg(loan["interest_paid"]), "closing": loan["closing"]["owed"], "check": "Ties" if loan["checks"]["passed"] else "Check", "note": ""}


async def statements(ask):
    meta, month, names = await months(ask)
    if not month:
        return b.section("lender-statements", "Monthly Lender Statements", "No loans yet", [b.note("No loans yet. Statements appear here from the month of your first loan.")])
    ask.words.append({"key": "month", "label": "Month", "value": month, "text": names.get(month, month)})
    data = await ask.reader.get(f"{LENDER}/{month}")
    ask.period = kit.period_words(data["period"]["from"], data["period"]["to"])
    t, (title, text) = data["totals"], banner(data, meta)
    if not data["loans"]:
        return b.section("lender-statements", "Monthly Lender Statements", data["label"], [b.facts([(title, text)]), b.note(f"No loan was running in {data['label']}.")])
    rows = [{**loan_row(loan), "_open": open_link("lender-statements.loan", loan["lender"], month=month, loan=loan["loan_id"])} for loan in data["loans"]]
    return b.section("lender-statements", "Monthly Lender Statements", f"{data['label']} · every loan’s money in, money out and day-wise interest", [
        b.facts([(title, text)]),
        b.tiles([b.tile("Loans", t["loans"], "count", "teal", f"{t['verified']}/{t['loans']} tie to paise"), b.tile("Opening owed", t["opening_owed"], M),
                 b.tile("Money received", t["principal_drawn"], M), b.tile("Principal repaid", -t["principal_repaid"] or 0, M), b.tile("Interest this month", t["interest_for_month"], M),
                 b.tile("Interest paid", -t["interest_paid"] or 0, M), b.tile("Closing owed", t["closing_owed"], M, "rose")]),
        b.table("Loans", cols(("who", "Lender"), ("loan", "Loan"), ("rate", "Rate"), ("opening", "Opening owed", M), ("received", "Received", M), ("repaid", "Repaid", M),
                              ("interest", "Interest", M), ("interest_paid", "Interest paid", M), ("closing", "Closing owed", M), ("check", "Check"), ("note", "Note")), rows),
        b.note("Minus = paid off (reduces what you owe). Owed = principal + unpaid interest − prepaid interest credit."
               + ("" if meta.get("full_company") is not False else " You see only the loans of your sites."))])


async def statement(ask):
    """One loan of one month: the website's 'View' popup."""
    data = await ask.reader.get(f"{LENDER}/{ask['month']}")
    ask.period = kit.period_words(data["period"]["from"], data["period"]["to"])
    loan = next((x for x in data["loans"] if x["loan_id"] == ask["loan"]), None)
    if not loan:
        raise HTTPException(400, "This report could not be read: this loan is not in the statement of this month.")
    title, sub = loan["lender"], f"{loan['loan_no']} · {loan['loan_name']}" + (f" · {loan['site']}" if loan.get("site") else "")
    if not loan["verified"]:
        return b.section("lender-statements.loan", title, sub, [b.note(loan.get("reason") or "Not certified")])
    base = 360 if "360" in str(loan.get("day_count") or "") else 365
    r = kit.rupees
    parts = [("Opening owed", loan["opening"]["owed"]), ("+ Received", loan["principal_drawn"]), ("− Principal repaid", -loan["principal_repaid"]), ("+ Interest", loan["interest_for_month"]),
             ("+ Carried forward", loan.get("interest_carried_forward") or 0), ("− Interest paid", -loan["interest_paid"])]
    working = [{"span": f"{b.fmt(s['from'], 'date')} → {b.fmt(s['to'], 'date')}", "days": s["days"], "principal": s["principal"], "rate": f"{s['rate']}%",
                "working": f"{r(s['principal'])} × {s['rate']}% × {s['days']}/{base}", "interest": s["interest"]} for s in loan["interest_working"]]
    if loan.get("interest_rounding"):
        working.append({"span": "Rounding / dated adjustment", "interest": loan["interest_rounding"]})
    return b.section("lender-statements.loan", title, f"Lender statement · {data['label']} · {sub}", [
        b.tiles([b.tile("Principal base", loan["opening"]["principal"], M, sub=f"Approved {r(loan['approved_principal'])}"),
                 b.tile("Current rate", f"{loan['rate']}% a year", "text", sub=f"{loan['day_count']} · {loan['frequency']}"),
                 b.tile("Interest this month", loan["interest_for_month"], M, "gold", f"Next due {b.fmt(loan['next_due_date'], 'date')}" if loan.get("next_due_date") else ""),
                 b.tile("Cash paid to lender", loan["cash_paid"], M, "green", f"Principal {r(loan['principal_repaid'])} + interest {r(loan['interest_paid'])}")]),
        b.table("Opening → closing", cols(("balance", "Balance"), ("opening", "Opening", M), ("closing", "Closing", M)),
                [{"balance": label, "opening": loan["opening"][key], "closing": loan["closing"][key]}
                 for label, key in (("Principal", "principal"), ("Unpaid interest", "interest_unpaid"), ("Prepaid interest credit", "prepaid_interest"))],
                {"balance": "Total owed", "opening": loan["opening"]["owed"], "closing": loan["closing"]["owed"]}),
        b.table("Money in & out (dated)", cols(("date", "Date", "date"), ("entry", "Entry"), ("principal", "Principal", M), ("interest", "Interest", M), ("amount", "Amount", M)),
                [{k: m.get(k) for k in ("date", "entry", "principal", "interest", "amount")} for m in loan["movements"]]) if loan["movements"]
        else b.note("No money moved on this loan this month."),
        b.table("Day-wise interest working", cols(("span", "From → To"), ("days", "Days", "count"), ("principal", "Principal", M), ("rate", "Rate"), ("working", "Working"),
                                                  ("interest", "Interest", M)), working,
                {"span": "Interest for the month", "days": sum(s["days"] for s in loan["interest_working"]), "interest": loan["interest_for_month"]},
                f"Interest = Principal × Rate × Days ÷ {base}. A new line starts whenever the principal or the rate changes."),
        b.facts([("Principal and total owed tie exactly to the paise" if loan["checks"]["passed"] else "Does not tie — please review",
                  " ".join(f"{label} {r(abs(value))}" for i, (label, value) in enumerate(parts) if i == 0 or value) + f" = Closing owed {r(loan['closing']['owed'])}")])])


# ── The report list ──

SITES = F("sites", "Sites", "multi", "sites", "Koi site na chuno = All Sites.")
L_GROUP = {"group": "ledgers", "website": "/loans/statements", "rights": ["finance.loan.view"]}
REPORTS = [
    {"id": "ledger", "group": "ledgers", "name": "Individual ledger (har type)", "website": "/ledgers", "rights": ["operations.ledgers.view"], "read": ledger,
     "source": [f"{LEDGER}/{{party_id}}"],
     "filters": [kit.need(F("party", "Party", "one", "parties", "Zaroori. Kisi bhi type ka Individual: Supplier, Contractor, Labour, Lender, Staff ya koi bhi. List ko `type` se chhota kar sakte ho "
                                                               "(website par 'Party type').")), SITES,
                 F("date_from", "From", "date", about="Khaali = is financial year ki 1 April ('This FY')."), F("date_to", "To", "date", about="Khaali = aaj."),
                 F("all_time", "All Time", "flag", about="1 = shuru se; `date_from` nahi lagta.", default=False),
                 F("newest", "Newest first", "flag", about="Guide 5.0 parity: website ka 'Newest first' — 1 = sabse nayi entry upar.", default=False),
                 *[f for f in kit.PAGING if f["key"] != "q"]],
     "levels": ["Individual", "Entry (100 per page)"],
     "meaning": "Ek Individual (Supplier, Subcontractor, Labour, Lender, Staff ya koi bhi type) ka poora khaata: opening, har Debit / Credit entry, chalta balance, closing.",
     "intent": "Kisi ek party ka poora len-den aur aaj ka baaki dekhna.",
     "understand": "Opening Balance + Debits − Credits = Closing Balance (proof ki line me likha aata hai). Plus (Dr) = hum par dena; minus (Cr) = unke paas hamara advance. "
                   "Staff ke liye Salary payable / Advance outstanding ke card; Lender ke liye Principal outstanding / Interest unpaid / Prepaid interest ke card aur har loan ka milaan. "
                   "Supplier ke liye Net cash paid / Held retention / Tax payable (Individual TDS; yeh Govt ko jaata hai).",
     "errors": "Party na chuni ho to 'Select a party'. Adhoora itihaas ho to website ki chetavni ki line. Report check: opening + debit − credit = closing; cards = website."},
    {**L_GROUP, "id": "lender-statements", "name": "Lender Statements (monthly)", "read": statements, "source": [f"{LENDER}/months", f"{LENDER}/{{month}}"],
     "filters": [F("month", "Month", "one", None, "Statement ki apni list (jis mahine se pehla loan hai). Khaali = pichhla poora mahina.", web="haan — pehle loan ke mahine se aaj tak, har mahina")],
     "levels": ["Month", "Loan"],
     "meaning": "Har mahine ka lender statement: har loan ka opening owed, mila paisa, lautaya principal, mahine ka byaaj, diya byaaj, closing owed.",
     "intent": "Lender ko dene wala mahine ka hisaab; aur yeh ki har loan paise-paise mil raha hai.",
     "understand": "Owed = principal + unpaid interest − prepaid interest credit. Minus = chukaya gaya. 'Ties' = us loan ka hisaab paise tak milta hai. Chalta mahina 'still running' dikhata hai.",
     "errors": "Loan na ho to 'No loans yet'. Jo loan certify nahi ho saka uski wajah line me aati hai. Report check: loans ka jod = totals."},
    {**L_GROUP, "id": "lender-statements.loan", "name": "Lender Statement · one loan", "read": statement, "source": [f"{LENDER}/{{month}}"], "child_of": "lender-statements",
     "filters": [F("month", "Month", "text", hidden=True), F("loan", "Loan", "text", hidden=True)], "levels": ["Loan"],
     "meaning": "Ek loan ka mahine ka statement: opening → closing, tareekh-wise paisa, din-wise byaaj ka hisaab.", "intent": "Byaaj kaise bana, yeh din-din dekhna.",
     "understand": "Interest = Principal × Rate × Days ÷ 365 (ya 360). Opening owed + Received − Principal repaid + Interest − Interest paid = Closing owed.",
     "errors": "Loan us mahine me na ho to saaf line."},
]


async def check_ledger(run, reader):
    people = (await reader.get("/api/parties", {"limit": 1}))["data"]
    if not people:
        return []
    pid, c = people[0]["id"], kit.checked
    section = await run("ledger", {"party": pid, "all_time": "1"})
    site = await reader.get(f"{LEDGER}/{pid}", {"include_links": "true", "page": 1, "page_size": 100})
    s = site["summary"]
    tiles = {t["label"]: t["value"] for x in section["blocks"] if x["type"] == "tiles" for t in x["items"]}
    out = [c("Debits (Dr): pipeline = website", tiles["Debits (Dr)"], s["total_debit"]), c("Credits (Cr): pipeline = website", tiles["Credits (Cr)"], s["total_credit"]),
           c("Closing Balance: pipeline = website", tiles["Closing Balance"], abs(s["closing_balance"])),
           c("Opening + Debits − Credits = Closing", round(s["opening_balance"] + s["total_debit"] - s["total_credit"], 2), s["closing_balance"])]
    if not site.get("has_more"):
        out += [c("Debits: every entry added = card", round(sum(e["debit"] or 0 for e in site["entries"]), 2), s["total_debit"]),
                c("Credits: every entry added = card", round(sum(e["credit"] or 0 for e in site["entries"]), 2), s["total_credit"])]
    return out


async def check_lender(run, reader):
    section = await run("lender-statements", {})
    tiles = next((x for x in section["blocks"] if x["type"] == "tiles"), None)
    if not tiles:
        return []
    table = next(x for x in section["blocks"] if x["type"] == "table")
    meta = await reader.get(f"{LENDER}/months")
    auto = meta.get("auto_month")
    month = auto if any(m["month"] == auto for m in meta["months"]) else meta["months"][0]["month"]
    site, c = await reader.get(f"{LENDER}/{month}"), kit.checked
    value = {t["label"]: t["value"] for t in tiles["items"]}
    good = [r for r in table["rows"] if r.get("closing") is not None]
    return [c("Closing owed: pipeline = website", value["Closing owed"], site["totals"]["closing_owed"]), c("Opening owed: pipeline = website", value["Opening owed"], site["totals"]["opening_owed"]),
            c("Closing owed: loans added = total", round(sum(r["closing"] for r in good), 2), site["totals"]["closing_owed"]),
            c("Interest this month: loans added = total", round(sum(r["interest"] for r in good), 2), site["totals"]["interest_for_month"])]


CHECKS = {"ledger": check_ledger, "lender-statements": check_lender}
