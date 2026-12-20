"""One dated source population for every expense report and drilldown."""
import asyncio

from financial_report_common import complete, scoped, period_bounds
from status_salary import salary_components
from status_commission import commission_components
from supplier_settlement import money
from deps import db
from expense_interest_rows import interest_kharcha_rows, interest_paid_rule
from profit_rules import ADVANCE_LABEL, advance_rows, govt_cost, is_wallet_kharch, pc_match, staff_paid_rule
import kharcha_live
from rejected_rule import counting

# Exclusive cost families of E01, in display order.

def kharcha_rule_words():
    """One sentence for report bases: the kharcha rule in force (Kharcha ka Ek Niyam, owner 2026-12-07; each flag OFF = its old words)."""
    individuals = ("every other individual = what was paid (payment + TDS); their bill is a dues record" if kharcha_live.settled_payments_count()
                   else "a payment that settles a contractor's bill is not kharcha again")
    staff = ("salary = salary paid + Salary TDS jama (earned salary is only the staff's baaki); staff advance = given minus refund"
             if staff_paid_rule() else "salary earned is kharcha; staff advance counts until adjusted")
    loan = "loan interest = byaaj diya only; principal never" if interest_paid_rule() else "loan interest accrued is kharcha; principal never"
    return (f"Kharcha: supplier = challan on its date + the bill's difference; supplier advance is information only; {individuals}; {staff}; {loan}. "
            "Paid out / cash in otherwise are cash movements. ")

FAMILY = {"supplier_bills": "Supplier challans / bills", "supplier_advance": "Advance to supplier", "site_transfer": "Site transfer kharcha",
          "payments": "Payments to other individuals", "daily_kharch": "Daily kharch",
          "salary": "Salary (paid + TDS jama)" if staff_paid_rule() else "Salary (earned)", "advance": ADVANCE_LABEL, "wallet": "Wallet / site cash spend", "commission": "P2 commission", "bg_charges": "BG charges",
          "government": "Govt deductions (cost)", "fd_loss": "FD principal loss", "interest": "Loan byaaj (diya)" if interest_paid_rule() else "Loan interest (accrued)", "pc": "PC"}


