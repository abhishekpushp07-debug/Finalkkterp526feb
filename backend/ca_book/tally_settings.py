"""T1 Tally settings and lock: Tally start date, the Tally company's Books beginning date, and one switch per section.
Every switch starts OFF ("CA khud Tally mein karta hai"); without both dates no Tally file is made."""
import re
from datetime import date, datetime, timezone

from fastapi import HTTPException

from deps import db, create_audit_log

# key, label; RA bill sale (A5) and Bank-Cash transfer (A4) make vouchers only once those pockets are built.
SECTIONS = [("purchase", "Purchase bills"), ("party_payments", "Party payments"), ("salary", "Salary"), ("expenses", "Kharcha"), ("loan", "Loan"),
            ("fd_bg", "FD / BG"), ("tax_paid", "TDS / Tax jama aur refund"), ("govt", "Govt receipts"), ("ra_sale", "RA bill sale"), ("other_income", "Other income"),
            ("contra", "Bank-Cash transfer")]
LABELS = dict(SECTIONS)
LATER = {"ra_sale": "abhi is section ka voucher nahi banta (aage ke pocket me)", "contra": "abhi is section ka voucher nahi banta (aage ke pocket me)"}


def section_of(head, row):
    """The Tally section of one CA Master Book entry (None = never a voucher: challan, P2)."""
    kind = row.get("kind") or ""
    if row.get("tax_head"):   # A2: a Tax Office payment or an Income Tax / GST refund
        return "tax_paid"
    if head == "other_out":
        return "fd_bg" if kind == "FD placed" else "tax_paid"
    if head == "received":
        return "loan" if kind == "Loan received" else "fd_bg" if kind == "FD released" else "other_income"
    return {"bills": "purchase", "supplier": "party_payments", "subcontractor": "party_payments", "labour": "party_payments", "salary": "salary",
            "expenses": "expenses", "loan": "loan", "bg": "fd_bg", "govt": "govt"}.get(head)


TYPES = ("Payment", "Receipt", "Journal", "Purchase", "Sales", "Contra")


def blank():
    return {"start_date": None, "books_from": None, "sections": {key: False for key, _ in SECTIONS},
            "voucher_types": {k: k for k in TYPES}, "voucher_types_ok": False, "voucher_types_ok_for": [], "deposit_per_party": False}


async def load(cid):
    saved = await db.ca_tally_settings.find_one({"company_id": cid}, {"_id": 0}) or {}
    out = blank()
    out["start_date"], out["books_from"] = saved.get("start_date"), saved.get("books_from")
    out["sections"].update({k: bool(v) for k, v in (saved.get("sections") or {}).items() if k in LABELS})
    out["voucher_types"].update({k: v for k, v in (saved.get("voucher_types") or {}).items() if k in TYPES and v})
    out["voucher_types_ok"] = bool(saved.get("voucher_types_ok"))
    out["voucher_types_ok_for"] = [k for k in saved.get("voucher_types_ok_for") or [] if k in TYPES]   # the tick covers only the types shown when ticked
    out["deposit_per_party"] = bool(saved.get("deposit_per_party"))
    return out


def gate(settings):
    """What still stops the file (empty = the file may be made)."""
    out = []
    if not settings["start_date"]:
        out.append("Tally start date likhiye: is tareekh se pehle ki koi entry file me nahi jaayegi")
    if not settings["books_from"]:
        out.append("Tally company ki Books beginning date likhiye (Tally me F11 / company details me dikhti hai)")
    if not any(settings["sections"].values()):
        out.append("Kam se kam ek section 'File se bhejo' par kijiye; abhi sab 'CA khud Tally me karta hai' par hain")
    return out


def _day(value, label):
    if value in (None, ""):
        return None
    try:
        return date.fromisoformat(value).isoformat()
    except (TypeError, ValueError):
        raise HTTPException(400, f"{label}: sahi tareekh likhiye") from None


async def save(user, body):
    cid = user["company_id"]
    start, books = _day(body.start_date, "Tally start date"), _day(body.books_from, "Books beginning date")
    if start and books and start < books:
        raise HTTPException(400, "Tally start date, Tally ki Books beginning date se pehle nahi ho sakti")
    unknown = set(body.sections or {}) - set(LABELS)
    if unknown:
        raise HTTPException(400, f"Ye section nahi hai: {', '.join(sorted(unknown))}")
    names = {k: re.sub(r"\s+", " ", str(v or "")).strip()[:60] for k, v in (body.voucher_types or {}).items()}
    if set(names) - set(TYPES) or not all(names.values()):
        raise HTTPException(400, "Voucher type: sirf Payment, Receipt, Journal, Purchase, Sales, Contra, aur naam khaali nahi")
    before = await load(cid)
    after = {"start_date": start, "books_from": books, "sections": {**before["sections"], **{k: bool(v) for k, v in (body.sections or {}).items()}},
             "voucher_types": {**before["voucher_types"], **names}, "voucher_types_ok": bool(body.voucher_types_ok),
             "voucher_types_ok_for": sorted({k for k in body.voucher_types_ok_for or [] if k in TYPES}) if body.voucher_types_ok else [],
             "deposit_per_party": before["deposit_per_party"] if body.deposit_per_party is None else bool(body.deposit_per_party)}
    await db.ca_tally_settings.update_one({"company_id": cid}, {"$set": {"company_id": cid, **after, "updated_by": user["id"],
                                                                        "updated_at": datetime.now(timezone.utc).isoformat()}}, upsert=True)
    await create_audit_log(cid, "audit_book", "tally_settings", "update", user["id"], user.get("name", ""), before, after)
    return {"message": "Tally settings saved", "settings": after}
