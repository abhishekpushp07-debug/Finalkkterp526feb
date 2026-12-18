"""App Phase 0, last website report screens: Payables, Receivables, Category Kharch, Owner Alerts, Audit Trail, Rate Intelligence, the three Insight
screens (Material Rates, Low Stock, Stock Table), Reports Hub and the seven Detailed Reports tabs not yet on the phone. Every figure is the website
address's own answer, read as the signed-in person; the phone only draws it."""
from fastapi import HTTPException

from . import kit, r_family, webshape
from . import regkit as rk
from .kit import F, b
from .views import c, count, money, table

M = "money2"
SITES = F("sites", "Sites", "multi", "sites", "Khaali = har site.")
DATES = [F("date_from", "From", "date", about="Khaali = website ka apna shuru."), F("date_to", "To", "date", about="Khaali = aaj.")]
right, ids = r_family.right, r_family.ids


def note_if_empty(rows, text="Is filter me kuch nahi."):
    return None if rows else b.note(text)


async def say_lists(ask, keys):
    """The chosen filters in words (a list of the website's own choices: their names)."""
    for key in keys:
        f = next(x for x in ask.spec["filters"] if x["key"] == key)
        if ask.chosen.get(key) in (None, "", []):
            continue
        own = {o["id"]: o["name"] for o in (f.get("choices") or ask.choices.get(key) or [])} if f["kind"] == "multi" and not f["list"] else None
        await ask.say(key, own=own or None)


# ── Outstanding Payables / Receivables (/outstanding/*) ──

async def payables(ask):
    await say_lists(ask, ["sites", "party_types"])
    data = await ask.reader.get("/api/outstanding/payables", {"site_ids": ids(ask["sites"]), "party_types": ids(ask["party_types"]),
                                                              "date_from": ask["date_from"], "date_to": ask["date_to"]})
    s, rows = data["summary"], data["data"]
    return b.section("outstanding.payables", "Outstanding Payables", "Kis party ko kitna dena baaki hai (bill − payment), kitne din se.", [
        b.tiles([b.tile("Total pending", s["total_pending"], M, "rose"), b.tile("Parties", s["total_parties"], "count")]),
        table(ask, "by_type", "By type", [c("type", "Type"), count("count", "Parties"), money("pending", "Pending")], data["by_type"]),
        table(ask, "data", "Parties", [c("party_name", "Party"), c("party_type", "Type"), c("sites", "Sites"), money("total_billed", "Billed"),
                                       money("total_paid", "Paid"), money("pending", "Pending"), c("oldest_pending_days", "Age (days)", "count")], rows,
              link=lambda r: kit.open_link("ledger", r["party_name"], party=r["party_id"]) if r.get("party_id") else None),
        note_if_empty(rows, "Kisi party ka kuch baaki nahi.")])


GOVT_BOXES = [("pending", "Govt pending"), ("recoverable_now", "Recoverable now"), ("tax_credit", "Tax credit"), ("refundable", "Refundable"),
              ("non_refundable", "Non-refundable (kharcha)"), ("retention_due", "Retention due"), ("retention_deferred", "Retention deferred"), ("te_held", "TE held")]


async def receivables(ask):
    await say_lists(ask, ["sites", "receivable_types"])
    data = await ask.reader.get("/api/outstanding/receivables", {"site_ids": ids(ask["sites"]), "receivable_types": ids(ask["receivable_types"]),
                                                                 "date_from": ask["date_from"], "date_to": ask["date_to"]})
    s, rows, govt = data["summary"], data["data"], data.get("govt") or {}
    boxes = govt.get("boxes") or {}
    return b.section("outstanding.receivables", "Outstanding Receivables", "Kis se kitna aana baaki hai: P2, party receivables aur Govt (RA bill).", [
        b.tiles([b.tile("Total pending", s["total_pending"], M, "teal"), b.tile("Entries", s["total_entries"], "count")]),
        b.tiles([b.tile(label, boxes[key], M) for key, label in GOVT_BOXES if key in boxes], "Govt") if boxes and not ask.chosen.get("table") else None,
        table(ask, "by_type", "By type", [c("type", "Type"), count("count", "Entries"), money("pending", "Pending")], data["by_type"]),
        table(ask, "data", "Receivables", [c("source", "Source"), c("type", "Type"), c("site", "Site"), money("expected", "Expected"), money("received", "Received"),
                                           money("pending", "Pending"), c("age_days", "Age (days)", "count")], rows),
        table(ask, "govt", "Govt bills (RA)", [c("receipt_no", "Receipt no."), c("ra_bill_no", "RA bill"), c("date", "Date", "date"), c("site", "Site"),
                                               money("expected", "Expected"), money("received", "Received"), money("tax_credit", "Tax credit"),
                                               money("non_refundable", "Non-refundable"), money("refundable", "Refundable"), money("retention_due", "Retention due"),
                                               money("retention_deferred", "Retention deferred"), money("pending", "Pending")], govt.get("bills") or [],
              link=rk.source_link) if govt.get("bills") else None,
        b.note(data["note"]) if data.get("note") and not ask.chosen.get("table") else None])


# ── Category Kharch Report (/category-kharch-report) ──

