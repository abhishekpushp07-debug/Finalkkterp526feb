"""Pipeline v4 Pockets 2-3: the money, cash and site registers. Each is one website screen, read as the signed-in person:
Bills / Payments / Supplier Challans = Detailed Reports cards + the Register's own tiles; Govt Receipts / Other Income / Daily Kharch / Site Transfers = the same
config screen the website draws (tiles, tables, footers)."""
from . import kit
from . import regkit as rk
from .kit import F, b
from .views import c, chip, count, human, money

M = rk.M
RIGHT = ["reports.detailed_reports.view"]
BILL_TYPES = [{"id": "supplier_bill", "name": "Supplier Bill"}, {"id": "subcontractor_bill", "name": "Subcontractor Bill"}, {"id": "labour_bill", "name": "Labour Bill"},
              {"id": "staff_claim", "name": "Staff Claim"}, {"id": "office_expense", "name": "Office Expense"}, {"id": "site_transfer_bill", "name": "Site Transfer Bill"}]
MODES = [{"id": k, "name": n} for k, n in (("cash", "Cash"), ("bank", "Bank"), ("upi", "UPI"), ("cheque", "Cheque"), ("neft", "NEFT"), ("rtgs", "RTGS"))]
CHALLAN_STATUS = [{"id": "pending", "name": "Pending"}, {"id": "approved", "name": "Approved"}, {"id": "converted", "name": "Converted"}]
TRANSFER_STATUS = [{"id": "pending", "name": "Requested / Approved"}, {"id": "in_transit", "name": "In Transit"}, {"id": "completed", "name": "Received"},
                   {"id": "cancelled", "name": "Cancelled"}]

BILL_TILES = [("invoice_amount", "Invoice value"), ("paid_amount", "Paid"), ("outstanding_amount", "Outstanding"), ("payable_now_amount", "Payable now"),
              ("retention_held_amount", "Retention held"), ("withholding_amount", "Individual TDS"), ("tax_amount", "GST"), ("bill_count", "Bills", "count"),
              ("unpaid_count", "Unpaid", "count"), ("partial_count", "Part paid", "count"), ("challan_bill_count", "From challans", "count")]
PAY_TILES = [("net_paid_amount", "Net paid"), ("gross_paid_amount", "Paid"), ("reversed_amount", "Reversed"), ("refund_amount", "Refunds"), ("cash_amount", "Cash"),
             ("bank_amount", "Bank"), ("payment_count", "Payments", "count"), ("reversal_count", "Reversals", "count"), ("allocated_amount", "Against bills"),
             ("advance_amount", "Advance / on account"), ("unchecked_amount", "Pending check")]
CHALLAN_TILES = [("challan_amount", "Challan value"), ("billed_amount", "Billed"), ("remaining_amount", "To bill"), ("challan_count", "Challans", "count"),
                 ("billed_count", "Fully billed", "count"), ("part_billed_count", "Part billed", "count"), ("unbilled_count", "Unbilled", "count"),
                 ("internal_transfer_challan_count", "Internal transfer challans (total me nahi)", "count")]


def multi(key, label, choices, about="Khaali = sab."):
    return F(key, label, "multi", about=about, choices=choices)


async def say_all(ask, keys):
    for key in keys:
        f = next(x for x in ask.spec["filters"] if x["key"] == key)
        own = {ch["id"]: ch["name"] for ch in f["choices"]} if f.get("choices") and f["kind"] == "multi" else None
        await ask.say(key, "Sab", own) if own is not None or f["list"] or f["kind"] == "choice" else None


def joined(ask, key):
    return ",".join(ask[key]) if isinstance(ask[key], list) else ask[key]


def base_params(ask, start="fy"):
    date_from, date_to = rk.period(ask, start)
    return {"date_from": date_from, "date_to": date_to, "sites": joined(ask, "sites") if "sites" in ask.chosen else None, "keyword": ask.chosen.get("keyword"),
            "amount_min": ask.chosen.get("amount_min"), "amount_max": ask.chosen.get("amount_max"), "checked": ask.chosen.get("checked")}


# ── card registers: Bills, Payments, Supplier Challans ──

CARD = {
    "register.bills": ("bills", "Bills Register", "Har bill (supplier, subcontractor, labour, staff claim, office) poori detail ke saath.", BILL_TILES,
                       {"bill_types": "bill_types", "parties": "party_ids"}),
    "register.payments": ("payments", "Payments Register", "Har payment (party, staff, lender, advance): cancel hua payment aur uski minus line bhi.", PAY_TILES,
                          {"parties": "party_ids", "party_types": "party_types", "modes": "payment_modes", "banks": "bank_ids"}),
    "register.challans": ("challans", "Supplier Challan Register", "Har challan: kitna bill bana, kitna baaki. Internal transfer challan list me hai, total me nahi.",
                          CHALLAN_TILES, {"parties": "party_ids", "challan_status": "challan_status"}),
}


