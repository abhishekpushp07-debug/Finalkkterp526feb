"""L07 / R02 Bank Book: every posted bank line from the same sources as the balance engine, with a running balance per bank."""
import asyncio
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

from deps import db
from bank_ledger import bank_book, _compute_bank_book, bank_specs
from financial_report_common import report
from opening_contracts import opening_signed
from supplier_settlement import money
from payment_tds import PAYMENT, kind_of, marks, parts
from rejected_rule import counting_for

LABELS = {"payments": "Payment", "govt_receipts": "Govt receipt", "loan_disbursements_v2": "Loan drawdown", "loan_payments_v2": "Loan repayment",
          "fd_master": "FD funded", "fd_cash_movements": "FD release / closure", "bill_withholding_remittances": "Individual TDS deposited", "bg_charges": "BG charge",
          "salary_tds_deposits": "Salary TDS deposited",
          "p2_receipts": "P2 receipt", "other_income": "Other income", "expenses": "Expense", "salary_payments": "Salary payment", "opening": "Opening balance"}
LINK = {"payments": ("payment", "id"), "govt_receipts": ("receipt", "source_receipt_id", "id"), "loan_disbursements_v2": ("loan", "loan_id"),
        "loan_payments_v2": ("loan", "loan_id"), "fd_master": ("fd", "id"), "fd_cash_movements": ("fd", "fd_id"), "bg_charges": ("bg", "bg_id"),
        "bill_withholding_remittances": ("bill", "bill_id"), "salary_tds_deposits": ("salary_tds", "id"), "p2_receipts": ("p2_deal", "p2_deal_id"), "expenses": ("expense", "id")}
REF = ("payment_no", "receipt_no", "fd_number", "bg_number", "entry_no", "expense_no", "reference", "reference_no", "cheque_no", "payment_reference")
BASIS = ("Every posted bank-cash entry for the bank(s): payments, receipts, loans, FD/BG, TDS, P2, other income, expenses, salary. "
         "Opening = dated openings + all earlier entries; reversals/refunds are separate minus lines; cash entries are not in the bank book.")


async def lines_for(spec, cid, banks, start, end):
    collection, field, amount, direction, filters, stages = spec
    query = counting_for(collection, {"company_id": cid, "is_deleted": {"$ne": True}, **filters, field: {"$lte": end, **({"$gte": start} if start else {})}})
    pipeline = [{"$match": query}, *stages, {"$match": {"bank_account_id": {"$in": banks}}}, {"$project": {"_id": 0, "_mirror": 0, "_bg": 0}}]
    rows = await db[collection].aggregate(pipeline, maxTimeMS=30000).to_list(20001)
    out = []
    for r in rows:
        value = money(r.get(amount) or 0)
        side = direction if value >= 0 else ("credit" if direction == "debit" else "debit")
        link = LINK.get(collection)
        kind = r.get("event_type") or ""
        cancelled = collection == "salary_tds_deposits" and value < 0
        line = {"collection": collection, "date": r[field], "bank_id": r["bank_account_id"], "source": "Salary TDS deposit cancelled" if cancelled else LABELS[collection],
            "source_type": link[0] if link else None, "source_id": next((r.get(k) for k in (link or ())[1:] if r.get(k)), None),
            "event_id": r.get("id"), "reference": next((str(r[k]) for k in REF if r.get(k)), ""), "detail": r.get("remarks") or r.get("reason") or r.get("description") or "",
            "party_id": r.get("party_id"), "loan_id": r.get("loan_id"), "fd_id": r.get("fd_id") or (r.get("id") if collection == "fd_master" else None),
            "credit": abs(value) if side == "credit" else 0.0, "debit": abs(value) if side == "debit" else 0.0,
            "entry": "refund" if kind == "interest_refund" else "reversal" if value < 0 else "credit" if side == "credit" else "debit",
            "created_at": r.get("created_at") or ""}
        out += tds_lines(line, r) if collection == "payments" and kind_of(r) != PAYMENT else [line]
    return out


def tds_lines(line, payment):
    """Payment + TDS = two debit lines (party, then "TDS deposited"); Only TDS = one "TDS deposited" line. Same bank money in total."""
    out, side = [], "credit" if line["credit"] else "debit"
    for part, value in parts(payment):
        if part == "payment" and not value:
            continue
        tds = part == "tds"
        out.append({**line, "source": ("Individual TDS cancelled" if value < 0 else LABELS["bill_withholding_remittances"]) if tds else line["source"], side: abs(value),
                    "reference": (payment.get("tds_challan_no") or "") if tds else line["reference"], "line_part": part, **marks(payment)})
    return out


async def names(collection, ids, field):
    ids = [i for i in set(ids) if i]
    if not ids:
        return {}
    docs = await db[collection].find({"id": {"$in": ids}}, {"_id": 0, "id": 1, field: 1}).to_list(None)
    return {d["id"]: d.get(field) or "" for d in docs}