ENTRY = [c("category", "Category"), c("date", "Date", "date"), c("source", "Kahan se"), c("ref", "Ref"), c("wallet", "Wallet"), c("paid_to", "Naam"),
         c("site_name", "Site"), money("amount", "Amount"), c("remarks", "Remarks"), c("checking", "Checking")]
STATUS = {"checked": "Checked", "unchecked": "Unchecked", "flagged": "2nd Opinion", "rejected": "Rejected"}


def kharch_line(category, row):
    return {**row, "category": category, "checking": STATUS.get(row.get("checked_status"), row.get("checked_status") or "")}


def kharch_dates(ask):
    day = kit.today()
    out = ask["date_from"] or day.replace(day=1).isoformat(), ask["date_to"] or day.isoformat()
    ask.period = kit.period_words(*out)
    return out


def kharch_open(row: dict) -> dict | None:
    """W-44: the website's row link as the phone's own place: the Daily Kharch entry, or that wallet's ledger on that day."""
    link = (row.get("link") or "").partition("?")
    where, day = link[0].strip("/").split("/"), next((p[5:] for p in link[2].split("&") if p.startswith("date=")), None)
    if where[0] == "expenses":
        return rk.entry_link("expenses", where[-1], row.get("ref") or "")
    return kit.open_link("wallet-ledger", row.get("wallet") or "", wallet=where[-1], date_from=day, date_to=day) if where[:2] == ["roznamcha", "ledger"] else None


async def category_kharch(ask):
    date_from, date_to = kharch_dates(ask)
    data = await ask.reader.get("/api/daily-kharch/report", {"date_from": date_from, "date_to": date_to, "site_ids": ids(ask["sites"]),
                                                             "wallet_ids": ids(ask["wallets"]), "category_ids": ids(ask["categories"])})
    ask.offer("categories", [{"id": o["key"], "name": o["name"]} for o in data.get("category_options") or [] if o.get("key")])   # R-BUG-634: the website's own key
    await say_lists(ask, ["sites", "wallets", "categories"])
    t, pay = data["totals"], data.get("payments") or {"rows": [], "entries": 0, "total": 0}
    entries = [kharch_line(cat["category"], r) for cat in data["categories"] for r in cat.get("rows") or []]
    return b.section("category-kharch", "Category Kharch Report", "Daily Kharch + Wallet Spend, category-wise; har entry apni category me.", [
        b.tiles([b.tile("Kharch total", t["total"], M, "gold", f"{date_from} se {date_to}"), b.tile("Daily Kharch", t["daily_kharch"], M),
                 b.tile("Wallet Spend", t["wallet_spend"], M, "teal"), b.tile("Entries", t["entries"], "count"),
                 *([b.tile("Payment (wallet se individual ko; total me nahi)", pay["total"], M)] if pay.get("entries") else [])]),
        table(ask, "categories", "Categories", [c("category", "Category"), money("daily_kharch", "Daily Kharch"), money("wallet_spend", "Wallet Spend"),
                                                money("total", "Total"), count("entries", "Entries")], data["categories"]),
        table(ask, "entries", "Har entry", ENTRY, entries, link=kharch_open),
        table(ask, "payments", "Payment (wallet se individual ko; total me nahi)", ENTRY, [kharch_line("Payment (total me nahi)", r) for r in pay["rows"]],
              link=kharch_open) if pay.get("rows") else None,
        note_if_empty(entries, "Is period me koi kharcha nahi."), b.note(data["basis"]) if data.get("basis") and not ask.chosen.get("table") else None])


# ── Owner Alerts (/owner-alerts) ──

async def owner_alerts(ask):
    await ask.say("status")
    data = await ask.reader.get("/api/owner-alerts", {"status": ask["status"] or "open", "limit": 200})
    rows = [{**a, "seen_word": "Dekh liya" if a.get("seen") else "Naya", "change_word": kit.human(a.get("change"))} for a in data["alerts"]]
    return b.section("owner-alerts", "Owner Alerts", "Checked entry badli / hatayi gayi: kisne, kab, kitni rakam se kitni.", [
        b.tiles([b.tile("Naye red alert", data["open"], "count", "rose" if data["open"] else "green", "Dekhne baaki hain" if data["open"] else "Sab dekh liye"),
                 b.tile("Ab tak kul", data["total"], "count")]),
        table(ask, "alerts", "Alerts", [c("created_at", "Kab", "date"), c("label", "Entry"), c("number", "Number"), c("change_word", "Kya hua"),
                                        money("amount_old", "Pehle", None), money("amount_new", "Ab", None), c("site_name", "Site"), c("user_name", "Kisne badla"),
                                        c("checked_by_name", "Check kiya tha"), c("seen_word", "Dekha")], rows,
              link=lambda r: rk.entry_link(r.get("module"), r.get("record_id") if r.get("change") != "deleted" else None, r.get("number") or "")),
        note_if_empty(rows, "Koi naya alert nahi."), b.note("'Dekh liya' karna (website ka button) ek badlav hai: App Phase 0 me nahi; website par kijiye.")])


# ── Audit Trail (/audit-trail) ──

