"""Pipeline v4: what the 13 new registers share. Every figure is the website address's own; the app only draws it."""
from . import kit, views
from .kit import F, b

M = "money2"
DR = "/api/detailed-reports"
MOST = 200   # the website's own largest page
CHECK_CHOICES = [{"id": "checked", "name": "Checked"}, {"id": "unchecked", "name": "Unchecked"}]

SITES = F("sites", "Sites", "multi", "sites", "Koi site na chuno = aapki sab sites (website jaisa).")
SITE = F("site", "Site", "one", "sites", "Khaali = aapki sab sites.")
FROM_FY = F("date_from", "From", "date", about="Khaali = is financial year ki 1 April (website ka 'This FY').")
FROM_MONTH = F("date_from", "From", "date", about="Khaali = is mahine ki 1 taarikh (website ka 'Is mahine').")
TO = F("date_to", "To", "date", about="Khaali = aaj.")
CHECKED = F("checked", "Checking", "choice", choices=CHECK_CHOICES, about="Khaali = sab (website ka 'all').")
KEYWORD = F("keyword", "Search", "text", about="Website ka apna search box (number, party, remarks).")
AMOUNTS = [F("amount_min", "Amount from", "number"), F("amount_max", "Amount up to", "number")]
PARTIES = F("parties", "Individuals", "multi", "parties", "Khaali = sab.")
PAGE = [F("offset", "Rows to skip", "number", hidden=True), F("limit", "Rows per page (100, sabse zyada 200)", "number", hidden=True)]


def period(ask, start="fy"):
    """The register's dates: the website's own default when left empty."""
    day = kit.today()
    first = kit.fy_start(day) if start == "fy" else day.replace(day=1)
    out = ask["date_from"] or first.isoformat(), ask["date_to"] or day.isoformat()
    ask.period = kit.period_words(*out)
    return out


def checking_word(value):
    return {"checked": "Checked", "flagged": "2nd Opinion", "rejected": "Rejected"}.get(value, "Unchecked")


async def cards(ask, path, params, own=True):
    """One page of a card register (the website pages it itself: 1-200 a page). own=False: another table of the report is being paged, this one stays on page 1."""
    limit = max(1, min(int(ask.chosen.get("limit") or kit.PAGE), MOST))
    number = max(0, int(ask.chosen.get("offset") or 0)) // limit + 1 if own else 1
    data = await ask.reader.get(path, {**params, "page": number, "limit": limit})
    return data, {"offset": (number - 1) * limit, "limit": limit, "total": data["total"], "more": number < data["pages"], "search": ""}


async def every_card(reader, path, params):
    """Report check: every card of the register, page by page (the website's own pages)."""
    rows, number = [], 1
    while True:
        data = await reader.get(path, {**params, "page": number, "limit": MOST})
        rows += data["cards"]
        if number >= data["pages"] or number >= 200:
            return data, rows
        number += 1


def facts(card):
    """The website's cardFacts: number, date, amount (minus = reversal / refund), party, site, type, bank."""
    pick = lambda *keys: next((card[k] for k in keys if card.get(k)), "")  # noqa: E731
    ref = (card.get("source_type") == "bill" and card.get("bill_no")) or pick("challan_no", "bill_no", "payment_no", "expense_no", "receipt_no", "transfer_no", "deal_no",
                                                                          "txn_no", "pay_no", "entry_no") or (card.get("id") or "")[:8]
    amount = card["register_amount"] if isinstance(card.get("register_amount"), (int, float)) and not isinstance(card.get("register_amount"), bool) else \
        pick("grand_total", "total_amount", "amount", "amount_received", "net_amount", "bill_amount", "interest_due_final") or 0
    minus = card.get("entry") in ("reversal", "refund")
    site = card.get("site_name") or (f"{card['source_site_name']} → {card['destination_site_name']}" if card.get("source_site_name") and card.get("destination_site_name") else "") \
        or card.get("site_split") or ""
    kind = card.get("expense_module") or card.get("txn_type_display") or (" · ".join(x for x in (card.get("entry"), card.get("salary_month")) if x) if card.get("pay_no") else "") \
        or ("reversal" if card.get("kind") == "reversal" else "") or (card.get("entry") if minus else "") or ""
    return {"ref": ref, "date": pick("challan_date", "bill_date", "payment_date", "expense_date", "entry_date", "receipt_date", "transfer_date", "deal_date", "income_date",
                                     "txn_date", "period_end_date") or None,
            "amount": amount, "party": pick("party_name", "staff_name", "counterparty_name", "paid_to"), "site": site, "type": str(kind).replace("_", " "),
            "bank": "Cash" if card.get("mode") == "cash" else card.get("bank_display") or "", "checking": checking_word(card.get("checked_status")),
            "in_total": card.get("in_register_total", True)}


# A row's own entry type (register kind / the website row's source_type -> the entry type the door opens)
MODULE_OF = {"bills": "bills", "payments": "payments", "challans": "challans", "salary-payments": "salary_payments", "receipt": "govt_receipts",
             "other_income": "other_income", "transfer": "site_transfers_v2", "expense": "expenses"}


