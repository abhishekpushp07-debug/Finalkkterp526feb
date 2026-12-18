"""Pipeline v4 Pocket 12 (4.1: Pocket 4): Checking from the app, through the website's own Checking (/checking): the same waiting list and
filters (type, site, Pending / 2nd Opinion, date, search), the same 30-second review clock (opening the detail starts it), the same
Check / Flag / Reject rules (a reason for Flag and Reject, the confirm box for Check, nobody checks his own entry, a second opinion where the
website asks for one). The detail shows the whole saved entry the website's checker window shows. Every result goes to the website's history."""
from fastapi import HTTPException
import maker_checker
import second_opinion
from late_entry import late_tag
from party_banks import payee_text

from .create import KEY, can
from .inner import fail, reason
from .regkit import entry_link

NUMBER = ("challan_no", "bill_no", "payment_no", "expense_no", "receipt_no", "advance_no", "deal_no", "entry_no", "slip_no", "_ref")
DATE = ("challan_date", "bill_date", "payment_date", "expense_date", "receipt_date", "advance_date", "deal_date", "entry_date", "salary_date", "_date", "date")
AMOUNT = ("grand_total", "net_amount", "amount", "amount_received", "bill_amount", "total_amount", "_amount")
PARTY = ("party_name", "counterparty_name", "paid_to", "staff_name")
STATUSES = ("checked", "flagged", "rejected")
WAITING = ("unchecked", "flagged")   # the website's two lists: All Pending, 2nd Opinion
PAY_KIND = {"payment": "Payment", "payment_tds": "Payment + Individual TDS", "tds_only": "Only Individual TDS"}
RECEIPT_KIND = {"original": "Govt receipt", "receipt_reversal": "Receipt reversed", "collection": "Deduction received back",
                "collection_reversal": "Received-back reversed", "writeoff": "Deduction closed", "writeoff_reversal": "Closed deduction reopened"}
GOODS = (("Subtotal", "subtotal", "money2"), ("Discount", "discount_amount", "money2"), ("Transport", "transport_charge", "money2"),
         ("Labour charge", "labour_charge", "money2"), ("Other charge", "other_charge", "money2"), ("GST %", "gst_percent", "number"),
         ("GST", "gst_amount", "money2"), ("Grand total", "grand_total", "money2"))
