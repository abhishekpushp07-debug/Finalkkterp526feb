"""Payment kinds: Payment (as before), Payment + TDS (party share + TDS to Govt, same day, same bank), Only TDS.
The payment amount is always the whole credit to the party; tds_amount is the part that went to Govt."""
from fastapi import HTTPException

from supplier_settlement import money

PAYMENT, WITH_TDS, ONLY_TDS = "payment", "payment_tds", "tds_only"
KINDS = {PAYMENT: "Payment", WITH_TDS: "Payment + Individual TDS", ONLY_TDS: "Only Individual TDS"}
FIELDS = ("payment_kind", "tds_amount", "party_amount", "tds_challan_no")
PLAIN_ONLY = ("loan_repayment", "staff_advance")


def kind_of(doc):
    return (doc or {}).get("payment_kind") or PAYMENT


def _wanted(request, before):
    """Kind, TDS and challan of this save; an edit that does not send the kind keeps the saved one."""
    if before is not None and "payment_kind" not in request.model_fields_set:
        return kind_of(before), before.get("tds_amount"), before.get("tds_challan_no")
    return request.payment_kind or PAYMENT, request.tds_amount, request.tds_challan_no


def tds_fields(request, before=None):
    """Checked before anything is saved. The plain Payment kind adds nothing to the entry."""
    kind, tds, challan = _wanted(request, before)
    if kind not in KINDS:
        raise HTTPException(400, "Choose Payment, Payment + Individual TDS or Only Individual TDS")
    tds = money(tds)
    if kind == PAYMENT:
        if tds:
            raise HTTPException(400, "Individual TDS can be saved only with Payment + Individual TDS or Only Individual TDS")
        return {}
    if request.is_cash:
        raise HTTPException(400, "Individual TDS goes to Govt only from a bank account; a cash payment stays the Payment kind")
    if request.source_loan_id or request.payment_type in PLAIN_ONLY:
        raise HTTPException(409, "A loan payment or staff advance can only be the Payment kind for now")
    if tds <= 0:
        raise HTTPException(400, "Individual TDS to Govt must be greater than 0")
    challan = " ".join((challan or "").split())
    if not challan:
        raise HTTPException(400, "Individual TDS challan no. is required")
    total = money(request.amount)
    if kind == ONLY_TDS:
        if request.allocations or request.bill_references or request.source_salary_slip_id:
            raise HTTPException(409, "Only Individual TDS cannot be linked to a bill, salary slip or loan")
        if total != tds:
            raise HTTPException(400, "Only Individual TDS: the amount must be the Individual TDS to Govt")
        party = 0.0
    else:
        party = money(total - tds)
        if party <= 0:
            raise HTTPException(400, "Paid to party must be greater than 0")
    return {"payment_kind": kind, "tds_amount": tds, "party_amount": party, "tds_challan_no": challan}


def clear_fields(before, fields):
    """An edit back to the plain Payment kind removes the TDS fields the entry had."""
    return {} if fields or kind_of(before) == PAYMENT else {name: "" for name in FIELDS}


def contra_fields(original):
    """A cancel turns both parts round."""
    if kind_of(original) == PAYMENT:
        return {}
    return {"tds_amount": -money(original.get("tds_amount")), "party_amount": -money(original.get("party_amount"))}


def parts(doc):
    """(part, signed amount) of one payment; together they are its amount."""
    amount = money(doc.get("amount"))
    kind = kind_of(doc)
    if kind == PAYMENT:
        return [("payment", amount)]
    if kind == ONLY_TDS:
        return [("tds", amount)]
    tds = money(doc.get("tds_amount"))
    return [("payment", money(amount - tds)), ("tds", tds)]


def tds_of(doc):
    return money(doc.get("tds_amount")) if kind_of(doc) != PAYMENT else 0.0


TDS_KINDS = ("payment_tds", "payment_tds_reversal", "salary_tds", "salary_tds_reversal")


def ledger_kind(part, amount, plain="payment", contra="payment_reversal"):
    if part == "tds":
        return "payment_tds_reversal" if amount < 0 else "payment_tds"
    return contra if amount < 0 else plain


def part_text(doc, part, amount, plain):
    if part != "tds":
        return plain
    challan = doc.get("tds_challan_no") or "-"
    return f"Individual TDS cancelled · challan {challan}" if amount < 0 else f"Individual TDS deposited with Govt · challan {challan}"


def marks(doc):
    """Extra fields on a ledger / bank line of a TDS kind; a plain payment's lines stay exactly as before."""
    return {"payment_kind": doc["payment_kind"], "tds_challan_no": doc.get("tds_challan_no")} if kind_of(doc) != PAYMENT else {}


def share_tds(doc, shares):
    """Site shares [(site, value)] of one payment -> [(site, party value, TDS value)]; the last site takes the paisa left."""
    tds, total = abs(tds_of(doc)), money(sum(value for _, value in shares))
    out, left = [], tds
    for index, (site, value) in enumerate(shares):
        cut = left if index == len(shares) - 1 else (money(tds * value / total) if total else 0.0)
        left = money(left - cut)
        out.append((site, money(value - cut), cut))
    return out
