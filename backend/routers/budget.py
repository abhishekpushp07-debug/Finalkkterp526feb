"""
Budget Module — Monthly budget planning with auto-fetch expenditure.
Collections: budget_categories, monthly_budgets, budget_audit
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
import re
from typing import Optional
from datetime import datetime, timezone, timedelta, date
import uuid

from pymongo.errors import DuplicateKeyError

from deps import db, get_current_user, raw_db
from transaction_queries import site_scope, assert_site_access
from budget_actuals import budget_period, fetch_actuals, actual_basis, range_actuals
from special_expenses import special_buckets, special_totals
from supplier_settlement import money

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
AUTO_ENABLED = {"salaries", "daily_kharch", "p2_commission", "pc"}  # PC: apne aap PC entries se (owner 2026-11-24)

# ── Helpers ────────────────────────────────────────────────────────────────
def ist_today() -> str:
    """Return today's date in IST (Asia/Kolkata) as YYYY-MM-DD."""
    utc_now = datetime.now(timezone.utc)
    ist_now = utc_now + timedelta(hours=5, minutes=30)
    return ist_now.strftime("%Y-%m-%d")

def month_range(month_str: str):
    """Prior bucket stops at month end; current-day bucket never crosses months."""
    return budget_period(month_str, ist_today())


async def add_head_once(company_id: str, key: str, fields: dict):
    """One head per company: saved in a single step, so two screens opening together cannot make it twice."""
    try:
        await db.budget_categories.update_one({"company_id": company_id, "category_key": key, "is_active": True}, {"$setOnInsert": {
            "id": str(uuid.uuid4()), **fields, "created_at": datetime.now(timezone.utc).isoformat()}}, upsert=True)
    except DuplicateKeyError:
        pass


async def ensure_predefined_categories(company_id: str, allowed_sites=None):
    """Ensure all predefined + site categories exist for this company."""
    have = set(await db.budget_categories.distinct("category_key", {"company_id": company_id}))
    for p in ([] if allowed_sites else PREDEFINED):
        if p["key"] not in have:
            await add_head_once(company_id, p["key"], {"category_type": "PREDEFINED", "name": p["name"], "site_id": None})

    # Site categories — one per active site
    active_sites = await db.sites.find(
        {"company_id": company_id, "status": "active", **({"id": {"$in": allowed_sites}} if allowed_sites else {})},
        {"_id": 0, "id": 1, "name": 1}
    ).to_list(100)
    for site in active_sites:
        if f"site_{site['id']}" not in have:
            await add_head_once(company_id, f"site_{site['id']}", {"category_type": "SITE", "name": f"Site: {site['name']}", "site_id": site["id"]})


async def fetch_auto_values(company_id: str, category_key: str, site_id: Optional[str],
                             month_start: str, today_str: str, till_yest_str: Optional[str]):
    """Preserve category basis; query errors must not masquerade as zero actuals."""
    return await fetch_actuals(company_id, category_key, site_id, month_start, today_str, till_yest_str)


async def ensure_monthly_rows(company_id: str, month: str, category_scope=None):
    """Ensure monthly_budget rows exist for all categories; auto-populate."""
    today_str = ist_today()
    month_start, till_yest_str = month_range(month)

    categories = await db.budget_categories.find(
        {"company_id": company_id, "is_active": True, **(category_scope or {})},
        {"_id": 0}
    ).to_list(500)

    have = set(await db.monthly_budgets.distinct("category_id", {"company_id": company_id, "month": month}))
    for cat in categories:
        if cat["id"] in have:
            continue
        till_auto, today_auto = await fetch_auto_values(
            company_id, cat.get("category_key", ""), cat.get("site_id"),
            month_start, today_str, till_yest_str
        )
        now = datetime.now(timezone.utc).isoformat()
        try:
            await db.monthly_budgets.update_one({"company_id": company_id, "month": month, "category_id": cat["id"]}, {"$setOnInsert": {
                "id": str(uuid.uuid4()), "budget_amount": 0.0,
                "exp_till_yesterday_auto": till_auto, "exp_today_auto": today_auto,
                "exp_till_yesterday_override": None, "exp_today_override": None,
                "created_at": now, "updated_at": now}}, upsert=True)
        except DuplicateKeyError:
            pass


