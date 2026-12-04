"""Cash conservation uses source entries and dated availability, never mutable cached balance."""
from datetime import date

from fastapi import HTTPException

from deps import db
from ledger_periods import validate_period
from material_movements import valid_site
from supplier_settlement import money
from transaction_queries import assert_site_access, site_scope


async def wallet_owner(user, wallet_type, owner_id):
    cid = user["company_id"]
    if wallet_type == "SITE":
        site = await valid_site(user, owner_id)
        return site["name"], site["id"]
    if wallet_type == "STAFF":
        party = await db.parties.find_one({"id": owner_id, "company_id": cid, "party_type": "staff"}, {"_id": 0})
        if not party:
            raise HTTPException(400, "Wallet owner must be a staff party in this company")
        assert_site_access(user, party.get("assigned_site_id"))
        return party["name"], party.get("assigned_site_id")
    office = await db.sites.find_one({"company_id": cid, "is_office": True}, {"_id": 0})
    if not office:
        raise HTTPException(409, "Office site is required for an office cash wallet")
    assert_site_access(user, office["id"])
    return office["name"], office["id"]


async def get_wallet_source(user, wallet_id, *, active=True):
    wallet = await db.roznamcha_wallets.find_one({"id": wallet_id, "company_id": user["company_id"]}, {"_id": 0})
    if not wallet:
        raise HTTPException(404, "Wallet not found")
    from wallet_access import assert_use
    await assert_use(user, wallet)
    if active and not wallet.get("active", True):
        raise HTTPException(409, "Inactive wallet cannot receive new movements")
    if wallet.get("site_id"):
        assert_site_access(user, wallet["site_id"])
    else:
        await wallet_owner(user, wallet["wallet_type"], wallet["owner_id"])
    return wallet


def assert_enabled(wallet):
    """Owner rule: no new entry from or into a disabled wallet; it is enabled first."""
    if wallet and not wallet.get("active", True):
        raise HTTPException(409, f"{wallet['name']} is disabled. Enable it in Wallet Setup before making a new entry in it.")


def validate_cash(amount, entry_date, wallet):
    if amount <= 0 or money(amount) != amount:
        raise HTTPException(400, "Cash amount must be positive and use at most two decimal places")
    validate_period(wallet.get("opening_date"), entry_date)


async def balance_of(wallet, company_id):
    from rejected_cash import live
    totals = await db.roznamcha_entries.aggregate([
        {"$match": live({"wallet_id": wallet["id"], "company_id": company_id})},
        {"$group": {"_id": None, "net": {"$sum": {"$cond": [{"$eq": ["$entry_type", "CREDIT"]}, "$amount", {"$multiply": ["$amount", -1]}]}}}},
        {"$project": {"_id": 0, "net": 1}},
    ], maxTimeMS=10000).to_list(1)
    return money(wallet.get("opening_balance", 0) + (totals[0]["net"] if totals else 0))


async def require_available(user, wallet, amount, entry_date, exclude_id=None):
    validate_cash(amount, entry_date, wallet)
    # Daily prefixes are sufficient for date-only records; new debits follow all
    # existing events on that date. Later committed payments remain solvent too.
    from rejected_cash import live
    match = live({"wallet_id": wallet["id"], "company_id": user["company_id"]})
    if exclude_id:
        match["id"] = {"$ne": exclude_id}
    rows = await db.roznamcha_entries.aggregate([
        {"$match": match},
        {"$group": {"_id": "$entry_date", "net": {"$sum": {"$cond": [{"$eq": ["$entry_type", "CREDIT"]}, "$amount", {"$multiply": ["$amount", -1]}]}}}},
        {"$facet": {
            "prior": [{"$match": {"_id": {"$lte": entry_date}}}, {"$group": {"_id": None, "net": {"$sum": "$net"}}}],
            "future": [{"$match": {"_id": {"$gt": entry_date}}},
                {"$setWindowFields": {"sortBy": {"_id": 1}, "output": {"running": {"$sum": "$net", "window": {"documents": ["unbounded", "current"]}}}}},
                {"$group": {"_id": None, "minimum": {"$min": "$running"}}}],
        }},
    ], maxTimeMS=10000).to_list(1)
    row = rows[0]
    before = money(wallet.get("opening_balance", 0) + (row["prior"][0]["net"] if row["prior"] else 0))
    available = money(before + min(0, row["future"][0]["minimum"] if row["future"] else 0))
    if amount > available:
        raise HTTPException(409, f"Insufficient dated cash after existing commitments. Available: {available:.2f}")


async def visible_wallet_query(user):
    from wallet_access import scope
    query = {"company_id": user["company_id"], **await scope(user)}
    scope = site_scope(user)
    if scope:
        query["$or"] = [{"site_id": scope["site_id"]}, {"wallet_type": "SITE", "owner_id": scope["site_id"]}]
    return query