def card_params(ask, report_id):
    kind, *_, extra = CARD[report_id]
    return {**base_params(ask), **{web: joined(ask, key) for key, web in extra.items()}}


def card_reader(report_id):
    kind, title, tagline, tiles, extra = CARD[report_id]

    async def read(ask):
        await say_all(ask, ["sites", "checked", *extra])
        data, page = await rk.cards(ask, f"{rk.DR}/{kind}", card_params(ask, report_id))
        s = data["summary"]
        blocks = [b.tiles(rk.detailed_tiles(s, kind)), b.tiles([b.tile(label, s.get(key) or 0, M if not rest else rest[0]) for key, label, *rest in tiles if key in s], "Register"),
                  rk.card_table(title, data["cards"], page, kind) if page["total"] else b.note("Is period aur filter me koi entry nahi.")]
        if kind == "payments" and s.get("by_bank") and not ask.chosen.get("offset"):
            rows = [{k: r.get(k) for k in ("bank_account", "count", "payment_count", "paid_amount", "reversed_amount", "amount")} for r in s["by_bank"]]
            block = b.table("Bank-wise", kit.cols(("bank_account", "Bank"), ("count", "Lines", "count"), ("payment_count", "Payments", "count"), ("paid_amount", "Paid", M),
                                                  ("reversed_amount", "Reversed", M), ("amount", "Net", M)), rows)
            block["name"] = "by_bank"
            blocks.append(block)
        return b.section(report_id, title, tagline, blocks)
    return read


def card_check(report_id):
    kind, title, _, tiles, _ = CARD[report_id]

    async def check(run, reader: object, query: dict | None = None):
        """With the filters on the person's screen (none = the register's own defaults), every row shown compared box by box."""
        section = await run(report_id, query or {})
        data, rows = await rk.every_card(reader, f"{rk.DR}/{kind}", card_params(run.asks[report_id], report_id))
        s, ch = data["summary"], kit.checked
        added = kit.paise_sum([{"a": rk.facts(r)["amount"]} for r in rows if r.get("in_register_total", True)], "a")
        table = next((x for x in section["blocks"] if x.get("page")), None)
        out = [ch("Count: pipeline = website", rk.shown(section, "Count"), s["count"]),
               ch("Total Amount: pipeline = website", rk.shown(section, "Total Amount") or 0, s["total_amount"]),
               ch("Total Amount = every entry added (internal transfers left out, website jaisa)", added, s["total_amount"]),
               ch("Entries on the pipeline = entries on the website", table["page"]["total"] if table else 0, len(rows)),
               *[ch(f"{label}: pipeline = website", rk.shown(section, label), s[key]) for key, label, *_ in tiles if key in s]]
        if table:
            lines = [rk.card_line(kind, r) for r in rows]
            out += [rk.rows_check("Entries", table, lines), rk.core_check("Entries", table, rows, rk.core_pairs(kind))]
            if far := await rk.far_page(run, report_id, query, table):
                out += [rk.rows_check("Entries, last page", far, lines), rk.core_check("Entries, last page", far, rows, rk.core_pairs(kind))]
        if kind == "payments" and s.get("by_bank"):
            out.append(ch("Bank-wise Net added = Net paid", kit.paise_sum(s["by_bank"], "amount"), s["net_paid_amount"]))
        return out
    return check


# ── config screens: Govt Receipts, Other Income, Daily Kharch, Site Transfers ──

