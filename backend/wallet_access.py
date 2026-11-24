"""Who may use which wallet and whose balance they may see (owner rule 2026-11-24).

Owner / Super Admin: every wallet, every balance. Everyone else: only the wallets ticked for them, a balance only where
that is ticked too, and never the Factory Cash Wallet (their cash entries still draw from it; they only never see it)."""
from datetime import datetime, timezone

from fastapi import HTTPException

from business_commands.context import request_context
from deps import raw_db, create_audit_log

HIDDEN = ("current_balance", "opening_balance", "low_limit", "low_limit_effective", "low_limit_source")
SHORT = "Rakam chune hue wallet ke balance se zyada hai."
FACTORY_SHORT = "Factory Wallet me paisa bahut kam hai."
NOT_GIVEN = "Yeh wallet aapko diya nahi gaya hai. Owner ya Super Admin se kahiye."


def is_boss(user):
    return bool(user.get("is_owner") or user.get("is_super_admin"))


async def grant(user):
    """{"use": ids, "balance": ids} ticked for this person; read once per request."""
    context = request_context.get()
    cached = (context or {}).get("wallet_grant")
    if cached and cached[0] == user["id"]:
        return cached[1]
    row = await raw_db.wallet_access.find_one({"company_id": user["company_id"], "user_id": user["id"]}, {"_id": 0}) or {}
    use = set(row.get("wallet_ids") or [])
    found = {"use": use, "balance": use & set(row.get("balance_wallet_ids") or [])}
    if context is not None:
        context["wallet_grant"] = (user["id"], found)
    return found


async def scope(user):
    """Extra Mongo filter for any wallet list this person asks for."""
    if is_boss(user):
        return {}
    return {"id": {"$in": sorted((await grant(user))["use"])}, "is_factory_cash": {"$ne": True}}


async def may_use(user, wallet):
    if is_boss(user):
        return True
    return not wallet.get("is_factory_cash") and wallet["id"] in (await grant(user))["use"]


async def sees_balance(user, wallet):
    if is_boss(user):
        return True
    return not wallet.get("is_factory_cash") and wallet["id"] in (await grant(user))["balance"]


async def assert_use(user, wallet):
    if not await may_use(user, wallet):
        raise HTTPException(403, NOT_GIVEN)


def hidden(wallet):
    return {**wallet, **{key: None for key in HIDDEN if key in wallet}, "is_low": False, "balance_hidden": True}


async def shown(user, wallets):
    """The same wallets, with every balance figure blanked where this person may not see it."""
    return [({**w, "balance_hidden": False} if await sees_balance(user, w) else hidden(w)) for w in wallets]


async def balance_or_none(user, wallet, value):
    return value if await sees_balance(user, wallet) else None


async def available_or_stop(user, wallet, amount, when, exclude_id=None):
    """Same cash check as always; a person who may not see the balance is told only that the amount is too much."""
    from wallet_sources import require_available
    try:
        await require_available(user, wallet, amount, when, exclude_id)
    except HTTPException as exc:
        if "Insufficient dated cash" in str(exc.detail) and not await sees_balance(user, wallet):
            raise HTTPException(exc.status_code, SHORT) from None
        raise


async def report_scope(user):
    """None for the owner / Super Admin, else the ticked ids: wallet reports show only these."""
    return None if is_boss(user) else await grant(user)


async def overview(user):
    """Owner's screen: every approved person x every wallet that can be given."""
    from access_control.service import load_access
    cid = user["company_id"]
    wallets = await raw_db.roznamcha_wallets.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1, "wallet_type": 1, "owner_id": 1,
        "owner_name": 1, "active": 1, "is_factory_cash": 1}).sort("name", 1).to_list(500)
    people = await raw_db.users.find({"company_id": cid, "status": "approved", "ca_only": {"$ne": True}}, {"_id": 0, "id": 1, "name": 1, "phone": 1, "is_owner": 1,
        "designation_id": 1, "rbac_version": 1, "company_id": 1}).sort("name", 1).to_list(2000)
    grants = {g["user_id"]: g async for g in raw_db.wallet_access.find({"company_id": cid}, {"_id": 0})}
    staff_phone = {p["id"]: p.get("phone") async for p in raw_db.parties.find(
        {"company_id": cid, "party_type": "staff", "id": {"$in": [w["owner_id"] for w in wallets if w["wallet_type"] == "STAFF"]}},
        {"_id": 0, "id": 1, "phone": 1})}
    givable = [w for w in wallets if not w.get("is_factory_cash")]
    live = {w["id"] for w in givable}
    rows = []
    for person in people:
        boss = bool(person.get("is_owner") or (await load_access(raw_db, person))["is_super_admin"])
        row = grants.get(person["id"]) or {}
        use = [i for i in row.get("wallet_ids") or [] if i in live]
        rows.append({"user_id": person["id"], "name": person.get("name", ""), "phone": person.get("phone", ""), "sees_all": boss,
                     "wallet_ids": use, "balance_wallet_ids": [i for i in row.get("balance_wallet_ids") or [] if i in use],
                     "own_wallet_ids": [w["id"] for w in givable if w["wallet_type"] == "STAFF" and person.get("phone")
                                        and staff_phone.get(w["owner_id"]) == person["phone"]],
                     "updated_at": row.get("updated_at")})
    return {"people": rows, "wallets": givable, "factory_wallet": next(({"id": w["id"], "name": w["name"]} for w in wallets if w.get("is_factory_cash")), None)}


async def save(user, target_id, wallet_ids, balance_ids):
    cid = user["company_id"]
    target = await raw_db.users.find_one({"company_id": cid, "id": target_id, "status": "approved"}, {"_id": 0, "id": 1, "name": 1})
    if not target:
        raise HTTPException(404, "Yeh vyakti is company me nahi mila")
    use = list(dict.fromkeys(wallet_ids))
    found = await raw_db.roznamcha_wallets.find({"company_id": cid, "id": {"$in": use}}, {"_id": 0, "id": 1, "name": 1, "is_factory_cash": 1}).to_list(500)
    if len(found) != len(use):
        raise HTTPException(400, "Ek wallet is company ka nahi hai")
    if any(w.get("is_factory_cash") for w in found):
        raise HTTPException(409, "Factory Cash Wallet sirf Owner aur Super Admin dekhte hain; yeh kisi ko diya nahi ja sakta")
    balance = [i for i in dict.fromkeys(balance_ids) if i in use]
    if len(balance) != len(set(balance_ids)):
        raise HTTPException(400, "Balance sirf usi wallet ka dikh sakta hai jo use ke liye diya gaya ho")
    before = await raw_db.wallet_access.find_one({"company_id": cid, "user_id": target_id}, {"_id": 0}) or {}
    now = datetime.now(timezone.utc).isoformat()
    await raw_db.wallet_access.update_one({"company_id": cid, "user_id": target_id}, {"$set": {
        "id": f"{cid}:{target_id}", "wallet_ids": use, "balance_wallet_ids": balance, "updated_by": user["id"], "updated_at": now}}, upsert=True)
    names = {w["id"]: w["name"] for w in found}
    await create_audit_log(cid, "wallet_access", target_id, "update", user["id"], user.get("name", ""),
                           before_data={"wallet_ids": before.get("wallet_ids") or [], "balance_wallet_ids": before.get("balance_wallet_ids") or []},
                           after_data={"person": target["name"], "wallets": [names[i] for i in use], "balance_of": [names[i] for i in balance]})
    return {"message": f"{target['name']}: {len(use)} wallet diye gaye, {len(balance)} ka balance dikhega",
            "wallet_ids": use, "balance_wallet_ids": balance}
