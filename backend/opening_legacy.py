"""Read-only existing master openings. Never migrate missing dates or duplicate sources."""
from fastapi import HTTPException
from deps import db
from transaction_queries import site_scope
from opening_sources import allowed
from opening_contracts import KINDS


async def existing_openings(user):
    rows = []
    for kind in ("bank", "wallet", "party", "loan"):
        if not allowed(user, kind):
            continue
        scope = site_scope(user)
        if kind == "bank" and scope:
            continue
        query = {"company_id": user["company_id"], "source_opening_balance_id": {"$exists": False}}
        query.update({"principal_basis": "opening_balance"} if kind == "loan" else {"opening_balance": {"$ne": 0, "$exists": True}})
        if scope:
            query["assigned_site_id" if kind == "party" else "site_id"] = scope["site_id"]
        sources = await db[KINDS[kind]["collection"]].find(query, {"_id": 0}).limit(1001).to_list(1001)
        if len(sources) > 1000:
            raise HTTPException(409, "Existing openings exceed review bound; narrow the assigned scope")
        for source in sources:
            when = (source.get("start_date") if kind == "loan" else source.get("opening_date") or source.get("opening_balance_date"))
            rows.append({"id": source["id"], "kind": kind,
                "entity_name": source.get("name") or source.get("loan_name") or source.get("bank_name") or source["id"],
                "amount": source.get("principal_amount", 0) if kind == "loan" else source["opening_balance"],
                "direction": source.get("opening_balance_type", ""), "effective_date": when,
                "history_status": "dated_source_opening" if when else "opening_date_missing"})
    return rows