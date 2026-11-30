"""Government money: TDS Register (/reports/tds-register), Salary TDS still to deposit, Tax Summary (GST + TDS).
Every figure is the website endpoint's own; nothing is deposited, cancelled or changed from here."""
import re

from fastapi import HTTPException

from . import kit, views
from .kit import F, b, open_link
from .views import chip, money

M = "money2"
REGISTER = "/api/reports/tds-register"
PENDING = "/api/salary-tds/pending"
TAX = "/api/reports/financial/tax-summary"
QUARTERS = [{"id": "Q1", "name": "Q1 · Apr–Jun"}, {"id": "Q2", "name": "Q2 · Jul–Sep"}, {"id": "Q3", "name": "Q3 · Oct–Dec"}, {"id": "Q4", "name": "Q4 · Jan–Mar"},
            {"id": "FY", "name": "Whole year"}]
TABS = [("individuals", "All individuals", "individuals"), ("bills", "From bills", "from_bills"), ("payments", "From payments", "from_payments"),
        ("salary", "Salary TDS", "from_salary"), ("govt", "Govt TDS", "govt")]
FY = re.compile(r"^\d{4}-\d{2}$")


def fy_of(day):
    first = day.year if day.month >= 4 else day.year - 1
    return f"{first}-{str(first + 1)[2:]}"


def quarter_of(day):
    return f"Q{[4, 4, 4, 1, 1, 1, 2, 2, 2, 3, 3, 3][day.month - 1]}"


def fy_choices(day, back=5):
    first = int(fy_of(day)[:4])
    return [{"id": f"{first - i}-{str(first - i + 1)[2:]}", "name": f"FY {first - i}-{str(first - i + 1)[2:]}"} for i in range(back + 1)]


def pan(row):
    status = row.get("pan_status")
    return row.get("pan") if status == "valid" else "not needed" if status == "not needed" else f"PAN galat: {row.get('pan')}" if status == "invalid" else "PAN missing"


def challans(row):
    return " | ".join(f"{c['ref']} · {kit.rupees(c['amount'])}" for c in row.get("challans") or []) or "—"


def col(key, label, kind="text", get=None):
    return {"key": key, "label": label, "kind": kind, "get": get}


def sheet(ask, name, title, columns, rows, empty):
    """One table of a tab: the website's own search box, a footer that adds every money column of the rows found, then one page."""
    lines = [{c["key"]: (c["get"](row) if c["get"] else row.get(c["key"])) for c in columns} for row in rows]
    word = (ask["q"] or "").lower()
    if word:
        lines = [line for line in lines if any(word in str(v).lower() for v in line.values() if v is not None)]
    if not lines:
        return b.note(empty if not word else "Is search me kuch nahi mila.")
    total = {c["key"]: kit.js_round(sum(line[c["key"]] for line in lines) * 100) / 100 for c in columns
             if c["kind"] == M and all(isinstance(line[c["key"]], (int, float)) for line in lines)}
    total[columns[0]["key"]] = f"Total · {len(lines)}"
    shown, page = ask.table_page(name, lines)
    block = b.table(f"{title} ({len(lines)})", [b.col(c["key"], c["label"], c["kind"]) for c in columns], shown, total)
    block["name"], block["page"] = name, {**page, "search": word}
    return block


