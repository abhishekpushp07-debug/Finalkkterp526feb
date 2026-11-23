"""Wallet Access: the owner / Super Admin ticks which wallets a person may use and whose balance they may see."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from deps import get_current_user
from wallet_access import is_boss, overview, save

router = APIRouter(prefix="/api/wallet-access", tags=["Wallet Access"])


class AccessBody(BaseModel):
    wallet_ids: List[str] = Field(default_factory=list, max_length=500)
    balance_wallet_ids: List[str] = Field(default_factory=list, max_length=500)


def boss(user: dict = Depends(get_current_user)):
    if not is_boss(user):
        raise HTTPException(403, "Wallet Access sirf Owner ya Super Admin set kar sakte hain")
    return user


@router.get("")
async def wallet_access_overview(user: dict = Depends(boss)):
    return await overview(user)


@router.put("/{user_id}")
async def set_wallet_access(user_id: str, body: AccessBody, user: dict = Depends(boss)):
    return await save(user, user_id, body.wallet_ids, body.balance_wallet_ids)