async def audit_trail(ask):
    limit = max(1, min(int(ask.chosen.get("limit") or kit.PAGE), rk.MOST))
    number = max(0, int(ask.chosen.get("offset") or 0)) // limit + 1
    data = await ask.reader.get("/api/audit-logs", {"page": number, "limit": limit, "entity_type": ask["entity_type"], "user_id": ask["user"],
                                                    "from_date": ask["date_from"], "to_date": ask["date_to"], "oldest_first": "true" if ask["oldest"] else None})
    ask.offer("entity_type", [{"id": e, "name": kit.human(e)} for e in data.get("entity_types") or []])
    await say_lists(ask, ["entity_type", "user"])
    rows = [{**r, "where": "App se" if r.get("via") == "app" else "Website", "record": (r.get("record_id") or "")[:8]} for r in data["logs"]]
    cols = kit.cols(("created_at", "Kab", "date"), ("user_name", "Kisne"), ("action", "Kya"), ("module_name", "Module"), ("record", "Record"), ("where", "Kahan se"))
    block = b.table(f"Audit Trail ({data['total']})", cols, [{k: r.get(k) for k in ("created_at", "user_name", "action", "module_name", "record", "where")} for r in rows])
    block["name"], block["page"] = "logs", {"offset": (number - 1) * limit, "limit": limit, "total": data["total"], "more": number < data["pages"], "search": ""}
    return b.section("audit-trail", "Audit Trail", "Har badlav ki line: kisne, kab, kya, kis module me; phone se hua to 'App se'.",
                     [b.tiles([b.tile("Lines", data["total"], "count")]), block, note_if_empty(rows, "Is filter me koi line nahi.")])


# ── Rate Intelligence (/market-rates) ──

SORTS = [{"id": "name", "name": "Item Name (A–Z)"}, {"id": "latest_rate_desc", "name": "Rate: High → Low"}, {"id": "latest_rate_asc", "name": "Rate: Low → High"}]


async def market_rates(ask):
    limit = max(1, min(int(ask.chosen.get("limit") or 24), 100))
    number = max(0, int(ask.chosen.get("offset") or 0)) // limit + 1
    data = await ask.reader.get("/api/market/item-rates", {"sort_by": ask["sort"] or "name", "page": number, "limit": limit, "item_search": ask.chosen.get("search"),
                                                           "site_id": ask["site"], "from_date": ask["date_from"], "to_date": ask["date_to"]})
    await say_lists(ask, ["site", "sort"])
    rows = []
    for item in data["items"]:
        last, prev = item.get("latest_rate") or {}, item.get("prev_rate") or {}
        rows.append({"item": item["item_name"], "unit": item.get("unit"), "rate": last.get("rate"), "date": last.get("date"), "supplier": last.get("supplier_name"),
                     "site": last.get("site_name"), "previous": prev.get("rate"), "trend": (item.get("trend") or "").upper(), "entries": item.get("total_entries")})
    cols = kit.cols(("item", "Item"), ("unit", "Unit"), ("rate", "Latest rate", M), ("date", "Date", "date"), ("supplier", "Supplier"), ("site", "Site"),
                    ("previous", "Previous rate", M), ("trend", "Trend"), ("entries", "Entries", "count"))
    block = b.table(f"Items ({data['total']})", cols, rows)
    block["name"], block["page"] = "items", {"offset": (number - 1) * limit, "limit": limit, "total": data["total"], "more": number < data["pages"], "search": ""}
    return b.section("market-rates", "Rate Intelligence", "Har item ka aakhri khareed rate, pichhla rate aur trend (bill se).", [block, note_if_empty(rows, "Koi item nahi mila.")])


# ── Wallet ledger (/roznamcha/ledger/:walletId) and Staff ledger (/salary → Staff Ledger) ──