FACTS = {   # the website checker window's boxes per classic entry type (BillDetail, PaymentDetail + TdsPartsCard, ReceiptCheckDetail, GenericDetail)
    "challans": (("Challan no", "challan_no", "text"), ("Company challan no", "company_challan_no", "text"), ("Vehicle no", "vehicle_no", "text"),
                 ("Challan date", "challan_date", "date"), ("Site", "site_name", "text"), ("Supplier", "party_name", "text"), *GOODS),
    "bills": (("Bill no", "bill_no", "text"), ("Bill type", "bill_type", "text"), ("Bill date", "bill_date", "date"), ("Site", "site_name", "text"),
              ("Party", "party_name", "text"), ("Party ka bill / invoice no", "supplier_invoice_no", "text"), ("Challans", "_challans", "text"), *GOODS,
              ("Retention roka", "retention_amount", "money2"), ("Individual TDS roka", "withholding_amount", "money2")),
    "payments": (("Payment no", "payment_no", "text"), ("Payment date", "payment_date", "date"), ("Site", "site_name", "text"), ("Party", "party_name", "text"),
                 ("Payment kind", "_kind", "text"), ("Paid to party", "party_amount", "money2"), ("Individual TDS to Govt", "tds_amount", "money2"),
                 ("Individual TDS challan no", "tds_challan_no", "text"), ("Amount (total credited to party)", "amount", "money2"),
                 ("Kis bank se", "_paid_from", "text"), ("Kis account me gaya (party)", "_payee", "text"), ("Account kaunsa", "_payee_note", "text"),
                 ("UTR / Ref (tax: Challan / UTR)", "reference_no", "text"), ("Cheque", "cheque_no", "text"),
                 ("Tax period", "tax_period", "text"), ("Prakar", "payment_purpose", "text")),
    "govt_receipts": (("Entry type", "_kind", "text"), ("Receipt no", "receipt_no", "text"), ("Receipt date", "receipt_date", "date"), ("Site", "site_name", "text"),
                      ("RA bill no", "ra_bill_no", "text"), ("Expected gross", "expected_amount", "money2"), ("Gross (govt bill)", "gross_amount", "money2"),
                      ("RA bill GST", "ra_bill_gst", "money2"), ("TDS cut", "tds_deduction", "money2"), ("GST TDS cut", "gst_deduction", "money2"),
                      ("Retention (held by govt)", "retention_deduction", "money2"), ("Roka hua paisa", "_held_kind", "text"), ("Other deduction", "other_deduction", "money2"),
                      ("Royalty / Seigniorage (in Other)", "seigniorage_fee", "money2"), ("Penalty / Time Extension (in Other)", "time_extension_charge", "money2"),
                      ("Labour Cess (in Other)", "labour_cess", "money2"), ("Mode", "_mode", "text"), ("Cheque / ref no", "cheque_no", "text"),
                      ("Received in bank", "bank_label", "text"), ("Cheque amount (to bank)", "net_amount", "money2")),
    "expenses": (("Entry no", "expense_no", "text"), ("Date", "expense_date", "date"), ("Site", "site_name", "text"), ("Kisko / kis par", "paid_to", "text"),
                 ("Category", "category", "text"), ("Wallet", "wallet_name", "text"), ("Amount", "amount", "money2"), ("Description", "description", "text")),
    "salary_slips": (("Staff", "staff_name", "text"), ("Designation", "designation", "text"), ("Month", "month", "text"), ("Salary date", "salary_date", "date"),
                     ("Site", "site_name", "text"), ("Gross", "gross", "money2"), ("Deductions", "total_deductions", "money2"),
                     ("Advance recovery", "advance_recovery_amount", "money2"), ("Net salary", "net_salary", "money2"), ("Paid", "paid_amount", "money2"),
                     ("Balance", "balance", "money2"), ("Payment status", "payment_status", "text")),
    "staff_advances": (("Advance no", "advance_no", "text"), ("Date", "advance_date", "date"), ("Staff", "staff_name", "text"), ("Site", "site_name", "text"),
                       ("Amount", "amount", "money2"), ("Remaining", "remaining_amount", "money2"), ("Purpose", "purpose", "text"), ("Status", "status", "text")),
}
ALWAYS = ("amount", "grand_total", "gross_amount", "net_amount")   # shown even at 0, like the website; other zero boxes are left out
COMMON = (("Remarks", "remarks", "text"), ("Banaya", "created_by_name", "text"), ("Banaya", "operator_name", "text"), ("Kab", "created_at", "datetime"),
          ("Checking", "checked_status", "text"), ("Flag / reject ka reason", "flag_reason", "text"), ("Flag / reject ka reason", "rejection_reason", "text"))


def first(row: dict, keys: tuple):
    return next((row[k] for k in keys if row.get(k) not in (None, "")), None)


def card(row: dict, user: dict) -> dict:
    return {"module": row["_module"], "id": row["id"], "type": row.get("_label") or row["_module"], "number": first(row, NUMBER),
            "date": first(row, DATE) or (row.get("created_at") or "")[:10], "site": row.get("site_name"), "site_id": row.get("_site_id") or row.get("site_id"),
            "party": first(row, PARTY), "amount": first(row, AMOUNT), "remarks": row.get("remarks"), "by": row.get("operator_name"), "at": row.get("created_at"),
            "status": row.get("checked_status"), "flag_reason": row.get("flag_reason"), "flagged_by": row.get("flagged_by_name"),
            "own": user["id"] in maker_checker.makers(row), "can_decide": may_decide(user, row), "late": late_tag(row)}


def may_decide(user: dict, entry: dict) -> bool:
    """R-BUG-300: the website's own rule: the Checking approve right, never an entry one made or last changed, never the 2nd Opinion of
    one's own first Flag / Reject, never a final Rejected entry."""
    status = entry.get("checked_status") or "unchecked"
    return (can(user, "workflow.checking.approve") and user["id"] not in maker_checker.makers(entry) and status != "rejected"
            and not (status == second_opinion.WAITING and second_opinion.first_mine(entry, user)))


def kept(c: dict, sites: set, status: str | None, date_from: str | None, date_to: str | None) -> bool:
    """The website Checking screen's own filters: site (many), Pending / 2nd Opinion, the entry's own date (from / to)."""
    return ((not sites or c["site_id"] in sites) and (not status or c["status"] == status)
            and (not date_from or c["date"] >= date_from) and (not date_to or c["date"] <= date_to))


