"""Validate source identity and canonical balances before any settlement write."""
from fastapi import HTTPException
from decimal import Decimal, ROUND_FLOOR

from deps import db
from material_movements import valid_site
from supplier_settlement import money
from transaction_queries import assert_site_access


def allocate_salary_cost(amount, site_costs):
    """Largest remainder distributes whole paise without duplicating or losing cost."""
    if not site_costs:
        raise HTTPException(409, "Salary slip needs site cost allocations before payment")
    weights = [Decimal(str(row.get("allocation_pct", 0))) for row in site_costs]
    if any(not value.is_finite() or value < 0 for value in weights) or sum(weights) != Decimal(100):
        raise HTTPException(409, "Salary site allocations must total exactly 100 percent")
    if Decimal(str(amount)) < 0:
        # A contra mirrors its original's paise split exactly.
        return [(row, -value) for row, value in allocate_salary_cost(-Decimal(str(amount)), site_costs)]
    paise = int(Decimal(str(amount)) * 100)
    shares = [Decimal(paise) * weight / 100 for weight in weights]
    floors = [int(value.to_integral_value(rounding=ROUND_FLOOR)) for value in shares]
    priority = sorted(range(len(shares)), key=lambda i: (-(shares[i] - floors[i]), site_costs[i]["site_id"]))
    for i in priority[:paise - sum(floors)]:
        floors[i] += 1
    return [(row, cents / 100) for row, cents in zip(site_costs, floors)]


def running_payout_split(payouts, fallback=None):
    """payout id -> [(site_id, share)] for payouts on ONE payroll source. In date order each site's running paid
    total is the exact paise split of the running total, so a fully paid slip leaves no stray paisa at any site."""
    groups = {}
    for p in sorted(payouts, key=lambda p: (p.get("payment_date") or "", str(p.get("created_at") or ""), p.get("id") or "")):
        costs = p.get("site_costs") or fallback
        if not costs:
            raise HTTPException(409, "Salary slip needs site cost allocations before payment")
        groups.setdefault(tuple((c["site_id"], str(c.get("allocation_pct"))) for c in costs), []).append((p, costs))
    out = {}
    for rows in groups.values():
        total, before = Decimal(0), {}
        for p, costs in rows:
            total += Decimal(str(p["amount"]))
            after = {c["site_id"]: value for c, value in allocate_salary_cost(float(total), costs)}
            out[p["id"]] = [(c["site_id"], money(after[c["site_id"]] - before.get(c["site_id"], 0))) for c in costs]
            before = after
    return out


async def payment_bank(user, is_cash, bank_id):
    if is_cash:
        return None
    if not bank_id or not await db.bank_accounts.find_one(
        {"id": bank_id, "company_id": user["company_id"]}, {"_id": 0, "id": 1}
    ):
        raise HTTPException(400, "A valid company bank account is required")
    return bank_id


async def salary_source(user, slip_id):
    cid = user["company_id"]
    slip = await db.salary_slips.find_one({"id": slip_id, "company_id": cid}, {"_id": 0})
    if not slip:
        from opening_adapters import opening_by_id, salary_document
        entry = await opening_by_id(cid, slip_id, ["salary_arrears"])
        slip = salary_document(entry) if entry else None
    if not slip:
        raise HTTPException(404, "Salary slip not found")
    from slip_rejects import refuse
    refuse(slip)
    from access_control.salary_scope import assert_salary_record
    assert_salary_record(user, slip)
    staff = await db.salary_staff.find_one({"id": slip["staff_id"], "company_id": cid}, {"_id": 0})
    if slip.get("source_opening_balance_id"):
        staff = {**(staff or {}), "masters_party_id": slip.get("staff_party_id")}
    party_id = (staff or {}).get("masters_party_id")
    if not party_id or not await db.parties.find_one(
        {"id": party_id, "company_id": cid, "party_type": "staff"}, {"_id": 0, "id": 1}
    ):
        raise HTTPException(409, "Salary staff needs its linked staff party before payment")
    costs = slip.get("site_costs", [])
    for cost in costs:
        assert_site_access(user, cost["site_id"])
    site_id = max(costs, key=lambda row: row.get("allocation_pct", 0))["site_id"] if costs else None
    if not site_id:
        office = await db.sites.find_one({"company_id": cid, "is_office": True}, {"_id": 0, "id": 1})
        site_id = (office or {}).get("id")
    site = await valid_site(user, site_id)
    if not costs:
        slip["site_costs"] = [{"site_id": site["id"], "site_name": site.get("name", ""), "allocation_pct": 100}]
    allocate_salary_cost(0, slip["site_costs"])
    from rejected_rule import counting
    paid = await db.salary_payments.aggregate([
        {"$match": counting({"company_id": cid, "slip_id": slip_id})},
        {"$group": {"_id": None, "amount": {"$sum": "$amount"}}},
        {"$project": {"_id": 0, "amount": 1}},
    ], maxTimeMS=10000).to_list(1)
    slip["paid_amount"] = money(paid[0]["amount"] if paid else 0)
    slip["balance"] = money(slip["net_salary"] - slip["paid_amount"])
    return slip, staff, site


async def loan_site(user, loan):
    site_id = loan.get("site_id")
    if not site_id:
        office = await db.sites.find_one({"company_id": user["company_id"], "is_office": True}, {"_id": 0, "id": 1})
        site_id = (office or {}).get("id")
    return await valid_site(user, site_id)