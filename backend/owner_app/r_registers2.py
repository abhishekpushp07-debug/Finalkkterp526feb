"""Pipeline v4 Pockets 4-5: the people and goods registers. Salary = the Salary module's S01 Salary Register (+ the payouts of Detailed Reports);
Labour / Kiraya / Trip / Fee = each register page's own entries and tiles; Stock Ledger = the Stock Ledger page. Every figure is the website's own."""
from fastapi import HTTPException

from . import kit
from . import regkit as rk
from .kit import F, b
from .views import c, money

M = rk.M
LIVE = lambda r: r.get("status") != "cancelled" and r.get("checked_status") != "rejected"  # noqa: E731  the registers' own rule (cancel / Rejected = not in the totals)
BILLED = [{"id": "false", "name": "Bill baaki"}, {"id": "true", "name": "Bill bana"}]
CHECKS4 = [{"id": k, "name": n} for k, n in (("unchecked", "Unchecked"), ("checked", "Checked"), ("flagged", "2nd Opinion"), ("rejected", "Rejected"))]
PAY_STATUS = [{"id": "paid", "name": "Paid"}, {"id": "partial", "name": "Partial"}, {"id": "unpaid", "name": "Unpaid"}]
TXN_TYPES = [{"id": k, "name": n} for k, n in (("grn_receive", "GRN"), ("bill_receive", "Bill Receive"), ("consumption", "Consumed"), ("issue", "Issued"),
                                                ("transfer_in", "Transfer In"), ("transfer_out", "Transfer Out"), ("adjustment_plus", "Adj(+)"),
                                                ("adjustment_minus", "Adj(-)"), ("opening_stock", "Opening"))]
PARTY = F("party", "Individual", "one", "parties", "Khaali = sab.")


def qty(n):
    return f"{float(n or 0):,.4f}".rstrip("0").rstrip(".")


def state(r):
    """The register's own chips: Cancel / Bill X / Bill baaki, then the Checking word."""
    first = "Cancel" if r.get("status") == "cancelled" else f"Bill {r.get('bill_no') or 'bana'}" if r.get("bill_id") else "Fixed deal" if r.get("fixed_deal") \
        else "Record (subcontract)" if r.get("sc_record") else "" if r.get("checked_status") == "rejected" else "Bill baaki"
    return " · ".join(x for x in (first, rk.checking_word(r.get("checked_status"))) if x)


def apart_state(r):
    """R-BUG-291: the register's chips read apart from state(): Cancel / Bill X / Bill baaki, then the Checking word."""
    if r.get("status") == "cancelled":
        first = "Cancel"
    elif r.get("bill_id"):
        first = f"Bill {r.get('bill_no') or 'bana'}"
    elif r.get("fixed_deal"):
        first = "Fixed deal"
    elif r.get("sc_record"):
        first = "Record (subcontract)"
    else:
        first = "" if r.get("checked_status") == "rejected" else "Bill baaki"
    return " · ".join(x for x in (first, rk.apart_checking(r)) if x)


def lines_text(lines, key="quantity"):
    return ", ".join(f"{x.get('item_name')} {qty(x.get(key))}{' ' + x['unit'] if key == 'quantity' and x.get('unit') else ''}" for x in lines or [] if x.get(key)) or "—"


async def say_filters(ask):
    for f in ask.spec["filters"]:
        if f["kind"] in ("multi", "choice") or (f["kind"] == "one" and f["list"]):
            await ask.say(f["key"], "Sab")


# ── Labour / Kiraya / Trip / Fee: the register page itself ──