WHO = col("party", "Individual", get=lambda r: r.get("party") or "—")
PAN = col("pan", "PAN", get=pan)
DATE = col("date", "Date", "date")
SHEETS = {
    "individuals": [WHO, col("party_type", "Type", get=lambda r: kit.human(r.get("party_type"))), PAN, col("entries", "Entries", "count"), col("credited", "Paid / credited", M),
                    col("bill_tds", "From bills", M), col("payment_tds", "From payments", M), col("salary_tds", "From salary", M), col("tds", "Individual TDS cut", M),
                    col("opening", "Before this period", M), col("deposited", "Deposited", M), col("to_deposit", "To deposit", M)],
    "from_bills": [DATE, col("bill_no", "Bill no"), col("supplier_invoice_no", "Invoice no", get=lambda r: r.get("supplier_invoice_no") or "—"), WHO, PAN, col("site", "Site"),
                   col("bill_amount", "Bill amount", M), col("tds", "Individual TDS", M), col("deposited", "Deposited", M), col("due", "To deposit", M),
                   col("challans", "Challan", get=challans), col("status", "Status"), col("in_audit", "In Audit", get=lambda r: "Yes" if r.get("in_audit") else "No")],
    "deposits": [DATE, col("ref", "Challan / reference"), col("bill_no", "Bill no", get=lambda r: f"{r.get('bill_no')}{' · pehle ka bill' if r.get('earlier_bill') else ''}"), WHO,
                 col("bank", "Bank"), col("amount", "Amount", M)],
    "from_payments": [DATE, col("payment_no", "Payment no", get=lambda r: f"{r.get('payment_no')}{' · ' + r['cancel'] if r.get('cancel') else ''}"), WHO, PAN,
                      col("kind", "Kind", get=lambda r: f"{r.get('kind')}{' · Salary' if r.get('salary') else ''}"), col("party_part", "Paid to party", M),
                      col("tds", "Individual TDS", M), col("total", "Total credited", M), col("challan", "Challan"), col("bank", "Bank")],
    "from_salary": [col("month", "Salary month", get=lambda r: r.get("month_label")), col("date", "Cut on", "date"), col("party", "Staff", get=lambda r: r.get("party") or "—"),
                    col("designation", "Designation", get=lambda r: r.get("designation") or "—"), PAN, col("site", "Site"), col("base", "Base salary", M), col("gross", "Gross", M),
                    col("tds", "Salary TDS", M), col("deposited", "Deposited", M), col("due", "To deposit", M), col("challans", "Challan", get=challans),
                    col("deposit_date", "Deposit date", "date", get=lambda r: r.get("deposit_date") or None),
                    col("status", "Status", get=lambda r: f"{r.get('status')}{' · Slip Checking me hai' if r.get('checking') != 'checked' and (r.get('due') or 0) > 0 else ''}")],
    "salary_deposits": [DATE, col("deposit_no", "Deposit no", get=lambda r: f"{r.get('deposit_no')}{' · Cancel entry' if r.get('kind') == 'Cancel' else ''}{' · Cancelled' if r.get('cancelled') else ''}"),
                        col("ref", "Challan / reference"), col("bank", "Bank"), col("staff", "Staff", get=lambda r: f"{r.get('staff_count')} · {r.get('staff')}"),
                        col("amount", "Amount", M), col("checking", "Checking", get=lambda r: kit.human(r.get("checking")))],
    "govt": [DATE, col("ref", "Receipt no"), col("ra_bill", "RA bill"), col("site", "Site"), col("gross", "Gross", M), col("tds", "Govt TDS", M), col("net", "Net received", M),
             col("bank", "Bank")],
}


def register_query(ask):
    day = kit.today()
    fy = ask["fy"] or fy_of(day)
    if not FY.match(fy):
        raise HTTPException(400, "Financial year: likho jaise 2026-27")
    return {"fy": fy, "quarter": ask["quarter"] or quarter_of(day), "site_ids": ",".join(ask["sites"])}


def top(t):
    r = kit.rupees
    return b.tiles([
        b.tile("Individual TDS cut", t["tds"], M, "teal", f"Bills {r(t['bill_tds'])} · Payments {r(t['payment_tds'])} · Salary {r(t['salary_tds'])}"),
        b.tile("Individual TDS deposited", t["deposited"], M, "green", "Govt me jama, is period me"),
        b.tile("Individual TDS to deposit", t["to_deposit"], M, "gold" if t["to_deposit"] > 0 else "slate", f"Pehle ka {r(t['opening'])} bhi shamil" if t["opening"] else "Period ke ant tak"),
        b.tile("Individuals", t["individuals"], "count", "gold" if t["pan_missing"] else "slate", f"{t['pan_missing']} ka PAN nahi / galat" if t["pan_missing"] else "Sab ka PAN theek"),
        b.tile("Govt TDS", t["govt_tds"], M, "slate", f"{t['govt_receipts']} receipt · gross {r(t['govt_gross'])}")])


