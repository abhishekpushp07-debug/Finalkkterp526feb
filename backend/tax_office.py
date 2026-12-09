"""Owner plan 1E: Tax Office. A protected Individuals type with two offices per company: "Income Tax (TDS)" and "GST".
Receipt TDS / GST cut = a credit line read from the receipt (never a second kharcha). A payment to the office = kharcha "Tax".
"Tax bana" is only information: credit + paid - tax bana says "Aur dena hai" or "Refund milega". A refund = Other Income."""
import re
import uuid
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from deps import db
from rejected_rule import counting
from supplier_settlement import money

TYPE = "tax_office"
HEADS = {"income_tax": "Income Tax (TDS)", "gst": "GST"}
REFUND_SOURCE = {"income_tax": "Income Tax Refund", "gst": "GST Refund"}
_READY: set = set()


def office_id(cid: str, head: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"sitepe-tax-office:{cid}:{head}"))   # fixed id: a second start can never add a copy


async def ensure_tax_office(cid: str) -> None:
    """The type and its two offices exist in every company (made on first need; nothing else is touched)."""
    if cid in _READY:
        return
    from routers.party_types import ensure_defaults
    await ensure_defaults(cid)   # a brand-new company still gets its normal types first
    now = datetime.now(timezone.utc).isoformat()
    await db.party_types.update_one({"company_id": cid, "code": TYPE}, {"$setOnInsert": {
        "id": str(uuid.uuid4()), "company_id": cid, "code": TYPE, "label": "Tax Office", "icon": "Landmark", "sort_order": 90,
        "is_system": True, "is_active": True, "no_bill": True, "created_at": now, "updated_at": now}}, upsert=True)
    for head, name in HEADS.items():
        pid = office_id(cid, head)
        if not await db.parties.find_one({"id": pid}, {"_id": 0, "id": 1}):
            try:
                await db.parties.insert_one({"id": pid, "company_id": cid, "party_type": TYPE, "tax_head": head, "name": name, "name_lower": name.lower(),
                    "code": "", "phone": "", "email": "", "address": "", "gstin": "", "pan": "", "opening_balance": 0.0, "opening_balance_type": "cr",
                    "assigned_site_id": None, "status": "active", "is_system": True, "created_by": "system", "created_at": now, "updated_at": now})
            except Exception as error:   # another server made it a moment ago
                if "E11000" not in str(error):
                    raise
    _READY.add(cid)


def refuse_office_change(party: dict, name: str | None = None, party_type: str | None = None, deactivate: bool = False) -> None:
    if not party.get("tax_head"):
        return
    if deactivate or (name is not None and name != party.get("name")) or (party_type is not None and party_type != TYPE):
        raise HTTPException(409, "Tax Office (Income Tax / GST) apne aap bani hai: iska naam, type nahi badalta aur yeh band / delete nahi hoti.")


def fy_bounds(fy: str | None) -> tuple[str, str, str]:
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    first = int(fy[:4]) if fy and len(fy) == 7 and fy[:4].isdigit() else (today.year if today.month >= 4 else today.year - 1)
    return f"{first}-{str(first + 1)[2:]}", date(first, 4, 1).isoformat(), date(first + 1, 3, 31).isoformat()


def tax_payment_fields(cid: str, party: dict, req, before: dict | None = None) -> dict:
    """1E.3: a payment to a Tax Office is a tax payment: bank, challan / UTR and period; kharcha 'Tax' on its date (Checking like every entry)."""
    head = next((h for h in HEADS if party.get("id") == office_id(cid, h)), None)
    if not head:
        return {"tax_head": None, "tax_period": None, "category": None} if (before or {}).get("tax_head") else {}
    period = (req.tax_period or "").strip()
    if req.payment_kind not in (None, "", "payment") or req.bill_references or req.allocations or req.sc_deal_id or req.source_loan_id or req.source_salary_slip_id:
        raise HTTPException(409, "Tax payment sirf saadi Payment hai: Individual TDS, bill, deal ya loan isse nahi judta.")
    if head == "income_tax" and not (re.fullmatch(r"\d{4}-\d{2}", period) and int(period[5:]) == (int(period[:4]) + 1) % 100):
        raise HTTPException(400, "Income Tax payment ka FY likhiye, jaise 2026-27")
    if head == "gst" and not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", period):
        raise HTTPException(400, "GST payment ka mahina chuniye, jaise 2027-01")
    if not (req.reference_no or "").strip():
        raise HTTPException(400, "Tax payment ka Challan / UTR number likhiye")
    return {"tax_head": head, "tax_period": period, "category": "Tax"}