BOOK = {
    "register.labour": ("/api/labour-register/entries", "Labour Register", "Thekedar ki haazri aur kaam: har entry, bill bana ya baaki.", ["operations.labour_register.view"],
                        [("date", "Date", "date"), ("no", "LR No"), ("site", "Site"), ("party", "Contractor"), ("haazri", "Haazri"), ("kaam", "Kaam"), ("amount", "Rakam", M),
                         ("state", "Haal"), ("by", "Kisne bhari")],
                        lambda r: {"haazri": ", ".join(f"{x.get('item_name')} {qty(x.get('count'))}" for x in r.get("attendance") or [] if x.get("count")) or "—",
                                   "kaam": lines_text(r.get("work"))}),
    "register.kiraya": ("/api/kiraya-register/entries", "Kiraya Register", "Machine, gaadi, shuttering ka kiraya: har istemal, katauti, bill bana ya baaki.",
                        ["operations.kiraya_register.view"],
                        [("date", "Date", "date"), ("no", "KR No"), ("site", "Site"), ("party", "Kiraya party"), ("thing", "Machine / gaadi"), ("meter", "Meter"),
                         ("lines", "Istemal"), ("cut", "Katauti", M), ("amount", "Rakam", M), ("state", "Haal")],
                        lambda r: {"thing": r.get("thing_no") or "—", "lines": lines_text(r.get("lines")), "cut": r.get("cut_amount") or 0,
                                   "meter": f"{qty(r['meter_start'])} → {qty(r.get('meter_end'))} ({qty(r.get('meter_used'))})" if r.get("meter_start") is not None else "—"}),
    "register.trip": ("/api/trip-register/entries", "Trip Register", "Transporter ka gaadi bhaada: har trip, katauti, bill bana ya baaki.", ["operations.trip_register.view"],
                      [("date", "Date", "date"), ("no", "TR No"), ("site", "Site"), ("party", "Transporter"), ("vehicle", "Gaadi"), ("route", "Kahan se → kahan"),
                       ("lines", "Bhaada"), ("cut", "Katauti", M), ("amount", "Rakam", M), ("state", "Haal")],
                      lambda r: {"vehicle": r.get("vehicle_no") or "—", "lines": lines_text(r.get("lines")), "cut": r.get("cut_amount") or 0,
                                 "route": " → ".join(x for x in (r.get("from_place"), r.get("to_place")) if x) or "—"}),
    "register.fee": ("/api/fee-register/entries", "Fee Register", "Consultant / architect ki fees: har bill, GST, TDS katega.", ["operations.fee_register.view"],
                     [("date", "Date", "date"), ("no", "Bill"), ("site", "Site"), ("party", "Consultant"), ("work", "Kaam / stage / visit"), ("their_no", "Unka bill no"),
                      ("fees", "Fees", M), ("gst", "GST", M), ("amount", "Kul", M), ("tds", "TDS katega", M), ("state", "Haal")],
                     lambda r: {"work": r.get("fee_work") or "—", "their_no": r.get("supplier_invoice_no") or "—", "fees": r.get("subtotal"), "gst": r.get("gst_amount"),
                                "tds": r.get("fee_tds_expected") or 0, "state": rk.checking_word(r.get("checked_status"))}),
}
TILES = {
    "register.labour": [("amount", "Kul kaam ki rakam"), ("unbilled", "Bill baaki"), ("billed", "Bill bana"), ("entries", "Entries", "count")],
    "register.kiraya": [("entries", "Istemal", "count"), ("amount", "Rakam"), ("unbilled", "Bill baaki"), ("billed", "Bill bana"), ("cuts", "Katauti")],
    "register.trip": [("entries", "Trip", "count"), ("amount", "Rakam"), ("unbilled", "Bill baaki"), ("billed", "Bill bana"), ("cuts", "Katauti")],
    "register.fee": [("entries", "Entries", "count"), ("amount", "Fees"), ("gst", "GST"), ("grand_total", "Kul (dena hai)"), ("tds", "TDS katega")],
}


ENTRY_OF = {"register.labour": "labour_register", "register.kiraya": "kiraya_register", "register.trip": "trip_register", "register.fee": "bills"}


def book_params(ask, report_id):
    date_from, date_to = rk.period(ask, "month")
    out = {"date_from": date_from, "date_to": date_to, "site_ids": ",".join(ask["sites"]), "party_id": ask["party"]}
    if report_id != "register.fee":
        out["billed"] = ask["billed"]
    if report_id == "register.labour":
        out["checked_status"] = ask["checked"]
    return out


def book_line(report_id, r):
    shape = BOOK[report_id][5]
    fee = report_id == "register.fee"
    return {"date": r.get("bill_date") if fee else r.get("entry_date"), "no": r.get("bill_no") if fee else r.get("entry_no"), "site": r.get("site_name"),
            "party": r.get("party_name"), "amount": r.get("grand_total") if fee else r.get("total_amount"), "state": state(r), "by": r.get("created_by_name") or "—", **shape(r),
            **({"_note": "Cancel / Rejected: total me nahi"} if not LIVE(r) else {}),
            "_open": rk.entry_link(ENTRY_OF[report_id], r.get("id"), r.get("bill_no") if fee else r.get("entry_no"))}


