"""Bounded historical aggregates for date-filtered party ledger openings."""
import asyncio
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException

from feature_flags import flag_enabled
from rejected_rule import counting_for


def validate_period(from_date, to_date):
    try:
        for value in (from_date, to_date):
            if value and date.fromisoformat(value).isoformat() != value:
                raise ValueError("format")
        if from_date and to_date and from_date > to_date:
            raise ValueError("reversed")
    except ValueError:
        raise HTTPException(400, "Invalid ledger date range") from None


async def period_opening(db, party, company_id, scope, from_date):
    opening = Decimal(str(party.get("opening_balance") or 0))
    if party.get("opening_balance_type") == "dr":
        opening = -opening
    if not from_date:
        return float(opening)

    async def total(collection, party_field, date_field, amount):
        rows = await db[collection].aggregate([
            {"$match": counting_for(collection, {"company_id": company_id, party_field: party["id"],
                        **scope, date_field: {"$lt": from_date}})},
            {"$group": {"_id": None, "amount": {"$sum": amount}}},
            {"$project": {"_id": 0, "amount": 1}},
        ], maxTimeMS=10000).to_list(1)
        return Decimal(str(rows[0]["amount"] if rows else 0))

    amounts = [
        total("bills", "party_id", "bill_date",
              {"$subtract": [{"$ifNull": ["$grand_total", "$total_amount"]}, {"$ifNull": ["$withholding_amount", 0]}]}),
        total("payments", "party_id", "payment_date", "$amount"),
    ]
    # Mirror the existing in-period source rules; don't fetch historical rows
    # into Python or invent another staff-advance movement already in payments.
    if (party.get("party_type") == "staff"
            and flag_enabled("PARTY_STAFF_ADVANCE_SALARY_MODULE_V2")):
        amounts.append(total("salary_payments", "staff_party_id", "salary_date",
                             {"$ifNull": ["$net_salary", "$amount"]}))
    if (party.get("party_type") == "lender"
            and flag_enabled("PARTY_LENDER_INTEREST_CANONICAL_V2")):
        amounts.append(total("loans_v2", "lender_party_id", "loan_date",
                             "$principal_amount"))
    debit, *credits = await asyncio.gather(*amounts)
    balance = opening + debit - sum(credits, Decimal(0))
    return float(balance.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))