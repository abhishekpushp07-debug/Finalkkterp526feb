"""Edit of a wallet adjustment (owner 2026-12: Edit everywhere; a Rejected entry is fixed by Edit). Its own file: the Wallet / Roznamcha
router is on the freeze list (new endpoints go in a separate file)."""
from fastapi import APIRouter, Depends

from deps import get_current_user
from wallet_entry_rejects import AdjustmentEdit, edit_adjustment as run

router = APIRouter(prefix="/api/roznamcha", tags=["Roznamcha"])


@router.put("/adjustment/{entry_id}")
async def edit_adjustment(entry_id: str, req: AdjustmentEdit, user: dict = Depends(get_current_user)):
    return await run(entry_id, req, user)