def entry_link(module: str | None, entry_id: str | None, title: str = "") -> dict | None:
    """Tapping the row opens its entry: GET /entries/{module}/{id} (the whole saved entry, like the website's own page / checker window)."""
    return {"entry": {"module": module, "id": entry_id}, "path": f"/entries/{module}/{entry_id}", "title": title} if module and entry_id else None


def source_link(row: dict) -> dict | None:
    return entry_link(MODULE_OF.get(row.get("source_type")), row.get("source_id"), row.get("receipt_no") or row.get("entry_no") or row.get("transfer_no") or row.get("ref") or "")


def card_line(kind: str, card: dict) -> dict:
    """One card as the register shows it (the screen and the Report check build it the same way)."""
    line = facts(card)
    if not line.pop("in_total"):
        line["_note"] = "Internal transfer: list me hai, total me nahi"
    link = entry_link(MODULE_OF.get(kind), card.get("id"), line["ref"])
    return line | ({"_open": link} if link else {})


def card_table(title: str, rows: list, page: dict, kind: str) -> dict:
    """The website's card list, in its own order (newest first). Grey rows (in_total False) are listed, never added."""
    columns = [("ref", "Number"), ("date", "Date", "date"), ("party", "Party"), ("site", "Site"), ("type", "Type"), ("amount", "Amount", M), ("checking", "Checking")]
    if kind == "payments":
        columns.insert(-1, ("bank", "Bank"))
    lines = [card_line(kind, c) for c in rows]
    block = b.table(f"{title} ({page['total']})", kit.cols(*columns), lines)
    block["name"], block["page"] = "entries", page
    return block


def detailed_tiles(summary, report):
    """The website's Detailed Reports header figures, with its own show-rules."""
    s, rev = summary, (summary.get("reversed_amount") or 0) + (summary.get("refund_amount") or 0)
    items = [b.tile("Count", s.get("count"), "count"),
             (s.get("total_amount") or 0) > 0 and b.tile("Total Amount", s["total_amount"], M, "teal"),
             (s.get("total_net") or 0) > 0 and b.tile("Net", s["total_net"], M),
             (s.get("total_commission") or 0) > 0 and b.tile("Commission", s["total_commission"], M),
             (s.get("total_pending") or 0) > 0 and b.tile("Pending", s["total_pending"], M),
             (s.get("unchecked_count") or 0) > 0 and b.tile("Unchecked", s["unchecked_count"], "count", "gold"),
             report == "payments" and rev != 0 and b.tile("Reversed / Refund", round(rev, 2), M),
             report == "salary-payments" and (s.get("reversals") or 0) != 0 and b.tile("Payouts", s.get("gross_payouts") or 0, M),
             report == "salary-payments" and (s.get("reversals") or 0) != 0 and b.tile("Reversals", s.get("reversals") or 0, M),
             s.get("selected_site_share") is not None and b.tile("Site Share", s["selected_site_share"], M)]
    return [x for x in items if x]


def shown(section, label):
    """Report check: one tile's value as the pipeline showed it."""
    for block in section["blocks"]:
        for item in block.get("items") or []:
            if item.get("label") == label:
                return item.get("value")
    return None


def table_of(section, name):
    return next((x for x in section["blocks"] if x.get("name") == name), None)