def sees(user: dict, key: str) -> bool:
    return bool(user.get("is_owner") or user.get("is_super_admin") or key in (user.get("permission_keys") or []))


async def office_view(user: dict, head: str, fy: str | None, site_ids: str | None = None) -> dict:
    if head not in HEADS:
        raise HTTPException(400, "head = income_tax ya gst")
    cid = user["company_id"]
    await ensure_tax_office(cid)
    fy, start, end = fy_bounds(fy)
    from receipt_reports import receipt_report
    key = "recorded_tds" if head == "income_tax" else "recorded_gst"
    report = await receipt_report(user, None, end, site_ids)
    credits = [{"date": r["date"], "kind": "credit", "ref": r["receipt_no"], "ra_bill_no": r.get("ra_bill_no") or "", "site": r["site"],
                "amount": r[key], "link": f"/receipts/{r['source_id']}" if r["source_type"] == "receipt" else None,
                "label": "Govt ne kaata (receipt)" if r["source_type"] == "receipt" else "Opening b/f"}
               for r in report["sections"]["positions"]
               if start <= r["date"] <= end and r.get("status") not in ("reversed", "not_yet_effective") and (r.get(key) or 0) > 0]
    pid = office_id(cid, head)
    from transaction_queries import site_scope
    own_sites = site_scope(user, site_ids)   # a site-limited person sees only their own sites' tax payments and refunds
    money_seen = sees(user, PAYMENT_RIGHT)   # 1J.1 tax payments and refunds only with the Payment view right (owner always)
    pays = await db.payments.find(counting({"company_id": cid, "party_id": pid, **own_sites}), {"_id": 0}).to_list(5000) if money_seen else []
    paid = [{"date": p["payment_date"], "kind": "payment", "ref": p.get("payment_no") or "", "challan": p.get("reference_no") or "",
             "period": p.get("tax_period") or "", "amount": money(p.get("amount") or 0), "link": f"/payments/{p['id']}", "label": "Tax jama kiya",
             "checked_status": p.get("checked_status") or "unchecked"}
            for p in pays if (p.get("tax_period") or "")[:7] == fy or (not p.get("tax_period") and start <= p["payment_date"] <= end)
            or (head == "gst" and p.get("tax_period") and start[:7] <= p["tax_period"] <= end[:7])]
    refunds = [{"date": o["income_date"], "kind": "refund", "ref": o.get("entry_no") or "", "amount": money(o.get("total_amount") or 0),
                "period": f"FY {o['refund_fy']}" if o.get("refund_fy") else "", "link": "/other-income", "label": "Refund aaya (Other income)"}
               for o in ([] if not money_seen else await db.other_income.find(counting({"company_id": cid, "income_source": REFUND_SOURCE[head], **own_sites,   # its own FY, else the FY it came in
                                                              "$or": [{"refund_fy": fy}, {"refund_fy": {"$in": [None, ""]}, "income_date": {"$gte": start, "$lte": end}}]}),
                                                   {"_id": 0}).to_list(2000))]
    saved = await db.tax_office_years.find_one({"company_id": cid, "head": head, "fy": fy}, {"_id": 0})
    credit, paid_total, refund = (money(sum(x["amount"] for x in rows)) for rows in (credits, paid, refunds))
    tax_due = saved.get("tax_due") if saved else None
    net = money(credit + paid_total - refund - tax_due) if tax_due is not None and money_seen else None   # a refund already received is no longer due
    verdict = None if net is None else "refund" if net > 0 else "aur_dena" if net < 0 else "barabar"
    return {"head": head, "name": HEADS[head], "party_id": pid, "fy": fy, "fy_start": start, "fy_end": end,
            "offices": [{"head": h, "name": n, "party_id": office_id(cid, h)} for h, n in HEADS.items()],
            "box": {"credit": credit, "paid": paid_total if money_seen else None, "refund": refund if money_seen else None, "tax_due": tax_due, "net": net, "verdict": verdict},
            "payments_hidden": not money_seen, "hidden_parts": [k for k, right in PART_RIGHT.items() if not sees(user, right)],
            "months": await gst_months(user, start, end, site_ids) if head == "gst" else [],
            "lines": sorted(credits + paid + refunds, key=lambda x: (x["date"], x["kind"], x["ref"]))}


