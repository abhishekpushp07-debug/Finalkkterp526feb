"""Phase 2.1 (owner 2026-12-07, Kharcha ka Ek Niyam §3): a payment to a non-supplier individual says what it is —
Payment, Advance or Jama (wapas milega). All three are kharcha on the day given (Pocket 3); Advance and Jama are also listed
on their own. Supplier (advance is worked out from bills), lender (Loans flow) and staff (salary / staff advance flows) keep their own ways."""
from fastapi import HTTPException

PURPOSES = {"payment": "Payment", "advance": "Advance", "deposit": "Jama (wapas milega)"}
DEPOSIT_KINDS = {"security": "Security", "emd": "EMD", "rent_deposit": "Kiraye ka jama", "other": "Doosra jama"}
OWN_FLOW = ("supplier", "lender", "staff", "tax_office")


def purpose_fields(party_type, purpose=None, deposit_kind=None, kind=None, bills=False):
    """The purpose fields to store on the payment; refuses a combination that cannot be right."""
    purpose = purpose or "payment"
    if party_type in OWN_FLOW:
        if purpose != "payment":
            raise HTTPException(409, "Advance / Jama ka chunaav supplier, lender aur staff ke liye nahi hai; unke apne form hain")
        return {"payment_purpose": None, "deposit_kind": None}
    if purpose not in PURPOSES:
        raise HTTPException(400, "Payment ka prakar Payment, Advance ya Jama hona chahiye")
    if kind == "tds_only" and purpose != "payment":
        raise HTTPException(409, "Only Individual TDS sirf Payment hota hai")
    if purpose == "deposit":
        if deposit_kind not in DEPOSIT_KINDS:
            raise HTTPException(400, "Jama kis cheez ka hai chuniye: Security, EMD, Kiraye ka jama ya Doosra")
        if kind == "payment_tds":
            raise HTTPException(409, "Jama par Individual TDS nahi katta; sirf Payment chuniye")
    if purpose != "payment" and bills:
        raise HTTPException(409, "Advance / Jama kisi bill se nahi judta")
    return {"payment_purpose": purpose, "deposit_kind": deposit_kind if purpose == "deposit" else None}


def purpose_label(payment):
    """'Advance' / 'Jama (Security)' for the ledger and lists; '' for a plain payment."""
    purpose = payment.get("payment_purpose")
    if purpose == "advance":
        return "Advance"
    if purpose == "deposit":
        return f"Jama ({DEPOSIT_KINDS.get(payment.get('deposit_kind'), 'wapas milega')})"
    return ""
