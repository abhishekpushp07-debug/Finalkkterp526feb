"""Pipeline v4 Pocket 8: Create Payment, the website's /payments/new boxes, rules and words (PaymentFormPage + TdsAmountFields +
PaymentPurposePick). The website save keeps every money rule (bill dues, loan split, slip balance, Individual TDS)."""
from decimal import ROUND_HALF_UP, Decimal

from routers.loans import get_loans_by_party
from routers.salary_v2 import get_pending_slips_by_party
from routers.supplier_settlements import supplier_position

from .create import can, doc, field, line, register
from .kit import rupees, today

TYPE_PARTY = {"supplier_payment": "supplier", "subcontractor_payment": "subcontractor", "labour_payment": "labour_contractor", "staff_salary": "staff",
              "staff_advance": "staff", "staff_reimbursement": "staff", "loan_repayment": "lender"}
NO_PURPOSE = ["supplier", "lender", "staff", "tax_office"]
KINDS = [{"id": "payment", "name": "Payment"}, {"id": "payment_tds", "name": "Payment + Individual TDS"}, {"id": "tds_only", "name": "Only Individual TDS"}]
PURPOSES = [{"id": "payment", "name": "Payment (kaam / bill ke liye)"}, {"id": "advance", "name": "Advance (bill se pehle diya)"},
            {"id": "deposit", "name": "Jama (wapas milega)"}]
DEPOSITS = [{"id": "security", "name": "Security"}, {"id": "emd", "name": "EMD"}, {"id": "rent_deposit", "name": "Kiraye ka jama"}, {"id": "other", "name": "Doosra jama"}]


def r2(x):
    return float(Decimal(str(x or 0)).quantize(Decimal("0.01"), ROUND_HALF_UP))


def number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def total(v):
    """kindTotal: Payment + TDS = party part + TDS; Only TDS = TDS; a loan = principal + interest."""
    if v.get("source_loan_id"):
        return r2((v.get("loan_allocation_principal") or 0) + (v.get("loan_allocation_interest") or 0))
    kind = v.get("payment_kind")
    if kind == "payment_tds":
        return r2((v.get("party_part") or 0) + (v.get("tds_amount") or 0))
    if kind == "tds_only":
        return r2(v.get("tds_amount"))
    return r2(v.get("amount")) if number(v.get("amount")) else 0


def party_type_of(type_row):
    return TYPE_PARTY.get(type_row["code"]) or type_row.get("party_type") or (type_row.get("applicable_party_types") or [None])[0] or "supplier"


def due(sees: bool, label: str, value) -> str:
    return f" · {label}{rupees(value or 0)}" if sees else ""


async def options(reader, user: dict, values: dict, name: str) -> list[dict]:
    """The Payment form's own lists; without the bills / loan / salary view right a person gets names only, never a due."""
    if name == "payment_types":
        rows = (await reader.get("/api/payment-types")).get("payment_types") or []
        return [{"id": t["code"], "name": t["name"], "party_type": party_type_of(t)} for t in rows if t.get("is_active", True) is not False]
    party = values.get("party_id")
    if not party:
        return []
    if name == "bills":
        sees = can(user, "operations.supplier_settlements.view")
        data = await supplier_position(party, values.get("site_id") or None, None, 100, None, None, user)
        return [{"id": b["id"], "name": f"{b.get('bill_no') or b.get('number') or 'Bill'}{due(sees, '', b['payable_now'])}", "payable_now": b["payable_now"] if sees else None}
                for b in data.get("bills") or [] if (b.get("payable_now") or 0) > 0]
    if name == "loans":
        sees = can(user, "finance.loan.view")
        return [{"id": x["id"], "name": f"{x.get('loan_no') or 'Loan'}{due(sees, 'baaki ', x.get('outstanding_amount'))}", "outstanding": x.get("outstanding_amount") if sees else None}
                for x in (await get_loans_by_party(party, user)).get("loans") or []]
    sees = can(user, "finance.salary.view")
    return [{"id": x["id"], "name": f"{x.get('staff_name', '')} · {x.get('month', '')}{due(sees, 'baaki ', x.get('balance'))}", "balance": x.get("balance") if sees else None,
             "salary_tds": (x.get("salary_tds") or 0) if sees else None,
             "site_id": max(x.get("site_costs") or [{}], key=lambda c: c.get("allocation_pct") or 0).get("site_id")}
            for x in (await get_pending_slips_by_party(party, user)).get("slips") or []]