RECEIPT_VIEW = {
    "tiles": [("verified_period_cash_received", "Cash received (period)"), ("verified_period_gross_net", "Gross certified (net of reversals)"),
              ("verified_period_revenue_recognized", "Revenue recognised"), ("verified_period_deduction_expense", "Deductions expensed"),
              ("verified_recoverable_now", "Recoverable now (= Retention due)"), ("verified_earned_receivable", "Govt recoverable incl. opening b/f"),
              ("verified_recoverable_tds", "TDS to recover"), ("verified_recoverable_gst", "GST to recover"), ("verified_recoverable_other", "Other to recover"),
              ("verified_earned_retention", "Retention due"), ("verified_deferred_retention", "Retention deferred"), ("receipt_count", "Receipts", "count"),
              ("reversed_count", "Reversed", "count")],
    "tables": ["positions", "period_movements"],
    "titles": {"positions": "Receipt positions as of the end date", "period_movements": "Receipts, settlements & reversals in the period (minus rows = reversals)"},
    "columns": {
        "positions": [c("receipt_no", "Receipt no."), c("ra_bill_no", "RA bill"), c("date", "Date", "date"), c("site", "Site"), money("recorded_gross", "Gross"),
                      money("recorded_deductions", "Deductions"), money("recorded_net", "Net cheque"), money("period_cash_received", "Cash in period"),
                      money("recoverable_tds", "TDS to recover"), money("recoverable_gst", "GST to recover"), money("recoverable_other", "Other to recover"),
                      money("earned_retention", "Retention due"), money("deferred_retention", "Retention deferred"), c("retention_due_on", "Retention date"),
                      chip("status", "Position"), chip("checked", "Checking")],
        "period_movements": [c("date", "Date", "date"), c("receipt_no", "Receipt no."), c("site", "Site"), human("type", "Event"), c("component", "Part"),
                             c("reference", "Reference"), money("gross", "Gross"), money("cash", "Cash"), money("revenue", "Revenue"), money("deduction_expense", "Expensed"),
                             chip("entry", "Entry")]},
    "links": {"positions": rk.source_link, "period_movements": rk.source_link}}

INCOME_GROUP = lambda key, name: [c(key, name), count("count", "Entries"), money("cash_amount", "Cash"), money("bank_amount", "Bank"), money("amount", "Total")]  # noqa: E731
INCOME_VIEW = {
    "tiles": [("total_amount", "Other income"), ("cash_amount", "Cash"), ("bank_amount", "Bank"), ("entry_count", "Entries", "count"), ("source_count", "Sources", "count"),
              ("top_source", "Top source", "text"), ("largest_entry_amount", "Largest entry"), ("fd_interest_auto_amount", "FD interest (auto)")],
    "tables": ["entries", "by_source", "by_site", "by_mode", "monthly_trend"],
    "titles": {"entries": "Other income entries", "by_source": "By income source", "by_site": "By site", "by_mode": "Cash / bank received", "monthly_trend": "Monthly"},
    "columns": {
        "entries": [c("entry_no", "Entry no."), c("date", "Date", "date"), c("site", "Site"), c("income_source", "Source"), c("received_from", "Received from"),
                    c("bank_account", "Bank"), c("reference_no", "Reference"), money("cash_amount", "Cash"), money("bank_amount", "Bank amount"), money("amount", "Total"),
                    c("entry_kind", "Entry", get=lambda r: "FD interest (auto)" if r.get("entry_kind") == "fd_interest_auto" else "Manual")],
        "by_source": INCOME_GROUP("income_source", "Source"), "by_site": INCOME_GROUP("site", "Site"),
        "by_mode": [c("mode", "Received in"), count("count", "Parts"), money("amount", "Amount")],
        "monthly_trend": [c("month", "Month"), count("count", "Entries"), money("amount", "Total")]},
    "links": {"entries": rk.source_link}}

KHARCH_VIEW = {
    "tiles": [("daily_kharch", "Daily kharch"), ("entry_count", "Cost entries", "count"), ("correction_amount", "Minus rows (corrections)"),
              ("checked_amount", "Checked"), ("unchecked_amount", "Not yet checked"), ("missing_history_count", "Needs review", "count")],
    "tables": ["sources", "by_site"],
    "titles": {"sources": "Every Daily Kharch entry (minus rows = reversals / corrections)", "by_site": "By site (original site)"},
    "columns": {
        "sources": [c("date", "Date", "date"), c("ref", "Ref / doc no."), c("category", "Category"), c("party", "Party"), c("site", "Site"), money("amount", "Amount"),
                    chip("checked_status", "Checking")],
        "by_site": [c("site", "Site"), count("count", "Entries"), money("daily_kharch", "Daily kharch")]},
    "links": {"sources": rk.source_link}}