async def far_page(run, report_id: str, query: dict | None, table: dict | None) -> dict | None:
    """R-BUG-318: rows from across the report, not only the first ones: when the list runs past the screen's page, its last page is opened too
    (same filters) and compared the same way. None = everything is already on the screen."""
    page = (table or {}).get("page") or {}
    limit, start, total = page.get("limit") or 0, page.get("offset") or 0, page.get("total") or 0
    if not table or not limit or total <= start + len(table.get("rows") or []):
        return None
    section = await run(report_id, {**(query or {}), "offset": (total - 1) // limit * limit, "limit": limit})
    return table_of(section, table.get("name") or "entries")


def rows_check(name: str, table: dict | None, expected: list[dict]) -> dict:
    """Report check, row by row: every row the pipeline shows = the website's own row in the same place, box by box."""
    shown = (table or {}).get("rows") or []
    start = ((table or {}).get("page") or {}).get("offset") or 0
    want = expected[start:start + len(shown)]
    keys = [c["key"] for c in (table or {}).get("columns") or []]
    bad = [i for i, (got, exp) in enumerate(zip(shown, want, strict=False)) if any(got.get(k) != exp.get(k) for k in keys)]
    same = len(shown) - len(bad) if len(want) == len(shown) else len(want)
    return kit.checked(f"{name}: every row shown = the website's row, box by box", same, len(shown), f"first different row: {start + bad[0] + 1}" if bad else "")


CORE = {"bills": "grand_total", "payments": "amount", "challans": "grand_total", "salary-payments": "amount"}


def card_money(kind: str):
    """R-BUG-291: a card's amount straight from the website's own entry (its register figure when the website gives one)."""
    field = CORE[kind]
    return lambda r: r["register_amount"] if isinstance(r.get("register_amount"), (int, float)) and not isinstance(r.get("register_amount"), bool) else r.get(field)


SKIP = object()
# R-BUG-291: each register's identity boxes read straight from the website card's own fields (written apart from facts()).
IDENTITY = {
    "bills": (("ref", lambda r: r.get("challan_no") or r.get("bill_no")), ("date", lambda r: r.get("challan_date") or r.get("bill_date")),
              ("party", lambda r: r.get("party_name"))),
    "payments": (("ref", lambda r: r.get("payment_no")), ("date", lambda r: r.get("payment_date")), ("party", lambda r: r.get("party_name"))),
    "challans": (("ref", lambda r: r.get("challan_no")), ("date", lambda r: r.get("challan_date")), ("party", lambda r: r.get("party_name"))),
    "salary-payments": (("ref", lambda r: r.get("pay_no")), ("date", lambda r: r.get("payment_date")), ("party", lambda r: r.get("staff_name"))),
}


WORDS = {"checked": "Checked", "flagged": "2nd Opinion", "rejected": "Rejected"}   # R-BUG-291: the Checking word, read apart from checking_word


def apart_checking(r: dict) -> str:
    return WORDS.get(r.get("checked_status"), "Unchecked")


def apart_type(kind: str):
    """R-BUG-291: the row's type straight from the website card (a salary payout: its entry and its slip's month)."""
    if kind == "salary-payments":
        return lambda r: " · ".join(x for x in (r.get("entry"), r.get("salary_month")) if x)
    return lambda r: str(r.get("expense_module") or r.get("txn_type_display") or ("reversal" if r.get("kind") == "reversal" else "")
                         or (r.get("entry") if r.get("entry") in ("reversal", "refund") else "")).replace("_", " ")


def core_pairs(kind: str) -> list:
    """Number, date, party, site (when the website card names one), type, Checking, bank (payments) and money of every row, from the website's own fields."""
    bank = [("bank", lambda r: "Cash" if r.get("mode") == "cash" else r.get("bank_display") or "")] if kind == "payments" else []
    return [*IDENTITY[kind], ("site", lambda r: r.get("site_name") or SKIP), ("type", apart_type(kind)), ("checking", apart_checking), *bank, ("amount", card_money(kind))]


def same(left, right) -> bool:
    if isinstance(left, (int, float)) or isinstance(right, (int, float)):
        return kit.near(left or 0, right or 0)
    return (left or "") == (right or "")


def core_check(name: str, table: dict | None, raw: list[dict], pairs: list) -> dict:
    """R-BUG-291: every row shown, found by its own entry id, against the website's own entry: the identity and money boxes are read here
    straight from the website's fields, never through the screen's own mapping."""
    shown = (table or {}).get("rows") or []
    by_id = {r.get("id"): r for r in raw}
    bad = []
    for i, row in enumerate(shown):
        src = by_id.get(((row.get("_open") or {}).get("entry") or {}).get("id"))
        if not src or any(not same(row.get(key), want) for key, get in pairs if (want := get(src)) is not SKIP):
            bad.append(i)
    return kit.checked(f"{name}: every row shown = its own website entry (read apart)", len(shown) - len(bad), len(shown), f"first different row: {bad[0] + 1}" if bad else "")


def view_lines(view: dict, name: str, rows: list[dict]) -> list[dict]:
    """A config screen table's rows as the pipeline draws them (views.table), from the website's own rows."""
    return [{col["key"]: (col["get"](row) if col["get"] else row.get(col["key"])) for col in view["columns"][name]} for row in rows]


def view_check(section, data, view):
    """Report check of a website config screen: every tile = website; every table's lines = website; footer = summary where the website says so."""
    c, sections = kit.checked, data.get("sections") or {}
    summary = sections.get("summary") or {}
    whole = any(x.get("type") == "tiles" for x in section["blocks"])   # False = the person is paging one table: only that table is on screen
    out = [c(f"{label}: pipeline = website", shown(section, label), summary[key]) for key, label, *rest in view["tiles"]   # both empty = nothing to compare
           if whole and key in summary and (rest or ["money"])[0] != "text" and (summary[key] is not None or shown(section, label) is not None)]
    for name in view["tables"]:
        table, rows = table_of(section, name), sections.get(name) or []
        if not table and not whole:
            continue
        out.append(c(f"{view['titles'].get(name, name)}: lines on the pipeline = lines on the website", table["page"]["total"] if table and table.get("page") else 0, len(rows)))
        for col in view["columns"][name]:
            if col["total"] == "sum" and col["kind"] == M and table and rows and all(r.get(col["key"]) is not None for r in rows):
                out.append(c(f"{view['titles'].get(name, name)} · {col['label']}: footer = every row added", table["total"][col["key"]], kit.paise_sum(rows, col["key"])))
        if table:
            out.append(rows_check(view["titles"].get(name, name), table, view_lines(view, name, rows)))
    return out


def section_view(ask, data, view):
    return views.blocks(ask, data, view)