def locks(v):
    """kindLocks: the kinds the website does not allow for this payment, with its words."""
    tax = v.get("party_type") == "tax_office"
    purpose_lock = v.get("party_type") not in NO_PURPOSE and not v.get("source_loan_id") and not v.get("source_salary_slip_id") and (v.get("payment_purpose") or "payment") != "payment"
    plain = v.get("payment_type") in ("staff_advance", "loan_repayment") or bool(v.get("source_loan_id"))
    if tax:
        return {"payment_tds": "Tax payment: sirf Payment", "tds_only": "Tax payment: sirf Payment"}
    if purpose_lock:
        return {"tds_only": "Advance / Jama: Only Individual TDS nahi", **({"payment_tds": "Jama par Individual TDS nahi"} if v.get("payment_purpose") == "deposit" else {})}
    if plain:
        return {"payment_tds": "Loan, staff advance aur cash: sirf Payment", "tds_only": "Loan, staff advance aur cash: sirf Payment"}
    return {}


def check(v):
    kind, tds = v.get("payment_kind"), r2(v.get("tds_amount"))
    if kind not in ("payment", "payment_tds", "tds_only"):
        return ["Payment kind chuniye: Payment, Payment + Individual TDS ya Only Individual TDS"]
    if kind in locks(v):
        return [locks(v)[kind]]
    if v.get("party_type") == "lender" and not v.get("source_loan_id"):
        return ["Lender ko payment sirf loan chun kar hoti hai: loan chuniye, mool aur byaaj alag likhiye. Kharcha sirf byaaj hai."]
    if kind == "payment_tds" and not (number(v.get("party_part")) and v["party_part"] > 0):
        return ["Paid to party must be greater than 0"]
    if kind != "payment" and not tds > 0:
        return ["Individual TDS to Govt must be greater than 0"]
    if kind != "payment" and not str(v.get("tds_challan_no") or "").strip():
        return ["Individual TDS challan no. is required"]
    if total(v) <= 0:
        return ["Enter valid amount"]
    purpose = v.get("party_type") not in NO_PURPOSE and not v.get("source_loan_id") and not v.get("source_salary_slip_id")
    if purpose and v.get("payment_purpose") == "deposit" and not v.get("deposit_kind"):
        return ["Jama kis cheez ka hai chuniye"]
    if purpose and v.get("payment_purpose") == "deposit" and v.get("deposit_kind") in ("security", "emd") and not v.get("expected_return_date"):
        return ["EMD / Security jama par wapsi ki ummeed ki tareekh bhariye"]
    if v.get("party_type") == "tax_office" and not v.get("tax_period"):
        return ["Tax payment ka FY / mahina chuniye"]
    if v.get("party_type") == "tax_office" and not str(v.get("reference_no") or "").strip():
        return ["Tax payment ka Challan / UTR likhiye"]
    return []


async def body(reader, user, v):
    kind, loan, slip = v["payment_kind"], v.get("source_loan_id") or None, v.get("source_salary_slip_id") or None
    purpose = v.get("party_type") not in NO_PURPOSE and not loan and not slip
    chosen = v.get("payment_purpose") or "payment"
    out = {"payment_date": v.get("payment_date") or today().isoformat(), "payment_type": "staff_salary" if slip else v["payment_type"],
           "site_id": v["site_id"], "party_id": v["party_id"], "party_type": v["party_type"], "bank_account_id": v["bank_account_id"], "is_cash": False,
           "amount": total(v), "reference_no": str(v.get("reference_no") or "").strip(), "remarks": str(v.get("remarks") or "").strip(),
           "bill_references": [] if (purpose and chosen != "payment") or kind == "tds_only" or loan or slip else list(v.get("bill_references") or []),
           "party_bank_account_id": None, "payment_kind": kind,
           "tds_amount": None if kind == "payment" else r2(v.get("tds_amount")),
           "tds_challan_no": None if kind == "payment" else str(v["tds_challan_no"]).strip(),
           "source_loan_id": loan, "source_salary_slip_id": slip,
           "loan_allocation_principal": r2(v.get("loan_allocation_principal")) if loan else None,
           "loan_allocation_interest": r2(v.get("loan_allocation_interest")) if loan else None,
           "sc_deal_id": None, "tax_period": v.get("tax_period") if v.get("party_type") == "tax_office" else None,
           "payment_purpose": chosen if purpose else "payment", "deposit_kind": v.get("deposit_kind") if purpose and chosen == "deposit" else None}
    if purpose and chosen == "deposit":
        out["expected_return_date"] = v.get("expected_return_date") or None
    return out