def tab_blocks(ask, data, tab):
    t = data["tiles"]
    if tab == "individuals":
        return [sheet(ask, "individuals", "All individuals", SHEETS["individuals"], data["individuals"], "Is period me koi Individual TDS nahi.")]
    if tab == "bills":
        warn = (f"{t['not_in_audit_bills']} bill ka Individual TDS {kit.rupees(t['not_in_audit_tds'])} In Audit nahi hai: CA ki TDS sheet use chhodti hai, register me woh bhi hai. "
                "Bill par Audit switch ON karein.") if t["not_in_audit_bills"] > 0 else None
        return [b.note(warn) if warn and not ask["table"] else None,
                sheet(ask, "from_bills", "From bills", SHEETS["from_bills"], data["from_bills"], "Is period ke kisi bill par Individual TDS nahi kata.") if ask.wants("from_bills") else None,
                sheet(ask, "deposits", "Deposits in this period (challan-wise)", SHEETS["deposits"], data["deposits"], "Is period me bill ka koi Individual TDS jama nahi hua.")
                if ask.wants("deposits") else None]
    if tab == "payments":
        return [sheet(ask, "from_payments", "From payments", SHEETS["from_payments"], data["from_payments"], "Is period me Payment + Individual TDS ya Only Individual TDS nahi.")]
    if tab == "salary":
        return [None if ask["table"] else b.headline("Salary TDS · period ke ant tak jama karna baaki", t["salary_to_deposit"], M,
                                                     "Staff ki slip par kata Salary TDS, salary mahine ke aakhri din se gina jaata hai."),
                sheet(ask, "from_salary", "Salary TDS", SHEETS["from_salary"], data["from_salary"], "Is period ki kisi slip par Salary TDS nahi kata.") if ask.wants("from_salary") else None,
                sheet(ask, "salary_deposits", "Salary TDS deposits in this period (challan-wise)", SHEETS["salary_deposits"], data["salary_deposits"],
                      "Is period me koi Salary TDS jama nahi hua.") if ask.wants("salary_deposits") else None]
    return [None if ask["table"] else b.note("Govt ne hamari receipts se kaata: apni 26AS se milaane ke liye."),
            sheet(ask, "govt", "Govt TDS", SHEETS["govt"], data["govt"], "Is period me Govt ne koi TDS nahi kaata.")]


async def tds_register(ask):
    q = register_query(ask)
    ask.offer("fy", fy_choices(kit.today()))
    ask.words.append({"key": "fy", "label": "Financial year", "value": q["fy"], "text": f"FY {q['fy']}"})
    ask.words.append({"key": "quarter", "label": "Quarter", "value": q["quarter"], "text": next(c["name"] for c in QUARTERS if c["id"] == q["quarter"])})
    await ask.say("sites", "Sab sites")
    data = await ask.reader.get(REGISTER, q)
    period = data["period"]
    ask.period = {"kind": "range", "from": period["from"], "to": period["to"], "text": period["label"]}
    tab = ask["tab"]
    carry = {k: v for k, v in ask.carry().items() if k not in ("tab", "table", "q")}
    tabs = b.tiles([{**b.tile(label, len(data[rows]), "count", "navy" if key == tab else "slate"), "key": key, "on": key == tab,
                     "open": open_link("tds-register", label, **carry, tab=key)} for key, label, rows in TABS], "Tabs")
    paging = bool(ask["table"])
    return b.section("tds-register", "TDS Register", "Kiska kitna TDS kata, kitna jama hua.", [
        None if paging else top(data["tiles"]), None if paging else tabs, *tab_blocks(ask, data, tab), None if paging else b.bullets(data["basis"])])


async def salary_pending(ask):
    data = await ask.reader.get(PENDING, {"month": ask["month"]})
    everything = await ask.reader.get(PENDING) if ask["month"] else data   # the month box of the website lists every month that still has dues
    months = ask.offer("month", [{"id": m["month"], "name": m["label"]} for m in everything["months"]])
    if ask["month"]:
        ask.words.append({"key": "month", "label": "Salary month", "value": ask["month"], "text": months.get(ask["month"], ask["month"])})
    else:
        await ask.say("month", "Sab mahine")
    ask.period = kit.as_of_words(data["today"], f"Aaj tak ({b.fmt(data['today'], 'date')})")
    lines = [{"staff": x["staff_name"], "month": x["month_label"], "site": x.get("site") or "—", "designation": x.get("designation") or "—", "cut_on": x["cut_on"],
              "amount": x["amount"], "status": x.get("blocked") or "Jama ho sakta hai"} for x in data["lines"]]
    shown, page = ask.page(lines)
    free = sum(1 for x in data["lines"] if not x.get("blocked"))
    table = b.table(f"{len(lines)} slips", kit.cols(("staff", "Staff"), ("month", "Salary month"), ("site", "Site"), ("designation", "Designation"), ("cut_on", "Cut on", "date"),
                                                   ("amount", "Salary TDS to deposit", M), ("status", "Haal")), shown, {"staff": f"Total · {len(lines)}", "amount": data["total"]})
    table["page"] = page
    return b.section("salary-tds-pending", "Salary TDS — Govt ko dena baaki", "Har slip jiska Salary TDS aaj tak jama nahi hua.", [
        b.tiles([b.tile("Salary TDS to deposit", data["total"], M, "gold" if data["total"] > 0 else "slate"), b.tile("Slips", len(lines), "count", sub=f"{free} abhi jama ho sakti hain"),
                 b.tile("Mahine", len(data["months"]), "count")]),
        table if lines else b.note("Is mahine ka koi Salary TDS jama karna baaki nahi."),
        b.note("'Slip is waiting in Checking' = slip pehle check ho, tab jama hoga. 'Partly deposited' = kuch hissa jama ho chuka. Jama karna website se hota hai; app sirf dikhata hai.")])


