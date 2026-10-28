"""Dated cash custody reports; no cached financial totals."""
from fastapi import APIRouter, Depends
from deps import get_current_user
from wallet_report_views import wallet_view

router = APIRouter(prefix="/api/roznamcha-reports", tags=["Roznamcha Reports"])


def filters(site_ids: str | None = None, staff_ids: str | None = None, wallet_type: str | None = None,
            categories: str | None = None, date_from: str | None = None, date_to: str | None = None,
            keyword: str | None = None, amount_min: float | None = None, amount_max: float | None = None):
    return locals()


@router.get("/wallet-balances")
async def wallet_balances(query=Depends(filters), user=Depends(get_current_user)):
    return await wallet_view("wallet-balances", user, query)


@router.get("/transfers-summary")
async def transfers_summary(query=Depends(filters), user=Depends(get_current_user)):
    return await wallet_view("transfers-summary", user, query)


@router.get("/site-expenses")
async def site_expenses(query=Depends(filters), user=Depends(get_current_user)):
    return await wallet_view("site-expenses", user, query)


@router.get("/staff-expenses")
async def staff_expenses(query=Depends(filters), user=Depends(get_current_user)):
    return await wallet_view("staff-expenses", user, query)


@router.get("/pending-expenses")
async def pending_expenses(query=Depends(filters), user=Depends(get_current_user)):
    return await wallet_view("pending-expenses", user, query)


@router.get("/catalog")
async def catalog(user=Depends(get_current_user)):
    names = [("wallet-balances", "Wallet Balances"), ("transfers-summary", "Transfers Summary"),
        ("site-expenses", "Site Cash Spent"), ("staff-expenses", "Staff Cash Spent"), ("pending-expenses", "Pending Unchecked")]
    return {"total_reports": len(names), "section_name": "Roznamcha", "reports": [
        {"id": i + 1, "endpoint": "/" + key, "name": name, "description": "Dated cash and source reconciliation"} for i, (key, name) in enumerate(names)]}