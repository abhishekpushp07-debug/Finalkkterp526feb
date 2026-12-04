"""Q06 Site Money Snapshot: per-site recognised cost, attributed money in/out and cutoff balances.

Cost, money movement and balances sit side by side and are never added into one figure.
"""
import asyncio
from collections import defaultdict

from fastapi import HTTPException

from bank_ledger import exclude_mirrored
from deps import db, get_payable_party_types
from expense_report_sources import expense_sources
from financial_report_common import complete, period_bounds, reader, report, scoped
from liability_reports import balance_report
from payment_mirrors import ADVANCE_MODULES, SALARY_MODULES
from supplier_settlement import money
from rejected_rule import counting_for

COST = {"supplier_bills": "bill_cost", "salary": "salary_cost", "interest": "interest_cost"}
COST_COLUMNS = ("bill_cost", "salary_cost", "interest_cost", "other_cost")
OUT = ("trade_paid", "salary_paid", "staff_advance_paid", "loan_repaid", "tax_remitted",
       "site_expenses_paid", "fd_invested", "bg_charges_paid", "other_paid")
IN = ("client_received", "other_income_received", "p2_collected", "loan_drawn", "fd_returned")
PAYABLE = {"supplier_current": "trade_payable", "supplier_retention": "trade_payable",
           "supplier_withholding": "tax_withheld_payable", "salary_tds_payable": "tax_withheld_payable", "salary_payable": "salary_payable",
           "loan_principal": "loan_payable", "loan_interest_due": "loan_payable",
           "loan_interest_accrued_not_due": "loan_payable", "p2_excess_refundable": "p2_refundable"}
RECEIVABLE = {"earned_receipt_recoverables": "client_receivable", "staff_advance": "staff_advance_receivable",
              "salary_overpayment": "staff_advance_receivable", "supplier_unapplied_advance": "supplier_advance_receivable",
              "prepaid_loan_interest": "prepaid_interest", "p2_net_receivable": "p2_receivable"}
UNALLOCATED = "Unallocated (company level)"
LIMIT = 10000


def payment_family(payment, payable):
    module = payment.get("source_module")
    if module in SALARY_MODULES:
        return "salary_paid"
    if module in ADVANCE_MODULES:
        return "staff_advance_paid"
    if module == "loan":
        return "loan_repaid"
    return "trade_paid" if payment.get("party_type") in payable else "other_paid"


