"""Resolve a native active trade payment code without creating/changing masters."""
from fastapi import HTTPException
from deps import db


async def trade_payment_type(company_id, party_type):
    types = await db.payment_types.find(
        {"company_id": company_id, "is_active": True},
        {"_id": 0, "code": 1, "party_type": 1, "applicable_party_types": 1}).to_list(None)
    active = {row["code"]: row for row in types}
    specific = {"labour_contractor": ["labour_payment", "labour"],
                "labour": ["labour_payment", "labour"],
                "subcontractor": ["subcontractor_payment", "subcontractor"]}.get(party_type, [])
    for code in specific:
        if code in active:
            return code
    mapped = [row["code"] for row in types if row.get("party_type") == party_type
              or party_type in (row.get("applicable_party_types") or [])]
    if len(mapped) == 1:
        return mapped[0]
    for code in ("supplier", "supplier_payment"):
        if code in active:
            return code
    raise HTTPException(409, "No unambiguous active trade payment type; use the Payments screen or configure its master")