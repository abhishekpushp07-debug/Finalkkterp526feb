"""Plan 12 Dec C: Create Other Income (/other-income, OtherIncomePage) and Fee entry (/fee-register, FeeForm): the website forms' own
boxes, rules and words. The amounts come back from Jaanch (the website's own save, undone), never worked out by the app."""
import fee_register as fr
import usage_register as ur
from routers.other_income import income_banks, refund_years

from .create import Refuse, doc, field, line, register

SOURCES = ["Service Income", "Rental Income", "Interest Income", "Consultation", "Commission Received", "Dividend", "Scrap Sale",
           "Staff ne salary lautayi", "Income Tax Refund", "GST Refund", "Other"]
REFUNDS = ["Income Tax Refund", "GST Refund"]
MODES = [{"id": "cash", "name": "Cash"}, {"id": "bank", "name": "Bank"}, {"id": "both", "name": "Cash + Bank"}]


# ── Other Income: Site / Company → Source → (refund FY) → Received from → Date → Mode → Cash / Bank → Bank → Reference → Remarks ──

async def income_options(reader, user: dict, values: dict, name: str) -> list[dict]:
    if name == "banks":   # the website's own list: bank name + last 4 digits only
        return [{"id": b["id"], "name": f"{b['bank_name']} ••{b['last4']}" if b["last4"] else b["bank_name"]} for b in (await income_banks(user))["banks"]]
    return [{"id": y, "name": y} for y in (await refund_years(user))["years"]]


def income_check(v):
    if not v.get("company_level") and not v.get("site_id"):
        return ["Site ya Company chuniye"]
    mode = v.get("payment_mode") or "cash"
    cash, bank = (v.get("cash_amount") or 0) if mode != "bank" else 0, (v.get("bank_amount") or 0) if mode != "cash" else 0
    if cash + bank <= 0:
        return ["Amount must be > 0"]
    if mode in ("bank", "both") and bank > 0 and not v.get("bank_account_id"):
        return ["Paisa kis company bank mein aaya, chuniye"]
    if v.get("income_source") in REFUNDS and not v.get("refund_fy"):
        return ["Refund kis FY ka hai, chuniye"]
    return []


async def income_body(reader, user, v):
    mode = v.get("payment_mode") or "cash"
    cash, bank = (v.get("cash_amount") or 0) if mode != "bank" else 0, (v.get("bank_amount") or 0) if mode != "cash" else 0
    return {"site_id": "" if v.get("company_level") else v["site_id"], "income_source": v["income_source"], "received_from": str(v.get("received_from") or ""),
            "income_date": v["income_date"], "payment_mode": mode, "cash_amount": float(cash), "bank_amount": float(bank),
            "bank_account_id": v.get("bank_account_id") if mode != "cash" and bank > 0 else None, "reference_no": str(v.get("reference_no") or ""),
            "remarks": str(v.get("remarks") or ""), "refund_fy": v.get("refund_fy") if v["income_source"] in REFUNDS else None}


def income_preview(saved, v):
    e = doc(saved, "other_income") or {}
    return [line("Entry number (save par yahi ya agla)", e.get("entry_no"), "text"), line("Kul income", e.get("total_amount")),
            *([line("Cash", e["cash_amount"])] if e.get("cash_amount") else []), *([line("Bank", e["bank_amount"])] if e.get("bank_amount") else []),
            line("Source", e.get("income_source"), "text"), line("Kahan ki", e.get("site_name"), "text"), line("Checking", "Unchecked", "text")]


