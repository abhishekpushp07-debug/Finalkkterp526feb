"""Phase 2.2 (owner 2026-12-07, Kharcha ka Ek Niyam §2): every party type has its 'hisaab ka tareeka' — which entry form and bill it uses.
System types are fixed; a type the owner makes picks one of Kaam, Trip, Kiraya, Fees, Govt (M10). Kharcha is always the payment (Phase 1)."""
from fastapi import HTTPException

MODELS = {
    "maal": ("Maal", "Challan → bill (sirf Supplier)"),
    "kaam": ("Kaam", "Labour Register, deal, subcontract → bill"),
    "trip": ("Trip", "Gaadi bhaada: trip register → bill"),
    "kiraya": ("Kiraya", "Kiraya register / har mahine ka agreement"),
    "fees": ("Fees", "Fee entry / har mahine ki fees"),
    "govt": ("Govt", "Govt demand (royalty, cess, fees, penalty)"),
    "staff": ("Staff", "Salary module"),
    "lender": ("Lender", "Loans module: mool aur byaaj alag"),
    "bank": ("Bank", "Bank loan Loans mein; BG / FD apne module mein"),
    "tax": ("Tax", "Income Tax / GST: receipt ka kata tax credit; tax payment = kharcha 'Tax'"),
}
SYSTEM = {"supplier": "maal", "labour_contractor": "kaam", "subcontractor": "kaam", "staff": "staff",
          "lender": "lender", "bank": "bank", "government": "govt", "tax_office": "tax"}
CHOOSABLE = ("kaam", "trip", "kiraya", "fees", "govt")
GUESS = (("trip", ("transport", "truck", "tractor", "dumper", "tanker", "trip")),
         ("fees", ("consult", "architect", "engineer", "survey", "legal", "advocate", "ca ", "auditor", "designer")),
         ("kiraya", ("rent", "kiraya", "hire", "shuttering", "machine", "jcb", "crane", "godown", "godam")),
         ("govt", ("govt", "government", "municipal", "nagar", "panchayat", "royalty")))


def guessed(code, label=""):
    """Today's owner-made types get a model from their name (owner can change it in Party Types)."""
    words = f" {code} {label} ".lower().replace("_", " ")
    return next((model for model, hints in GUESS if any(h in words for h in hints)), "kaam")


def model_of(party_type):
    code = party_type.get("code", "")
    return SYSTEM.get(code) or party_type.get("hisaab_model") or guessed(code, party_type.get("label", ""))


def with_model(party_type):
    model = model_of(party_type)
    title, note = MODELS[model]
    return {**party_type, "hisaab_model": model, "hisaab_title": title, "hisaab_note": note,
            "hisaab_fixed": party_type.get("code") in SYSTEM, "hisaab_saved": bool(party_type.get("hisaab_model"))}


def chosen(model):
    if model not in CHOOSABLE:
        raise HTTPException(400, "Hisaab ka tareeka chuniye: Kaam, Trip, Kiraya, Fees ya Govt")
    return model