async def wallet_ledger(ask):
    if not ask["wallet"]:
        raise HTTPException(400, "Wallet: pehle ek wallet chuniye.")
    names = {w["id"]: w["name"] for w in (await ask.reader.get("/api/roznamcha/wallets", {"include_inactive": "true"}))["wallets"]}   # R-BUG-613: closed wallets too
    if ask["wallet"] not in names:
        raise HTTPException(400, "Wallet: yeh wallet aapki list me nahi hai. Dobara chuniye.")
    await ask.say("wallet", own=names)
    limit = max(1, min(int(ask.chosen.get("limit") or 50), rk.MOST))
    number = max(0, int(ask.chosen.get("offset") or 0)) // limit + 1
    data = await ask.reader.get(f"/api/roznamcha/ledger/{ask['wallet']}", {"page": number, "limit": limit, "date_from": ask["date_from"], "date_to": ask["date_to"],
                                                                           "newest_first": "true" if ask["newest"] else None})
    s, hidden, ask.period = data["summary"], data.get("balance_hidden"), kit.period_words(ask["date_from"], ask["date_to"] or kit.today().isoformat()) if ask["date_from"] else kit.as_of_words(ask["date_to"]) if ask["date_to"] else None   # W-48: the day(s) on top
    rows = [{"date": e.get("entry_date"), "entry_no": e.get("entry_no"), "what": kit.human(e.get("sub_type") or e.get("entry_type")),
             "name": e.get("payee"), "narration": e.get("remarks") or e.get("narration"),   # guide 5.3: the app writes the name over the narration
             "credit": e["amount"] if e.get("entry_type") == "CREDIT" and not e.get("source_rejected") else None, "debit": e["amount"] if e.get("entry_type") == "DEBIT" and not e.get("source_rejected") else None,
             "balance": None if hidden else e.get("running_balance"), "checking": STATUS.get(e.get("checked_status"), e.get("checked_status") or ""),
             **({"_note": f"Rejected: ₹{e['amount']:,.2f} cash wapas (ginti me nahi)"} if e.get("source_rejected") else {"_note": "Reverse hui entry"} if e.get("reversed") else {})} for e in data["entries"]]
    cols = kit.cols(("date", "Date", "date"), ("entry_no", "Entry no."), ("what", "Kya"), {**b.col("name", "Kisko / kisse"), "above": "narration"},
                    ("narration", "Narration"), ("credit", "Aaya (credit)", M), ("debit", "Gaya (debit)", M), *([] if hidden else [("balance", "Balance", M)]), ("checking", "Checking"))
    block = b.table(f"Entries ({data['total']})", cols, rows)
    block["name"], block["page"] = "entries", {"offset": (number - 1) * limit, "limit": limit, "total": data["total"], "more": number < data["pages"], "search": ""}
    tiles = [b.tile("Opening", s.get("opening_balance"), M), b.tile("Aaya (credit)", s.get("total_credit"), M, "green"), b.tile("Gaya (debit)", s.get("total_debit"), M, "rose"),
             b.tile("Kharcha", s.get("total_expenses"), M), b.tile("Closing balance", s.get("closing_balance"), M, "teal")]
    return b.section("wallet-ledger", f"Wallet ledger · {names[ask['wallet']]}", "Wallet ka har aaya-gaya, running balance ke saath (website jaisa).",
                     [b.tiles(tiles if not hidden else tiles[1:4]), block, b.note("Balance is wallet ke liye chhupa hai (website jaisa).") if hidden else None,
                      note_if_empty(rows, "Is period me koi entry nahi.")])


async def staff_ledger(ask):
    staff = (await ask.reader.get("/api/salary-v2/dropdown/staff")).get("staff") or []
    own = ask.offer("staff", [{"id": s["id"], "name": s["name"]} for s in staff if s.get("id")])
    if not ask["staff"]:
        raise HTTPException(400, "Staff: pehle ek staff chuniye.")
    if ask["staff"] not in own:
        raise HTTPException(400, "Staff: yeh naam aapki staff list me nahi hai. Dobara chuniye.")
    await ask.say("staff", own=own)
    data = await ask.reader.get(f"/api/salary-v2/ledger/{ask['staff']}", {"date_from": ask["date_from"], "date_to": ask["date_to"]})
    s, rec = data["summary"], data.get("reconciliation") or {}
    tiles = [b.tile("Salary entitled", s.get("salary_entitled"), M), b.tile("Paid (net)", s.get("salary_paid_net"), M, "green"),
             b.tile("Salary payable", s.get("salary_payable"), M, "rose"), b.tile("Advance outstanding", s.get("advance_outstanding"), M, "gold"),
             b.tile("Closing balance", s.get("closing_balance"), M, "teal"), b.tile("Status", s.get("settlement_status"), "text")]
    return b.section("staff-ledger", f"Staff ledger · {own[ask['staff']]}", "Staff ka salary haq, payment, advance aur baaki (website ka Staff Ledger).", [
        b.tiles(tiles),
        table(ask, "entries", "Entries", [c("date", "Date", "date"), c("ref_no", "Ref"), c("description", "Kya"), c("site_name", "Site"), money("debit", "Debit (haq)"),
                                          money("credit", "Credit (paid)"), c("balance", "Balance", M)], data["entries"]),
        b.note(f"Milan: {rec.get('status')} (farq {rec.get('difference')})") if rec and rec.get("status") != "matched" else None,
        b.note(data["basis"]) if data.get("basis") and not ask.chosen.get("table") else None])


# ── Insight screens: the same server answers as Inventory / Full Reports (Material Rates, Low Stock, Stock Table) ──

INSIGHT = {"insights.material-rates": ("full.parties.rate-comparison", "/insights/material-rates", "Material Rates",
                                       "Website ka Insight page isi report ka jawab dikhata hai; supplier ke hisaab se rate ki tulna."),
           "insights.low-stock": ("inventory.low-stock", "/insights/low-stock", "Low Stock Alert",
                                  "Website ka Insight page isi report ka jawab dikhata hai. Uska 'Est. order cost' browser me banta hai: phone par nahi (phone khud paisa nahi ginta)."),
           "insights.stock-table": ("inventory.valuation", "/insights/stock-table", "Stock Table", "Website ka Insight page isi report (stock valuation) ka jawab dikhata hai.")}
BASE = {s["id"]: s for s in r_family.REPORTS}


def insight_reader(rid):
    base, _, name, words = INSIGHT[rid]

    async def read(ask):
        section = await BASE[base]["read"](ask)
        return {**section, "id": rid, "title": name, "blocks": [*section["blocks"], b.note(words)]}
    return read


# ── Reports Hub (/reports/hub): every report family, each line opens the phone report ──