async def expense_sources(user, start=None, end=None, sites=None, daily=False):
    end, _ = period_bounds(start, end)
    kharcha_live.VIEWER.set(user)   # R-BUG-652: a site-limited person's supplier advance comes from their own sites only
    scope = scoped(user, sites)
    site_query = {"company_id": user["company_id"], **({"id": scope["site_id"]} if "site_id" in scope else {})}
    site_docs = await complete("sites", site_query)
    names = {s["id"]: s["name"] for s in site_docs}
    rows, cash, missing = [], [], []
    date_query = {**({"$gte": start} if start else {}), "$lte": end}

    def row(doc, when, amount, family, source_type, category=None, source_id=None):
        return {"source_id": source_id or doc["id"], "source_type": source_type, "date": when,
            "site_id": doc.get("site_id"), "party_id": doc.get("party_id"),
            "ref": doc.get("bill_no") or doc.get("payment_no") or doc.get("expense_no") or doc.get("receipt_no") or doc.get("reference", ""),
            "amount": money(amount), "family": family, "category": category or doc.get("category") or family.replace("_", " ").title(),
            "checked_status": doc.get("checked_status", "unchecked")}

    # Every source is independent of the others: all are read together here, then walked below in the same order as before.
    pc_query = pc_match(user["company_id"], start, end, scope.get("site_id", {}).get("$in"))
    ((rule_rows, transfer_income, supplier_info), payments, expenses, salary, wallet, (_, commissions), bg_rows, govt_rows, fd_rows, advances, pc_rows,
     (interest, unknown), openings, remittances) = await asyncio.gather(
        kharcha_live.expense_rows(user["company_id"], start, end, scope, list(names), names),   # owner rule 2026-11-26
        complete("payments", counting({**scope, "payment_date": date_query})),
        complete("expenses", counting({**scope, "expense_date": date_query, "expense_type": {"$ne": "salary"}})),
        salary_components(user["company_id"], start or "0001-01-01", end, list(names), user),
        complete("roznamcha_expenses", counting({**scope, "$expr": {"$and": [
            {"$lte": [{"$ifNull": ["$entry_date", "$expense_date"]}, end]},
            {"$gte": [{"$ifNull": ["$entry_date", "$expense_date"]}, start or "0001-01-01"]}]}})),
        commission_components(user["company_id"], start, end, list(names)),
        complete("bg_expenses", counting({**scope, "expense_date": date_query})),
        complete("govt_receipts", counting({**scope, "receipt_date": date_query})),
        complete("fd_cash_movements", counting({**scope, "movement_date": date_query})),
        advance_rows(user, start, end, sites),
        db.pc_entries.aggregate([{"$match": pc_query}, {"$group": {"_id": {"site": "$site_id", "date": "$pc_date"},
                                                                   "amount": {"$sum": "$amount"}}}]).to_list(None),
        interest_kharcha_rows(user, start, end, sites, daily),   # Pocket 5: byaaj diya
        complete("opening_balances", counting({**scope, "kind": "supplier_tax", "status": "posted"})),
        complete("bill_withholding_remittances", counting({**scope, "remittance_date": date_query})))
    rows.extend(rule_rows)
    for p in payments:
        r = row(p, p["payment_date"], p["amount"], "payments", "payment")
        cash.append(r)
        if kharcha_live.is_kharcha_payment(p):  # owner rule: any individual except a supplier, paid from bank, cash or a wallet
            rows.append({**r, "basis": "Supplier ke alawa kisi ko diya payment = kharcha; supplier ka payment kharcha nahi"})
    expense_ids = {e["id"] for e in expenses}
    for e in expenses:
        r = row(e, e["expense_date"], e["amount"], "daily_kharch", "expense")
        rows.append(r)
        if not any(p.get("source_expense_id") == e["id"] for p in payments):
            cash.append(r)
    # Only party/checked fields of slips whose permitted share is already in salary rows.
    salary_docs = {s["id"]: s for s in await db.salary_slips.find({"company_id": user["company_id"],
        "id": {"$in": [s["id"] for s in salary["rows"] if s["source"] == "Salary earned"]}},
        {"_id": 0, "id": 1, "party_id": 1, "checked_status": 1}).to_list(None)}
    for s in salary["rows"]:
        rows.append({**s, "source_id": s["id"], "source_type": s.get("source_type") or ("salary_slip" if s["source"] == "Salary earned" else "salary_payment"),
            "family": "salary", "ref": s["category"], "party_id": s.get("party_id") or salary_docs.get(s["id"], {}).get("party_id"),
            "checked_status": s.get("checked_status") or salary_docs.get(s["id"], {}).get("checked_status", "unchecked")})
    if salary["unresolved_source_count"]:
        missing.append({"status": "Payroll allocation history unavailable", "count": salary["unresolved_source_count"]})
    for w in wallet:
        r = {**row(w, w.get("entry_date") or w.get("expense_date"), w["amount"], "wallet", "wallet_expense"),
             "ref": " · ".join(x for x in (w.get("paid_to"), w.get("purpose")) if x), "original_source_type": "wallet", "original_source_id": w.get("wallet_id")}
        if is_wallet_kharch(w):  # money given to a party from a wallet is a payment (counted above), never a second cost
            rows.append(r)
            cash.append(r)
        elif not w.get("wallet_payment_id"):  # its payment row (above) already carries the cash; an unlinked old row keeps its own
            cash.append(r)
    for c in commissions:
        rows.append({**c, "source_id": c.get("deal_id"), "source_type": "p2_deal", "amount": c["commission_amount"], "ref": c.get("deal_ref") or "",
            "family": "commission", "category": "P2 commission", "checked_status": c.get("checked_status") or "unchecked"})
    for b in bg_rows:
        if b.get("source_expense_id") not in expense_ids and b.get("expense_id") not in expense_ids:
            rows.append({**row(b, b["expense_date"], b["amount"], "bg_charges", "bg", source_id=b.get("bg_id")), "ref": b.get("purpose") or ""})
    # Owner rule: every TDS / GST / other deduction is kharcha on the receipt date (a later refund is income, not a minus cost).
    for g in govt_rows:
        rows.append(row(g, g["receipt_date"], govt_cost(g), "government", "receipt"))
    for f in fd_rows:
        rows.append({**row(f, f["movement_date"], f.get("principal_loss", 0), "fd_loss", "fd", category="FD principal loss", source_id=f.get("fd_id")),
                     "ref": f.get("fd_number") or ""})
    rows.extend(advances)
    # PC outside the PC section is only a total: one row per site per day, no names or remarks.
    for g in pc_rows:
        rows.append({"source_id": f"pc:{g['_id']['site']}:{g['_id']['date']}", "source_type": "pc_total", "date": g["_id"]["date"],
                     "site_id": g["_id"]["site"], "party_id": None, "ref": "PC (sirf total)", "amount": money(g["amount"]), "family": "pc",
                     "category": "PC", "checked_status": "unchecked"})
    rows.extend(interest)
    missing.extend(unknown)
    # Remitting withholding settles an existing liability; it is cash, never a new cost.
    opening_ids = {o["id"] for o in openings}
    for t in remittances:
        cash.append(row(t, t["remittance_date"], t["amount"], "withholding_remittance",
                        "opening" if t.get("bill_id") in opening_ids else "bill", source_id=t.get("bill_id")))
    rows_income = [r for r in transfer_income if r["amount"]]
    party_ids = {r.get("party_id") for r in rows + cash + supplier_info if r.get("party_id")}
    parties = {p["id"]: p["name"] for p in await complete("parties", {"company_id": user["company_id"], "id": {"$in": list(party_ids)}})}
    for r in rows + cash + rows_income + supplier_info:
        r["site"] = names.get(r.get("site_id"), "Unallocated")
        r["party"] = parties.get(r.get("party_id"), r.get("party") or "Unallocated")
    return {"rows": [r for r in rows if r["amount"]], "cash": [r for r in cash if r["amount"]],
        "salary_cash": salary["cash_rows"], "missing": missing, "start": start, "end": end, "transfer_income": rows_income,
        "supplier_advance_info": [r for r in supplier_info if r["amount"]]}   # owner 2026-12-20: its own tab, never in the total