register({
    "key": "other-income", "name": "Other Income", "about": "Doosre source se aaya paisa: kiraya, byaaj, scrap, refund.", "website": "/other-income",
    "path": "/api/other-income/entries", "right": "operations.other_income.create", "module": "other_income",
    "fields": [field("company_level", "Company ki income (kisi site ki nahi)", "flag", default=False, about="Sirf poori company dekhne wale; tab site nahi chunte"),
               field("site_id", "Site", "list", lst="sites", when={"field": "company_level", "not_in": [True]}, about="Site chuniye, ya upar Company"),
               field("income_source", "Source", "choice", True, choices=[{"id": s, "name": s} for s in SOURCES], default="Service Income"),
               field("refund_fy", "Refund kis FY ka", "option", option="refund_years", when={"field": "income_source", "in": REFUNDS}),
               field("received_from", "Received from (kisse mila)", "text"), field("income_date", "Date", "date", True, default="today"),
               field("payment_mode", "Payment mode", "choice", True, choices=MODES, default="cash"),
               field("cash_amount", "Cash amount", "money", when={"field": "payment_mode", "in": ["cash", "both"]}),
               field("bank_amount", "Bank amount", "money", when={"field": "payment_mode", "in": ["bank", "both"]}),
               field("bank_account_id", "Kis company bank me aaya", "option", option="banks", when={"field": "payment_mode", "in": ["bank", "both"]}),
               field("reference_no", "Reference no", "text"), field("remarks", "Remarks", "text")],
    "options": income_options, "check": income_check, "build": income_body, "preview": income_preview,
    "entry": lambda r: (r["entry"]["id"], r["entry"].get("entry_no")),
})


# ── Fee entry: Date → Site → Consultant → Kaam / stage / visit → Rakam → GST % → TDS % → Consultant ka bill no → Remarks ──

async def fee_options(reader, user: dict, values: dict, name: str) -> list[dict]:
    return [{"id": p["id"], "name": p["name"]} for p in await ur.parties(fr.FEES, user)]   # names only, never a rate or due


def fee_check(v):
    if not str(v.get("work") or "").strip():
        return ["Kaam / stage / visit likhiye"]
    if not (v.get("amount") or 0) > 0:
        return ["Fees ki rakam likhiye"]
    if (v.get("gst_percent") or 0) > 28 or (v.get("tds_percent") or 0) > 30:
        return ["GST 0-28% aur TDS 0-30% tak"]
    return []


async def fee_body(reader, user, v):
    if v["party_id"] not in {p["id"] for p in await fee_options(reader, user, v, "consultants")}:
        raise Refuse("Consultant chuniye (jis party type ka hisaab 'Fees' hai)")
    return {"entry_date": v["entry_date"], "site_id": v["site_id"], "party_id": v["party_id"], "work": str(v["work"]).strip(), "amount": float(v["amount"]),
            "gst_percent": float(v.get("gst_percent") or 0), "tds_percent": float(v.get("tds_percent") or 0),
            "party_bill_no": str(v.get("party_bill_no") or ""), "remarks": str(v.get("remarks") or "")}


def fee_preview(saved, v):
    b = doc(saved, "bills") or {}
    return [line("Bill number (save par yahi ya agla)", b.get("bill_no"), "text"), line("Fees", b.get("subtotal")),
            *([line("GST", b["gst_amount"])] if b.get("gst_amount") else []), line("Kul (dena hai)", b.get("grand_total")),
            *([line("TDS katega (payment par)", b["fee_tds_expected"])] if b.get("fee_tds_expected") else []), line("Checking", "Unchecked", "text")]


register({
    "key": "fee", "name": "Fee entry", "about": "Consultant / architect ki fees: yahi entry uska bill hai.", "website": "/fee-register",
    "path": "/api/fee-register/entries", "right": ["operations.fee_register.create", "finance.bill.create"], "module": "bills",
    "fields": [field("entry_date", "Tareekh", "date", True, default="today"), field("site_id", "Site", "list", True, lst="sites"),
               field("party_id", "Consultant", "option", True, option="consultants"), field("work", "Kaam / stage / visit", "text", True),
               field("amount", "Fees ki rakam", "money", True), field("gst_percent", "GST %", "number", default=0),
               field("tds_percent", "TDS % (payment par katega)", "number", default=0), field("party_bill_no", "Consultant ka bill no", "text"),
               field("remarks", "Remarks", "text")],
    "options": fee_options, "check": fee_check, "build": fee_body, "preview": fee_preview,
    "entry": lambda r: (r["entry"]["id"], r["entry"].get("bill_no")),
})
