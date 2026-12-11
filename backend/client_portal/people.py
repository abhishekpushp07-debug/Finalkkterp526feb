"""Client Portal Phase 2 (owner rule 2026-12-03): Individuals come from the client's sites, never from a tag.
A supplier / contractor / staff may work for many client companies; a site belongs to one. So a client sees an Individual only
because it has an entry (bill, payment, challan, opening) or its home on one of the client's sites, and only those entries."""
from fastapi import HTTPException

from access_control.report_reader import report_reader
from deps import raw_db

# Our own money matters, never a client's (Phase 1 plan: loans, bank, TDS / CA stay ours): their Individuals are not shown.
OURS_ONLY = {"lender", "bank", "government"}


async def site_parties(user):
    """Every Individual the canonical site-limited reader finds on the client's sites (the website's own rule)."""
    if not user.get("assigned_site_ids"):
        return []
    return await report_reader(raw_db, user, None).parties.find(
        {"party_type": {"$nin": sorted(OURS_ONLY)}}, {"_id": 0, "id": 1, "name": 1, "party_type": 1, "client_company_id": 1}).to_list(None)


async def allowed_ids(user):
    return {p["id"] for p in await site_parties(user)}


async def client_types(cid):
    codes = await raw_db.party_types.find({"company_id": cid, "is_active": True}, {"_id": 0, "code": 1}).sort("sort_order", 1).to_list(100)
    return [t["code"] for t in codes if t["code"] not in OURS_ONLY]


async def only_types(user, query, spec, reader):
    """The type filters of a party report: empty = every client type the report offers; a type of ours only is refused.
    None = a level below the top with no type chosen (the page then only asks for one: never a company-wide read)."""
    keys, allowed = {f["key"] for f in spec["filters"]}, await client_types(user["company_id"])
    if spec["id"].startswith("dues-advance-book") and "party_types" in keys:   # the book offers only the types in use
        offered = {t["id"] for t in (await reader.get("/api/dues-advance-book/options"))["party_types"]}
        allowed = [t for t in allowed if t in offered]
    if "party_types" in keys:
        chosen = [t for t in str(query.get("party_types") or "").split(",") if t]
        if not chosen:
            query = {**query, "party_types": ",".join(allowed)}
        elif not set(chosen) <= set(allowed):
            raise HTTPException(403, "Yeh type client ke liye nahi")
    if "type" in keys and not query.get("type"):   # every level below the top needs its type (never a company-wide read)
        return None
    if "type" in keys and query["type"] not in allowed:
        raise HTTPException(403, "Yeh type client ke liye nahi")
    return query


async def pick_list(user, client_id):
    """Filter list: our staff appear only when they are the client's (others would all read "Other staff")."""
    return [p for p in await site_parties(user) if p.get("party_type") != "staff" or p.get("client_company_id") == client_id]
