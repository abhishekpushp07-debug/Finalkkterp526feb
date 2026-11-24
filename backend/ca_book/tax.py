"""GST arithmetic for the CA Master Book: the state of a GSTIN, the split of a bill by GST rate, and CGST + SGST or IGST."""
import re
from datetime import datetime, timezone

from fastapi import HTTPException

from deps import db, create_audit_log
from supplier_settlement import money

GSTIN = re.compile(r"\d{2}[A-Z]{5}\d{4}[A-Z][A-Z\d]Z[A-Z\d]")
PAN = re.compile(r"[A-Z]{5}\d{4}[A-Z]")
STATES = {
    "01": "Jammu and Kashmir", "02": "Himachal Pradesh", "03": "Punjab", "04": "Chandigarh", "05": "Uttarakhand", "06": "Haryana", "07": "Delhi",
    "08": "Rajasthan", "09": "Uttar Pradesh", "10": "Bihar", "11": "Sikkim", "12": "Arunachal Pradesh", "13": "Nagaland", "14": "Manipur", "15": "Mizoram",
    "16": "Tripura", "17": "Meghalaya", "18": "Assam", "19": "West Bengal", "20": "Jharkhand", "21": "Odisha", "22": "Chhattisgarh", "23": "Madhya Pradesh",
    "24": "Gujarat", "26": "Dadra and Nagar Haveli and Daman and Diu", "27": "Maharashtra", "29": "Karnataka", "30": "Goa", "31": "Lakshadweep", "32": "Kerala",
    "33": "Tamil Nadu", "34": "Puducherry", "35": "Andaman and Nicobar Islands", "36": "Telangana", "37": "Andhra Pradesh", "38": "Ladakh", "97": "Other Territory",
}
STANDARD_RATES = (0.1, 0.25, 1.5, 3, 5, 12, 18, 28)
FIELDS = ("gstin", "pan", "legal_name")


def clean(text):
    return re.sub(r"\s+", "", str(text or "")).upper()


def state_of(gstin):
    """(code, state name) of a well-formed GSTIN, else None."""
    text = clean(gstin)
    return (text[:2], STATES[text[:2]]) if GSTIN.fullmatch(text) and text[:2] in STATES else None


async def settings(company_id):
    doc = await db.ca_book_settings.find_one({"company_id": company_id}, {"_id": 0}) or {}
    return {key: doc.get(key) or "" for key in FIELDS} | {"state": (state_of(doc.get("gstin")) or ("", ""))[1]}


async def save_settings(user, body):
    gstin, pan = clean(body.gstin), clean(body.pan)
    if gstin and not state_of(gstin):
        raise HTTPException(400, "This GSTIN is not right. A GSTIN has 15 characters, like 09ABCDE1234F1Z5.")
    if pan and not PAN.fullmatch(pan):
        raise HTTPException(400, "This PAN is not right. A PAN has 10 characters, like ABCDE1234F.")
    if gstin and pan and gstin[2:12] != pan:
        raise HTTPException(400, "This PAN does not match the GSTIN (characters 3 to 12 of a GSTIN are the PAN).")
    before = await settings(user["company_id"])
    after = {"gstin": gstin, "pan": pan or gstin[2:12], "legal_name": (body.legal_name or "").strip()[:120]}
    await db.ca_book_settings.update_one({"company_id": user["company_id"]}, {"$set": {
        **after, "id": user["company_id"], "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}}, upsert=True)
    await create_audit_log(user["company_id"], "ca_book_settings", user["company_id"], "update", user["id"], user.get("name", ""), before, after)
    return await settings(user["company_id"])


def totals(doc):
    """(total, gst, value before GST) of a bill or challan, the same way the Audit page reads them."""
    gst = money(doc.get("tax_amount") if doc.get("tax_amount") is not None else doc.get("gst_amount") or 0)
    total = money(doc.get("grand_total") if doc.get("grand_total") is not None else doc.get("total_amount") or 0)
    return total, gst, money(total - gst)


def rate_lines(doc):
    """[(rate or None, taxable, gst)] and the round-off, adding up to the document's own value before GST and GST.
    A document whose parts do not explain its totals (older entry) is kept as one line at the rate its totals show."""
    total, gst, taxable = totals(doc)
    parts = [((doc.get("subtotal") or 0) - (doc.get("discount_amount") or 0), doc.get("gst_percent") or 0)]
    parts += [(doc.get(f"{name}_charge") or 0, doc.get(f"{name}_gst_percent") or 0) for name in ("transport", "labour", "other")]
    lines = {}
    for base, rate in parts:
        if base:
            row = lines.setdefault(float(rate), [0.0, 0.0])
            row[0], row[1] = row[0] + base, row[1] + base * float(rate) / 100
    lines = {rate: [money(base), money(tax)] for rate, (base, tax) in lines.items()}
    gap = money(taxable - sum(row[0] for row in lines.values()))
    taxed = [rate for rate in lines if rate > 0]
    if not lines or abs(gap) > max(1.0, abs(total) * 0.005) or (gst and not taxed):
        return [(shown_rate(taxable, gst), taxable, gst)], 0.0
    if taxed:
        top = max(taxed, key=lambda rate: lines[rate][1])
        lines[top][1] = money(lines[top][1] + gst - sum(row[1] for row in lines.values()))
    return [(rate, base, tax) for rate, (base, tax) in sorted(lines.items())], gap


def shown_rate(taxable, gst):
    if not gst:
        return 0.0
    if not taxable:
        return None
    rate = gst / taxable * 100
    near = min(STANDARD_RATES, key=lambda r: abs(r - rate))
    return float(near) if abs(near - rate) < 0.15 else None


def rate_text(rate):
    return "Rate not given" if rate is None else "No GST" if not rate else f"{rate:g} %"


def split(gst, own_state, party_state):
    """{cgst, sgst, igst, unsplit}: same state = CGST + SGST in halves, other state = IGST, a state not known = not split."""
    out = {"cgst": 0.0, "sgst": 0.0, "igst": 0.0, "unsplit": 0.0}
    if not gst:
        return out
    if not own_state or not party_state:
        out["unsplit"] = gst
    elif own_state == party_state:
        out["cgst"] = money(gst / 2)
        out["sgst"] = money(gst - out["cgst"])
    else:
        out["igst"] = gst
    return out
