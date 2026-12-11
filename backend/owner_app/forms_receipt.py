"""Pipeline v4 Pocket 11: Create Govt Receipt / RA bill, the website's /receipts/new boxes, rules and words (ReceiptFormPage, RaGstEntry,
TimeExtensionChoice). A new receipt starts on its site's last SAVED GST way and % (options/site_gst), like the website."""
from decimal import ROUND_HALF_UP, Decimal

from .create import doc, field, line, register
from .kit import today

PARTS = [("seigniorage_fee", "Royalty / Seigniorage"), ("time_extension_charge", "Penalty / Time Extension"), ("labour_cess", "Labour Cess")]
CUTS = ["tds_deduction", "gst_deduction", "retention_deduction", "other_deduction"]
GST_MODES = [{"id": "inside", "name": "GST gross ke andar hai"}, {"id": "added", "name": "GST alag se jodo"}]
TE = [{"id": "penalty", "name": "Penalty (wapas nahi aayega)"}, {"id": "held", "name": "Rok liya (wapas aayega)"}]
MODES = [{"id": "cheque", "name": "Cheque"}, {"id": "neft", "name": "NEFT/RTGS"}]


def r2(x):
    return float(Decimal(str(x or 0)).quantize(Decimal("0.01"), ROUND_HALF_UP))


def gross_and_gst(v):
    """RaGstEntry: 'added' = base + base x % (gross = base + GST); 'inside' = GST worked out of the gross at its %, or the typed GST."""
    rate = v.get("ra_gst_rate") or None
    if (v.get("ra_gst_mode") or "inside") == "added":
        base = v.get("ra_base") or 0
        gst = r2(base * rate / 100) if rate and base else None
        return (r2(base + (gst or 0)) if base else 0), gst
    gross = v.get("gross_amount") or 0
    if rate and gross:
        return r2(gross), r2(gross * rate / (100 + rate))
    return r2(gross), (None if v.get("ra_bill_gst") is None else r2(v["ra_bill_gst"]))


def figures(v):
    gross, gst = gross_and_gst(v)
    other = r2((v.get("other_deduction") or 0) + sum(v.get(k) or 0 for k, _ in PARTS))
    cuts = {k: r2(v.get(k)) for k in CUTS[:3]} | {"other_deduction": other}
    return gross, gst, cuts, r2(gross - sum(cuts.values()))


async def options(reader, user: dict, values: dict, name: str) -> list[dict]:
    from routers.transactions import last_receipt_gst
    if not values.get("site_id"):
        return []
    data = await last_receipt_gst(values["site_id"], user)
    return [{"id": data.get("mode") or "inside", "name": "Is site ki pichhli GST", "mode": data.get("mode") or "inside", "rate": data["rate"]}] if data.get("rate") else []


def check(v):
    gross, _, _, net = figures(v)
    if not gross > 0:
        return ["Please enter gross amount"]
    if net < 0:
        return ["Cuts are more than the gross amount"]
    if net > 0 and not v.get("bank_account_id"):
        return ["Select the bank account in which this money came"]
    if net > 0 and not str(v.get("cheque_no") or "").strip():
        return ["Enter the cheque / transfer reference no."]
    return []


async def body(reader, user, v):
    gross, gst, cuts, net = figures(v)
    mode = v.get("ra_gst_mode") or "inside"
    basis = v.get("time_extension_basis") or "penalty"
    return {"receipt_date": v.get("receipt_date") or today().isoformat(), "site_id": v["site_id"], "ra_bill_no": str(v.get("ra_bill_no") or ""),
            "gross_amount": gross, **cuts, **{k: r2(v.get(k)) for k, _ in PARTS},
            "time_extension_basis": basis, "time_extension_due_date": v.get("time_extension_due_date") or "" if basis == "held" else "",
            "net_amount": net, "payment_mode": v.get("payment_mode") or "cheque", "cheque_no": str(v.get("cheque_no") or "").strip(),
            "bank_account_id": v.get("bank_account_id") or "", "remarks": str(v.get("remarks") or ""), "retention_due_date": v.get("retention_due_date") or "",
            "expected_amount": v.get("expected_amount") or None, "ra_bill_gst": gst, "ra_gst_mode": mode, "ra_gst_rate": v.get("ra_gst_rate") or None}


def preview(saved, v):
    r = doc(saved, "govt_receipts") or {}
    out = [line("Receipt number (save par yahi ya agla)", r.get("receipt_no"), "text"), line("Gross (RA bill)", r.get("gross_amount"))]
    if r.get("ra_bill_gst") is not None:
        out.append(line("RA bill GST", r["ra_bill_gst"]))
    labels = {"tds_deduction": "Income Tax (TDS)", "gst_deduction": "GST (TDS on GST)", "retention_deduction": "Security / Retention", "other_deduction": "Other (sab non-refundable milakar)"}
    out += [line(labels[k], r[k]) for k in CUTS if r.get(k)]
    return out + [line("Net (bank me aaya)", r.get("net_amount")), line("Checking", "Unchecked", "text")]


register({
    "key": "govt-receipt", "name": "Govt Receipt / RA bill", "about": "Department se aaya RA bill ka paisa aur uske cuts.", "website": "/receipts/new",
    "path": "/api/govt-receipts", "right": "finance.receipt.create", "module": "govt_receipts",
    "fields": [
        field("receipt_date", "Receipt date", "date", True, default="today"), field("site_id", "Site", "list", True, lst="sites"),
        field("ra_bill_no", "RA bill no", "text"), field("expected_amount", "Expected amount (khaali = gross)", "money"),
        field("ra_gst_mode", "GST kaise", "choice", choices=GST_MODES, default="inside", about="Site chunte hi options/site_gst ka mode aur rate bhariye (pichhli SAVED receipt)."),
        field("ra_gst_rate", "GST %", "number", about="18 / 12 / 5 ya apna %; khaali = GST rakam khud likhiye"),
        field("ra_base", "GST se pehle ki rakam", "money", True, when={"field": "ra_gst_mode", "in": ["added"]}),
        field("gross_amount", "Gross amount (GST ke saath)", "money", True, when={"field": "ra_gst_mode", "in": ["inside"]}),
        field("ra_bill_gst", "RA bill GST rakam (sirf jab % khaali)", "money", when={"field": "ra_gst_mode", "in": ["inside"]}),
        field("tds_deduction", "Income Tax (TDS)", "money"), field("gst_deduction", "GST (TDS on GST)", "money"),
        field("retention_deduction", "Security Deposit / Retention", "money"), field("retention_due_date", "Retention return date (khaali = site ki)", "date"),
        *[field(k, label, "money") for k, label in PARTS],
        field("time_extension_basis", "Time Extension: kaisa kata", "choice", choices=TE, default="penalty", about="Sirf jab Time Extension > 0"),
        field("time_extension_due_date", "Time Extension wapsi ki tareekh", "date", when={"field": "time_extension_basis", "in": ["held"]}),
        field("other_deduction", "Any Other Deduction", "money"),
        field("payment_mode", "Payment mode", "choice", choices=MODES, default="cheque"),
        field("bank_account_id", "Bank account (paisa kahan aaya)", "list", lst="bank-accounts", about="Net > 0 ho to zaroori"),
        field("cheque_no", "Cheque / transfer reference no.", "text", about="Net > 0 ho to zaroori"), field("remarks", "Remarks", "text")],
    "lists": ["site_gst"], "options": options, "check": check, "build": body, "preview": preview,
    "entry": lambda r: (r["receipt"]["id"], r["receipt"].get("receipt_no")),
})