def preview(saved, v):
    p = doc(saved, "payments") or {}
    out = [line("Entry number (save par yahi ya agla)", p.get("payment_no"), "text"), line("Kul rakam (bank se)", p.get("amount"))]
    if p.get("tds_amount"):
        out += [line("Party ko", r2((p.get("amount") or 0) - (p.get("tds_amount") or 0))), line("Individual TDS (Govt ko)", p["tds_amount"])]
    for a in p.get("allocations") or []:   # the website's own split of this payment over the chosen bills
        out.append(line(f"Bill {a.get('bill_no') or ''} par lagega", a.get("amount")))
    if p.get("payment_purpose") in ("advance", "deposit"):
        out.append(line("Prakar", "Advance" if p["payment_purpose"] == "advance" else "Jama", "text"))
    return out + [line("Checking", "Unchecked", "text")]


register({
    "key": "payment", "name": "Payment", "about": "Party, staff, lender ya supplier advance ko bank se payment.", "website": "/payments/new",
    "path": "/api/payments", "right": "finance.payment.create", "module": "payments",
    "fields": [
        field("payment_type", "Payment type", "option", True, option="payment_types", about="Chunte hi party type usi ka (option ka party_type) bhar dijiye."),
        field("payment_date", "Payment date", "date", default="today"), field("site_id", "Site", "list", True, lst="sites"),
        field("party_type", "Party type", "list", True, lst="party-types"),
        field("party_id", "Party", "list", True, lst="parties", about="parties list me sirf is party type wali (filter type = party_type)."),
        field("tax_period", "Tax ka FY / mahina", "text", True, when={"field": "party_type", "in": ["tax_office"]}, about="FY 2026-27 ya mahina 2026-12"),
        field("source_loan_id", "Loan (lender ka)", "option", True, option="loans", when={"field": "party_type", "in": ["lender"]}),
        field("loan_allocation_principal", "Principal", "money", True, when={"field": "party_type", "in": ["lender"]}),
        field("loan_allocation_interest", "Interest", "money", when={"field": "party_type", "in": ["lender"]}, default=0),
        field("source_salary_slip_id", "Salary slip (staff ki baaki)", "option", option="slips", when={"field": "party_type", "in": ["staff"]},
              about="Slip chunne par website ki tarah type Staff Salary aur slip ki baaki rakam bhar dijiye."),
        field("payment_kind", "Payment kind", "choice", True, choices=KINDS),
        field("amount", "Amount", "money", True, when={"field": "payment_kind", "in": ["payment"]}),
        field("party_part", "Paid to party", "money", True, when={"field": "payment_kind", "in": ["payment_tds"]}),
        field("tds_amount", "Individual TDS to Govt", "money", True, when={"field": "payment_kind", "in": ["payment_tds", "tds_only"]}),
        field("tds_challan_no", "Individual TDS challan no.", "text", True, when={"field": "payment_kind", "in": ["payment_tds", "tds_only"]}),
        field("payment_purpose", "Payment ka prakar", "choice", choices=PURPOSES, default="payment", when={"field": "party_type", "not_in": NO_PURPOSE}),
        field("deposit_kind", "Jama kis cheez ka", "choice", choices=DEPOSITS, when={"field": "payment_purpose", "in": ["deposit"]}),
        field("expected_return_date", "Wapsi ki ummeed ki tareekh", "date", when={"field": "payment_purpose", "in": ["deposit"]}, about="EMD / Security par zaroori"),
        field("bill_references", "Kin bills ki payment (optional)", "option", option="bills", most=100, when=[
            {"field": "party_type", "not_in": ["staff", "lender"]}, {"field": "payment_kind", "not_in": ["tds_only"]}]),
        field("bank_account_id", "Company ka bank account (paisa kahan se gaya)", "list", True, lst="bank-accounts"),
        field("reference_no", "Reference no / Challan-UTR", "text", about="Tax Office ko payment me Challan / UTR zaroori"),
        field("remarks", "Remarks", "text")],
    "options": options, "check": check, "build": body, "preview": preview,
    "entry": lambda r: ((r.get("payment") or {}).get("id") or r.get("id"), (r.get("payment") or {}).get("payment_no") or r.get("payment_no")),
})
