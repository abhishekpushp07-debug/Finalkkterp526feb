"""Expense reports share one source population, with explicit cash/cost separation."""
from fastapi import APIRouter, Depends
from deps import get_current_user
from expense_report_views import expense_view

router = APIRouter(prefix="/api/expense-reports", tags=["Expense Reports"])


def expense_filters(sites: str | None = None, date_from: str | None = None, date_to: str | None = None,
                    categories: str | None = None, party_id: str | None = None, checked: str | None = None,
                    checked_status: str | None = None, amount_min: float | None = None, amount_max: float | None = None,
                    keyword: str | None = None, limit: int = 30):
    return locals()


@router.get("/summary")
async def expense_summary(filters=Depends(expense_filters), user=Depends(get_current_user)):
    return await expense_view("summary", user, filters)


@router.get("/by-site")
async def expense_by_site(filters=Depends(expense_filters), user=Depends(get_current_user)):
    return await expense_view("by-site", user, filters)


@router.get("/by-category")
async def expense_by_category(filters=Depends(expense_filters), user=Depends(get_current_user)):
    return await expense_view("by-category", user, filters)


@router.get("/monthly-trend")
async def expense_monthly_trend(filters=Depends(expense_filters), user=Depends(get_current_user)):
    return await expense_view("monthly-trend", user, filters)


@router.get("/cash-vs-accrual")
async def expense_cash_vs_accrual(filters=Depends(expense_filters), user=Depends(get_current_user)):
    return await expense_view("cash-vs-accrual", user, filters)


@router.get("/top-expenses")
async def top_expenses(filters=Depends(expense_filters), user=Depends(get_current_user)):
    return await expense_view("top-expenses", user, filters)


@router.get("/by-party")
async def expense_by_party(filters=Depends(expense_filters), user=Depends(get_current_user)):
    return await expense_view("by-party", user, filters)


@router.get("/checking-status")
async def expense_checking(filters=Depends(expense_filters), user=Depends(get_current_user)):
    return await expense_view("checking-status", user, filters)


@router.get("/daily")
async def expense_daily(filters=Depends(expense_filters), user=Depends(get_current_user)):
    return await expense_view("daily", user, filters)


@router.get("/budget-vs-actual")
async def expense_budget(user=Depends(get_current_user)):
    return {"removed": True, "message": "Budget tracking is in the Budget module (sidebar)."}


@router.get("/catalog")
async def expense_report_catalog(user=Depends(get_current_user)):
    names = [("summary", "Total Expense Summary"), ("by-site", "Site-wise Comparison"),
        ("by-category", "Category Breakdown"), ("monthly-trend", "Monthly Trend"),
        ("cash-vs-accrual", "Cash vs Accrual Split"), ("top-expenses", "Top Expenses"),
        ("by-party", "Party-wise Expense"), ("checking-status", "Verification Status"), ("daily", "Daily Report")]
    from expense_report_sources import expense_sources
    rows = (await expense_sources(user))["rows"]  # category filter options = categories really used by the cost entries in scope
    return {"total_reports": len(names), "section_name": "Expense Reports", "reports": [
        {"id": i + 1, "name": name, "endpoint": "/" + path, "description": "Dated source cost · cash movements separate"}
        for i, (path, name) in enumerate(names)], "categories": [{"name": c} for c in sorted({r["category"] for r in rows if r.get("category")})]}