TRANSFER_VIEW = {
    "tiles": [("total_transfers", "Transfers", "count"), ("period_dispatched_value", "Dispatched (period)"), ("period_received_value", "Received (period)"),
              ("period_returned_value", "Returned (period)"), ("in_transit_value", "In transit"), ("known_dispatched_value", "Known dispatched value"),
              ("known_in_transit_value", "Known in transit"), ("company_profit_impact", "Company profit impact"), ("missing_history_count", "Needs review", "count")],
    "tables": ["positions", "item_lines"],
    "titles": {"positions": "Every transfer", "item_lines": "Items in the transfers"},
    "columns": {
        "positions": [c("transfer_no", "Transfer no."), c("date", "Date", "date"), c("from", "From"), c("to", "To"), chip("status", "Status"),
                      money("period_dispatched", "Dispatched"), money("period_received", "Received"), money("period_returned", "Returned"),
                      money("in_transit_value", "In transit"), count("days_in_transit", "Days in transit", None)],
        "item_lines": [c("item", "Item"), c("unit", "Unit"), count("dispatched_quantity", "Dispatched qty", None), count("received_quantity", "Received qty", None),
                       count("returned_quantity", "Returned qty", None), count("in_transit_quantity", "In transit qty", None), money("dispatched_value", "Dispatched value")]},
    "links": {"positions": rk.source_link}}

SCREEN = {
    "register.govt-receipts": ("receipts", "Govt Receipts (RA) Register", "Har RA bill receipt: gross, katauti, net cheque, wapas lena (TDS / GST / retention).", RECEIPT_VIEW,
                               lambda ask: {**base_params(ask)}),
    "register.other-income": ("other-income", "Other Income Register", "Company ki apni aamdani (FD byaaj, kiraya, service...): cash aur bank alag.", INCOME_VIEW,
                              lambda ask: {**base_params(ask), "checked": None, "income_sources": joined(ask, "income_sources")}),
    "register.daily-kharch": ("total-expense", "Daily Kharch Register", "Wallet se roz ka kharcha: har entry, site-wise jod. Minus line = reverse.", KHARCH_VIEW,
                              lambda ask: {**base_params(ask), "expense_types": "daily_kharch"}),
    "register.site-transfers": ("site-transfers", "Site Transfer Register", "Ek site se doosri site maal: bheja, mila, wapas, raaste me.", TRANSFER_VIEW,
                                lambda ask: {**base_params(ask), "sites": None, "checked": None, "any_sites": joined(ask, "sites"), "source_sites": joined(ask, "from_sites"),
                                             "dest_sites": joined(ask, "to_sites"), "statuses": joined(ask, "statuses")}),
}


def screen_reader(report_id):
    path, title, tagline, view, params = SCREEN[report_id]

    async def read(ask):
        await say_all(ask, [f["key"] for f in ask.spec["filters"] if f["kind"] in ("multi", "choice") and not f.get("hidden")])
        data = await ask.reader.get(f"{rk.DR}/{path}", {**params(ask), "limit": 1})
        summary = (data.get("sections") or {}).get("summary") or {}
        blocks = rk.section_view(ask, data, view)
        if not summary or not any((data["sections"].get(name) for name in view["tables"])):
            blocks.append(b.note("Is period aur filter me koi entry nahi."))
        missing = data["sections"].get("missing_history") or []
        if missing and not ask.chosen.get("table"):
            blocks.append(b.note(f"Needs review: {len(missing)} entry ki history adhoori hai; unka jod andaze se nahi lagaya gaya (website jaisa)."))
        return b.section(report_id, title, tagline, blocks)
    return read


def screen_check(report_id):
    path, _, _, view, params = SCREEN[report_id]

    async def check(run, reader: object, query: dict | None = None):
        """With the filters on the person's screen (none = the register's own defaults), every row shown compared box by box."""
        section = await run(report_id, query or {})
        data = await reader.get(f"{rk.DR}/{path}", {**params(run.asks[report_id]), "limit": 1})
        return rk.view_check(section, data, view)
    return check


BASE_FILTERS = [rk.SITES, rk.FROM_FY, rk.TO]
SEARCH = [rk.KEYWORD, *rk.AMOUNTS]
DETAIL = "/reports/detailed → "


def spec(report_id, read, website, filters, source, levels, meaning, understand, errors, rights=RIGHT):
    return {"id": report_id, "group": "registers", "name": (CARD.get(report_id) or SCREEN.get(report_id))[1], "website": website, "rights": rights, "read": read,
            "source": source, "filters": filters, "levels": levels, "meaning": meaning, "intent": meaning, "understand": understand, "errors": errors,
            "files": ["excel", "pdf"]}


