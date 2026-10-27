"""Read-only accrued interest buckets; no fabricated cash/expense transactions."""
from calendar import monthrange
from datetime import date, timedelta
from fastapi import HTTPException
from financial_report_common import complete, scoped
from loan_positions import sources_for_loans, calculate_position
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