def book_reader(report_id):
    path, title, tagline, _, columns, _ = BOOK[report_id]

    async def read(ask):
        await say_filters(ask)
        data = await ask.reader.get(path, book_params(ask, report_id))
        t, rows = data["totals"], data["entries"]
        off = " · ".join(x for x in (t.get("cancelled") and f"{t['cancelled']} cancel", t.get("rejected") and f"{t['rejected']} Rejected") if x)
        tiles = [b.tile(label, t.get(key) or 0, M if not rest else rest[0], sub=f"{off} (jod me nahi)" if off and key == "entries" else "") for key, label, *rest in TILES[report_id]]
        blocks = [b.tiles(tiles)]
        if rows:
            lines = [book_line(report_id, r) for r in rows]
            shown, page = ask.page(lines)
            table = b.table(f"{title} ({page['total']})", kit.cols(*columns), shown)   # R-BUG-317: the count after the search box
            table["name"], table["page"] = "entries", page
            blocks.append(table)
        else:
            blocks.append(b.note("Is period me koi entry nahi."))
        return b.section(report_id, title, tagline, blocks)
    return read


def book_check(report_id):
    path = BOOK[report_id][0]

    async def check(run, reader: object, query: dict | None = None):
        """With the filters on the person's screen (none = this month), every row shown compared box by box."""
        section = await run(report_id, query or {})
        data = await reader.get(path, book_params(run.asks[report_id], report_id))
        t, rows, ch = data["totals"], data["entries"], kit.checked
        live = [r for r in rows if LIVE(r)]
        add = lambda key, pick=lambda r: True: kit.paise_sum([r for r in live if pick(r)], key) if live else 0  # noqa: E731
        out = [ch(f"{label}: pipeline = website", rk.shown(section, label), t[key]) for key, label, *_ in TILES[report_id]]
        table, fee = rk.table_of(section, "entries"), report_id == "register.fee"
        lines = run.asks[report_id].searched([book_line(report_id, r) for r in rows])   # R-BUG-317: the rows the search box keeps
        out.append(ch("Lines on the pipeline = lines on the website", table["page"]["total"] if table else 0, len(lines)))
        if table:
            pairs = [("no", lambda r: r.get("bill_no" if fee else "entry_no")), ("date", lambda r: r.get("bill_date" if fee else "entry_date")),
                     ("party", lambda r: r.get("party_name")), ("site", lambda r: r.get("site_name")), ("state", rk.apart_checking if fee else apart_state),
                     ("amount", lambda r: r.get("grand_total" if fee else "total_amount"))]
            out += [rk.rows_check("Entries", table, lines), rk.core_check("Entries", table, rows, pairs)]
            if far := await rk.far_page(run, report_id, query, table):
                out += [rk.rows_check("Entries, last page", far, lines), rk.core_check("Entries, last page", far, rows, pairs)]
        if report_id == "register.fee":
            fee_live = [r for r in rows if r.get("checked_status") != "rejected"]
            out += [ch("Kul = every bill added (Rejected chhod kar)", kit.paise_sum(fee_live, "grand_total") if fee_live else 0, t["grand_total"]),
                    ch("Fees = every bill's fees added", kit.paise_sum(fee_live, "subtotal") if fee_live else 0, t["amount"])]
        else:
            out += [ch("Rakam = every live entry added (cancel / Rejected chhod kar)", add("total_amount"), t["amount"]),
                    ch("Bill bana + Bill baaki = Rakam", round((t.get("billed") or 0) + (t.get("unbilled") or 0), 2), t["amount"]),
                    ch("Entries = live entries", len(live), t["entries"])]
        return out
    return check


# ── Salary Register: S01 (slips) + Detailed Reports Salary Payments (payouts) ──

def parts(value):
    return ", ".join(f"{k} {kit.rupees(v)}" for k, v in (value or {}).items()) or "—"