async def waiting(reader, user: dict, q: dict) -> dict:
    """The website's own waiting list (newest first), filtered like the website (q: type, search, sites, status, date_from, date_to),
    page by page (page, limit); `own` = made by this person."""
    status, date_from, date_to = q.get("status") or None, q.get("date_from") or None, q.get("date_to") or None
    if status not in (None, *WAITING):
        raise HTTPException(400, "status: unchecked (All Pending) ya flagged (2nd Opinion)")
    try:
        limit, page = max(1, min(int(q.get("limit") or 25), 100)), max(1, int(q.get("page") or 1))
    except ValueError:
        raise HTTPException(400, "page / limit: number") from None
    data = await reader.get("/api/checking/pending", {"light": "true", "newest": "true", "module": q.get("type"), "search": q.get("search")})
    picked = {s for s in (q.get("sites") or "").split(",") if s}
    cards = [c for c in (card(r, user) for r in data.get("entries") or []) if kept(c, picked, status, date_from, date_to)]
    return {"total": len(cards) if picked or status or date_from or date_to else data.get("total", len(cards)), "page": page, "limit": limit,
            "next": page + 1 if page * limit < len(cards) else None, "can_decide": can(user, "workflow.checking.approve"),
            "types": [{"key": t["key"], "name": t["label"], "count": t.get("count", 0)} for t in data.get("types") or []],
            "entries": cards[(page - 1) * limit: page * limit]}


def shaped(module: str, entry: dict) -> dict:
    """The few boxes the website's checker window works out from the saved entry (paid from, kind, challan numbers)."""
    bank = " · ".join(x for x in (entry.get("bank_name") or "Bank", entry.get("bank_account_last4") and f"a/c ••{entry['bank_account_last4']}") if x)
    payee = entry.get("payee_bank") or {}
    extra = {"payments": {"_kind": PAY_KIND.get(entry.get("payment_kind") or "payment"), "_payee": payee_text(payee) if payee else None, "_payee_note": payee.get("fallback"),
                          "_paid_from": " — ".join(x for x in ("Cash", entry.get("cash_wallet_name") or entry.get("wallet_name")) if x) if entry.get("is_cash") else bank},
             "govt_receipts": {"_kind": RECEIPT_KIND.get(entry.get("record_type") or "original", "Govt receipt"),
                               "_held_kind": "Security Deposit" if entry.get("retention_kind") == "security" else None,
                               "_mode": "NEFT / RTGS" if entry.get("payment_mode") == "neft" else "Cheque"},
             "bills": {"_challans": ", ".join(str(r.get("company_challan_no") or r.get("challan_no") or "") for r in entry.get("challan_refs") or []) or None}}
    return {**entry, **extra.get(module, {})}


def facts(module: str, entry: dict, website_fields: list) -> list[dict]:
    if module in PAGE_FACTS and not website_fields:   # read from its own website page (no checker rows there)
        return [{"label": label, "value": entry[key], "kind": kind} for label, key, kind in (*PAGE_FACTS[module], *COMMON) if entry.get(key) not in (None, "")]
    if module not in FACTS:   # a Step-4 entry type: the website's own rows (label, value)
        rows = [{"label": f["label"], "value": f["value"], "kind": "text"} for f in website_fields]
        return rows + [{"label": label, "value": entry[key], "kind": kind} for label, key, kind in COMMON if entry.get(key) not in (None, "")]
    entry, seen = shaped(module, entry), set()
    out = []
    for label, key, kind in (*FACTS[module], *COMMON):
        value = entry.get(key)
        if value in (None, "") or (value == 0 and key not in ALWAYS) or label in seen:
            continue
        seen.add(label)
        out.append({"label": label, "value": value, "kind": kind})
    return out


def row(item, amount, quantity=None, unit=None, rate=None) -> dict:
    return {"item": item, "quantity": quantity, "unit": unit, "rate": rate, "amount": amount}


