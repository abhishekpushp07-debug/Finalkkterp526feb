"""Source-based material transfer reports, preserving route identities."""
from fastapi import APIRouter, Depends
from deps import get_current_user
from transfer_report_views import transfer_view

router = APIRouter(prefix="/api/site-transfer-reports", tags=["Site Transfer Reports"])


def filters(source_sites: str | None = None, dest_sites: str | None = None, site_ids: str | None = None,
            items: str | None = None, statuses: str | None = None, date_from: str | None = None,
            date_to: str | None = None, days_threshold: int = 3, keyword: str | None = None,
            checked_status: str | None = None):
    return locals()


@router.get("/summary")
async def transfer_summary(query=Depends(filters), user=Depends(get_current_user)):
    return await transfer_view("summary", user, query)


@router.get("/in-transit")
async def in_transit(query=Depends(filters), user=Depends(get_current_user)):
    return await transfer_view("in-transit", user, query)


@router.get("/by-source")
async def by_source(query=Depends(filters), user=Depends(get_current_user)):
    return await transfer_view("by-source", user, query)


@router.get("/by-destination")
async def by_destination(query=Depends(filters), user=Depends(get_current_user)):
    return await transfer_view("by-destination", user, query)


@router.get("/by-item")
async def by_item(query=Depends(filters), user=Depends(get_current_user)):
    return await transfer_view("by-item", user, query)


@router.get("/register")
async def transfer_register(query=Depends(filters), user=Depends(get_current_user)):
    return await transfer_view("register", user, query)


@router.get("/value-impact")
async def value_impact(query=Depends(filters), user=Depends(get_current_user)):
    return await transfer_view("value-impact", user, query)


@router.get("/warehouse-movement")
async def warehouse_movement(query=Depends(filters), user=Depends(get_current_user)):
    return await transfer_view("warehouse-movement", user, query)


@router.get("/delayed-receipts")
async def delayed_receipts(query=Depends(filters), user=Depends(get_current_user)):
    return await transfer_view("delayed-receipts", user, query)


@router.get("/exceptions")
async def transfer_exceptions(query=Depends(filters), user=Depends(get_current_user)):
    return await transfer_view("exceptions", user, query)


@router.get("/catalog")
async def catalog(user=Depends(get_current_user)):
    names = [("summary", "Transfer Summary", "Sent, received, returned and still on the road"),
        ("in-transit", "In Transit", "Goods dispatched but not yet received"),
        ("by-source", "By Source Site", "What each site sent out"),
        ("by-destination", "By Destination Site", "What each site received"),
        ("by-item", "Item-wise Transfers", "Quantity and value per item and unit"),
        ("register", "Transfer Register", "Every transfer with its dated movements"),
        ("value-impact", "Value Impact", "Stock value each site gained or lost; company total stays zero"),
        ("warehouse-movement", "Warehouse Movement", "Totals per From → To route"),
        ("delayed-receipts", "Delayed Receipts", "On the road for 3 days or more"),
        ("exceptions", "Exceptions", "Over-receipts and transfers with missing history")]
    return {"total_reports": len(names), "section_name": "Site to Site", "reports": [
        {"id": i + 1, "name": name, "endpoint": "/" + key, "description": desc} for i, (key, name, desc) in enumerate(names)]}