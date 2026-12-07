"""Read-only accrued interest buckets; no fabricated cash/expense transactions."""
import asyncio
from calendar import monthrange
from datetime import date, timedelta

from fastapi import HTTPException

from financial_report_common import complete, scoped
from loan_positions import calculate_position, sources_for_loans
from supplier_settlement import money


async def interest_rows(user, start, end, sites=None, daily=False):
    loans = await complete("loans_v2", {**scoped(user, sites), "start_date": {"$lte": end}}, 1000)
    sources = await sources_for_loans(loans)
    rows, missing = [], []
    for loan in loans:
        if loan.get("interest_contract_version") != 2 or (str(loan.get("status", "")).upper() == "CLOSED" and not loan.get("closed_date")):
            missing.append({"source_id": loan["id"], "source_type": "loan", "status": "Dated interest contract/closure history unavailable"})
            continue
        first = date.fromisoformat(max(start or loan["start_date"], loan["start_date"]))
        last = date.fromisoformat(min(end, loan.get("closed_date") or end))
        if first > last:
            continue
        if daily and (last - first).days > 3660:
            raise HTTPException(409, "Narrow daily interest reporting to at most ten years")
        previous = calculate_position(loan, sources[loan["id"]], first - timedelta(days=1))["stats"]["interest_accrued_total"]
        cursor = first
        while cursor <= last:
            stop = cursor if daily else min(last, date(cursor.year, cursor.month, monthrange(cursor.year, cursor.month)[1]))
            current = calculate_position(loan, sources[loan["id"]], stop)["stats"]["interest_accrued_total"]
            amount = money(current - previous)
            if amount:
                rows.append({"source_id": loan["id"], "source_type": "loan", "date": stop.isoformat(),
                    "period_from": cursor.isoformat(), "site_id": loan.get("site_id"), "party_id": loan.get("lender_party_id"),
                    "ref": loan.get("loan_no") or loan.get("loan_name"), "amount": amount,
                    "family": "interest", "category": "Accrued loan interest", "checked_status": loan.get("checked_status", "unchecked"),
                    "basis": "Change in earned interest; opening/prior interest and cash excluded"})
            previous, cursor = current, stop + timedelta(days=1)
            if len(rows) > 10000:
                raise HTTPException(409, "Narrow interest report filters; no partial total returned")
    return rows, missing

def interest_paid_rule():
    """Owner 2026-12-07 (Kharcha Pocket 5): lender kharcha is only the interest actually paid; flag OFF = accrued interest."""
    from feature_flags import flag_enabled
    return flag_enabled("KHARCHA_INTEREST_PAID_V27")


PAID_LABEL = {"payment_reversal": "Byaaj wapas (payment reversed)", "interest_refund": "Byaaj lender ne lautaya"}


async def interest_paid_rows(user, start, end, sites=None):
    """Interest part of each counted loan payment in the period (reversal / lender refund minus), at the loan's site."""
    from rejected_rule import counting, counting_for
    loans = {l["id"]: l for l in await complete("loans_v2", counting(scoped(user, sites)), 1000)}
    if not loans:
        return []
    date_query = {**({"$gte": start} if start else {}), "$lte": end}
    pays, rejected = await asyncio.gather(
        complete("loan_payments_v2", counting_for("loan_payments_v2", {"company_id": user["company_id"], "loan_id": {"$in": list(loans)}, "date": date_query})),
        complete("loan_payments_v2", {"company_id": user["company_id"], "loan_id": {"$in": list(loans)}, "checked_status": "rejected"}, 10000, {"_id": 0, "id": 1}))
    rejected = {r["id"] for r in rejected}
    rows = []
    for p in pays:
        amount, loan = money(p.get("allocation_interest") or 0), loans[p["loan_id"]]
        if amount and p.get("reverses_payment_id") not in rejected:   # a reversal of a final-Rejected payment has nothing left to reverse
            rows.append({"source_id": p["id"], "source_type": "loan_payment", "date": p["date"], "site_id": loan.get("site_id"),
                         "party_id": loan.get("lender_party_id"), "ref": loan.get("loan_no") or loan.get("loan_name"), "amount": amount,
                         "family": "interest", "category": PAID_LABEL.get(p.get("event_type"), "Byaaj diya"),
                         "checked_status": p.get("checked_status") or "unchecked", "loan_id": loan["id"],
                         "basis": f"Loan payment ka byaaj hissa (mool {money(p.get('allocation_principal') or 0):.2f} kharcha nahi)"})
    return rows


async def interest_kharcha_rows(user, start, end, sites=None, daily=False):
    """Interest that is kharcha: paid (Pocket 5) or, flag off, accrued. Returns (rows, missing)."""
    if interest_paid_rule():
        return await interest_paid_rows(user, start, end, sites), []
    return await interest_rows(user, start, end, sites, daily)
