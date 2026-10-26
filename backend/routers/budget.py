"""
Budget Module — Monthly budget planning with auto-fetch expenditure.
Collections: budget_categories, monthly_budgets, budget_audit
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
import re
from typing import Optional
from datetime import datetime, timezone, timedelta, date
from dateutil.relativedelta import relativedelta
import uuid

from deps import db, get_current_user
from transaction_queries import site_scope, assert_site_access

router = APIRouter(prefix="/api", tags=["Budget"])

# ── Constants ────────────────────────────────────────────────────────────────
PREDEFINED = [
    {"key": "salaries",     "name": "Salaries"},
    {"key": "interest",     "name": "Interest"},
    {"key": "fd",           "name": "Fixed Deposit (FD)"},
    {"key": "bg",           "name": "Bank Guarantee (BG)"},
    {"key": "land",         "name": "Land"},
    {"key": "pc",           "name": "PC"},
    {"key": "agreement",    "name": "Agreement"},
    {"key": "daily_kharch", "name": "Daily Kharch"},
    {"key": "p2_sent",      "name": "P2 Amount Sent"},
    {"key": "p2_commission","name": "P2 Commissions"},
]

# Categories that have auto-fetch capability
AUTO_ENABLED = {"salaries", "daily_kharch", "p2_sent", "p2_commission"}

# ── Helpers ────────────────────────────────────────────────────────────────
def ist_today() -> str:
    """Return today's date in IST (Asia/Kolkata) as YYYY-MM-DD."""
    utc_now = datetime.now(timezone.utc)
    ist_now = utc_now + timedelta(hours=5, minutes=30)
    return ist_now.strftime("%Y-%m-%d")

def month_range(month_str: str):
    """Return (start_date, yesterday) for the given month YYYY-MM-01."""
    start = date.fromisoformat(month_str)
    today = date.fromisoformat(ist_today())
    yesterday = today - timedelta(days=1)
    # Don't go before month start
    till_yest = min(yesterday, date(start.year, start.month + 1 if start.month < 12 else 1,
                                    1) - timedelta(days=1))
    if yesterday < start:
        till_yest_str = None  # month hasn't started yet
    else:
        till_yest_str = yesterday.strftime("%Y-%m-%d")
    return start.strftime("%Y-%m-%d"), till_yest_str


async def ensure_predefined_categories(company_id: str, allowed_sites=None):
    """Ensure all predefined + site categories exist for this company."""
    for p in ([] if allowed_sites else PREDEFINED):
        existing = await db.budget_categories.find_one(
            {"company_id": company_id, "category_key": p["key"]}, {"_id": 0, "id": 1}
        )
        if not existing:
            await db.budget_categories.insert_one({
                "id": str(uuid.uuid4()),
                "company_id": company_id,
                "category_type": "PREDEFINED",
                "category_key": p["key"],
                "name": p["name"],
                "site_id": None,
                "is_active": True,
                "created_at": datetime.now(timezone.utc).isoformat(),
            })

    # Site categories — one per active site
    active_sites = await db.sites.find(
        {"company_id": company_id, "status": "active", **({"id": {"$in": allowed_sites}} if allowed_sites else {})},
        {"_id": 0, "id": 1, "name": 1}
    ).to_list(100)

    for site in active_sites:
        existing = await db.budget_categories.find_one(
            {"company_id": company_id, "category_type": "SITE", "site_id": site["id"]},
            {"_id": 0, "id": 1}
        )
        if not existing:
            await db.budget_categories.insert_one({
                "id": str(uuid.uuid4()),
                "company_id": company_id,
                "category_type": "SITE",
                "category_key": f"site_{site['id']}",
                "name": f"Site: {site['name']}",
                "site_id": site["id"],
                "is_active": True,
                "created_at": datetime.now(timezone.utc).isoformat(),
            })