async def money_sources(user, site_ids, start, end, salary_cash):
    scope = reader(user, site_ids)
    window = {"$lte": end, **({"$gte": start} if start else {})}

    async def fetch(collection, date_field, query=None, stages=()):
        match = counting_for(collection, {"is_deleted": {"$ne": True}, **({date_field: window} if date_field else {}), **(query or {})})
        pipeline = [*scope[collection].prefix(), {"$match": match}, *stages, {"$project": {"_id": 0}}, {"$limit": LIMIT + 1}]
        rows = await db[collection].aggregate(pipeline, maxTimeMS=30000).to_list(LIMIT + 1)
        if len(rows) > LIMIT:
            raise HTTPException(409, "Site money sources exceed the complete review batch; narrow the site/date filters")
        return rows

    wallet_day = {"$ifNull": ["$entry_date", "$expense_date"]}
    (payments, expenses, loan_cash, remittances, salary_tds, fds, bg_charges, wallet, receipts, income,
     p2, drawdowns, fd_cash, loans, fd_master, bgs, deals, payable) = await asyncio.gather(
        fetch("payments", "payment_date"),
        fetch("expenses", "expense_date", {"expense_type": {"$ne": "salary"}, "salary_payment_id": {"$exists": False}},
              exclude_mirrored("source_expense_id")),
        fetch("loan_payments_v2", "date", None, exclude_mirrored("source_loan_payment_id")),
        fetch("bill_withholding_remittances", "remittance_date"),
        fetch("salary_tds_deposits", "deposit_date"),
        fetch("fd_master", "start_date", {"funding_basis": {"$nin": ["record_only", "opening_balance"]}}),
        fetch("bg_charges", "charge_date"),
        fetch("roznamcha_expenses", None, {"$expr": {"$and": [{"$lte": [wallet_day, end]},
                                                              {"$gte": [wallet_day, start or "0001-01-01"]}]}}),
        fetch("govt_receipts", "receipt_date"),
        fetch("other_income", "income_date", {"auto_source": {"$ne": "fd_interest"}}),
        fetch("p2_receipts", "receipt_date"),
        fetch("loan_disbursements_v2", "date"),
        fetch("fd_cash_movements", "movement_date"),
        fetch("loans_v2", None), fetch("fd_master", None), fetch("bg_master", None), fetch("p2_deals", None),
        get_payable_party_types(user["company_id"]))
    loan_site = {row["id"]: row.get("site_id") for row in loans}
    fd_site = {row["id"]: row.get("site_id") for row in fd_master}
    bg_site = {row["id"]: row.get("site_id") for row in bgs}
    deal_site = {row["id"]: row.get("office_site_id") or row.get("site_id") for row in deals}
    rows = []

    def add(direction, family, doc, day, amount, source_type, source_id, site_id, cash=False, ref=None):
        if amount:
            rows.append({"direction": direction, "family": family, "date": day, "site_id": site_id,
                         "mode": "cash" if cash else "bank", "amount": money(amount), "source_type": source_type,
                         "source_id": source_id, "ref": ref or doc.get("payment_no") or doc.get("receipt_no") or doc.get("reference") or "",
                         "party_id": doc.get("party_id") or doc.get("staff_party_id") or doc.get("lender_party_id")})

    for p in payments:
        if p.get("source_salary_payment_id"):
            continue  # payroll cash comes from its salary payout, split by the slip's original sites
        add("out", payment_family(p, payable), p, p["payment_date"], p.get("amount"), "payment", p["id"], p.get("site_id"), p.get("is_cash"))
    salary_mode = {p["source_salary_payment_id"]: p for p in payments if p.get("source_salary_payment_id")}
    for s in salary_cash:
        mirror = salary_mode.get(s["id"], {})
        add("out", "salary_paid", mirror, s["date"], s["amount"], "payment" if mirror else "salary_slip",
            mirror.get("id") or s["id"], s["site_id"], mirror.get("is_cash"), mirror.get("payment_no"))
    for e in expenses:
        add("out", "site_expenses_paid", e, e["expense_date"], e.get("amount"), "expense", e["id"], e.get("site_id"), e.get("is_cash"), e.get("expense_no"))
    for lp in loan_cash:
        add("out", "loan_repaid", lp, lp["date"], lp.get("amount_total"), "loan", lp.get("loan_id"), loan_site.get(lp.get("loan_id")))
    for t in remittances:
        add("out", "tax_remitted", t, t["remittance_date"], t.get("amount"), "bill", t.get("bill_id"), t.get("site_id"))
    for t in salary_tds:  # one line per staff slip, at the slip's site; a cancelled deposit comes back as its own minus
        for x in t.get("lines") or []:
            add("out", "tax_remitted", t, t["deposit_date"], x.get("amount"), "salary_tds", t["id"], x.get("site_id"), ref=t.get("reference"))
    for f in fds:
        add("out", "fd_invested", f, f["start_date"], f.get("principal_amount"), "fd", f["id"], f.get("site_id"), ref=f.get("fd_number"))
    for b in bg_charges:
        add("out", "bg_charges_paid", b, b["charge_date"], b.get("total_amount"), "bg", b.get("bg_id"), b.get("site_id") or bg_site.get(b.get("bg_id")))
    for w in wallet:
        add("out", "site_expenses_paid", w, w.get("entry_date") or w.get("expense_date"), w.get("amount"), "wallet", w.get("wallet_id"), w.get("site_id"), True, w.get("category"))
    for r in receipts:
        add("in", "client_received", r, r["receipt_date"], r.get("net_amount"), "receipt", r["id"], r.get("site_id"), not r.get("bank_account_id"))
    for o in income:
        amount = o.get("total_amount", (o.get("bank_amount") or 0) + (o.get("cash_amount") or 0))
        add("in", "other_income_received", o, o["income_date"], amount, "other_income", o["id"], o.get("site_id"), not o.get("bank_amount"))
    for r in p2:
        add("in", "p2_collected", r, r["receipt_date"], r.get("amount_received"), "p2_deal", r.get("p2_deal_id"),
            deal_site.get(r.get("p2_deal_id")) or r.get("site_id"), r.get("mode") == "cash")
    for d in drawdowns:
        add("in", "loan_drawn", d, d["date"], d.get("amount"), "loan", d.get("loan_id"), loan_site.get(d.get("loan_id")) or d.get("site_id"),
            cash=bool(d.get("is_cash")))
    for m in fd_cash:
        add("in", "fd_returned", m, m["movement_date"], m.get("amount"), "fd", m.get("fd_id"), m.get("site_id") or fd_site.get(m.get("fd_id")))
    return rows