def lines_of(module: str, entry: dict, website_lines: list) -> list[dict]:
    if module == "payments":   # the website's "Against Bills"
        return [row(b.get("bill_no") or b.get("bill_id"), b.get("amount")) for b in entry.get("bill_references") or []]
    if module == "salary_slips":   # R-BUG-356: each named earning, then each deduction (minus), as on the website's slip
        return [*(row(e.get("name"), e.get("amount")) for e in entry.get("earnings") or []),
                *(row(f"{d.get('name')} (kata)", -(d.get("amount") or 0)) for d in entry.get("deductions") or [])]
    if module in REGISTER_LINES and not website_lines:   # R-BUG-360: the register's own saved lines and cuts (its own website page)
        rows = [*(entry.get("lines") or []), *(entry.get("attendance") or []), *(entry.get("work") or [])]
        return [*(row(" · ".join(x for x in (ln.get("item_name"), ln.get("day_label")) if x), ln.get("amount"), ln.get("quantity", ln.get("count")),
                      ln.get("unit"), ln.get("rate")) for ln in rows),
                *(row(f"{c.get('label')} (kata)", -(c.get("amount") or 0)) for c in entry.get("cuts") or [])]
    return [{"item": ln.get("item_name") or ln.get("description"), "quantity": ln.get("quantity"), "unit": ln.get("unit"), "rate": ln.get("rate"),
             "amount": ln.get("total_amount") or ln.get("amount")} for ln in entry.get("line_items") or website_lines or []]


OWN_PAGE = {"salary_slips": "/api/salary-v2/slips/{}", "staff_advances": "/api/staff-advances/{}"}
# Each entry type's own website page (its View right), for a person without the Checking right.
PAGES = {"bills": "/api/bills/{}", "challans": "/api/challans/{}", "payments": "/api/payments/{}", "expenses": "/api/expenses/{}",
         "govt_receipts": "/api/govt-receipts/{}", "site_transfers_v2": "/api/site-transfers/{}", "labour_register": "/api/labour-register/entries/{}",
         "trip_register": "/api/trip-register/entries/{}", "kiraya_register": "/api/kiraya-register/entries/{}",
         "other_income": "/api/other-income/entries/{}", **OWN_PAGE}
# An own page without the checker window's rows: that website page's own boxes (R-BUG-360: Trip, Kiraya, Labour, Site transfer too).
REG = (("Entry no", "entry_no", "text"), ("Date", "entry_date", "date"), ("Site", "site_name", "text"))
PAGE_FACTS = {"other_income": (("Entry no", "entry_no", "text"), ("Date", "income_date", "date"), ("Site", "site_name", "text"),
                               ("Source", "income_source", "text"), ("Kisse mila", "received_from", "text"), ("Mode", "payment_mode", "text"),
                               ("Cash", "cash_amount", "money2"), ("Bank", "bank_amount", "money2"), ("Bank account", "bank_account_name", "text"),
                               ("Refund FY", "refund_fy", "text"), ("Kul income", "total_amount", "money2")),
              "trip_register": (*REG, ("Transporter", "party_name", "text"), ("Vehicle no", "vehicle_no", "text"), ("Kahan se", "from_place", "text"),
                                ("Kahan tak", "to_place", "text"), ("Maal", "material", "text"), ("Supplier challan no", "supplier_challan_no", "text"),
                                ("Gross", "gross_amount", "money2"), ("Kata", "cut_amount", "money2"), ("Total", "total_amount", "money2")),
              "kiraya_register": (*REG, ("Party", "party_name", "text"), ("Machine / gaadi", "thing_no", "text"), ("Meter shuru", "meter_start", "number"),
                                  ("Meter band", "meter_end", "number"), ("Meter chala", "meter_used", "number"), ("Gross", "gross_amount", "money2"),
                                  ("Kata", "cut_amount", "money2"), ("Total", "total_amount", "money2")),
              "labour_register": (*REG, ("Contractor", "party_name", "text"), ("Hisaab", "charge_on", "text"), ("Deal part", "deal_part_name", "text"),
                                  ("Total", "total_amount", "money2")),
              "site_transfers_v2": (("Transfer no", "transfer_no", "text"), ("Date", "transfer_date", "date"), ("Kis site se", "source_site_name", "text"),
                                    ("Kis site ko", "destination_site_name", "text"), ("Vehicle no", "vehicle_no", "text"), ("Status", "status", "text"),
                                    ("Total", "total_amount", "money2"))}
REGISTER_LINES = ("trip_register", "kiraya_register", "labour_register")


