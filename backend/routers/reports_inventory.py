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


CARD_FIELDS = ("item", "item_id", "site", "site_id", "unit", "quantity", "deficit")


@router.get("/low-stock")
async def low_stock_alert(query=Depends(filters), card: bool = False, user=Depends(get_current_user)):
    """card=true: the Home line's own copy of the same rows, cut to what the line shows (no sources / proofs)."""
    result = await inventory_view("low-stock", user, query)
    if card:
        return {"sections": {"breakdown": [{k: r.get(k) for k in CARD_FIELDS} for r in result["sections"]["breakdown"]]}}
    return result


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
    names = [("valuation", "N01", "Stock Valuation", "Quantity and carrying value of every site/item position as of the end date"),
        ("movement", "N02", "Stock Movement", "Every dated stock document in the period: receipts, issues, transfers, adjustments"),
        ("low-stock", "N03", "Low Stock Alert", "Positions at zero, below reorder level, or negative"),
        ("by-item", "N04", "Item-wise Summary", "Each item across sites, with stock in transit"),
        ("by-site", "N05", "Site-wise Distribution", "Stock value held at each site, with transit in/out"),
        ("rate-history", "N06", "Rate History", "Supplier receipt rates per item: lowest, highest, weighted and latest"),
        ("supplier-purchase", "N07", "Supplier Purchase", "Stock value received from each supplier"),
        ("consumption", "N08", "Consumption Analysis", "Material issued, returned unused and net used per site/item"),
        ("dead-stock", "N09", "Dead Stock", "Stock in hand with no movement for the chosen days"),
        ("transfers", "N10", "Transfer Summary", "Site-to-site material transfers with transit")]
    return {"total_reports": len(names), "section_name": "Inventory Reports", "reports": [
        {"id": i + 1, "code": code, "endpoint": "/" + key, "name": name, "description": text} for i, (key, code, name, text) in enumerate(names)]}