SLIP_MONEY = [money("gross", "Gross", "gross"), money("employee_deductions", "Employee deductions", "employee_deductions")]
SALARY_VIEW = {
    "tiles": [("total_slips", "Payslips", "count"), ("staff_count", "Staff", "count"), ("gross", "Gross"), ("employee_deductions", "Employee deductions"),
              ("salary_tds", "Salary TDS cut"), ("salary_tds_deposited", "Salary TDS deposited"), ("salary_tds_to_deposit", "Salary TDS to deposit"),
              ("advance_recovered", "Advance recovered"), ("net_payable", "Net payable"), ("paid_through_cutoff", "Paid"), ("residual_due", "Due"), ("ctc", "CTC"),
              ("paid_count", "Paid slips", "count"), ("partial_count", "Partial slips", "count"), ("unpaid_count", "Unpaid slips", "count")],
    "tables": ["salary_slips"], "titles": {"salary_slips": "Every payslip"},
    "links": {"salary_slips": lambda r: rk.entry_link("salary_slips", r.get("source_id"), f"{r.get('staff_name') or ''} {r.get('month') or ''}".strip())},   # R-BUG-311
    "columns": {"salary_slips": [
        c("month", "Month"), c("staff_name", "Staff"), c("designation", "Designation"), c("sites", "Sites"), c("earnings", "Earnings", get=lambda r: parts(r.get("earnings"))),
        c("employee_deduction_components", "Deductions", get=lambda r: parts(r.get("employee_deduction_components"))), *SLIP_MONEY,
        money("salary_tds", "Salary TDS", "salary_tds"), c("salary_tds_status", "Salary TDS deposit"),
        money("entitlement_before_recovery", "Entitlement", "entitlement_before_recovery"), money("advance_recovered", "Advance recovered", "advance_recovered"),
        money("net_payable", "Net payable", "net_payable"), money("paid_through_cutoff", "Paid", "paid_through_cutoff"), money("residual_due", "Due", "residual_due"),
        c("status", "Status", get=lambda r: kit.human(r.get("status"))), money("employer_pf", "Employer PF", "employer_pf"), money("employer_esi", "Employer ESI", "employer_esi"),
        money("ctc", "CTC", "ctc")]}}
SALARY = "/api/salary-v2/reports/salary-register"
PAYOUTS = f"{rk.DR}/salary-payments"


def salary_params(ask):
    return {"month": ask["month"], "site_id": ask["site"], "designation": ask["designation"], "payment_status": ask["payment_status"], "search": ask["search"],
            "date_from": ask["date_from"], "date_to": ask["date_to"]}


def payout_params(ask) -> dict:
    """The payouts of the payslips' staff: a staff search / designation is matched on each payslip (name and designation at payroll time,
    inactive staff too), by the website's own Salary Payments list; never a payment-number search (R-BUG-310 / 322 / 323)."""
    return {"month": ask["month"], "sites": ask["site"], "date_from": ask["date_from"], "date_to": ask["date_to"],
            "designation": ask["designation"], "staff_search": ask["search"]}


async def payouts(ask):
    """The payout cards, when this person may open Detailed Reports (the website asks that right for them)."""
    try:
        return await rk.cards(ask, PAYOUTS, payout_params(ask), own=ask["table"] == "payouts")
    except HTTPException as error:
        if error.status_code == 403:
            return None, None
        raise


async def salary(ask):
    await say_filters(ask)
    data = await ask.reader.get(SALARY, salary_params(ask))
    period = data.get("period") or {}
    ask.period = {"kind": "range", "from": period.get("from"), "to": period.get("to"), "text": f"{period.get('from')} to {kit.b.fmt(period.get('to'), 'date')}"}
    blocks = rk.section_view(ask, data, SALARY_VIEW)
    if ask.wants("payouts"):
        got, page = await payouts(ask)
        if got is not None:
            s = got["summary"]
            if not ask["table"]:
                blocks.append(b.tiles(rk.detailed_tiles(s, "salary-payments") + [b.tile("Payout total", s.get("total_amount") or 0, M, "teal")], "Salary payments"))
            block = rk.card_table("Salary payments", got["cards"], page, "salary-payments")
            block["name"] = "payouts"
            if ask["payment_status"]:
                block["note"] = "Payment status sirf payslips par lagta hai; payments sab dikhte hain (inke staff ke)."
            blocks.append(block)
        elif not ask["table"]:
            blocks.append(b.note("Salary payments ki list Detailed Reports ke haq se khulti hai (website jaisa); woh haq aapke paas nahi."))
    return b.section("register.salary", "Salary Register", "Har payslip (kamaai, katauti, Salary TDS, net, paid, due) aur har salary payment.", blocks)