async def hub(ask):
    rows = [{"family": r_family.FAMILIES[s["family"]]["title"], "section": s["website"].split(" → ")[1] if s["website"].count(" → ") > 1 else "", "name": s["name"],
             "id": s["id"]} for s in r_family.REPORTS]
    by = {}
    for r in rows:
        by[r["family"]] = by.get(r["family"], 0) + 1
    return b.section("reports-hub", "Reports Hub", "Website ki saari report families ek jagah; line dabao = wahi report phone par.", [
        b.tiles([b.tile("Families", len(by), "count"), b.tile("Reports", len(rows), "count")]),
        table(ask, "families", "Families", [c("family", "Family"), count("reports", "Reports")], [{"family": k, "reports": v} for k, v in by.items()]),
        table(ask, "reports", "Reports", [c("family", "Family"), c("section", "Section"), c("name", "Report")], rows, link=lambda r: kit.open_link(r["id"], r["name"]))])


# ── Detailed Reports (/reports/detailed): the seven tabs not yet on the phone ──

P2_TXN = [{"id": "deals", "name": "Deals"}, {"id": "receipts", "name": "Receipts (Money In)"}, {"id": "expenses", "name": "Expenses (Money Out)"}]
LOAN_TXN = [{"id": "loans", "name": "Loan Master"}, {"id": "disbursements", "name": "Disbursements"}, {"id": "payments", "name": "Repayments"},
            {"id": "schedule", "name": "Interest Schedule"}]
EXPENSE_TYPES = [{"id": k, "name": n} for k, n in (("supplier_bills", "Bills"), ("payments", "Independent payments"), ("daily_kharch", "Daily Kharch"),
                                                     ("salary", "Salary (earned)"), ("wallet", "Wallet / Roznamcha"), ("commission", "P2 Commission"),
                                                     ("bg_charges", "BG Charges"), ("government", "Govt deductions"), ("fd_loss", "FD loss"), ("interest", "Loan Interest"))]
MODES = [{"id": k, "name": n} for k, n in (("cash", "Cash"), ("bank", "Bank"), ("upi", "UPI"), ("cheque", "Cheque"), ("neft", "NEFT"), ("rtgs", "RTGS"))]
P2_STATUS = [{"id": "OPEN", "name": "Open"}, {"id": "CLOSED", "name": "Closed"}, {"id": "CANCELLED", "name": "Cancelled"}]
LOAN_STATUS = [{"id": "active", "name": "Active"}, {"id": "closed", "name": "Closed"}]
FDBG_STATUS = [{"id": k, "name": n} for k, n in (("ACTIVE", "Active"), ("MATURED", "Matured"), ("CLOSED", "Closed"), ("EXPIRED", "Expired"), ("ENCASHED", "Encashed"))]
FDBG_TYPE = [{"id": "all", "name": "FD + BG (All)"}, {"id": "fd", "name": "Fixed Deposits only"}, {"id": "bg", "name": "Bank Guarantees only"}]
INV_TXN = [{"id": "GRN", "name": "GRN (Inward)"}, {"id": "Consumption", "name": "Consumption"}, {"id": "Transfer", "name": "Transfer"}, {"id": "Adjustment", "name": "Adjustment"}]


def multi(key, label, choices):
    return F(key, label, "multi", about="Khaali = sab.", choices=choices)


DETAILED = {   # id: (endpoint, title, website tab, own filters, own params)
    "register.other-expenses": ("total-expense", "Other Expenses (Total Expense)", "Other Expenses", [multi("expense_types", "Expense types", EXPENSE_TYPES)],
                                lambda a: {"expense_types": ids(a["expense_types"])}),
    "register.roznamcha": ("roznamcha", "Roznamcha Register", "Roznamcha", [F("categories", "Categories", "multi", "roznamcha-categories", "Khaali = sab.")],
                           lambda a: {"categories": ids(a["categories"])}),
    "register.salary-payments": ("salary-payments", "Salary Payments Register", "Salary Payments",
                                 [F("staff", "Staff", "multi", about="Website ki staff list (`/api/detailed-reports/filter-options/staff`)."),
                                  F("month", "Salary month", "text", about="YYYY-MM."), multi("modes", "Payment mode", MODES)],
                                 lambda a: {"staff_ids": ids(a["staff"]), "month": a["month"], "payment_modes": ids(a["modes"])}),
    "register.p2-deals": ("p2-deals", "P2 Deals Register", "P2 Deals", [F("view", "Show", "choice", choices=P2_TXN, about="Khaali = Deals."), rk.PARTIES,
                                                                         multi("statuses", "Status", P2_STATUS)],
                          lambda a: {"txn_type": a["view"] or "deals", "party_ids": ids(a["parties"]), "statuses": ids(a["statuses"])}),
    "register.loans": ("loans", "Loans Register", "Loans", [F("view", "Show", "choice", choices=LOAN_TXN, about="Khaali = Loan Master."), multi("statuses", "Status", LOAN_STATUS)],
                       lambda a: {"txn_type": a["view"] or "loans", "statuses": ids(a["statuses"])}),
    "register.fd-bg": ("fd-bg", "FD & BG Register", "FD / BG", [F("instrument", "Type", "choice", choices=FDBG_TYPE, about="Khaali = FD + BG (All)."),
                                                                multi("statuses", "Status", FDBG_STATUS)],
                       lambda a: {"instrument_type": a["instrument"] or "all", "statuses": ids(a["statuses"])}),
    "register.inventory-transactions": ("inventory-transactions", "Inventory Transactions Register", "Inventory Transactions",
                                        [F("items", "Items", "multi", "items", "Khaali = sab."), multi("txn_types", "Transaction types", INV_TXN)],
                                        lambda a: {"item_ids": ids(a["items"]), "txn_types": ids(a["txn_types"])}),
}