@router.on_event("startup")
async def budget_head_integrity():
    """A first-open race once made every head twice: the empty twin is switched off (never deleted), then the database itself refuses a second one."""
    twins = await raw_db.budget_categories.aggregate([{"$match": {"is_active": True}},
        {"$group": {"_id": {"c": "$company_id", "k": "$category_key"}, "ids": {"$push": "$id"}, "n": {"$sum": 1}}},
        {"$match": {"n": {"$gt": 1}}}]).to_list(None)
    for group in twins:
        ranked = []
        for cat_id in group["ids"]:
            used = await raw_db.special_expenses.count_documents({"category_id": cat_id}) + await raw_db.monthly_budgets.count_documents(
                {"category_id": cat_id, "$or": [{"budget_amount": {"$gt": 0}}, {"exp_till_yesterday_override": {"$ne": None}}, {"exp_today_override": {"$ne": None}}]})
            ranked.append((-used, cat_id))
        ranked.sort()
        spare = [cat_id for used, cat_id in ranked[1:] if used == 0]
        if spare:
            await raw_db.budget_categories.update_many({"id": {"$in": spare}}, {"$set": {"is_active": False, "merged_into": ranked[0][1],
                                                                                         "updated_at": datetime.now(timezone.utc).isoformat()}})
    for collection, keys, name, extra in ((raw_db.budget_categories, [("company_id", 1), ("category_key", 1)], "budget_head_once", {"partialFilterExpression": {"is_active": True}}),
                                          (raw_db.monthly_budgets, [("company_id", 1), ("month", 1), ("category_id", 1)], "budget_row_once", {})):
        try:
            await collection.create_index(keys, unique=True, name=name, **extra)
        except Exception as exc:  # heads that both carry data stay as they are; the owner decides
            print(f"BUDGET_INTEGRITY|{name}|not enforced|{str(exc)[:160]}")


# ── Request Models ─────────────────────────────────────────────────────────
class AddCategoryRequest(BaseModel):
    name: str
    note: Optional[str] = None

class BudgetHeadAmount(BaseModel):
    category_id: str
    budget_amount: float = Field(ge=0, allow_inf_nan=False)

class ProvideBudgetRequest(BaseModel):
    month: str
    rows: list[BudgetHeadAmount] = Field(min_length=1, max_length=500)

class SpecialExpenseRequest(BaseModel):
    expense_date: str
    category_id: str
    amount: float = Field(gt=0, allow_inf_nan=False)
    note: Optional[str] = Field(default=None, max_length=500)


def is_manual_head(category: dict) -> bool:
    """A head with no feature behind it: its spend is typed by hand as Special Expense."""
    key = category.get("category_key", "")
    return key not in AUTO_ENABLED and not (key.startswith("site_") and category.get("site_id"))


def month_first(month: str) -> str:
    try:
        return date.fromisoformat(month).replace(day=1).isoformat()
    except ValueError:
        raise HTTPException(400, "month must be YYYY-MM-DD (use 1st of month)")


def valid_range(date_from: str, date_to: str):
    try:
        start, end = date.fromisoformat(date_from), date.fromisoformat(date_to)
    except ValueError:
        raise HTTPException(400, "Dates must be YYYY-MM-DD")
    if end < start:
        raise HTTPException(400, "From date cannot be after To date")
    return start.isoformat(), end.isoformat()


async def reports_reread(company_id: str):
    """Special Expense saves run outside the save journal, so they give the same signal a save gives: cached reports are dropped and re-read."""
    from cache import report_cache
    await raw_db.business_read_versions.update_one({"_id": company_id}, {"$inc": {"revision": 1}}, upsert=True)
    await report_cache.invalidate_company(company_id)


def company_level(user: dict):
    if site_scope(user):
        raise HTTPException(403, "Special Expense is company level; it needs company-wide access")


class UpdateBudgetRequest(BaseModel):
    budget_amount: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    exp_till_yesterday_override: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    exp_today_override: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    reason: Optional[str] = None
    clear_till_yesterday_override: bool = False
    clear_today_override: bool = False


# ── Endpoints ──────────────────────────────────────────────────────────────

def past_view_day(as_of: Optional[str], today: str) -> Optional[str]:
    """A past day to read the budget at; None means the live (editable) view of today."""
    if not as_of:
        return None
    try:
        day = date.fromisoformat(as_of).isoformat()
    except ValueError:
        raise HTTPException(400, "as_of must be YYYY-MM-DD")
    if day > today:
        raise HTTPException(400, "Aage ki tareekh ka budget nahi dekh sakte")
    return None if day == today else day


