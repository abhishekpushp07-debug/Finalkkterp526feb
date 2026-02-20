"""
Profit Calculation Settings Router — Admin-configurable rules for expense recognition.
Also includes Reconciliation view.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime, timezone
import uuid

from deps import db, get_current_user, require_permission, serialize_doc
from profit_engine import calculate_profit, calculate_profit_by_site, get_profit_settings

router = APIRouter(prefix="/api/profit-settings", tags=["Profit Settings"])


class ProfitSettingsRequest(BaseModel):
    revenue_basis: str = "gross"
    party_type_rules: Dict[str, str] = {}
    cost_categories: Dict[str, str] = {}
    daily_kharch_category: str = "overhead"


@router.get("")
async def get_settings(user: dict = Depends(get_current_user)):
    settings = await get_profit_settings(user["company_id"])
    return {"settings": settings}


@router.put("")
async def update_settings(request: ProfitSettingsRequest, user: dict = Depends(require_permission("master_item"))):
    await db.profit_settings.update_one(
        {"company_id": user["company_id"]},
        {"$set": {
            "company_id": user["company_id"],
            "revenue_basis": request.revenue_basis,
            "party_type_rules": request.party_type_rules,
            "cost_categories": request.cost_categories,
            "daily_kharch_category": request.daily_kharch_category,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }},
        upsert=True,
    )
    return {"message": "Profit settings updated"}


# ── Reconciliation View ──

@router.get("/reconciliation")
async def reconciliation_view(
    site_ids: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    checked: Optional[str] = "all",
    user: dict = Depends(get_current_user),
):
    """Admin-only reconciliation proving challans are excluded from profit."""
    sites = [s.strip() for s in site_ids.split(",") if s.strip()] if site_ids else []
    result = await calculate_profit(
        user["company_id"],
        site_ids=sites or None,
        date_from=date_from,
        date_to=date_to,
        checked=checked,
    )
    return {
        "report_name": "Profit Reconciliation",
        "period": {"from": date_from or "all", "to": date_to or "all"},
        "revenue": result["revenue"],
        "expenses_for_profit": {
            "supplier_bills_accrual":       result["expenses"]["supplier_bills"],
            "non_supplier_payments_cash":   result["expenses"]["non_supplier_payments"],
            "daily_kharch":                 result["expenses"]["daily_kharch"],
            "roznamcha_expenses":           result["expenses"]["roznamcha"],          # fixed: was roznamcha_expenses
            "p2_commission":                result["expenses"]["p2_commission"],
            "salary":                       result["expenses"]["salary"],
            "interest":                     result["expenses"]["interest_accrued"],
            "bg_charges":                   result["expenses"]["bg_charges"],
            "total_expense_for_profit":     result["expenses"]["total"],
        },
        "cost_breakdown": result["cost_breakdown"],
        "profit": result["profit"],
        "cashflow_only_NOT_expense": result.get("cashflow_only", {}),                # safe .get()
        "diagnostic_CHALLAN_NOT_EXPENSE": {
            "challan_total": result.get("diagnostic", {}).get("challan_total_NOT_expense", 0),  # safe .get()
            "note": "This amount is NOT included in any expense or profit calculation",
        },
        "counts": result.get("counts", {}),                                          # safe .get()
    }


# ── Site-wise Profit ──

@router.get("/site-profit")
async def site_wise_profit(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    checked: Optional[str] = "all",
    user: dict = Depends(get_current_user),
):
    sites = await calculate_profit_by_site(
        user["company_id"], date_from=date_from, date_to=date_to, checked=checked
    )
    total = await calculate_profit(user["company_id"], date_from=date_from, date_to=date_to, checked=checked)
    return {
        "report_name": "Site-wise Profit (Corrected)",
        "company_totals": total["profit"],
        "revenue_basis": total["revenue"]["basis"],
        "sites": sites,
    }