CHECKED_TABS = {"total-expense"}   # of these seven tabs only Other Expenses' website address reads the Checking filter


def detailed_params(ask, rid):
    date_from, date_to = rk.period(ask)
    return {"date_from": date_from, "date_to": date_to, "sites": ids(ask["sites"]), "keyword": ask.chosen.get("keyword"), "checked": ask.chosen.get("checked") if DETAILED[rid][0] in CHECKED_TABS else None,
            "amount_min": ask.chosen.get("amount_min"), "amount_max": ask.chosen.get("amount_max"), **DETAILED[rid][4](ask)}


def detailed_reader(rid):
    path, title, *_ = DETAILED[rid]

    async def read(ask):
        if rid == "register.salary-payments":
            staff = (await ask.reader.get(f"{rk.DR}/filter-options/staff")).get("staff") or []
            ask.offer("staff", [{"id": s["id"], "name": s["name"]} for s in staff if s.get("id")])
        await say_lists(ask, [f["key"] for f in ask.spec["filters"] if f["kind"] in ("multi", "choice", "one") and not f.get("hidden")])
        params = detailed_params(ask, rid)
        probe = await ask.reader.get(f"{rk.DR}/{path}", {**params, "page": 1, "limit": 1})
        if probe.get("sections"):   # the website draws these with its own report screen (SectionReportView)
            data = await ask.reader.get(f"{rk.DR}/{path}", {**params, "page": 1, "limit": rk.MOST})
            return b.section(rid, title, f"Website ki Detailed Reports → {DETAILED[rid][2]}.", webshape.blocks(ask, data))
        data, page = await rk.cards(ask, f"{rk.DR}/{path}", params)
        kind = path
        blocks = [b.tiles(rk.detailed_tiles(data["summary"], kind)),
                  rk.card_table(title, data["cards"], page, kind) if page["total"] else b.note("Is period aur filter me koi entry nahi.")]
        return b.section(rid, title, f"Website ki Detailed Reports → {DETAILED[rid][2]}: har entry ka card.", blocks)
    return read


def detailed_check(rid):
    path = DETAILED[rid][0]

    async def check(run, reader, query=None):
        section = await run(rid, query or {})
        params, ch = detailed_params(run.asks[rid], rid), kit.checked
        first = await reader.get(f"{rk.DR}/{path}", {**params, "page": 1, "limit": 1})
        if first.get("sections"):
            data = await reader.get(f"{rk.DR}/{path}", {**params, "page": 1, "limit": rk.MOST})
            out = []
            for block in section["blocks"]:
                rows = (data["sections"].get(block.get("name")) if block["type"] == "table" else None)
                if isinstance(rows, list):
                    out.append(ch(f"{block['name']}: rows = website", block["page"]["total"], len(rows)))
            return out or [ch("Report opens", 1, 1)]
        data, rows = await rk.every_card(reader, f"{rk.DR}/{path}", params)
        table_block = next((x for x in section["blocks"] if x.get("page")), None)
        return [ch("Count: pipeline = website", rk.shown(section, "Count"), data["summary"].get("count")),
                ch("Entries on the pipeline = entries on the website", table_block["page"]["total"] if table_block else 0, len(rows))]
    return check


# ── the list ──

def spec(rid, group, name, website, source, read, filters, meaning, understand, levels=("Report",), errors="Kuch na mile to 'Is filter me kuch nahi.'", **extra):
    return {"id": rid, "group": group, "name": name, "website": website, "rights": right(source), "read": read,
            "source": [source], "filters": filters, "levels": list(levels), "meaning": meaning, "intent": meaning, "understand": understand, "errors": errors, **extra}


