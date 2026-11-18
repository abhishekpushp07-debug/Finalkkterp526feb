"""Monthly lender interest statements: per loan and all loans of a month, built on the same value-dated loan engine as the
Loans page and lender ledger. Every statement proves itself: opening + money in − repaid + interest − interest paid = closing."""
import hashlib
import json
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from deps import db
from loan_calculations import day_fraction, rounded
from loan_positions import calculate_position, principal_events, sources_for_loans
from supplier_settlement import money

IST = ZoneInfo("Asia/Kolkata")


def month_bounds(month):
    try:
        y, m = (int(p) for p in month.split("-"))
        start = date(y, m, 1)
    except (ValueError, TypeError):
        raise HTTPException(400, "Month must look like 2026-11") from None
    return start, date(y, m, monthrange(y, m)[1])


def month_label(month):
    return month_bounds(month)[0].strftime("%B %Y")


def previous_month(today=None):
    first = (today or datetime.now(IST).date()).replace(day=1)
    return (first - timedelta(days=1)).strftime("%Y-%m")


def inside(day, start, end):
    return start.isoformat() <= (day or "") <= end.isoformat()


def segments(loan, src, start, end):
    """Day-wise interest working: each stretch where principal and rate stay the same."""
    changes, rates = {}, {}
    for row in principal_events(loan, src):
        d = date.fromisoformat(row["date"])
        changes[d] = changes.get(d, Decimal(0)) + Decimal(str(row["amount"]))
    for row in src["payments"]:
        if row.get("allocation_principal"):
            d = date.fromisoformat(row["date"])
            changes[d] = changes.get(d, Decimal(0)) - Decimal(str(row["allocation_principal"]))
    for row in src["rates"]:
        rates[date.fromisoformat(row["effective_date"])] = Decimal(str(row["interest_rate"]))
    loan_start = date.fromisoformat(loan["start_date"])
    close = date.fromisoformat(loan["closed_date"]) if loan.get("closed_date") else None
    first, last = max(start, loan_start), min(end, close) if close else end
    if last < first:
        return []
    balance, rate = Decimal(0), Decimal(str(loan["interest_rate"]))
    for d in sorted(set(changes) | set(rates)):
        if d > first:
            break
        balance += changes.get(d, 0)
        rate = rates.get(d, rate)
    cuts = sorted({first, last + timedelta(days=1), *[d for d in set(changes) | set(rates) if first < d <= last]})
    out = []
    for left, right in zip(cuts, cuts[1:]):
        if left != first:
            balance += changes.get(left, 0)
            rate = rates.get(left, rate)
        raw = balance * rate / 100 * day_fraction(left, right, loan["day_count_convention"])
        out.append({"from": left.isoformat(), "to": (right - timedelta(days=1)).isoformat(), "days": (right - left).days,
                    "principal": float(rounded(balance)), "rate": float(rate), "interest": float(rounded(raw)), "_raw": raw})
    return out


def movements(loan, src, start, end):
    rows = []
    for d in src["draws"]:
        if inside(d["date"], start, end):
            back = money(d["amount"]) < 0
            rows.append({"date": d["date"], "entry": "Drawdown reversed" if back else "Money received from lender", "principal": money(d["amount"]),
                         "interest": 0, "amount": money(d["amount"])})
    for e in loan.get("opening_events", []) if loan.get("principal_basis") == "opening_balance" else []:
        if inside(e["effective_date"], start, end):
            rows.append({"date": e["effective_date"], "entry": "Opening principal carried forward", "principal": money(e["amount"]), "interest": 0,
                         "amount": money(e["amount"])})
    for e in loan.get("interest_openings", []):
        if inside(e["effective_date"], start, end):
            due = e["kind"] == "loan_interest_due"
            rows.append({"date": e["effective_date"], "entry": "Earlier unpaid interest carried forward" if due else "Prepaid interest credit carried forward",
                         "principal": 0, "interest": money(e["amount"] if due else -e["amount"]), "amount": money(e["amount"] if due else -e["amount"])})
    for p in src["payments"]:
        if inside(p["date"], start, end):
            label = {"payment_reversal": "Repayment reversed", "interest_refund": "Prepaid interest refunded by lender"}.get(p.get("event_type"), "Repayment")
            rows.append({"date": p["date"], "entry": label, "principal": -money(p.get("allocation_principal", 0)),
                         "interest": -money(p.get("allocation_interest", 0)), "amount": -money(p.get("amount_total", 0))})
    for r in src["rates"]:
        if inside(r["effective_date"], start, end):
            rows.append({"date": r["effective_date"], "entry": f"Interest rate changed to {r['interest_rate']}% a year", "principal": 0, "interest": 0,
                         "amount": 0, "info": True})
    for o in src["overrides"]:
        if inside(o["effective_date"], start, end):
            rows.append({"date": o["effective_date"], "entry": "Interest for a period set by hand (dated adjustment)", "principal": 0, "interest": 0,
                         "amount": 0, "info": True})
    return sorted(rows, key=lambda r: (r["date"], r["entry"]))