CARD_ERRORS = "Kuch na ho to 'Is period aur filter me koi entry nahi.' Report check: Count aur Total Amount = website; har entry ka jod = Total Amount; Register ke tiles = website."
SCREEN_ERRORS = "Khaali period me tiles 0 aur tables khaali. Report check: har tile = website; har table ki lines = website; footer = lines ka jod (paisa-paisa)."
REPORTS = [
    spec("register.bills", card_reader("register.bills"), DETAIL + "Bills",
         [*BASE_FILTERS, rk.CHECKED, multi("bill_types", "Bill types", BILL_TYPES), rk.PARTIES, *SEARCH, *rk.PAGE], [f"{rk.DR}/bills"], ["Company (tiles)", "Bill"],
         "Har bill: party, site, type, rakam, checking. Upar Detailed Reports ke figures aur Bill Register ke tiles.",
         "Total Amount = Invoice value. Site Transfer Bill list me grey hai, total me nahi (website jaisa). Kram: nayi tareekh upar.", CARD_ERRORS),
    spec("register.payments", card_reader("register.payments"), DETAIL + "Payments",
         [*BASE_FILTERS, rk.CHECKED, rk.PARTIES, F("party_types", "Individual types", "multi", "party-types", "Khaali = sab."), multi("modes", "Payment mode", MODES),
          F("banks", "Banks", "multi", "bank-accounts", "Khaali = sab bank."), *SEARCH, *rk.PAGE], [f"{rk.DR}/payments"], ["Company (tiles)", "Payment", "Bank-wise"],
         "Har payment, cancel hua payment aur uski minus (reversal) line ke saath; bank-wise jod.",
         "Total Amount = Net paid = Paid − Reversed − Refund. Minus line = reversal / refund.", CARD_ERRORS),
    spec("register.challans", card_reader("register.challans"), DETAIL + "Challans",
         [*BASE_FILTERS, rk.CHECKED, rk.PARTIES, multi("challan_status", "Challan status", CHALLAN_STATUS), *SEARCH, *rk.PAGE], [f"{rk.DR}/challans"], ["Company (tiles)", "Challan"],
         "Supplier ka har challan: kitne ka bill bana, kitna bill banna baaki.", "Total Amount = Challan value. Internal transfer challan list me hai, total me nahi.", CARD_ERRORS),
    spec("register.govt-receipts", screen_reader("register.govt-receipts"), DETAIL + "Govt Receipts",
         [*BASE_FILTERS, rk.CHECKED, *SEARCH, *kit.TABLE], [f"{rk.DR}/receipts"], ["Company (tiles)", "Receipt position", "Period movement"],
         "Har Govt receipt (RA bill): gross, katauti, net cheque, aur Govt se wapas lena (TDS / GST / other / retention).",
         "Positions = end date tak ka haal; movements = period ki har ghatna (minus = reversal).", SCREEN_ERRORS),
    spec("register.other-income", screen_reader("register.other-income"), DETAIL + "Other Income",
         [*BASE_FILTERS, F("income_sources", "Income source", "multi", "income-sources", "Khaali = sab. Website ke apne source naam."), *SEARCH, *kit.TABLE],
         [f"{rk.DR}/other-income"],
         ["Company (tiles)", "Entry", "Source / site / mode / month"], "Company ki apni aamdani: har entry, source-wise, site-wise, cash / bank, mahine-wise.",
         "Other income = Cash + Bank. Site wale ko sirf apni site ki entries (website jaisa).", SCREEN_ERRORS),
    spec("register.daily-kharch", screen_reader("register.daily-kharch"), DETAIL + "Other Expenses → Daily kharch",
         [*BASE_FILTERS, rk.CHECKED, *SEARCH, *kit.TABLE], [f"{rk.DR}/total-expense?expense_types=daily_kharch"], ["Company (tiles)", "Entry", "Site"],
         "Wallet se har Daily Kharch: tareekh, category, party, site, rakam, checking; site-wise jod.",
         "Reject hui entry jod me nahi (website jaisa). Minus line = reverse hui entry.", SCREEN_ERRORS),
    spec("register.site-transfers", screen_reader("register.site-transfers"), DETAIL + "Site Transfers",
         [F("sites", "Any site (from ya to)", "multi", "sites", "Khaali = sab."), F("from_sites", "From sites", "multi", "sites", "Khaali = sab."),
          F("to_sites", "To sites", "multi", "sites", "Khaali = sab."), multi("statuses", "Status", TRANSFER_STATUS), rk.FROM_FY, rk.TO, *SEARCH, *kit.TABLE],
         [f"{rk.DR}/site-transfers"], ["Company (tiles)", "Transfer", "Item"], "Ek site se doosri site gaya maal: bheja, mila, wapas aaya, abhi raaste me.",
         "Company profit par asar 0: maal company ke andar hi ghooma (website jaisa).", SCREEN_ERRORS),
]
CHECKS = {**{rid: card_check(rid) for rid in CARD}, **{rid: screen_check(rid) for rid in SCREEN}}