PAGE = [F("offset", "Rows to skip", "number", hidden=True), F("limit", "Rows per page", "number", hidden=True)]
REPORTS = [
    spec("outstanding.payables", "outstanding", "Outstanding Payables", "/outstanding/payables", "/api/outstanding/payables", payables,
         [SITES, F("party_types", "Party types", "multi", "party-types", "Khaali = sab."), *DATES, *kit.TABLE],
         "Har party ko kitna dena baaki: billed, paid, pending, kitne din se.", "Pending = Billed − Paid (website ka hi). Line dabao = party ka ledger.",
         ("Company (tiles)", "Type", "Party")),
    spec("outstanding.receivables", "outstanding", "Outstanding Receivables", "/outstanding/receivables", "/api/outstanding/receivables", receivables,
         [SITES, F("receivable_types", "Receivable types", "multi", "party-types", "Khaali = sab."), *DATES, *kit.TABLE],
         "Kis se kitna aana baaki: P2, party receivables, Govt RA bills.", "Pending = Expected − Received. Govt ke TDS / GST / other cut kharcha hain, pending nahi.",
         ("Company (tiles)", "Type", "Entry", "Govt bill")),
    spec("category-kharch", "outstanding", "Category Kharch Report", "/category-kharch-report", "/api/daily-kharch/report", category_kharch,
         [F("date_from", "From", "date", about="Khaali = is mahine ki 1 taarikh (website jaisa)."), F("date_to", "To", "date", about="Khaali = aaj."), SITES,
          F("wallets", "Wallets", "multi", "cash-wallets", "Khaali = sab."), F("categories", "Categories", "multi", about="Report ke jawab ki category list."), *kit.TABLE],
         "Daily Kharch + Wallet Spend category-wise, har entry ke saath.", "Kharch total = Daily Kharch + Wallet Spend. Wallet se individual ko payment alag dikhta hai, total me nahi.",
         ("Company (tiles)", "Category", "Entry")),
    spec("owner-alerts", "outstanding", "Owner Alerts", "/owner-alerts", "/api/owner-alerts", owner_alerts,
         [F("status", "Dikhao", "choice", choices=[{"id": "open", "name": "Naye (dekhne baaki)"}, {"id": "all", "name": "Sab"}], about="Khaali = Naye."), *kit.TABLE],
         "Check ho chuki entry badli ya hati to red alert: kisne, kab, pehle aur ab ki rakam.", "Sirf padhna. 'Dekh liya' website par (App Phase 0 me badlav nahi).",
         ("Alerts", "Alert")),
    spec("audit-trail", "outstanding", "Audit Trail", "/audit-trail", "/api/audit-logs", audit_trail,
         [F("entity_type", "Module", "text", about="Module ka key; app ko list report ke jawab se milti hai (entity_types)."), F("user", "User", "one", "users"), *DATES,
          F("oldest", "Purani pehle", "choice", choices=[{"id": "yes", "name": "Haan"}]), *PAGE],
         "Har badlav ki line: kisne, kab, kya, kis module me; phone se hua to 'App se'.", "Website ke panne (sabse nayi upar). 'Kahan se' = App se / Website.",
         ("Line",)),
    spec("market-rates", "outstanding", "Rate Intelligence", "/market-rates", "/api/market/item-rates", market_rates,
         [F("search", "Item search", "text"), F("site", "Site", "one", "sites", "Khaali = sab."), *DATES, F("sort", "Sort", "choice", choices=SORTS, about="Khaali = naam se."), *PAGE],
         "Har item ka aakhri rate, pichhla rate aur trend.", "Rate bill line ka hi; trend website ka (UP / DOWN / SAME / NEW).", ("Item",)),
    spec("wallet-ledger", "outstanding", "Wallet ledger", "/roznamcha/ledger/:walletId", "/api/roznamcha/ledger/{wallet_id}", wallet_ledger,
         [kit.need(F("wallet", "Wallet", "one", "cash-wallets", "Zaroori: ek wallet (website: Roznamcha → Wallets → wallet kholo).")), *DATES,
          F("newest", "Nayi pehle", "choice", choices=[{"id": "yes", "name": "Haan"}]), *PAGE],
         "Ek wallet ka har aaya-gaya aur running balance.", "Balance website ka hi (running_balance). Website par balance chhupa ho to phone par bhi nahi.", ("Entry",)),
    spec("staff-ledger", "outstanding", "Staff ledger", "/salary → Staff Ledger", "/api/salary-v2/ledger/{staff_id}", staff_ledger,
         [kit.need(F("staff", "Staff", "one", "salary-staff", "Zaroori. Website ki salary staff list (Staff Ledger ka picker).")), *DATES, *kit.TABLE],
         "Ek staff ka salary haq, payment, advance aur baaki.", "Closing balance = haq − paid (website ka). Status website ka (DUE / SETTLED / ADVANCE).", ("Entry",)),
    *[{**BASE[base], "id": rid, "group": "outstanding", "name": name, "website": page, "read": insight_reader(rid), "meaning": f"{name}: {words}"}
      for rid, (base, page, name, words) in INSIGHT.items()],
    spec("reports-hub", "outstanding", "Reports Hub", "/reports/hub", "/api/reports/catalog", hub, [*kit.TABLE],
         "Website ki saari report families; line dabao = wahi report.", "Ginti pipeline ki apni list se (website catalogs ka snapshot).", ("Family", "Report")),
    *[spec(rid, "registers", title, f"/reports/detailed → {tab}", f"{rk.DR}/{path}", detailed_reader(rid),
           [rk.SITES, rk.FROM_FY, rk.TO, *([rk.CHECKED] if path in CHECKED_TABS else []), *own, rk.KEYWORD, *rk.AMOUNTS, *kit.TABLE], f"Website ki Detailed Reports → {tab}: wahi entries, wahi jod.",
           "Card wale tab: har entry ek line (nayi upar). Report-screen wale tab (Loans, FD / BG, Other Expenses): website ke tiles aur tables.",
           ("Company (tiles)", "Entry"), files=["excel", "pdf"])
      for rid, (path, title, tab, own, _) in DETAILED.items()],
]
GROUPS = [("outstanding", "Outstanding, alerts & rates")]
def tile(section, label):
    return rk.shown(section, label)


def block(section, name):
    return next((x for x in section["blocks"] if x.get("name") == name), None) or {"page": {"total": 0}, "total": {}}