GST_PARTS = ("deposited", "govt_cut", "itc", "itc_no_gstin")
PAYMENT_RIGHT = "finance.payment.view"
PART_RIGHT = {"deposited": PAYMENT_RIGHT, "govt_cut": "finance.receipt.view", "itc": "finance.bill.view", "itc_no_gstin": "finance.bill.view"}


def refund_fy_of(source: str | None, fy: str | None) -> str | None:
    """An Income Tax / GST refund says which FY it belongs to (Tax Office closes that year); any other income keeps none."""
    if source not in REFUND_SOURCE.values():
        return None
    if not (fy and re.fullmatch(r"\d{4}-\d{2}", fy) and int(fy[5:]) == (int(fy[:4]) + 1) % 100):
        raise HTTPException(400, "Refund kis FY ka hai chuniye, jaise 2025-26")
    return fy


async def cancel_dates(cid: str, ids: list) -> dict:
    """G3: receipt id -> the date of its cancel (receipt reversal), whenever it is; a final-Rejected cancel does not count."""
    if not ids:
        return {}
    return {e["receipt_id"]: e["date"] async for e in db.govt_receipt_events.find(
        counting({"company_id": cid, "kind": "receipt_reversal", "receipt_id": {"$in": list(ids)}}), {"_id": 0, "receipt_id": 1, "date": 1})}


async def gst_months(user: dict, start: str, end: str, site_ids: str | None = None, items: bool = False) -> list[dict]:
    """1E.5 GST month by month, only information: deposited = GST tax payments (their GST month); Govt cut = receipt GST (receipt month);
    ITC = GST on bills that count (a Rejected bill is left out), a party without a valid GSTIN shown apart. items=True keeps each entry (drilldown)."""
    from ca_book import tax
    from receipt_reports import receipt_report
    from supplier_settlement import external_bill_query
    from transaction_queries import site_scope
    cid, scope = user["company_id"], site_scope(user, site_ids)
    months: dict = {}
    row = lambda m: months.setdefault(m, {"month": m, **dict.fromkeys(GST_PARTS, 0.0), "bills": 0, "bills_no_gstin": 0, "items": {k: [] for k in GST_PARTS}})  # noqa: E731

    def add(m, part, amount, **item):
        r = row(m)
        r[part] += amount
        if items:
            r["items"][part].append({**item, "amount": money(amount)})
        return r
    report = await receipt_report(user, None, end, site_ids)
    # G4: an opening (app se pehle ka) GST TDS shows once, as Opening b/f in the Tax Office ledger, never as a month's Govt cut.
    cuts = [r for r in report["sections"]["positions"] if r["source_type"] == "receipt" and r.get("status") != "not_yet_effective" and (r.get("recorded_gst") or 0) > 0]
    gone = await cancel_dates(cid, [r["source_id"] for r in cuts])
    for r in cuts:
        m, cancel = r["date"][:7], gone.get(r["source_id"])
        if cancel and cancel[:7] == m:
            continue   # G3: cancelled in its own month = never in a GST month
        item = {"ref": r["receipt_no"], "party": r.get("ra_bill_no") or "", "site": r["site"], "link": f"/receipts/{r['source_id']}"}
        if start <= r["date"] <= end:
            add(m, "govt_cut", r["recorded_gst"], date=r["date"], kind="Govt receipt", **item)
        if cancel and start <= cancel <= end:   # cancelled in a later month (or FY): its month stays, the cancel month takes it back
            add(cancel[:7], "govt_cut", -r["recorded_gst"], date=cancel, kind=f"Cancel (asli mahina {m})", orig=m, **item)
    pays = [] if not sees(user, PART_RIGHT["deposited"]) else await db.payments.find(counting({"company_id": cid, "party_id": office_id(cid, "gst"), **scope}),
                                    {"_id": 0, "id": 1, "payment_no": 1, "reference_no": 1, "tax_period": 1, "payment_date": 1, "amount": 1, "site_id": 1}).to_list(5000)
    bills = [] if not sees(user, PART_RIGHT["itc"]) else await db.bills.find({"company_id": cid, "is_deleted": {"$ne": True}, "bill_date": {"$gte": start, "$lte": end}, **scope, **external_bill_query(),
                                 "$or": [{"tax_amount": {"$gt": 0}}, {"gst_amount": {"$gt": 0}}]},
                                {"_id": 0, "id": 1, "bill_no": 1, "supplier_invoice_no": 1, "party_id": 1, "bill_date": 1, "tax_amount": 1, "gst_amount": 1,
                                 "grand_total": 1, "total_amount": 1, "site_id": 1}).to_list(20000)
    from register_reports import lookup
    sites = await lookup(user, "sites", [x.get("site_id") for x in pays + bills]) if items else {}   # 1L.4 the site of each bill / payment
    site = lambda x: (sites.get(x.get("site_id")) or {}).get("name") or ""
    for p in pays:
        m = p.get("tax_period") or p["payment_date"][:7]
        if start[:7] <= m <= end[:7]:
            add(m, "deposited", p.get("amount") or 0, date=p["payment_date"], kind="GST payment", ref=p.get("payment_no") or "",
                party=f"Challan {p['reference_no']}" if p.get("reference_no") else "", challan=p.get("reference_no") or "", site=site(p), link=f"/payments/{p['id']}")
    parties = {p["id"]: p async for p in db.parties.find({"company_id": cid, "id": {"$in": list({x.get("party_id") for x in bills})}}, {"_id": 0, "id": 1, "gstin": 1, "name": 1})}
    for x in bills:
        gst = tax.totals(x)[1]
        if gst > 0:
            party = parties.get(x.get("party_id")) or {}
            named = bool(tax.state_of(party.get("gstin")))
            add(x["bill_date"][:7], "itc" if named else "itc_no_gstin", gst, date=x["bill_date"], kind="Bill", ref=x.get("bill_no") or x.get("supplier_invoice_no") or "",
                party=party.get("name") or "", gstin=tax.clean(party.get("gstin")) if named else "", site=site(x), link=f"/bills/{x['id']}")["bills" if named else "bills_no_gstin"] += 1
    return [{**{k: v for k, v in r.items() if items or k != "items"}, **{k: money(r[k]) for k in GST_PARTS}} for _, r in sorted(months.items())]