@router.get("/budget/monthly")
async def get_monthly_budget(month: str, as_of: Optional[str] = None, user: dict = Depends(get_current_user)):
    """
    Fetch budget rows for a given month (YYYY-MM-01).
    Initializes categories + rows if missing.
    as_of = a past day: that day's month, read only, spend counted up to that day, hand overrides not applied.
    """
    company_id = user["company_id"]

    # Validate month format
    try:
        parsed = date.fromisoformat(month)
        month = parsed.replace(day=1).isoformat()  # normalize to 1st
    except ValueError:
        raise HTTPException(400, "month must be YYYY-MM-DD (use 1st of month)")
    view_day = past_view_day(as_of, ist_today())
    if view_day:
        month = view_day[:8] + "01"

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
    today_str = view_day or ist_today()
    month_start, till_yest_str = budget_period(month, today_str)
    special = {} if scope else await special_buckets(company_id, month_start, today_str, till_yest_str)
    overrides_ignored = []
    serial = 1
    for row in rows_raw:
        cat = cats.get(row["category_id"])
        if not cat:
            continue

        budget = row.get("budget_amount", 0.0) or 0.0
        # Zero is an editable, real planning state, not an absent record. Hiding
        # it prevents the first budget from ever being entered through the UI.

        # Read current source facts; stale saved snapshots must not hide a payment
        # or reversal. Manual overrides stay untouched and explicit.
        till_auto, today_auto = await fetch_auto_values(company_id, cat.get("category_key", ""),
            cat.get("site_id"), month_start, today_str, till_yest_str)
        # A head without a feature takes its spend from the Special Expense entries typed for it.
        manual = is_manual_head(cat)
        # Special Expense keeps its own column on every head (owner 2026-11-28: also old spend typed on an automatic head):
        # never inside Till Yesterday / Today, only taken off Budget Left.
        special_spent = money(sum(special.get(cat["id"], (0.0, 0.0))))
        if manual:
            till_auto, today_auto = 0.0, 0.0
        till_over   = row.get("exp_till_yesterday_override")
        today_over  = row.get("exp_today_override")
        if view_day:
            # An override is tied to no date, so a past-day view shows the automatic figure and says so.
            if till_over is not None or today_over is not None:
                overrides_ignored.append(cat["name"])
            till_over = today_over = None

        till_final  = till_over  if till_over  is not None else (till_auto  or 0.0)
        today_final = today_over if today_over is not None else (today_auto or 0.0)

        spent = till_final + today_final
        budget_left = budget - spent - special_spent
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
            "manual_head": manual,
            "special_expense": special_spent,
            "actual_basis": "Special Expense: spend typed by hand, date-wise." if manual else actual_basis(cat.get("category_key", "")),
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
        "view_date": today_str,
        "read_only": bool(view_day),
        "overrides_ignored": sorted(overrides_ignored),
        "actuals_through": today_str if today_str[:7] == month[:7] else till_yest_str,
        "reconciliation_note": "Planning-row totals may overlap across site and company categories; they are not consolidated company expense. Salaries use cash paid, not accrued payroll cost. P2 Amount Sent has no automatic source; gross deal value is not cash sent.",
        "rows": rows,
        "totals": {
            "total_budget": total_budget,
            "total_spent_till_yesterday": total_till_yest,
            "total_spent_today": total_today,
            "total_spent": total_till_yest + total_today,
            "total_budget_left": total_left,
            "total_special_expense": money(sum(r["special_expense"] for r in rows)),
            "basis": "planning_row_sum_not_consolidated_expense",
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


@router.put("/budget/monthly/bulk")
async def provide_budget(req: ProvideBudgetRequest, user: dict = Depends(get_current_user)):
    """Provide Budget: one month, every head, saved together."""
    company_id = user["company_id"]
    month = month_first(req.month)
    scope = site_scope(user)
    await ensure_predefined_categories(company_id, scope.get("site_id", {}).get("$in"))
    await ensure_monthly_rows(company_id, month, scope)
    categories = await db.budget_categories.distinct("id", {"company_id": company_id, "is_active": True, **scope})
    rows = {r["category_id"]: r for r in await db.monthly_budgets.find(
        {"company_id": company_id, "month": month, "category_id": {"$in": categories}}, {"_id": 0}).to_list(500)}
    missing = [item.category_id for item in req.rows if item.category_id not in rows]
    if missing:
        raise HTTPException(404, "Budget head not found")
    now, changed = datetime.now(timezone.utc).isoformat(), 0
    for item in req.rows:
        row = rows[item.category_id]
        old = row.get("budget_amount", 0) or 0
        if abs(old - item.budget_amount) < 0.005:
            continue
        await db.monthly_budgets.update_one({"id": row["id"], "company_id": company_id},
                                            {"$set": {"budget_amount": item.budget_amount, "updated_at": now}})
        await db.budget_audit.insert_one({
            "id": str(uuid.uuid4()), "company_id": company_id, "monthly_budget_id": row["id"],
            "field_changed": "budget_amount", "old_value": old, "new_value": item.budget_amount,
            "reason": "Provide Budget", "changed_by": user.get("name", user.get("id")), "changed_at": now,
        })
        changed += 1
    return {"success": True, "month": month, "updated_rows": changed}


@router.get("/budget/range")
async def budget_range(date_from: str, date_to: str, user: dict = Depends(get_current_user)):
    """Budget against spend between any two dates. Special Expense stays in its own column."""
    company_id = user["company_id"]
    start, end = valid_range(date_from, date_to)
    scope = site_scope(user)
    await ensure_predefined_categories(company_id, scope.get("site_id", {}).get("$in"))
    return await range_report(company_id, start, end, scope)


async def range_report(company_id: str, start: str, end: str, scope: dict):
    """The figures of the between-two-dates view for the heads in scope. It only reads, so a report may call it too."""
    cats = await db.budget_categories.find({"company_id": company_id, "is_active": True, **scope}, {"_id": 0}).to_list(500)
    budgets = {r["_id"]: r["total"] for r in await db.monthly_budgets.aggregate([
        {"$match": {"company_id": company_id, "category_id": {"$in": [c["id"] for c in cats]},
                    "month": {"$gte": start[:8] + "01", "$lte": end[:8] + "01"}}},
        {"$group": {"_id": "$category_id", "total": {"$sum": "$budget_amount"}}},
    ]).to_list(500)}
    special = {} if scope else await special_totals(company_id, start, end)
    order = {"PREDEFINED": 0, "SITE": 1, "CUSTOM": 2}
    rows = []
    for cat in sorted(cats, key=lambda c: (order.get(c["category_type"], 3), c["name"])):
        manual = is_manual_head(cat)
        auto = 0.0 if manual else (await range_actuals(company_id, cat.get("category_key", ""), cat.get("site_id"), start, end) or 0.0)
        extra = special.get(cat["id"], 0.0)
        budget = money(budgets.get(cat["id"], 0.0))
        rows.append({"serial": len(rows) + 1, "category_id": cat["id"], "category_name": cat["name"],
                     "category_type": cat["category_type"], "manual_head": manual,
                     "budget_amount": budget, "auto_spent": auto, "special_expense": extra,
                     "total_with_special": money(auto + extra), "budget_left": money(budget - auto - extra)})
    months = (int(end[:4]) - int(start[:4])) * 12 + int(end[5:7]) - int(start[5:7]) + 1
    total = lambda field: money(sum(r[field] for r in rows))  # noqa: E731
    return {"date_from": start, "date_to": end, "months_counted": months, "rows": rows,
            "totals": {"total_budget": total("budget_amount"), "total_auto_spent": total("auto_spent"),
                       "total_special_expense": total("special_expense"), "total_with_special": total("total_with_special"),
                       "total_budget_left": total("budget_left")},
            "note": "Budget = is range ke har mahine ka poora budget. Kharcha = sirf in taarikhon ka. Site aur company heads ka kharcha aapas mein overlap kar sakta hai."}


@router.get("/budget/special-expenses")
async def list_special_expenses(date_from: str, date_to: str, category_id: Optional[str] = None,
                                user: dict = Depends(get_current_user)):
    """Special Expense register: every entry of the period, head-wise and day-wise."""
    company_id = user["company_id"]
    company_level(user)
    start, end = valid_range(date_from, date_to)
    await ensure_predefined_categories(company_id)
    cats = await db.budget_categories.find({"company_id": company_id, "is_active": True}, {"_id": 0}).sort("name", 1).to_list(500)
    names = {c["id"]: c["name"] for c in cats}
    query = {"company_id": company_id, "status": "active", "expense_date": {"$gte": start, "$lte": end}}
    if category_id:
        query["category_id"] = category_id
    entries = await db.special_expenses.find(query, {"_id": 0}).sort([("expense_date", -1), ("created_at", -1)]).to_list(5000)
    by_head, by_day = {}, {}
    for entry in entries:
        entry["category_name"] = names.get(entry["category_id"], entry.get("category_name", ""))
        head = by_head.setdefault(entry["category_id"], {"category_id": entry["category_id"], "category_name": entry["category_name"], "amount": 0.0, "entries": 0})
        head["amount"] += entry["amount"]
        head["entries"] += 1
        by_day[entry["expense_date"]] = by_day.get(entry["expense_date"], 0.0) + entry["amount"]
    return {"date_from": start, "date_to": end, "today": ist_today(), "entries": entries,
            "total": money(sum(e["amount"] for e in entries)),
            "by_head": sorted(({**h, "amount": money(h["amount"])} for h in by_head.values()), key=lambda h: -h["amount"]),
            "by_day": [{"date": day, "amount": money(amount)} for day, amount in sorted(by_day.items(), reverse=True)],
            "heads": [{"id": c["id"], "name": c["name"], "auto": not is_manual_head(c)} for c in cats]}


async def special_fields(company_id: str, req: SpecialExpenseRequest) -> dict:
    """Validated date, head, amount and note of a special expense."""
    day, _ = valid_range(req.expense_date, req.expense_date)
    if day > ist_today():
        raise HTTPException(400, "Aage ki taarikh ka kharcha nahi dal sakta")
    category = await db.budget_categories.find_one({"company_id": company_id, "id": req.category_id, "is_active": True}, {"_id": 0})
    if not category:
        raise HTTPException(404, "Budget head not found")
    note = (req.note or "").strip() or None
    if not is_manual_head(category) and not note:
        raise HTTPException(400, f"{category['name']} ka kharcha app se apne aap aata hai. Yahan haath se likhne ke liye note zaroori hai")
    return {"expense_date": day, "category_id": category["id"], "category_name": category["name"],
            "amount": money(req.amount), "note": note}


@router.post("/budget/special-expenses")
async def add_special_expense(req: SpecialExpenseRequest, user: dict = Depends(get_current_user)):
    company_id = user["company_id"]
    company_level(user)
    entry = {"id": str(uuid.uuid4()), "company_id": company_id, **await special_fields(company_id, req),
             "status": "active", "created_by": user["id"], "created_by_name": user.get("name", ""),
             "created_at": datetime.now(timezone.utc).isoformat()}
    await db.special_expenses.insert_one(dict(entry))
    await reports_reread(company_id)
    return {"success": True, "entry": entry}


@router.put("/budget/special-expenses/{entry_id}")
async def edit_special_expense(entry_id: str, req: SpecialExpenseRequest, user: dict = Depends(get_current_user)):
    """Correct an entry; what it said before stays in its history."""
    company_id = user["company_id"]
    company_level(user)
    entry = await db.special_expenses.find_one({"company_id": company_id, "id": entry_id, "status": "active"}, {"_id": 0})
    if not entry:
        raise HTTPException(404, "Special expense not found")
    fields = await special_fields(company_id, req)
    now = datetime.now(timezone.utc).isoformat()
    before = {key: entry.get(key) for key in fields}
    await db.special_expenses.update_one({"company_id": company_id, "id": entry_id}, {
        "$set": {**fields, "updated_by": user["id"], "updated_by_name": user.get("name", ""), "updated_at": now},
        "$push": {"history": {**before, "changed_by": user["id"], "changed_by_name": user.get("name", ""), "changed_at": now}}})
    await reports_reread(company_id)
    return {"success": True, "entry": {**entry, **fields, "updated_by_name": user.get("name", ""), "updated_at": now}}


@router.delete("/budget/special-expenses/{entry_id}")
async def remove_special_expense(entry_id: str, user: dict = Depends(get_current_user)):
    """The entry stays in the database, marked removed, so the history is never lost."""
    company_id = user["company_id"]
    company_level(user)
    entry = await db.special_expenses.find_one({"company_id": company_id, "id": entry_id, "status": "active"}, {"_id": 0, "id": 1})
    if not entry:
        raise HTTPException(404, "Special expense not found")
    await db.special_expenses.update_one({"company_id": company_id, "id": entry_id}, {"$set": {
        "status": "removed", "removed_by": user["id"], "removed_by_name": user.get("name", ""),
        "removed_at": datetime.now(timezone.utc).isoformat()}})
    await reports_reread(company_id)
    return {"success": True}