async def website(reader, ask, rid):
    """The website's own answer for the same filters as the pipeline screen."""
    a = ask.chosen
    if rid == "outstanding.payables":
        return await reader.get("/api/outstanding/payables", {"site_ids": ids(a["sites"]), "party_types": ids(a["party_types"]), "date_from": a["date_from"], "date_to": a["date_to"]})
    if rid == "outstanding.receivables":
        return await reader.get("/api/outstanding/receivables", {"site_ids": ids(a["sites"]), "receivable_types": ids(a["receivable_types"]),
                                                                 "date_from": a["date_from"], "date_to": a["date_to"]})
    if rid == "category-kharch":
        date_from, date_to = kharch_dates(ask)
        return await reader.get("/api/daily-kharch/report", {"date_from": date_from, "date_to": date_to, "site_ids": ids(a["sites"]), "wallet_ids": ids(a["wallets"]),
                                                             "category_ids": ids(a["categories"])})
    if rid == "owner-alerts":
        return await reader.get("/api/owner-alerts", {"status": a["status"] or "open", "limit": 200})
    if rid == "audit-trail":
        return await reader.get("/api/audit-logs", {"page": 1, "limit": 1, "entity_type": a["entity_type"], "user_id": a["user"], "from_date": a["date_from"],
                                                    "to_date": a["date_to"]})
    if rid == "market-rates":
        return await reader.get("/api/market/item-rates", {"sort_by": a["sort"] or "name", "page": 1, "limit": 1, "item_search": a.get("search"), "site_id": a["site"],
                                                           "from_date": a["date_from"], "to_date": a["date_to"]})
    return {}


def page_check(rid):
    async def check(run, reader, query=None):
        section = await run(rid, query or {})
        w, ch = await website(reader, run.asks[rid], rid), kit.checked
        if rid == "outstanding.payables":
            rows = w["data"]
            return [ch("Total pending: pipeline = website", tile(section, "Total pending"), w["summary"]["total_pending"]),
                    ch("Parties: pipeline = website", block(section, "data")["page"]["total"], len(rows)),
                    ch("Parties · Pending footer = every website row added", block(section, "data")["total"]["pending"], kit.paise_sum(rows, "pending"))]
        if rid == "outstanding.receivables":
            rows = w["data"]
            return [ch("Total pending: pipeline = website", tile(section, "Total pending"), w["summary"]["total_pending"]),
                    ch("Receivables: pipeline = website", block(section, "data")["page"]["total"], len(rows)),
                    ch("Receivables · Pending footer = every website row added", block(section, "data")["total"]["pending"], kit.paise_sum(rows, "pending"))]
        if rid == "category-kharch":
            cats = w["categories"]
            return [ch("Kharch total: pipeline = website", tile(section, "Kharch total"), w["totals"]["total"]),
                    ch("Categories · Total footer = website total", block(section, "categories")["total"].get("total", 0) if cats else 0, w["totals"]["total"]),
                    ch("Entries: pipeline = website", block(section, "entries")["page"]["total"], sum(len(x.get("rows") or []) for x in cats)),
                    ch("Payments (total me nahi): pipeline = website", block(section, "payments")["page"]["total"], len((w.get("payments") or {}).get("rows") or []))]
        if rid == "owner-alerts":
            return [ch("Naye red alert: pipeline = website", tile(section, "Naye red alert"), w["open"]),
                    ch("Alerts: pipeline = website", block(section, "alerts")["page"]["total"], len(w["alerts"]))]
        if rid == "audit-trail":
            return [ch("Lines: pipeline = website", tile(section, "Lines"), w["total"]), ch("Paged lines total = website", block(section, "logs")["page"]["total"], w["total"])]
        if rid == "market-rates":
            return [ch("Items: pipeline = website", block(section, "items")["page"]["total"], w["total"])]
        if rid == "wallet-ledger":
            w = await reader.get(f"/api/roznamcha/ledger/{run.asks[rid]['wallet']}", {"page": 1, "limit": 1, **{k: run.asks[rid][k] for k in ("date_from", "date_to")}})   # R-BUG-536: screen dates
            return [*([] if w.get("balance_hidden") else [ch("Closing balance: pipeline = website", tile(section, "Closing balance"), w["summary"]["closing_balance"])]),   # R-BUG-585
                    ch("Entries: pipeline = website", block(section, "entries")["page"]["total"], w["total"])]
        if rid == "staff-ledger":
            w = await reader.get(f"/api/salary-v2/ledger/{run.asks[rid]['staff']}", {})
            return [ch("Salary payable: pipeline = website", tile(section, "Salary payable"), w["summary"]["salary_payable"]),
                    ch("Entries: pipeline = website", block(section, "entries")["page"]["total"], len(w["entries"])),
                    ch("Debit footer = every website line added", block(section, "entries")["total"]["debit"], kit.paise_sum(w["entries"], "debit"))]
        if rid == "reports-hub":
            return [ch("Reports: pipeline = families list", tile(section, "Reports"), len(r_family.REPORTS))]
        return []
    return check


PAGES = ("outstanding.payables", "outstanding.receivables", "category-kharch", "owner-alerts", "audit-trail", "market-rates", "reports-hub", "wallet-ledger", "staff-ledger")
CHECKS = {**{rid: detailed_check(rid) for rid in DETAILED}, **{rid: page_check(rid) for rid in PAGES}, **{rid: r_family.CHECKS[base] for rid, (base, *_) in INSIGHT.items()}}