async def check_salary(run, reader: object, query: dict | None = None):
    section, ask = await run("register.salary", query or {}), run.asks["register.salary"]
    data = await reader.get(SALARY, salary_params(ask))
    out = rk.view_check(section, data, SALARY_VIEW)
    s = data["sections"]["summary"]
    if s["net_payable"] is not None and s["paid_through_cutoff"] is not None:   # the website leaves both empty when a slip has no such figure
        out.append(kit.checked("Net payable − Paid = Due", round(s["net_payable"] - s["paid_through_cutoff"], 2), s["residual_due"]))
    params = payout_params(ask)
    got = await reader.maybe(PAYOUTS, {**params, "page": 1, "limit": 1})
    if got is not None:
        _, rows = await rk.every_card(reader, PAYOUTS, params)
        live = [r for r in rows if r.get("checked_status") != "rejected"]
        table = rk.table_of(section, "payouts")
        out += [*([kit.checked("Payout total: pipeline = website", rk.shown(section, "Payout total"), got["summary"]["total_amount"])] if not ask["table"] else []),
                kit.checked("Payout total = every payout added (Rejected chhod kar)", kit.paise_sum(live, "amount") if live else 0, got["summary"]["total_amount"]),
                kit.checked("Payouts on the pipeline = payouts on the website", table["page"]["total"] if table else 0, len(rows))]
        if table:
            out += [rk.rows_check("Salary payments", table, [rk.card_line("salary-payments", r) for r in rows]),
                    rk.core_check("Salary payments", table, rows, rk.core_pairs("salary-payments"))]
    return out


# ── Stock Ledger: the Stock Ledger page (all / many items) ──

LEDGER = "/api/inventory/stock-ledger-multi"
TYPE_WORD = {ch["id"]: ch["name"] for ch in TXN_TYPES}


def ledger_line(r: dict) -> dict:
    return {"date": r.get("date"), "item": r.get("item_name"), "type": TYPE_WORD.get(r.get("txn_type"), r.get("txn_type")), "ref": r.get("txn_no") or "—",
            "site": r.get("site_name"), "in": r.get("qty_in") or 0, "out": r.get("qty_out") or 0, "rate": r.get("rate"), "balance": r.get("running_balance"),
            "amount": r.get("amount")}


def ledger_params(ask):
    return {"item_ids": ",".join(ask["items"]), "site_id": ",".join(ask["sites"]), "from_date": ask["date_from"], "to_date": ask["date_to"], "txn_type": ask["type"]}


