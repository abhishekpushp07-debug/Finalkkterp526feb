"""FD/BG reports: original route/action identities, native dated source positions."""
from typing import Optional
from fastapi import APIRouter, Depends
from deps import get_current_user
from instrument_reports import instrument_report

router = APIRouter(prefix="/api/fd-bg-reports", tags=["FD BG Reports"])


@router.get("/fd-summary")
async def fd_summary(site_ids: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None, amount_min: Optional[float] = None, amount_max: Optional[float] = None, keyword: Optional[str] = None, user=Depends(get_current_user)):
    return await instrument_report(user, "fd_summary", date_from, date_to, site_ids, minimum=amount_min, maximum=amount_max, keyword=keyword)


@router.get("/fd-maturity")
async def fd_maturity(site_ids: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None, amount_min: Optional[float] = None, amount_max: Optional[float] = None, keyword: Optional[str] = None, user=Depends(get_current_user)):
    return await instrument_report(user, "maturity", date_from, date_to, site_ids, minimum=amount_min, maximum=amount_max, keyword=keyword)


@router.get("/fd-ledger")
async def fd_ledger(site_ids: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None, amount_min: Optional[float] = None, amount_max: Optional[float] = None, keyword: Optional[str] = None, user=Depends(get_current_user)):
    payload = await instrument_report(user, "interest", date_from, date_to, site_ids, minimum=amount_min, maximum=amount_max, keyword=keyword)
    summary = payload["sections"]["summary"]
    payload["tiles"] = {alias: summary[key] for alias, key in {
        "created_amount": "verified_period_funding", "closed_amount": "verified_period_cash_received", "opening_principal": "verified_opening_funded_principal",
        "net_blocked": "verified_funded_principal_remaining", "principal_released": "verified_period_principal_released",
        "opening_introduced": "verified_period_opening_introduced",
        "interest_received": "verified_period_interest_received", "principal_loss": "verified_period_principal_loss"}.items()}
    return payload


@router.get("/bg-summary")
async def bg_summary(site_ids: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None, amount_min: Optional[float] = None, amount_max: Optional[float] = None, keyword: Optional[str] = None, purpose_ids: Optional[str] = None, user=Depends(get_current_user)):
    return await instrument_report(user, "bg_summary", date_from, date_to, site_ids, minimum=amount_min, maximum=amount_max, keyword=keyword, purposes=purpose_ids)


@router.get("/bg-charges")
async def bg_charges_register(site_ids: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None, amount_min: Optional[float] = None, amount_max: Optional[float] = None, keyword: Optional[str] = None, purpose_ids: Optional[str] = None, user=Depends(get_current_user)):
    return await instrument_report(user, "bg_charges", date_from, date_to, site_ids, minimum=amount_min, maximum=amount_max, keyword=keyword, purposes=purpose_ids)


@router.get("/fd-bg-linked")
async def fd_bg_linked(site_ids: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None, amount_min: Optional[float] = None, amount_max: Optional[float] = None, keyword: Optional[str] = None, purpose_ids: Optional[str] = None, user=Depends(get_current_user)):
    return await instrument_report(user, "links", date_from, date_to, site_ids, minimum=amount_min, maximum=amount_max, keyword=keyword, purposes=purpose_ids)


@router.get("/catalog")
async def fd_bg_catalog(user=Depends(get_current_user)):
    return {"total_reports": 6, "section_name": "FD & BG", "reports": [
        {"id": 1, "name": "FD Summary", "endpoint": "/fd-summary", "description": "Funded principal and dated collateral"},
        {"id": 2, "name": "FD Maturity Calendar", "endpoint": "/fd-maturity", "description": "Maturity at selected cutoff"},
        {"id": 3, "name": "FD Ledger (In/Out)", "endpoint": "/fd-ledger", "description": "Principal, actual cash, interest and loss"},
        {"id": 4, "name": "BG Summary", "endpoint": "/bg-summary", "description": "Dated guarantee exposure"},
        {"id": 5, "name": "BG Charges Register", "endpoint": "/bg-charges", "description": "Commission, GST and other charges once"},
        {"id": 6, "name": "FD Linked to BG", "endpoint": "/fd-bg-linked", "description": "Unique funded collateral and source coverage"}]}