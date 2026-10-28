"""Inventory report routes; calculations live in the shared source views."""
from fastapi import APIRouter, Depends
from deps import get_current_user
from inventory_report_views import inventory_view

router = APIRouter(prefix="/api/inventory-reports", tags=["Inventory Reports"])


def filters(sites: str | None = None, site_ids: str | None = None, items: str | None = None,
            parties: str | None = None, txn_types: str | None = None, date_from: str | None = None,
            date_to: str | None = None, days: int = 90, keyword: str | None = None,
            amount_min: float | None = None, amount_max: float | None = None):
    return locals()


@router.get("/valuation")
async def stock_valuation(query=Depends(filters), user=Depends(get_current_user)):
    return await inventory_view("valuation", user, query)


@router.get("/movement")
async def stock_movement(query=Depends(filters), user=Depends(get_current_user)):
    return await inventory_view("movement", user, query)


@router.get("/low-stock")
async def low_stock_alert(query=Depends(filters), user=Depends(get_current_user)):
    return await inventory_view("low-stock", user, query)


@router.get("/by-item")
async def stock_by_item(query=Depends(filters), user=Depends(get_current_user)):
    return await inventory_view("by-item", user, query)


@router.get("/by-site")
async def stock_by_site(query=Depends(filters), user=Depends(get_current_user)):
    return await inventory_view("by-site", user, query)


@router.get("/rate-history")
async def rate_history(query=Depends(filters), user=Depends(get_current_user)):
    return await inventory_view("rate-history", user, query)


@router.get("/supplier-purchase")
async def supplier_purchase(query=Depends(filters), user=Depends(get_current_user)):
    return await inventory_view("supplier-purchase", user, query)


@router.get("/consumption")
async def consumption_analysis(query=Depends(filters), user=Depends(get_current_user)):
    return await inventory_view("consumption", user, query)


@router.get("/dead-stock")
async def dead_stock(query=Depends(filters), user=Depends(get_current_user)):
    return await inventory_view("dead-stock", user, query)


@router.get("/transfers")
async def transfer_summary(query=Depends(filters), user=Depends(get_current_user)):
    return await inventory_view("transfers", user, query)


@router.get("/catalog")
async def inventory_report_catalog(user=Depends(get_current_user)):
    names = [("valuation", "Stock Valuation"), ("movement", "Stock Movement"), ("low-stock", "Low Stock Alert"),
        ("by-item", "Item-wise Summary"), ("by-site", "Site-wise Distribution"), ("rate-history", "Rate History"),
        ("supplier-purchase", "Supplier Purchase"), ("consumption", "Consumption Analysis"), ("dead-stock", "Dead Stock"), ("transfers", "Transfer Summary")]
    return {"total_reports": len(names), "section_name": "Inventory Reports", "reports": [
        {"id": i + 1, "endpoint": "/" + key, "name": name, "description": "Dated source movements and reconciliation"} for i, (key, name) in enumerate(names)]}