TAX_MOVES = [views.c("date", "Date", "date"), views.c("receipt_no", "Receipt no."), views.c("site", "Site"), views.human("type", "Event"), views.c("component", "Part"),
             views.c("reference", "Reference"), money("gross", "Gross"), money("cash", "Cash"), money("revenue", "Revenue"), money("deduction_expense", "Expensed"), chip("entry", "Entry")]
TAX_VIEW = {
    "tiles": [("recorded_purchase_tax", "GST on purchases"), ("purchase_taxable_amount", "Taxable purchases"), ("purchase_document_count", "Purchase bills", "count"),
              ("period_withholding", "Individual TDS withheld on bills"), ("period_tax_remitted", "Individual TDS deposited"), ("tax_due", "Individual TDS still to deposit"),
              ("opening_tax_due", "Opening Individual TDS due"), ("salary_tds_period_cut", "Salary TDS cut on slips"), ("salary_tds_period_deposited", "Salary TDS deposited"),
              ("salary_tds_due", "Salary TDS still to deposit"), ("salary_tds_opening_due", "Opening Salary TDS due"), ("verified_recoverable_tds", "Govt TDS to recover"),
              ("verified_recoverable_gst", "Govt GST to recover"), ("verified_recoverable_other", "Govt other to recover"),
              ("verified_period_deduction_expense", "Govt deductions expensed"), ("missing_history_count", "Needs review", "count")],
    "tables": ["purchase_documents", "supplier_tax_events", "receipt_tax_events"],
    "titles": {"purchase_documents": "GST on purchase bills", "supplier_tax_events": "Party withholding / remittance / retention events",
               "receipt_tax_events": "Govt receipt deductions & settlements"},
    "columns": {
        "purchase_documents": [views.c("bill_no", "Bill no."), views.c("date", "Date", "date"), views.c("party", "Party"), views.c("site", "Site"), money("document_subtotal", "Taxable"),
                               money("document_tax", "GST"), money("document_total", "Bill total"), views.c("tax_basis", "Basis")],
        "supplier_tax_events": [views.c("date", "Date", "date"), views.c("bill_no", "Bill no."), views.human("type", "Event"), money("amount", "Amount"), money("cash_effect", "Cash effect")],
        "receipt_tax_events": TAX_MOVES},
}
PERIODS = [{"id": "fy", "name": "Financial Year"}, {"id": "year", "name": "Calendar Year"}, {"id": "quarter", "name": "Quarter"}, {"id": "month", "name": "This Month"},
           {"id": "week", "name": "Last 7 Days"}, {"id": "today", "name": "Today"}]


def tax_query(ask):
    """Typed dates replace the period, exactly as on the website's screen."""
    dated = ask["date_from"] or ask["date_to"]
    return {"period": None if dated else ask["period"], "from_date": ask["date_from"], "to_date": ask["date_to"]}


async def tax_summary(ask):
    q = tax_query(ask)
    data = await ask.reader.get(TAX, q)
    period = data["period"]
    if q["period"]:
        await ask.say("period")
    else:
        ask.words.append({"key": "period", "label": "Period", "value": "custom", "text": "Custom dates"})
    ask.period = kit.period_words(period["from"], period["to"])
    missing = (data.get("sections") or {}).get("missing_history") or []
    return b.section("tax-summary", "Tax Summary (GST + TDS)", data["basis"], [
        *views.blocks(ask, data, TAX_VIEW),
        None if ask["table"] or not missing else b.note(f"Needs review: {len(missing)} source ki history adhoori hai ya tax ke do field alag hain; unka jod andaze se nahi lagaya gaya."),
        None if ask["table"] else b.note(data["basis"])])