async def gst_month_items(user: dict, month: str, part: str) -> dict:
    """Drilldown: the exact receipts, bills or GST payments behind one GST month amount (same rule as the month table)."""
    if not sees(user, PART_RIGHT[part]):
        raise HTTPException(403, f"Source permission required: {PART_RIGHT[part]}")
    y = int(month[:4]) if month[5:] >= "04" else int(month[:4]) - 1   # same FY window as the month table, so a later reversal reads the same
    rows = [r for r in await gst_months(user, f"{y}-04-01", f"{y + 1}-03-31", None, items=True) if r["month"] == month]
    found = rows[0] if rows else {"items": {part: []}, part: 0.0}
    return {"month": month, "part": part, "total": found[part], "items": sorted(found["items"][part], key=lambda i: (i["date"], i["ref"]))}


async def save_tax_due(user: dict, head: str, fy: str, tax_due: float | None) -> dict:
    if head not in HEADS:
        raise HTTPException(400, "head = income_tax ya gst")
    if tax_due is not None and (tax_due < 0 or round(tax_due, 2) != tax_due):
        raise HTTPException(400, "Tax bana: 0 ya zyada, 2 decimal tak")
    fy = fy_bounds(fy)[0]
    cid = user["company_id"]
    before = await db.tax_office_years.find_one({"company_id": cid, "head": head, "fy": fy}, {"_id": 0})
    after = {"company_id": cid, "head": head, "fy": fy, "tax_due": tax_due, "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.tax_office_years.update_one({"company_id": cid, "head": head, "fy": fy}, {"$set": after}, upsert=True)
    from deps import create_audit_log
    await create_audit_log(cid, "tax_office_year", f"{head}:{fy}", "update", user["id"], user.get("name", ""), before, after)
    return await office_view(user, head, fy)
