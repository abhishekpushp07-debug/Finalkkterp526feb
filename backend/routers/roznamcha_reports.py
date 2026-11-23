"""Dated cash custody reports; no cached financial totals."""
from fastapi import APIRouter, Depends
from deps import get_current_user
from wallet_report_views import wallet_view

router = APIRouter(prefix="/api/roznamcha-reports", tags=["Roznamcha Reports"])


async def scoped_filters(user, query):
    """Wallet reports of a person who is not owner / Super Admin cover only the wallets ticked for them."""
    from wallet_access import report_scope
    return {**query, "_wallet_scope": await report_scope(user)}


def filters(site_ids: str | None = None, staff_ids: str | None = None, wallet_type: str | None = None,
            categories: str | None = None, date_from: str | None = None, date_to: str | None = None,
            keyword: str | None = None, amount_min: float | None = None, amount_max: float | None = None):
    return locals()


@router.get("/wallet-balances")
async def wallet_balances(query=Depends(filters), user=Depends(get_current_user)):
    return await wallet_view("wallet-balances", user, await scoped_filters(user, query))


@router.get("/transfers-summary")
async def transfers_summary(query=Depends(filters), user=Depends(get_current_user)):
    return await wallet_view("transfers-summary", user, await scoped_filters(user, query))


@router.get("/site-expenses")
async def site_expenses(query=Depends(filters), user=Depends(get_current_user)):
    return await wallet_view("site-expenses", user, await scoped_filters(user, query))


@router.get("/staff-expenses")
async def staff_expenses(query=Depends(filters), user=Depends(get_current_user)):
    return await wallet_view("staff-expenses", user, await scoped_filters(user, query))


@router.get("/pending-expenses")
async def pending_expenses(query=Depends(filters), user=Depends(get_current_user)):
    return await wallet_view("pending-expenses", user, await scoped_filters(user, query))


@router.get("/catalog")
async def catalog(user=Depends(get_current_user)):
    names = [("wallet-balances", "Z01", "Wallet Balances", "Dated opening, cash in, cash out and closing of every wallet"),
        ("transfers-summary", "Z02", "Transfers Summary", "Cash moved between wallets — custody only, never an expense"),
        ("site-expenses", "Z03", "Site Cash Spent", "Wallet cash spent on each site, with reversals and checking status"),
        ("staff-expenses", "Z04", "Staff Cash Spent", "Cash each staff member spent from their own wallet"),
        ("pending-expenses", "Z05", "Pending Unchecked", "Wallet expenses still waiting to be checked")]
    return {"total_reports": len(names), "section_name": "Roznamcha", "reports": [
        {"id": i + 1, "code": code, "endpoint": "/" + key, "name": name, "description": text} for i, (key, code, name, text) in enumerate(names)]}