SITES = F("sites", "Sites", "multi", "sites", "Koi site na chuno = sab sites.")
RIGHT = ["reports.financial.view"]
REPORTS = [
    {"id": "tds-register", "group": "govt-money", "name": "TDS Register", "website": "/reports/tds-register", "rights": RIGHT, "read": tds_register, "source": [REGISTER],
     "filters": [F("fy", "Financial year", "text", about="Jaise 2026-27. Khaali = chalu financial year. Chunne ke liye `applied.choices.fy` (chalu saal + pichhle 5).",
                   web="chalu saal + pichhle 5 saal"),
                 F("quarter", "Quarter", "choice", choices=QUARTERS, about="Khaali = aaj ka quarter (website jaisa). FY = poora saal."), SITES,
                 F("tab", "Tab", "choice", choices=[{"id": key, "name": label} for key, label, _ in TABS], default="individuals", about="Website ke paanch tab."),
                 F("q", "Search in table", "text", about="Website ki table ka apna search box; footer sirf mili hui lines ka jod hota hai (website jaisa)."), *kit.TABLE],
     "levels": ["Company (tiles)", "Tab", "Individual / bill / payment / slip / receipt"],
     "meaning": "Quarter-wise, individual-wise TDS: Individual TDS (jo hum party ke paise se kaatte hain — bill par, payment par, salary slip par), kitna jama hua, kitna Govt ko dena baaki; "
                "aur Govt TDS (jo Govt hamari receipts se kaatta hai, 26AS ke liye).",
     "intent": "26Q / 24Q bharne se pehle aur roz dekhna ki kiska kitna TDS kata aur Govt ko kitna dena baaki hai.",
     "understand": "To deposit = Before this period + cut − deposited. Individual TDS cut = From bills + From payments + From salary. Upar ke tiles 'All individuals' ki lines ka jod hain. "
                   "Payment par kata Individual TDS usi din jama hota hai, isliye woh kabhi baaki nahi rehta. Govt TDS hamara lena hai (26AS), dena nahi. Site chunne par sirf us site ki lines.",
     "errors": "Kisi tab me kuch na ho to us tab ki apni saaf line. Galat saal par 'Financial year: likho jaise 2026-27'. Report check: tiles = website; All individuals ka jod = tiles; "
               "cut = bills + payments + salary; to deposit = before + cut − deposited."},
    {"id": "salary-tds-pending", "group": "govt-money", "name": "Salary TDS — Govt ko dena baaki", "website": "/reports/tds-register → Salary TDS → Deposit Salary TDS (list)",
     "rights": ["finance.salary.view"], "read": salary_pending, "source": [PENDING],
     "filters": [F("month", "Salary month", "one", about="Khaali = sab mahine. Chunne ke liye `applied.choices.month` (sirf woh mahine jinka TDS baaki hai).",
                   web="sirf woh mahine jinka Salary TDS baaki hai"), *kit.PAGING],
     "levels": ["Company", "Slip"], "meaning": "Har salary slip jiska Salary TDS aaj tak Govt ko jama nahi hua: staff, mahina, site, rakam, aur jama kyun nahi ho sakta (agar ruka hai).",
     "intent": "Salary TDS jama karne se pehle dekhna ki kitna aur kis-kis ka baaki hai.",
     "understand": "Total = lines ka jod. Yeh aaj tak ka haal hai (koi period nahi). Jama karna (challan, bank) website se hota hai; app se nahi.",
     "errors": "Kuch baaki na ho to 'Is mahine ka koi Salary TDS jama karna baaki nahi.' Report check: total = website; lines ka jod = total."},
    {"id": "tax-summary", "group": "govt-money", "name": "Tax Summary (GST + TDS)", "website": "/reports/advanced → Financial → Tax Summary", "rights": RIGHT, "read": tax_summary,
     "source": [TAX], "filters": [F("period", "Period", "choice", choices=PERIODS, default="fy", about="Tareekh likhne par period nahi lagta (website jaisa)."),
                                  F("date_from", "From", "date", about="Khaali + To bhara = shuru se."), F("date_to", "To", "date", about="Khaali + From bhara = aaj tak."), *kit.TABLE],
     "levels": ["Company (tiles)", "Purchase bill / tax event / Govt receipt event"],
     "meaning": "Kharid par GST (bill-wise), party ke bill par kata / jama / baaki Individual TDS, Salary TDS (kata / jama / baaki), aur Govt receipt par kate TDS / GST / other jo wapas lene hain.",
     "intent": "GST aur TDS ka poora haal ek panne par.",
     "understand": "Teen cheezein alag hain aur kabhi netted nahi: (1) kharid ka GST — document ka tax, (2) Individual / Salary TDS — hamari Govt ko dendaari, (3) Govt receipt ki katauti — hamara lena. "
                   "'Needs review' = jin sources ki history adhoori hai; unka jod andaze se nahi lagta. Yeh GST return ya filing ka certificate nahi hai (website ki apni line).",
     "errors": "Khaali period me tiles 0 aur tables khaali. Report check: tiles = website; GST on purchases = bills ka jod; har table ki ginti = website."},
]