async def fetch_auto_values(company_id: str, category_key: str, site_id: Optional[str],
                             month_start: str, today_str: str, till_yest_str: Optional[str]):
    """Auto-fetch expenditure for a category. Returns (till_yest_auto, today_auto)."""
    if not till_yest_str:
        return None, None

    try:
        if category_key == "salaries":
            # salary_payments: payment_date, amount
            today_amt = await db.salary_payments.aggregate([
                {"$match": {"company_id": company_id, "payment_date": today_str}},
                {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
            ]).to_list(1)
            till_amt = await db.salary_payments.aggregate([
                {"$match": {"company_id": company_id, "payment_date": {"$gte": month_start, "$lte": till_yest_str}}},
                {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
            ]).to_list(1)
            t = today_amt[0]["total"] if today_amt else 0
            y = till_amt[0]["total"] if till_amt else 0
            return float(y), float(t)

        elif category_key == "daily_kharch":
            # expenses: expense_date, amount — exclude salary-type entries
            q_base = {"company_id": company_id, "expense_type": {"$ne": "salary"}}
            today_amt = await db.expenses.aggregate([
                {"$match": {**q_base, "expense_date": today_str}},
                {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
            ]).to_list(1)
            till_amt = await db.expenses.aggregate([
                {"$match": {**q_base, "expense_date": {"$gte": month_start, "$lte": till_yest_str}}},
                {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
            ]).to_list(1)
            t = today_amt[0]["total"] if today_amt else 0
            y = till_amt[0]["total"] if till_amt else 0
            return float(y), float(t)

        elif category_key == "p2_commission":
            # p2_deals: deal_date, commission_amount
            today_amt = await db.p2_deals.aggregate([
                {"$match": {"company_id": company_id, "deal_date": today_str}},
                {"$group": {"_id": None, "total": {"$sum": "$commission_amount"}}}
            ]).to_list(1)
            till_amt = await db.p2_deals.aggregate([
                {"$match": {"company_id": company_id, "deal_date": {"$gte": month_start, "$lte": till_yest_str}}},
                {"$group": {"_id": None, "total": {"$sum": "$commission_amount"}}}
            ]).to_list(1)
            t = today_amt[0]["total"] if today_amt else 0
            y = till_amt[0]["total"] if till_amt else 0
            return float(y), float(t)

        elif category_key == "p2_sent":
            # p2_deals: deal_date, amount (amount sent)
            today_amt = await db.p2_deals.aggregate([
                {"$match": {"company_id": company_id, "deal_date": today_str}},
                {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
            ]).to_list(1)
            till_amt = await db.p2_deals.aggregate([
                {"$match": {"company_id": company_id, "deal_date": {"$gte": month_start, "$lte": till_yest_str}}},
                {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
            ]).to_list(1)
            t = today_amt[0]["total"] if today_amt else 0
            y = till_amt[0]["total"] if till_amt else 0
            return float(y), float(t)

        elif category_key and category_key.startswith("site_") and site_id:
            # Site category: sum all expenses for this site
            today_amt = await db.expenses.aggregate([
                {"$match": {"company_id": company_id, "site_id": site_id, "expense_date": today_str}},
                {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
            ]).to_list(1)
            till_amt = await db.expenses.aggregate([
                {"$match": {"company_id": company_id, "site_id": site_id,
                            "expense_date": {"$gte": month_start, "$lte": till_yest_str}}},
                {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
            ]).to_list(1)
            t = today_amt[0]["total"] if today_amt else 0
            y = till_amt[0]["total"] if till_amt else 0
            return float(y), float(t)

    except Exception:
        pass

    return None, None


async def ensure_monthly_rows(company_id: str, month: str, category_scope=None):
    """Ensure monthly_budget rows exist for all categories; auto-populate."""
    today_str = ist_today()
    month_start, till_yest_str = month_range(month)

    categories = await db.budget_categories.find(
        {"company_id": company_id, "is_active": True, **(category_scope or {})},
        {"_id": 0}
    ).to_list(500)

    for cat in categories:
        existing = await db.monthly_budgets.find_one(
            {"company_id": company_id, "month": month, "category_id": cat["id"]},
            {"_id": 0, "id": 1}
        )
        if not existing:
            till_auto, today_auto = await fetch_auto_values(
                company_id, cat.get("category_key", ""), cat.get("site_id"),
                month_start, today_str, till_yest_str
            )
            await db.monthly_budgets.insert_one({
                "id": str(uuid.uuid4()),
                "company_id": company_id,
                "month": month,
                "category_id": cat["id"],
                "budget_amount": 0.0,
                "exp_till_yesterday_auto": till_auto,
                "exp_today_auto": today_auto,
                "exp_till_yesterday_override": None,
                "exp_today_override": None,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            })


# ── Request Models ─────────────────────────────────────────────────────────
class AddCategoryRequest(BaseModel):
    name: str
    note: Optional[str] = None

class UpdateBudgetRequest(BaseModel):
    budget_amount: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    exp_till_yesterday_override: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    exp_today_override: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    reason: Optional[str] = None
    clear_till_yesterday_override: bool = False
    clear_today_override: bool = False


# ── Endpoints ──────────────────────────────────────────────────────────────

@router.get("/budget/monthly")
async def get_monthly_budget(month: str, user: dict = Depends(get_current_user)):
    """
    Fetch budget rows for a given month (YYYY-MM-01).
    Initializes categories + rows if missing.
    """
    company_id = user["company_id"]

    # Validate month format
    try:
        parsed = date.fromisoformat(month)
        month = parsed.replace(day=1).isoformat()  # normalize to 1st
    except ValueError:
        raise HTTPException(400, "month must be YYYY-MM-DD (use 1st of month)")

    # Ensure predefined + site categories exist
    scope = site_scope(user)
    await ensure_predefined_categories(company_id, scope.get("site_id", {}).get("$in"))

    # Ensure monthly rows
    await ensure_monthly_rows(company_id, month, scope)

    # Fetch all categories
    cats = {c["id"]: c for c in await db.budget_categories.find(
        {"company_id": company_id, "is_active": True, **scope}, {"_id": 0}
    ).to_list(500)}

    # Fetch monthly rows (all)
    rows_raw = await db.monthly_budgets.find(
        {"company_id": company_id, "month": month, "category_id": {"$in": list(cats)}}, {"_id": 0}
    ).to_list(500)

    rows = []
    serial = 1
    for row in rows_raw:
        cat = cats.get(row["category_id"])
        if not cat:
            continue

        budget = row.get("budget_amount", 0.0) or 0.0
        # Zero is an editable, real planning state, not an absent record. Hiding
        # it prevents the first budget from ever being entered through the UI.

        till_auto   = row.get("exp_till_yesterday_auto")
        today_auto  = row.get("exp_today_auto")
        till_over   = row.get("exp_till_yesterday_override")
        today_over  = row.get("exp_today_override")

        till_final  = till_over  if till_over  is not None else (till_auto  or 0.0)
        today_final = today_over if today_over is not None else (today_auto or 0.0)

        spent = till_final + today_final
        budget_left = budget - spent
        status = budget_left
        remarks = "POSITIVE" if status >= 0 else "NEGATIVE"

        has_auto = cat.get("category_key", "") in AUTO_ENABLED or (
            cat.get("category_key", "").startswith("site_") and cat.get("site_id")
        )

        rows.append({
            "serial": serial,
            "monthly_budget_id": row["id"],
            "category_id": cat["id"],
            "category_name": cat["name"],
            "category_type": cat["category_type"],
            "category_key": cat.get("category_key", ""),
            "site_id": cat.get("site_id"),
            "budget_amount": budget,
            "exp_till_yesterday_auto": till_auto,
            "exp_today_auto": today_auto,
            "exp_till_yesterday_final": till_final,
            "exp_today_final": today_final,
            "has_override_till_yesterday": till_over is not None,
            "has_override_today": today_over is not None,
            "has_auto_support": has_auto,
            "budget_left": budget_left,
            "status": status,
            "remarks": remarks,
        })
        serial += 1

    # Sort: PREDEFINED first, then SITE, then CUSTOM
    order = {"PREDEFINED": 0, "SITE": 1, "CUSTOM": 2}
    rows.sort(key=lambda r: (order.get(r["category_type"], 3), r["category_name"]))
    for i, r in enumerate(rows):
        r["serial"] = i + 1

    # Totals
    total_budget    = sum(r["budget_amount"] for r in rows)
    total_till_yest = sum(r["exp_till_yesterday_final"] for r in rows)
    total_today     = sum(r["exp_today_final"] for r in rows)
    total_left      = sum(r["budget_left"] for r in rows)

    return {
        "month": month,
        "today": ist_today(),
        "rows": rows,
        "totals": {
            "total_budget": total_budget,
            "total_spent_till_yesterday": total_till_yest,
            "total_spent_today": total_today,
            "total_spent": total_till_yest + total_today,
            "total_budget_left": total_left,
        }
    }


@router.patch("/budget/monthly/{budget_id}")
async def update_monthly_budget(
    budget_id: str,
    req: UpdateBudgetRequest,
    user: dict = Depends(get_current_user)
):
    company_id = user["company_id"]
    row = await db.monthly_budgets.find_one(
        {"id": budget_id, "company_id": company_id}, {"_id": 0}
    )
    if not row:
        raise HTTPException(404, "Budget row not found")
    category = await db.budget_categories.find_one({"company_id": company_id, "id": row["category_id"]}, {"_id": 0})
    if not category:
        raise HTTPException(404, "Budget category not found")
    if site_scope(user) and not category.get("site_id"):
        raise HTTPException(403, "Company-wide budget category requires company-wide scope")
    assert_site_access(user, category.get("site_id"))

    updates = {"updated_at": datetime.now(timezone.utc).isoformat()}
    audits = []

    if req.budget_amount is not None:
        old = row.get("budget_amount", 0)
        updates["budget_amount"] = req.budget_amount
        audits.append({"field": "budget_amount", "old": old, "new": req.budget_amount})

    if req.clear_till_yesterday_override:
        old = row.get("exp_till_yesterday_override")
        updates["exp_till_yesterday_override"] = None
        audits.append({"field": "exp_till_yesterday_override", "old": old, "new": None, "note": "Reset to auto"})
    elif req.exp_till_yesterday_override is not None:
        old = row.get("exp_till_yesterday_override")
        updates["exp_till_yesterday_override"] = req.exp_till_yesterday_override
        audits.append({"field": "exp_till_yesterday_override", "old": old, "new": req.exp_till_yesterday_override})

    if req.clear_today_override:
        old = row.get("exp_today_override")
        updates["exp_today_override"] = None
        audits.append({"field": "exp_today_override", "old": old, "new": None, "note": "Reset to auto"})
    elif req.exp_today_override is not None:
        old = row.get("exp_today_override")
        updates["exp_today_override"] = req.exp_today_override
        audits.append({"field": "exp_today_override", "old": old, "new": req.exp_today_override})

    if updates:
        await db.monthly_budgets.update_one({"id": budget_id, "company_id": company_id}, {"$set": updates})

    for a in audits:
        await db.budget_audit.insert_one({
            "id": str(uuid.uuid4()),
            "company_id": company_id,
            "monthly_budget_id": budget_id,
            "field_changed": a["field"],
            "old_value": a.get("old"),
            "new_value": a.get("new"),
            "reason": req.reason or a.get("note"),
            "changed_by": user.get("name", user.get("id")),
            "changed_at": datetime.now(timezone.utc).isoformat(),
        })

    return {"success": True, "updated_fields": [a["field"] for a in audits]}


@router.post("/budget/categories")
async def add_custom_category(req: AddCategoryRequest, user: dict = Depends(get_current_user)):
    company_id = user["company_id"]
    if site_scope(user):
        raise HTTPException(403, "Company-wide custom categories require company-wide scope")
    name = req.name.strip()
    if not name:
        raise HTTPException(400, "Category name required")

    # Soft uniqueness check
    existing = await db.budget_categories.find_one(
        {"company_id": company_id, "name": {"$regex": f"^{re.escape(name)}$", "$options": "i"}},
        {"_id": 0, "id": 1}
    )
    if existing:
        raise HTTPException(409, f"Category '{name}' already exists")

    cat_id = str(uuid.uuid4())
    await db.budget_categories.insert_one({
        "id": cat_id,
        "company_id": company_id,
        "category_type": "CUSTOM",
        "category_key": f"custom_{cat_id[:8]}",
        "name": name,
        "note": req.note,
        "site_id": None,
        "is_active": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return {"id": cat_id, "name": name, "category_type": "CUSTOM"}


@router.post("/budget/recalculate")
async def recalculate_auto(month: str, user: dict = Depends(get_current_user)):
    """Re-fetch auto values for all rows in a month. Does NOT overwrite overrides."""
    company_id = user["company_id"]
    try:
        parsed = date.fromisoformat(month)
        month = parsed.replace(day=1).isoformat()
    except ValueError:
        raise HTTPException(400, "Invalid month")

    today_str = ist_today()
    month_start, till_yest_str = month_range(month)

    cats = {c["id"]: c for c in await db.budget_categories.find(
        {"company_id": company_id, "is_active": True, **site_scope(user)}, {"_id": 0}
    ).to_list(500)}

    rows = await db.monthly_budgets.find(
        {"company_id": company_id, "month": month, "category_id": {"$in": list(cats)}}, {"_id": 0, "id": 1, "category_id": 1}
    ).to_list(500)

    updated = 0
    for row in rows:
        cat = cats.get(row["category_id"])
        if not cat:
            continue
        till_auto, today_auto = await fetch_auto_values(
            company_id, cat.get("category_key", ""), cat.get("site_id"),
            month_start, today_str, till_yest_str
        )
        if till_auto is not None or today_auto is not None:
            await db.monthly_budgets.update_one(
                {"id": row["id"], "company_id": company_id},
                {"$set": {
                    "exp_till_yesterday_auto": till_auto,
                    "exp_today_auto": today_auto,
                    "updated_at": datetime.now(timezone.utc).isoformat(),
                }}
            )
            updated += 1

    return {"success": True, "updated_rows": updated}


@router.get("/budget/categories")
async def list_categories(user: dict = Depends(get_current_user)):
    """List all categories for this company."""
    company_id = user["company_id"]
    scope = site_scope(user)
    await ensure_predefined_categories(company_id, scope.get("site_id", {}).get("$in"))
    cats = await db.budget_categories.find(
        {"company_id": company_id, "is_active": True, **scope},
        {"_id": 0}
    ).sort("name", 1).to_list(500)
    return {"categories": cats}