async def bank_book_report(company_id, bank_account_id=None, start=None, end=None, site_ids=None):
    end = end or datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()   # 1F.2 India date
    book = await (_compute_bank_book(company_id, bank_account_id, start, end, site_ids=site_ids) if site_ids else bank_book(company_id, bank_account_id, start, end))
    banks = {b["bank_id"]: b for b in book["banks"]}
    found = await asyncio.gather(*(lines_for(spec, company_id, list(banks), start, end) for spec in bank_specs(company_id, site_ids)))
    lines = [line for group in found for line in group]
    if start and not site_ids:  # openings dated inside the period; earlier ones are already in the opening balance
        docs = await db.bank_accounts.find({"company_id": company_id, "id": {"$in": list(banks)}},
                                           {"_id": 0, "id": 1, "opening_events": 1, "opening_balance": 1, "opening_balance_type": 1,
                                            "opening_balance_date": 1, "opening_date": 1}).to_list(None)
        for d in docs:
            events = d.get("opening_events")
            when = str(d.get("opening_date") or d.get("opening_balance_date") or "")[:10]
            if events is None and when and money(d.get("opening_balance") or 0):
                events = [{"effective_date": when, "amount": opening_signed(d)}]   # a dated opening typed on the bank form
            for e in events or []:
                if e["effective_date"] <= end and (not start or e["effective_date"] >= start):
                    value = money(e["amount"])
                    lines.append({"collection": "opening", "date": e["effective_date"], "bank_id": d["id"], "source": LABELS["opening"],
                        "source_type": "opening", "source_id": e.get("source_id"), "event_id": e.get("source_id"), "reference": e.get("reference") or "",
                        "detail": "Dated opening introduced", "credit": max(value, 0.0), "debit": max(-value, 0.0), "entry": "opening", "created_at": ""})
    parties, loans, fds = await asyncio.gather(names("parties", [l.get("party_id") for l in lines], "name"),
        names("loans_v2", [l.get("loan_id") for l in lines], "loan_no"), names("fd_master", [l.get("fd_id") for l in lines], "fd_number"))
    lenders = await names("loans_v2", [l.get("loan_id") for l in lines], "lender_name")
    lines.sort(key=lambda l: (l["bank_id"], l["date"], l["collection"] != "opening", l["created_at"], l["event_id"] or ""))
    running = {bid: b["opening_balance"] for bid, b in banks.items()}
    for l in lines:
        running[l["bank_id"]] = money(running[l["bank_id"]] + l["credit"] - l["debit"])
        loan_id = l.pop("loan_id", None)
        l.update(bank=banks[l["bank_id"]]["bank_name"], balance=running[l["bank_id"]], party=parties.get(l.pop("party_id", None), "") or lenders.get(loan_id, ""))
        if loan_id:  # loan lines carry the loan no.; the user's own reference moves to details
            l["detail"] = " · ".join(x for x in (l["reference"], l["detail"]) if x)
            l["reference"] = loans.get(loan_id, "")
        fd_no = fds.get(l.pop("fd_id", None), "")
        l["reference"] = l["reference"] or fd_no
        l.pop("created_at")
    by_source = defaultdict(lambda: {"count": 0, "credit": 0.0, "debit": 0.0})
    for l in lines:
        g = by_source[l["source"]]
        g["count"] += 1
        g["credit"], g["debit"] = money(g["credit"] + l["credit"]), money(g["debit"] + l["debit"])
    by_bank = [{"source_type": None, "bank_id": b["bank_id"], "bank": b["bank_name"], "account_no": b.get("account_no", ""), "opening": b["opening_balance"],
                "opening_introduced": b["opening_introduced"], "credit": b["total_credit"], "debit": b["total_debit"], "closing": b["closing_balance"],
                "count": sum(l["bank_id"] == b["bank_id"] for l in lines), "status": b.get("account_status")} for b in book["banks"]]
    total = lambda key: money(sum(r[key] for r in by_bank))  # noqa: E731
    summary = {"closing_balance": total("closing"), "opening_balance": total("opening"), "opening_introduced": total("opening_introduced"),
               "total_credit": total("credit"), "total_debit": total("debit"), "bank_count": len(by_bank), "entry_count": len(lines),
               "reversal_count": sum(l["entry"] in ("reversal", "refund") for l in lines)}
    payload = report("Bank Book", start, end, summary, basis=BASIS + (" Site view: only entries allocated to your sites; no company opening." if site_ids else ""),
                     by_bank=by_bank, entries=lines, by_source=sorted(({"source": k, **v} for k, v in by_source.items()), key=lambda r: -(r["credit"] + r["debit"])))
    return {**payload, "banks": book["banks"], "total_balance": book["total_balance"], "bank_basis": book["basis"],
            "site_ids": book.get("site_ids", []), "excludes": book.get("excludes", [])}
