"""Wallet Low Alert: one common limit for all staff wallets + an own limit on any wallet. Blank = no alert."""
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from deps import db, get_current_user, create_audit_log
from supplier_settlement import money

router = APIRouter(prefix="/api/roznamcha", tags=["Wallet Low Alert"])


class LimitBody(BaseModel):
    limit: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)


async def common_limit(cid):
    row = await db.wallet_settings.find_one({"company_id": cid}, {"_id": 0, "low_limit": 1})
    return (row or {}).get("low_limit")


def effective(wallet, common):
    """Own limit wins; the common limit covers staff wallets only (never the Factory Cash Wallet)."""
    own = wallet.get("low_limit")
    if own is not None:
        return own
    return common if wallet.get("wallet_type") == "STAFF" and not wallet.get("is_factory_cash") else None


async def decorate(cid, wallets):
    common = await common_limit(cid)
    for w in wallets:
        limit = effective(w, common)
        w["low_limit_effective"] = limit
        w["low_limit_source"] = None if limit is None else "own" if w.get("low_limit") is not None else "common"
        w["is_low"] = bool(w.get("active", True) and limit is not None and money(w.get("current_balance") or 0) < limit)
    return {"common_low_limit": common, "low_count": sum(w["is_low"] for w in wallets)}


@router.get("/low-limit")
async def get_low_limit(user: dict = Depends(get_current_user)):
    from wallet_sources import visible_wallet_query
    wallets = await db.roznamcha_wallets.find({**await visible_wallet_query(user), "active": True},
        {"_id": 0, "id": 1, "name": 1, "wallet_type": 1, "current_balance": 1, "low_limit": 1, "is_factory_cash": 1, "active": 1}).sort("name", 1).to_list(500)
    info = await decorate(user["company_id"], wallets)
    from wallet_access import shown
    low = [w for w in await shown(user, wallets) if w["is_low"]]   # a hidden balance never raises a low alert for that person
    return {**info, "low_count": len(low), "low_wallets": low}


@router.put("/low-limit")
async def set_common_low_limit(body: LimitBody, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    before = await common_limit(cid)
    limit = money(body.limit) if body.limit is not None else None
    await db.wallet_settings.update_one({"company_id": cid}, {"$set": {"low_limit": limit, "updated_by": user["id"],
        "updated_at": datetime.now(timezone.utc).isoformat()}}, upsert=True)
    await create_audit_log(cid, "wallet_settings", cid, "update", user["id"], user.get("name", ""),
                           before_data={"low_limit": before}, after_data={"low_limit": limit})
    return {"message": "Common limit hata di gayi; ab sirf apni limit wale wallets par alert" if limit is None
            else f"Sab staff wallets ki low limit ₹{limit:,.2f} ho gayi", "common_low_limit": limit}


@router.put("/wallets/{wallet_id}/low-limit")
async def set_wallet_low_limit(wallet_id: str, body: LimitBody, user: dict = Depends(get_current_user)):
    from wallet_sources import get_wallet_source
    cid = user["company_id"]
    wallet = await get_wallet_source(user, wallet_id, active=False)
    if not wallet:
        raise HTTPException(404, "Wallet nahi mila")
    limit = money(body.limit) if body.limit is not None else None
    await db.roznamcha_wallets.update_one({"company_id": cid, "id": wallet_id}, {"$set": {"low_limit": limit,
        "updated_at": datetime.now(timezone.utc).isoformat()}})
    await create_audit_log(cid, "roznamcha_wallet", wallet_id, "update", user["id"], user.get("name", ""),
                           before_data={"low_limit": wallet.get("low_limit")}, after_data={"low_limit": limit})
    return {"message": f"{wallet['name']} ki apni limit hata di gayi" if limit is None else f"{wallet['name']} ki low limit ₹{limit:,.2f} ho gayi",
            "low_limit": limit}
