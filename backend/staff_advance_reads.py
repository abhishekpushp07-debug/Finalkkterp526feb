"""Bounded advance browsing, aggregate totals and source-linked movement history."""
import re

from deps import db
from ledger_periods import validate_period
from staff_advance_service import advance_record
from transaction_queries import transaction_page, site_scope


async def list_advances(user, *, staff_party_id=None, status=None, site_id=None, date_from=None, date_to=None,
                        search=None, page=1, limit=50, cursor_date=None, cursor_id=None):
    validate_period(date_from, date_to)
    query = {"company_id": user["company_id"], **site_scope(user, site_id), **{k: v for k, v in (("staff_party_id", staff_party_id), ("status", status)) if v}}
    if date_from or date_to:
        query["advance_date"] = {op: day for op, day in (("$gte", date_from), ("$lte", date_to)) if day}
    if search:
        query["staff_name"] = {"$regex": "^" + re.escape(search.strip()[:80]), "$options": "i"}
    documents, metadata = await transaction_page(db.staff_advances, query, "advance_date", page, limit, cursor_date, cursor_id, True, projection={"settlements": 0})
    result = {"advances": documents, **metadata}
    ids = list({row["staff_party_id"] for row in result["advances"]})
    names = {p["id"]: p["name"] for p in await db.parties.find({"company_id": user["company_id"], "id": {"$in": ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(limit)}
    site_ids = list({row["site_id"] for row in result["advances"] if row.get("site_id")})
    sites = {s["id"]: s["name"] for s in await db.sites.find({"company_id": user["company_id"],
        "id": {"$in": site_ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(len(site_ids) or 1)}
    for row in result["advances"]:
        row["staff_name"] = names.get(row["staff_party_id"], row.get("staff_name", "Unknown"))
        row["site_name"] = sites.get(row.get("site_id")) or row.get("site_name")
        row["remaining_amount"] = round(row["amount"] - row.get("settled_amount", 0), 2)
        row["requires_reconciliation"] = row.get("financial_contract_version") != 2
    from rejected_rule import counting
    totals = await db.staff_advances.aggregate([{"$match": counting(query)}, {"$group": {"_id": None, "amount": {"$sum": "$amount"},
        "settled": {"$sum": {"$ifNull": ["$settled_amount", 0]}}}}, {"$project": {"_id": 0, "amount": 1, "settled": 1}}], maxTimeMS=10000).to_list(1)
    total = totals[0] if totals else {"amount": 0, "settled": 0}
    result["summary"] = {**total, "remaining": round(total["amount"] - total["settled"], 2)}
    return result


async def advance_detail(user, advance_id):
    advance = await advance_record(user, advance_id)
    rows = await db.staff_advance_settlements.find({"company_id": user["company_id"], "advance_id": advance_id}, {"_id": 0}).sort([("settlement_date", -1), ("id", -1)]).limit(51).to_list(51)
    return {"advance": advance, "settlements": rows[:50], "has_more_settlements": len(rows) > 50}


async def checking_view(advance_id: str, user: dict) -> dict:
    from checking_types import HIDDEN, words
    a = (out := await advance_detail(user, advance_id))["advance"]
    pay = await db.payments.find_one({"company_id": a["company_id"], "id": a.get("source_payment_id")}, {"_id": 0, "cash_wallet_id": 1}) if a.get("is_cash") else None   # R-BUG-473: Factory Cash used
    coll, ref, name = ("roznamcha_wallets", a.get("pay_from_wallet_id") or (pay or {}).get("cash_wallet_id"), "name") if a.get("is_cash") else ("bank_accounts", a.get("bank_account_id"), "bank_name")
    src = await db[coll].find_one({"company_id": a["company_id"], "id": ref}, {"_id": 0, name: 1}) if ref else None
    fields = [{"label": words(k), "value": v} for k, v in a.items() if k not in HIDDEN and not k.endswith("_id") and isinstance(v, (str, int, float, bool)) and v not in ("", None)]
    return {**a, "fields": fields + [{"label": "Paid from", "value": (src or {}).get(name) or ("Cash" if a.get("is_cash") else "Bank")}],
            "lines": [{"item_name": f"{s['settlement_type'].replace('_', ' ')} · {s['settlement_date']}{' · Rejected' if s.get('checked_status') == 'rejected' else ''}",
                       "amount": s["amount"]} for s in out["settlements"]]}