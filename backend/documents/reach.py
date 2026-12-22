"""What a photo check reads of an entry, and the wallet wall: wallet photos only for the people given that wallet."""
from fastapi import HTTPException

from deps import db

WALLET_MODULES = ("roznamcha_entries", "roznamcha_expenses")


def fields_for(cfg):
    fields = {"_id": 0, "id": 1, "checked_status": 1, "attachments": 1, "is_deleted": 1, cfg["date"]: 1, "site_id": 1,
              "wallet_id": 1, "created_by": 1}
    fields.update({cfg[key]: 1 for key in ("site", "party", "name") if cfg[key]})
    if cfg["parent"]:
        fields[cfg["parent"][1]] = 1
    return fields


def checker(user):
    return bool(user.get("is_super_admin") or "workflow.checking.view" in user.get("permission_keys", []))


async def wallet_gate(user, module, entity, need):
    """Wallet transfer / wallet spend photos: the wallet's own people and the entry's maker; a checker may look while checking."""
    from wallet_access import is_boss, may_use
    if module not in WALLET_MODULES or is_boss(user) or not entity.get("wallet_id") or entity.get("created_by") == user["id"]:
        return
    wallet = await db.roznamcha_wallets.find_one({"id": entity["wallet_id"], "company_id": user["company_id"]},
                                                 {"_id": 0, "id": 1, "is_factory_cash": 1})
    if wallet and await may_use(user, wallet):
        return
    if need == "view" and checker(user):
        return
    raise HTTPException(404, "Entry not found")