async def stock_ledger(ask):
    await say_filters(ask)
    if ask["date_from"] or ask["date_to"]:
        ask.period = kit.period_words(ask["date_from"] or "shuru", ask["date_to"] or kit.today().isoformat())
    data = await ask.reader.get(LEDGER, ledger_params(ask))
    rows, items = data.get("ledger") or [], data.get("items_summary") or []
    unit = lambda x: (x or "").strip().lower()   # noqa: E731  the website keeps one balance per item and unit
    moved = {}
    for r in rows:
        m = moved.setdefault((r["item_id"], unit(r.get("item_unit"))), [0.0, 0.0])
        m[0] += float(r.get("qty_in") or 0)
        m[1] += float(r.get("qty_out") or 0)
    blocks = [] if ask["table"] else [b.tiles([b.tile("Items", data.get("items_count", len(items)), "count"), b.tile("Entries", data.get("total_entries", len(rows)), "count"),
                                               b.tile("In", round(sum(v[0] for v in moved.values()), 4), "count", "green"),
                                               b.tile("Out", round(sum(v[1] for v in moved.values()), 4), "count", "red"),
                                               b.tile("Entries value (in + out)", kit.paise_sum(rows, "amount") if rows else 0, M)])]   # NC-12: a movement total, not stock value
    if ask.wants("items"):
        lines = [{"item": i.get("item_name"), "unit": i.get("unit"), "opening": i.get("opening_quantity"), "in": round(moved.get((i["item_id"], unit(i.get("unit"))), [0, 0])[0], 4),
                  "out": round(moved.get((i["item_id"], unit(i.get("unit"))), [0, 0])[1], 4), "closing": i.get("closing_quantity"), "stock": i.get("total_stock"),
                  "_open": kit.open_link("stock-ledger", i.get("item_name"), **{k: v for k, v in ask.carry().items() if k not in ("items", "table")}, items=i["item_id"])}
                 for i in items if moved.get((i["item_id"], unit(i.get("unit")))) or i.get("opening_quantity") or i.get("closing_quantity")]
        shown, page = ask.table_page("items", lines)
        block = b.table(f"Item-wise: aaya, gaya, bacha ({len(lines)})", kit.cols(("item", "Item"), ("unit", "Unit"), ("opening", "Opening", "count"), ("in", "In", "count"),
                                                                                  ("out", "Out", "count"), ("closing", "Closing (bacha)", "count"), ("stock", "Aaj ka stock", "count")),
                        shown)
        block["name"], block["page"] = "items", page
        blocks.append(block)
    if ask.wants("ledger"):
        lines = [ledger_line(r) for r in rows]
        shown, page = ask.table_page("ledger", lines)
        total = {"date": "Total", "in": round(sum(x["in"] for x in lines), 4), "out": round(sum(x["out"] for x in lines), 4)} if lines else None
        block = b.table(f"Ledger ({len(lines)})", kit.cols(("date", "Date", "date"), ("item", "Item"), ("type", "Type"), ("ref", "Ref No"), ("site", "Site"), ("in", "In", "count"),
                                                         ("out", "Out", "count"), ("rate", "Rate", M), ("balance", "Balance", "count")), shown, total)
        block["name"], block["page"] = "ledger", page
        blocks.append(block)
    if not rows and not ask["table"]:
        blocks.append(b.note("Is filter me koi stock entry nahi."))
    return b.section("stock-ledger", "Stock Ledger", "Har item ka aana, jaana aur bacha: date-wise, site-wise.", blocks)


async def check_stock(run, reader: object, query: dict | None = None):
    section = await run("stock-ledger", query or {})
    data = await reader.get(LEDGER, ledger_params(run.asks["stock-ledger"]))
    rows, items, ch = data.get("ledger") or [], data.get("items_summary") or [], kit.checked
    unit = lambda x: (x or "").strip().lower()   # noqa: E731  one balance per item and unit, like the website
    moved = {}
    for r in rows:
        key = (r["item_id"], unit(r.get("item_unit")))
        moved[key] = moved.get(key, 0) + float(r.get("qty_in") or 0) - float(r.get("qty_out") or 0)
    off = [i["item_name"] for i in items
           if abs((i.get("opening_quantity") or 0) + moved.get((i["item_id"], unit(i.get("unit"))), 0) - (i.get("closing_quantity") or 0)) > 0.0001]
    ledger, whole = rk.table_of(section, "ledger"), not run.asks["stock-ledger"]["table"]
    return [*([ch("Entries: pipeline = website", rk.shown(section, "Entries"), data.get("total_entries", len(rows))),
               ch("Items: pipeline = website", rk.shown(section, "Items"), data.get("items_count", len(items)))] if whole else []),
            *([ch("Ledger lines on the pipeline = lines on the website", ledger["page"]["total"] if ledger else 0, len(rows))] if ledger or whole else []),
            *([rk.rows_check("Ledger", ledger, [ledger_line(r) for r in rows])] if ledger else []),
            ch("Every item: opening + in − out = closing", len(off), 0, ", ".join(off[:5]))]


def spec(report_id, name, read, website, rights, filters, source, levels, meaning, understand, errors, group="registers"):
    return {"id": report_id, "group": group, "name": name, "website": website, "rights": rights, "read": read, "source": source, "filters": filters, "levels": levels,
            "meaning": meaning, "intent": meaning, "understand": understand, "errors": errors, "files": ["excel", "pdf"]}


