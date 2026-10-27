"""Prior interest is a liability, not new earned cost; carried credit is not cash."""
from copy import deepcopy
from fastapi import HTTPException
from supplier_settlement import money


def position_with_openings(loan, sources, as_of, calculate):
    cutoff = as_of.isoformat()
    openings = [e for e in loan["interest_openings"] if e["effective_date"] <= cutoff]
    arrears = {e["source_id"]: {**e, "paid": 0.0} for e in openings if e["kind"] == "loan_interest_due"}
    adjusted = deepcopy(sources)
    adjusted["payments"] = []
    applied = {}
    for p in sorted(sources["payments"], key=lambda p: (p["date"], p.get("created_at", ""), p.get("id", ""))):
        if p["date"] > cutoff:
            continue
        value = money(p.get("allocation_interest", 0))
        target = p.get("linked_schedule_id")
        allocations = {}
        if p.get("reverses_payment_id"):
            allocations = {key: -amount for key, amount in applied.get(p["reverses_payment_id"], {}).items()}
            for key, amount in allocations.items():
                arrears[key]["paid"] = money(arrears[key]["paid"] + amount)
                value = money(value - amount)
        elif value > 0 and (not target or target in arrears):
            for key, arrear in sorted(arrears.items(), key=lambda pair: (pair[1]["effective_date"], pair[0])):
                if (target and target != key) or arrear["effective_date"] > p["date"]:
                    continue
                used = money(min(value, arrear["amount"] - arrear["paid"]))
                arrear["paid"] = money(arrear["paid"] + used)
                value = money(value - used)
                allocations[key] = used
            if target in arrears and value:
                raise HTTPException(409, "Targeted interest payment exceeds the carried interest payable")
        applied[p.get("id", "")] = allocations
        adjusted["payments"].append({**p, "allocation_interest": value,
            "linked_schedule_id": None if target in arrears else target})
    credits = [e for e in openings if e["kind"] == "loan_interest_credit"]
    for e in credits:
        # Calculation-only non-cash credit. Never inserted into either payment collection.
        adjusted["payments"].append({"date": e["effective_date"], "allocation_interest": e["amount"],
            "allocation_principal": 0, "amount_total": 0, "linked_schedule_id": None, "noncash_opening": True})
    plain = {k: v for k, v in loan.items() if k != "interest_openings"}
    result = calculate(plain, adjusted, as_of)
    stats = result["stats"]
    prior = money(sum(a["amount"] for a in arrears.values()))
    paid = money(sum(a["paid"] for a in arrears.values()))
    cash = money(sum(p.get("allocation_interest", 0) for p in sources["payments"] if p["date"] <= cutoff))
    stats.update(opening_interest_due=prior, opening_interest_paid=paid, opening_interest_remaining=money(prior-paid),
        opening_credit_introduced=money(sum(e["amount"] for e in credits)), interest_paid_total=cash,
        interest_accrued_unpaid=money(stats["interest_accrued_unpaid"] + prior - paid),
        interest_due_unpaid=money(stats["interest_due_unpaid"] + prior - paid),
        interest_allocated_total=money(stats["interest_allocated_total"] + paid))
    for pool in result["interest_pools"]:
        if not pool["linked_schedule_id"]:
            pool["cash_interest"] = money(sum(p.get("allocation_interest", 0) for p in sources["payments"] if p["date"] <= cutoff and not p.get("linked_schedule_id")))
    result["opening_interest_positions"] = list(arrears.values()) + credits
    result["basis"] += "; carried arrears separate from earned expense; opening credit separate from actual cash"
    return result