async def site_money_report(user, site_ids=None, date_from=None, date_to=None):
    end, _ = period_bounds(date_from, date_to)
    scope = scoped(user, site_ids)
    site_query = {"company_id": user["company_id"], **({"id": scope["site_id"]} if "site_id" in scope else {})}
    costs, positions, site_docs = await asyncio.gather(
        expense_sources(user, date_from, end, site_ids), balance_report(user, date_from, end, site_ids),
        complete("sites", site_query))
    money_rows = await money_sources(user, site_ids, date_from, end, costs["salary_cash"])
    names = {s["id"]: s["name"] for s in site_docs}
    columns = (*COST_COLUMNS, "total_cost", "money_received", "money_paid", "net_money_movement", "total_payables",
               "total_receivables", "deferred_claims", *IN, *OUT, *dict.fromkeys(PAYABLE.values()), *dict.fromkeys(RECEIVABLE.values()))
    sites = defaultdict(lambda: dict.fromkeys(columns, 0.0))

    def key(site_id):
        return site_id if site_id in names else None

    for row in costs["rows"]:
        target = sites[key(row.get("site_id"))]
        target[COST.get(row["family"], "other_cost")] += row["amount"]
        target["total_cost"] += row["amount"]
    for row in money_rows:
        target = sites[key(row["site_id"])]
        target[row["family"]] += row["amount"]
        target["money_received" if row["direction"] == "in" else "money_paid"] += row["amount"]
    sections = positions["sections"]
    for name, families, total in (("payables", PAYABLE, "total_payables"), ("receivables", RECEIVABLE, "total_receivables"),
                                  ("deferred_claims", {}, "deferred_claims")):
        for row in sections.get(name, []):
            if row["amount"] is None:
                continue
            target = sites[key(row.get("site_id"))]
            if families:
                target[families.get(row["family"], total)] += row["amount"]
            target[total] += row["amount"]
    table = []
    for site_id, values in sites.items():
        values["net_money_movement"] = values["money_received"] - values["money_paid"]
        rounded = {k: money(v) for k, v in values.items()}
        if any(rounded.values()):
            table.append({"site": names.get(site_id, UNALLOCATED), "site_id": site_id, **rounded})
    table.sort(key=lambda r: (r["site_id"] is None, r["site"]))
    for row in money_rows:
        row["site"] = names.get(key(row["site_id"]), UNALLOCATED)
    total = {col: money(sum(r[col] for r in table)) for col in columns}
    bank = [r for r in money_rows if r["mode"] == "bank"]
    summary = {"site_count": sum(1 for r in table if r["site_id"]), "total_cost": total["total_cost"],
               **{col: total[col] for col in COST_COLUMNS},
               "money_received": total["money_received"], "money_paid": total["money_paid"],
               "net_money_movement": total["net_money_movement"],
               "bank_received": money(sum(r["amount"] for r in bank if r["direction"] == "in")),
               "bank_paid": money(sum(r["amount"] for r in bank if r["direction"] == "out")),
               "total_payables": total["total_payables"], "total_receivables": total["total_receivables"],
               "deferred_claims": total["deferred_claims"],
               "missing_history_count": len(costs["missing"]) + len(sections.get("missing_history", []))}
    result = report("Site Money Snapshot", date_from, end, summary,
        basis="Per site, side by side and never added together: recognised cost in the period (same sources as Site-wise Comparison), "
              "money received and paid at the site in the period (site movements, not a bank balance; salary payouts follow the slip's "
              "original site split; loan principal and FD funds are financing, not cost) and balances payable/receivable at the end date.",
        sites=table, money_sources=sorted(money_rows, key=lambda r: (r["date"] or "", r["direction"], r["source_id"] or "")),
        cost_sources=costs["rows"], payables=sections.get("payables", []), receivables=sections.get("receivables", []),
        deferred_claims=sections.get("deferred_claims", []),
        missing_history=[*costs["missing"], *sections.get("missing_history", [])])
    # Stable compatibility names; payables and receivables stay separate, never netted.
    result["tiles"] = {"received": summary["money_received"], "paid": summary["money_paid"], "net": summary["net_money_movement"],
                       "payables": summary["total_payables"], "receivables": summary["total_receivables"]}
    return result