BOOK_FILTERS = [rk.SITES, rk.FROM_MONTH, rk.TO, PARTY]
BOOK_ERRORS = "Kuch na ho to 'Is period me koi entry nahi.' Report check: tiles = website; Rakam = live entries ka jod; Bill bana + Bill baaki = Rakam; lines = website."
REPORTS = [
    spec("register.salary", "Salary Register", salary, "/salary → Reports → S01 Salary Register (+ /reports/detailed → Salary Payments)", ["finance.salary.view"],
         [F("month", "Salary month", "text", about="YYYY-MM. Khaali = sab mahine."), F("date_from", "From", "date", about="Khaali = shuru se (website jaisa)."),
          F("date_to", "To", "date", about="Khaali = aaj."), rk.SITE, F("designation", "Designation", "text"), F("payment_status", "Payment status", "choice", choices=PAY_STATUS),
          F("search", "Search", "text", about="Website ka search box (staff ka naam)."), *kit.TABLE], [SALARY, PAYOUTS], ["Company (tiles)", "Payslip", "Payout"],
         "Har payslip: kamaai, katauti, Salary TDS, net payable, paid, due; aur har salary payment (payout / reversal).",
         "Net payable − Paid = Due. Employer PF / ESI CTC me judte hain, staff ko milne wale me nahi. Payment list Detailed Reports ke haq se.",
         "Report check: tiles = website; slips = website; footer = website ka jod; Net payable − Paid = Due; payouts ka jod = website."),
    spec("register.labour", "Labour Register", book_reader("register.labour"), "/labour-register → Entries", BOOK["register.labour"][3],
         [*BOOK_FILTERS, F("billed", "Bill", "choice", choices=BILLED, about="Khaali = sab. Tiles hamesha poore period ke (website jaisa)."),
          F("checked", "Checking", "choice", choices=CHECKS4), *kit.PAGING], [BOOK["register.labour"][0]], ["Company (tiles)", "Entry"],
         "Thekedar ki har entry: haazri, kaam, rakam, bill bana ya baaki, checking.", "Kharcha payment par hota hai, entry par nahi (website jaisa).", BOOK_ERRORS),
    spec("register.fee", "Fee Register", book_reader("register.fee"), "/fee-register → Entries", BOOK["register.fee"][3], [*BOOK_FILTERS, *kit.PAGING],
         [BOOK["register.fee"][0]], ["Company (tiles)", "Fee bill"], "Consultant / architect ka har fee bill: fees, GST, kul, TDS katega.",
         "Rejected bill jod me nahi (website jaisa).", "Report check: tiles = website; Kul aur Fees = bills ka jod; lines = website."),
    spec("register.kiraya", "Kiraya Register", book_reader("register.kiraya"), "/kiraya-register → Istemal", BOOK["register.kiraya"][3],
         [*BOOK_FILTERS, F("billed", "Bill", "choice", choices=BILLED, about="Khaali = sab."), *kit.PAGING], [BOOK["register.kiraya"][0]], ["Company (tiles)", "Istemal"],
         "Har kiraya istemal: machine / gaadi, meter, katauti, rakam, bill bana ya baaki.", "Rakam = istemal − katauti.", BOOK_ERRORS),
    spec("register.trip", "Trip Register", book_reader("register.trip"), "/trip-register → Trips", BOOK["register.trip"][3],
         [*BOOK_FILTERS, F("billed", "Bill", "choice", choices=BILLED, about="Khaali = sab."), *kit.PAGING], [BOOK["register.trip"][0]], ["Company (tiles)", "Trip"],
         "Har trip: gaadi, kahan se kahan, bhaada, katauti, rakam, bill bana ya baaki.", "Rakam = bhaada − katauti.", BOOK_ERRORS),
    spec("stock-ledger", "Stock Ledger", stock_ledger, "/inventory/stock-ledger", ["operations.inventory.view"],
         [F("items", "Items", "multi", "items", "Khaali = sab items."), rk.SITES, F("date_from", "From", "date", about="Khaali = shuru se."), rk.TO,
          F("type", "Type", "choice", choices=TXN_TYPES, about="Khaali = sab."), *kit.TABLE], [LEDGER], ["Company (tiles)", "Item", "Ledger line"],
         "Har item ka aana (GRN, transfer in), jaana (consumed, transfer out) aur bacha: item-wise aur line-wise.",
         "Opening + In − Out = Closing (har item). Balance = us item ka chalta bacha (website jaisa).",
         "Kuch na ho to 'Is filter me koi stock entry nahi.' Report check: entries = website; har item opening + in − out = closing."),
]
CHECKS = {**{rid: book_check(rid) for rid in BOOK}, "register.salary": check_salary, "stock-ledger": check_stock}
