"""Pocket 1 (2026-11-28): Budget read on a past day (as_of) — that day's month, read only, spend up to that day, overrides not applied."""
from datetime import date, timedelta

import pytest

from tests import test_cash_rules_lender_iter281 as base
from deps import raw_db
from routers.budget import ist_today
from supplier_settlement import money

w = base.w   # shared module fixture (WA2606 owner)
DAYS = ["2026-11-22", "2026-11-27", "2026-11-01"]


def month_of(w, **params):
    r = w["call"]("GET", "/budget/monthly", params={"month": "2026-11-01", **params})
    assert r.status_code == 200, r.text
    return r.json()


def by_head(data):
    return {r["category_id"]: r for r in data["rows"]}


def test_live_view_unchanged_and_today_is_live(w):
    live, same = month_of(w), month_of(w, as_of=ist_today())
    assert live["read_only"] is False and same["read_only"] is False and live["overrides_ignored"] == []
    assert live["rows"] == same["rows"] and live["totals"] == same["totals"]


def expense_sum(w, match, lo, hi):
    rows = w["run"](raw_db.expenses.aggregate([{"$match": {"company_id": w["cid"], **match, "checked_status": {"$ne": "rejected"}, "expense_date": {"$gte": lo, "$lte": hi}}},   # Rejected rule
                                                {"$group": {"_id": None, "n": {"$sum": "$amount"}}}]).to_list(1))
    return money(rows[0]["n"]) if rows else 0.0


def pc_sum(w, lo, hi):
    rows = w["run"](raw_db.pc_entries.aggregate([{"$match": {"company_id": w["cid"], "checked_status": {"$ne": "rejected"}, "pc_date": {"$gte": lo, "$lte": hi}}},
                                                  {"$group": {"_id": None, "n": {"$sum": "$amount"}}}]).to_list(1))
    return money(rows[0]["n"]) if rows else 0.0


def special_sum(w, head, lo, hi):
    rows = w["run"](raw_db.special_expenses.aggregate([{"$match": {"company_id": w["cid"], "status": "active", "category_id": head,
                                                                    "expense_date": {"$gte": lo, "$lte": hi}}},
                                                        {"$group": {"_id": None, "n": {"$sum": "$amount"}}}]).to_list(1))
    return money(rows[0]["n"]) if rows else 0.0


@pytest.mark.parametrize("day", DAYS)
def test_past_day_counts_entries_up_to_that_day(w, day):
    data = month_of(w, as_of=day)
    assert data["read_only"] is True and data["view_date"] == day and data["month"] == "2026-11-01" and data["actuals_through"] == day
    start, before = "2026-11-01", (date.fromisoformat(day) - timedelta(days=1)).isoformat()
    for r in data["rows"]:
        key = r["category_key"]
        match = {"site_id": r["site_id"]} if key.startswith("site_") and r["site_id"] else {"expense_type": {"$ne": "salary"}} if key == "daily_kharch" else None
        if match is not None:   # independent sum straight from the expense entries, by their own date
            assert r["exp_till_yesterday_final"] == (expense_sum(w, match, start, before) if day > start else 0.0), (day, r)
            assert r["exp_today_final"] == expense_sum(w, match, day, day), (day, r)
        if key == "pc":   # PC by its own date; a rejected entry never counts
            assert r["exp_till_yesterday_final"] == (pc_sum(w, start, before) if day > start else 0.0), (day, r)
            assert r["exp_today_final"] == pc_sum(w, day, day), (day, r)
        assert r["special_expense"] == special_sum(w, r["category_id"], start, day), (day, r)
        assert r["budget_left"] == money(r["budget_amount"] - r["exp_till_yesterday_final"] - r["exp_today_final"] - r["special_expense"])
    t = data["totals"]
    assert t["total_spent"] == money(t["total_spent_till_yesterday"] + t["total_spent_today"])


@pytest.mark.parametrize("day", DAYS[:2])
def test_past_day_matches_the_range_view(w, day):
    data, before = month_of(w, as_of=day), (date.fromisoformat(day) - timedelta(days=1)).isoformat()
    till = by_head(w["call"]("GET", "/budget/range", params={"date_from": "2026-11-01", "date_to": before}).json())
    same = by_head(w["call"]("GET", "/budget/range", params={"date_from": day, "date_to": day}).json())
    for r in data["rows"]:
        if not r["manual_head"]:
            assert r["exp_till_yesterday_final"] == till[r["category_id"]]["auto_spent"], r
            assert r["exp_today_final"] == same[r["category_id"]]["auto_spent"], r


def test_past_day_opens_that_days_month(w):
    data = month_of(w, as_of="2026-10-15")
    assert data["month"] == "2026-10-01" and data["read_only"] is True and data["view_date"] == "2026-10-15"


def test_bad_or_future_day_refused(w):
    future = (date.fromisoformat(ist_today()) + timedelta(days=1)).isoformat()
    assert w["call"]("GET", "/budget/monthly", params={"month": "2026-11-01", "as_of": future}).status_code == 400
    assert w["call"]("GET", "/budget/monthly", params={"month": "2026-11-01", "as_of": "28-11-2026"}).status_code == 400


def test_override_shows_live_but_not_on_a_past_day(w):
    live = month_of(w)
    row = next(r for r in live["rows"] if r["category_key"] == "daily_kharch")
    r = w["call"]("PATCH", f"/budget/monthly/{row['monthly_budget_id']}", json={"exp_till_yesterday_override": 4321, "reason": "TEST287 override"})
    assert r.status_code == 200, r.text
    try:
        now = by_head(month_of(w))[row["category_id"]]
        assert now["has_override_till_yesterday"] and now["exp_till_yesterday_final"] == 4321
        past = month_of(w, as_of="2026-11-22")
        old = by_head(past)[row["category_id"]]
        assert not old["has_override_till_yesterday"] and old["exp_till_yesterday_final"] == old["exp_till_yesterday_auto"]
        assert row["category_name"] in past["overrides_ignored"]
    finally:
        r = w["call"]("PATCH", f"/budget/monthly/{row['monthly_budget_id']}", json={"clear_till_yesterday_override": True, "reason": "TEST287 reset"})
        assert r.status_code == 200, r.text
    assert month_of(w)["rows"] == live["rows"]
