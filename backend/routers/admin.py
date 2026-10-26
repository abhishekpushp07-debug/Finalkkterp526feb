"""Retired global reset endpoints: deny all destructive actions.

Company admins previously could erase other tenants. Preserve the route names
to give existing clients a safe explicit failure, without retaining the delete
implementation or accepting a typed phrase as sufficient authorization.
"""
from fastapi import APIRouter, Depends, HTTPException

from deps import require_ceo

router = APIRouter(prefix="/api", tags=["Admin"])


@router.post("/admin/factory-reset")
@router.get("/admin/factory-reset/preview")
async def factory_reset_disabled(user: dict = Depends(require_ceo)):
    raise HTTPException(
        409, "Global factory reset is disabled. Existing company data is preserved."
    )