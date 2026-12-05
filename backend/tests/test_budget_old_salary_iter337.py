"""Budget "Salaries" head (2026-11-30): slip salary + salary typed on the old Salary Entry screen, each rupee once. Read only."""
from budget_actuals import (
    OLD_SALARY,
    budget_period,
    fetch_actuals,
    month_actuals,
    range_actuals,
)
from deps import raw_db
from rejected_rule import counting
from routers.budget import ist_today
from supplier_settlement import money
from tests import test_cash_rules_lender_iter281 as base

w = base.w   # WA2606 owner, in-process
FROM, MONTH = "2026-04-01", "2026-11-01"


def total(w, collection, match, lo, hi):
    # Phase 2 rule: a final Rejected entry counts nowhere (WA2606 PAY00066 is a Rejected old-screen salary row)
    rows = w["run"](raw_db[collection].aggregate([{"$match": counting({"company_id": w["cid"], **match, "payment_date": {"$gte": lo, "$lte": hi}})},
                                                   {"$group": {"_id": None, "n": {"$sum": "$amount"}}}]).to_list(1))
    return money(rows[0]["n"]) if rows else 0.0


def salaries_row(rows):
    return next(r for r in rows if r.get("category_key") == "salaries" or r.get("category_name") == "Salaries")


def test_old_screen_salary_is_in_the_head(w):
    today = ist_today()
    old = total(w, "payments", OLD_SALARY, FROM, today)
    slip = total(w, "salary_payments", {}, FROM, today)
    assert old > 0, "WA2606 keeps old Salary Entry test rows"
    assert w["run"](range_actuals(w["cid"], "salaries", None, FROM, today)) == money(old + slip)
    months = w["run"](month_actuals(w["cid"], "salaries", None, FROM, today))
    assert money(sum(months.values())) == money(old + slip)


def test_every_old_row_is_an_old_screen_row_and_slip_cash_is_not_counted_twice(w):
    rows = w["run"](raw_db.payments.find({"company_id": w["cid"], **OLD_SALARY}, {"_id": 0}).to_list(None))
    assert rows and all(r.get("salary_entry_id") for r in rows)
    entries = {e["id"]: e for e in w["run"](raw_db.salary_entries.find({"company_id": w["cid"]}, {"_id": 0}).to_list(None))}
    assert all(r["salary_entry_id"] in entries for r in rows)
    # A slip payout and its reversal carry the slip link, so they stay out of the second source.
    loose = w["run"](raw_db.payments.count_documents({**OLD_SALARY, "source_module": {"$in": ["salary", "salary_payout_reversal"]}}))
    assert loose == 0


def test_monthly_screen_and_range_screen_show_it(w):
    today = ist_today()
    month_end = min(today, "2026-11-30")   # the monthly screen is November only; the range below runs to today
    r = w["call"]("GET", "/budget/monthly", params={"month": MONTH})
    assert r.status_code == 200, r.text
    row = salaries_row(r.json()["rows"])
    in_month = total(w, "payments", OLD_SALARY, MONTH, month_end) + total(w, "salary_payments", {}, MONTH, month_end)
    assert money(row["exp_till_yesterday_auto"] + row["exp_today_auto"]) == money(in_month)
    old = total(w, "payments", OLD_SALARY, MONTH, today)
    slip = total(w, "salary_payments", {}, MONTH, today)
    assert "old Salary Entry screen" in row["actual_basis"]
    assert money(row["budget_left"]) == money(row["budget_amount"] - row["exp_till_yesterday_final"] - row["exp_today_final"] - row["special_expense"])
    rng = w["call"]("GET", "/budget/range", params={"date_from": MONTH, "date_to": today})
    assert rng.status_code == 200, rng.text
    assert salaries_row(rng.json()["rows"])["auto_spent"] == money(old + slip)


def test_today_and_till_yesterday_split_follows_the_date(w):
    today = ist_today()
    _, cutoff = budget_period(MONTH, today)
    till, now = w["run"](fetch_actuals(w["cid"], "salaries", None, MONTH, today, cutoff))
    both = lambda lo, hi: money(total(w, "payments", OLD_SALARY, lo, hi) + total(w, "salary_payments", {}, lo, hi))
    assert till == (both(MONTH, cutoff) if cutoff else 0.0)
    assert now == (both(today, today) if today[:7] == MONTH[:7] else 0.0)