async def check_register(run, reader):
    day = kit.today()
    q = {"fy": fy_of(day), "quarter": "FY"}
    section = await run("tds-register", {"quarter": "FY"})
    site, c = await reader.get(REGISTER, q), kit.checked
    t, rows = site["tiles"], site["individuals"]
    shown = {x["label"]: x["value"] for x in section["blocks"][0]["items"]}
    table = next((x for x in section["blocks"] if x.get("name") == "individuals"), None)
    add = lambda key: round(sum(r[key] for r in rows), 2)
    return [c("Individual TDS cut: pipeline = website", shown["Individual TDS cut"], t["tds"]), c("Individual TDS deposited: pipeline = website", shown["Individual TDS deposited"], t["deposited"]),
            c("Individual TDS to deposit: pipeline = website", shown["Individual TDS to deposit"], t["to_deposit"]), c("Govt TDS: pipeline = website", shown["Govt TDS"], t["govt_tds"]),
            c("Individual TDS cut = From bills + From payments + From salary", round(t["bill_tds"] + t["payment_tds"] + t["salary_tds"], 2), t["tds"]),
            c("To deposit = Before this period + cut − deposited", round(t["opening"] + t["tds"] - t["deposited"], 2), t["to_deposit"]),
            c("Individual TDS cut: every individual added = tile", add("tds"), t["tds"]), c("To deposit: every individual added = tile", add("to_deposit"), t["to_deposit"]),
            c("Govt TDS: every receipt added = tile", round(sum(r["tds"] for r in site["govt"]), 2), t["govt_tds"]),
            c("All individuals: table footer = tile", table["total"]["tds"] if table else 0, t["tds"]),
            c("All individuals: lines on the pipeline = lines on the website", table["page"]["total"] if table else 0, len(rows))]


async def check_pending(run, reader):
    section = await run("salary-tds-pending", {})
    site, c = await reader.get(PENDING), kit.checked
    shown = {x["label"]: x["value"] for x in section["blocks"][0]["items"]}
    return [c("Salary TDS to deposit: pipeline = website", shown["Salary TDS to deposit"], site["total"]),
            c("Salary TDS to deposit: every slip added = total", round(sum(x["amount"] for x in site["lines"]), 2), site["total"]),
            c("Slips: pipeline = website", shown["Slips"], len(site["lines"]))]


async def check_tax(run, reader):
    section = await run("tax-summary", {})
    site, c = (await reader.get(TAX, {"period": "fy"}))["sections"], kit.checked
    s = site["summary"]
    shown = {x["label"]: x["value"] for x in section["blocks"][0]["items"]}
    out = [c(f"{label}: pipeline = website", shown.get(label), s[key]) for key, label, *_ in TAX_VIEW["tiles"] if key in s]
    bills = site["purchase_documents"]
    if all(r.get("document_tax") is not None for r in bills):
        out.append(c("GST on purchases: every bill added = tile", round(sum(r["document_tax"] for r in bills), 2), s["recorded_purchase_tax"]))
    out.append(c("Purchase bills: lines = tile", len(bills), s["purchase_document_count"]))
    for name in TAX_VIEW["tables"]:
        table = next((x for x in section["blocks"] if x.get("name") == name), None)
        out.append(c(f"{TAX_VIEW['titles'][name]}: lines on the pipeline = lines on the website", table["page"]["total"] if table else 0, len(site.get(name) or [])))
    return out


CHECKS = {"tds-register": check_register, "salary-tds-pending": check_pending, "tax-summary": check_tax}