async def entry(reader, user: dict, module: str, entry_id: str) -> dict:
    """A register row's entry: the checker window's whole detail (Checking right), else the entry type's own website page (its View right),
    read-only, like the website (R-BUG-311)."""
    if can(user, "workflow.checking.view"):
        return await detail(reader, user, module, entry_id)
    if module not in PAGES:
        raise HTTPException(403, "Is entry ka apna page nahi hai; yeh Checking ke haq se khulti hai.")
    return await detail(reader, user, module, entry_id, path=PAGES[module].format(entry_id))


async def read_entry(reader, module: str, entry_id: str, path: str | None) -> dict:
    """The website's checker detail; a salary slip / staff advance (no such address) = its full row in the waiting list, else its own page."""
    if path or module not in OWN_PAGE:
        return await reader.get(path or f"/api/checking/{module}/{entry_id}/detail")
    rows = (await reader.get("/api/checking/pending", {"module": module, "search": None})).get("entries") or []
    return next(({"entry": r} for r in rows if r.get("id") == entry_id), None) or await reader.get(OWN_PAGE[module].format(entry_id))


async def detail(reader, user: dict, module: str, entry_id: str, clock: dict | None = None, path: str | None = None) -> dict:
    """The whole saved entry the website's checker window shows; `review` = the clock when it was opened (POST .../open), else None."""
    data = await read_entry(reader, module, entry_id, path)
    entry = next((v for v in data.values() if isinstance(v, dict) and v.get("id") == entry_id), None) if isinstance(data, dict) else None
    entry = entry or (data if isinstance(data, dict) and data.get("id") == entry_id else {})
    edits = [] if module in OWN_PAGE else (await reader.maybe(f"/api/checking/{module}/{entry_id}/changes") or {}).get("edits") or []   # no change list there
    # Read-only on an own page; Check / Flag / Reject only when the website itself would take this person's decision on this entry.
    return {"module": module, "id": entry_id, "date": first(entry, DATE), "facts": facts(module, entry, data.get("fields") or []),
            "lines": lines_of(module, entry, data.get("lines") or []), "edits": edits, "own": user["id"] in maker_checker.makers(entry),
            "status": entry.get("checked_status"), "can_decide": not path and may_decide(user, entry), "review": clock, "website": data,
            "read_only": bool(path), "photos": f"/checking/{module}/{entry_id}/photos", "original": entry_link(module, entry.get("reverses_expense_id"), "Asli entry")}   # 5.6: a reverse entry opens its original


async def start(reader, module: str, entry_id: str, session_id) -> dict:
    """Starts (or goes on with) the website's 30-second review clock for this person (None when his rights do not start one).
    Like the website's checker window, opening = the clock first, then the detail (one call: POST .../open)."""
    response = await reader.raw(f"/api/checking/{module}/{entry_id}/open", None, "POST", {"page_session_id": session_id})
    if response.status_code == 403:
        return {"remaining_seconds": None, "min_review_seconds": None, "opened_at": None}
    if response.status_code != 200:
        fail(response, (400, 404, 409))
    out = response.json()
    return {"remaining_seconds": out.get("remaining_seconds"), "min_review_seconds": out.get("min_review_seconds"), "opened_at": out.get("first_opened_at")}


async def decide(reader, module: str, entry_id: str, body: dict, save_key: str | None) -> dict:
    """Check / Flag / Reject in the website's own words; the same save key again = the same one decision."""
    if not save_key or not KEY.match(save_key):
        raise HTTPException(400, "Idempotency-Key header: one new key per decision, sent again unchanged on a retry")
    status = (body or {}).get("status")
    if status not in STATUSES:
        raise HTTPException(400, "status: checked, flagged ya rejected")
    payload = {"checked_status": status, "comment": str((body or {}).get("reason") or "").strip() or None,
               "checkbox_confirmed": bool((body or {}).get("confirmed")), "request_id": save_key}
    response = await reader.write("POST", f"/api/checking/{module}/{entry_id}/verify", payload, key=f"app:check:{save_key}")
    if response.status_code == 200:
        out = response.json()
        return {"ok": True, "status": out.get("checked_status"), "message": out.get("message")}
    if response.status_code in (401, 423) or response.status_code >= 500:
        fail(response)
    if response.status_code == 403:
        raise HTTPException(403, reason(response))
    return {"ok": False, "errors": [reason(response)], "wait": response.status_code == 429}