def balances(stats):
    p, i, c = stats["principal_outstanding"], stats["interest_accrued_unpaid"], stats["prepaid_interest"]
    return {"principal": money(p), "interest_unpaid": money(i), "prepaid_interest": money(c), "owed": money(p + i - c)}


def loan_statement(loan, src, start, end, sites):
    base = {"loan_id": loan["id"], "loan_no": loan.get("loan_no", ""), "loan_name": loan.get("loan_name", ""), "lender": loan.get("lender_name", ""),
            "site": sites.get(loan.get("site_id"), ""), "start_date": loan["start_date"], "closed_date": loan.get("closed_date"),
            "day_count": loan.get("day_count_convention"), "frequency": (loan.get("interest_frequency") or "").replace("_", " ").title(),
            "approved_principal": money(loan.get("principal_amount", 0))}
    if loan.get("interest_contract_version") != 2:
        return {**base, "verified": False, "reason": "Older loan without dated interest history — interest is not certified here"}
    try:
        opening = calculate_position(loan, src, start - timedelta(days=1))
        closing = calculate_position(loan, src, end)
    except HTTPException as error:
        return {**base, "verified": False, "reason": str(error.detail)}
    o, c = balances(opening["stats"]), balances(closing["stats"])
    moves = movements(loan, src, start, end)
    work = segments(loan, src, start, end)
    accrued = money(closing["stats"]["interest_accrued_total"] - opening["stats"]["interest_accrued_total"])
    adjust = money(accrued - sum(s["interest"] for s in work))
    drawn = money(sum(m["principal"] for m in moves if m["principal"] > 0))
    repaid = money(-sum(m["principal"] for m in moves if m["principal"] < 0))
    carried = money(sum(m["interest"] for m in moves if m["entry"].endswith("carried forward")))
    paid = money(-sum(m["interest"] for m in moves if m["entry"].startswith(("Repayment", "Prepaid interest refunded"))))
    principal_check = money(o["principal"] + drawn - repaid - c["principal"])
    owed_check = money(o["owed"] + drawn - repaid + accrued + carried - paid - c["owed"])
    rate = loan["interest_rate"]
    for r in src["rates"]:
        if r["effective_date"] <= end.isoformat():
            rate = r["interest_rate"]
    for s in work:
        s.pop("_raw", None)
    return {**base, "verified": True, "rate": rate, "opening": o, "closing": c, "movements": moves, "interest_working": work,
            "interest_rounding": adjust, "interest_for_month": accrued, "interest_carried_forward": carried, "interest_paid": paid,
            "principal_drawn": drawn, "principal_repaid": repaid, "cash_paid": money(repaid + paid),
            "interest_due_unpaid": money(closing["stats"]["interest_due_unpaid"]), "next_due_date": closing["stats"].get("next_due_date"),
            "checks": {"principal": principal_check, "owed": owed_check, "passed": not principal_check and not owed_check}}


async def month_statements(company_id, month, scope=None):
    start, end = month_bounds(month)
    query = {"company_id": company_id, "start_date": {"$lte": end.isoformat()}, **(scope or {})}
    loans = [l for l in await db.loans_v2.find(query, {"_id": 0}).sort([("start_date", 1), ("loan_no", 1)]).to_list(1000)
             if not l.get("closed_date") or l["closed_date"] >= start.isoformat()]
    sources = await sources_for_loans(loans)
    site_ids = list({l.get("site_id") for l in loans if l.get("site_id")})
    sites = {s["id"]: s["name"] for s in await db.sites.find({"company_id": company_id, "id": {"$in": site_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)}
    company = await db.companies.find_one({"id": company_id}, {"_id": 0, "name": 1, "code": 1}) or {}
    rows = [loan_statement(l, sources[l["id"]], start, end, sites) for l in loans]
    ok = [r for r in rows if r["verified"]]
    total = lambda f: money(sum(f(r) for r in ok))  # noqa: E731
    totals = {"loans": len(rows), "verified": len(ok), "opening_owed": total(lambda r: r["opening"]["owed"]),
              "principal_drawn": total(lambda r: r["principal_drawn"]), "principal_repaid": total(lambda r: r["principal_repaid"]),
              "interest_for_month": total(lambda r: r["interest_for_month"]), "interest_paid": total(lambda r: r["interest_paid"]),
              "closing_owed": total(lambda r: r["closing"]["owed"]), "closing_principal": total(lambda r: r["closing"]["principal"]),
              "all_checks_passed": all(r["checks"]["passed"] for r in ok)}
    today = datetime.now(IST).date()
    data = {"company": company, "month": month, "label": month_label(month), "period": {"from": start.isoformat(), "to": end.isoformat()},
            "in_progress": end >= today, "loans": rows, "totals": totals}
    data["hash"] = hashlib.sha256(json.dumps({k: data[k] for k in ("month", "loans", "totals")}, sort_keys=True, default=str).encode()).hexdigest()
    return data


def generated_stamp():
    return datetime.now(timezone.utc).isoformat()
