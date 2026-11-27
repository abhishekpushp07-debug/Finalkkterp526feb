"""Pocket 2 (2026-11-28): old spend typed by hand on an automatic head (Salaries, Daily Kharch, PC, P2 Commissions, a Site head).
It lives only in the Special Exp. column and comes off Budget Left; no card, Total Expense or Insights total moves."""
import httpx
import pytest

import server
from auth import create_access_token
from deps import raw_db
from routers.budget import ist_today
from supplier_settlement import money
from tests import test_cash_rules_lender_iter281 as base
from tests.inprocess_loop import LOOP

w = base.w   # shared module fixture (WA2606 owner)
DAY, NOTE = "2026-11-10", "TEST288 purana kharcha"
PERIOD = {"date_from": "2026-11-01", "date_to": ist_today()}
AUTO_KEYS = ["salaries", "daily_kharch", "pc", "p2_commission", "site"]
MOVES = {"Special Expense (Budget, alag se)", "Total Expense with Special Expense"}


def monthly(w, **extra):
    r = w["call"]("GET", "/budget/monthly", params={"month": "2026-11-01", **extra})
    assert r.status_code == 200, r.text
    return {row["category_id"]: row for row in r.json()["rows"]}


def ranged(w):
    r = w["call"]("GET", "/budget/range", params=PERIOD)
    assert r.status_code == 200, r.text
    return {row["category_id"]: row for row in r.json()["rows"]}


def status_cards(w):
    r = w["call"]("GET", "/dashboard/company-report/current_status_v1", params=PERIOD)
    assert r.status_code == 200, r.text
    return {key: r.json()[key] for key in ("company_totals", "site_table")}


def insights(w):
    r = w["call"]("GET", "/simple-reports/company/detailed-analysis", params=PERIOD)
    assert r.status_code == 200, r.text
    return {k["label"]: k["value"] for k in r.json()["kpis"]}


@pytest.fixture(scope="module")
def heads(w):
    listed = w["call"]("GET", "/budget/special-expenses", params=PERIOD).json()["heads"]
    cats = w["call"]("GET", "/budget/categories").json()["categories"]
    by_key = {c["category_key"]: c for c in cats}
    site = next(c for c in cats if c["category_key"].startswith("site_") and c.get("site_id"))
    picked = {key: by_key[key] for key in AUTO_KEYS[:4]} | {"site": site}
    return {"listed": {h["id"]: h for h in listed}, "picked": picked, "manual": by_key["land"]}


def test_head_list_offers_every_head_in_two_groups(heads):
    listed = heads["listed"]
    for cat in heads["picked"].values():
        assert listed[cat["id"]]["auto"] is True, cat["name"]
    assert listed[heads["manual"]["id"]]["auto"] is False


def test_auto_head_needs_a_note_and_no_future_date(w, heads):
    head = heads["picked"]["salaries"]["id"]
    for note in (None, "", "   "):
        r = w["call"]("POST", "/budget/special-expenses", json={"expense_date": DAY, "category_id": head, "amount": 5, "note": note})
        assert r.status_code == 400 and "note zaroori" in r.json()["detail"], r.text
    r = w["call"]("POST", "/budget/special-expenses", json={"expense_date": "2099-01-01", "category_id": head, "amount": 5, "note": NOTE})
    assert r.status_code == 400, r.text
    r = w["call"]("POST", "/budget/special-expenses", json={"expense_date": DAY, "category_id": heads["manual"]["id"], "amount": 1.5, "note": None})
    assert r.status_code == 200, r.text   # a hand head still needs no note
    assert w["call"]("DELETE", f"/budget/special-expenses/{r.json()['entry']['id']}").status_code == 200


def test_hand_spend_on_auto_heads_stays_in_its_own_column(w, heads):
    before = {"month": monthly(w), "range": ranged(w), "past": monthly(w, as_of="2026-11-09"), "cards": status_cards(w), "kpis": insights(w)}
    made, amounts = [], {}
    try:
        for at, key in enumerate(AUTO_KEYS):
            cat, amount = heads["picked"][key], 111.0 * (at + 1)
            r = w["call"]("POST", "/budget/special-expenses", json={"expense_date": DAY, "category_id": cat["id"], "amount": amount, "note": NOTE})
            assert r.status_code == 200, (key, r.text)
            made.append(r.json()["entry"]["id"])
            amounts[cat["id"]] = amount
        total = money(sum(amounts.values()))
        month, span, on_day, earlier = monthly(w), ranged(w), monthly(w, as_of=DAY), monthly(w, as_of="2026-11-09")
        for head, amount in amounts.items():
            was, now = before["month"][head], month[head]
            assert now["special_expense"] == money(was["special_expense"] + amount)
            assert (now["exp_till_yesterday_final"], now["exp_today_final"]) == (was["exp_till_yesterday_final"], was["exp_today_final"])   # never inside the automatic spend
            assert now["budget_left"] == money(was["budget_left"] - amount)
            assert span[head]["special_expense"] == money(before["range"][head]["special_expense"] + amount)
            assert span[head]["auto_spent"] == before["range"][head]["auto_spent"]
            assert span[head]["budget_left"] == money(before["range"][head]["budget_left"] - amount)
            assert on_day[head]["special_expense"] == money(before["past"][head]["special_expense"] + amount)   # counted on its own date
            assert earlier[head]["special_expense"] == before["past"][head]["special_expense"]                   # and not a day earlier
        untouched = set(before["month"]) - set(amounts)
        assert all(month[h] == before["month"][h] for h in untouched)
        assert status_cards(w) == before["cards"]   # Current Status: company card and every site card, unchanged
        kpis = insights(w)
        assert {label for label in kpis if kpis[label] != before["kpis"].get(label)} <= MOVES
        if "Special Expense (Budget, alag se)" in kpis:
            assert kpis["Special Expense (Budget, alag se)"] == money(before["kpis"]["Special Expense (Budget, alag se)"] + total)
            assert kpis["Aggregate All Expense Report"] == before["kpis"]["Aggregate All Expense Report"]

        edited = w["call"]("PUT", f"/budget/special-expenses/{made[0]}", json={"expense_date": "2026-11-11", "category_id": heads["picked"]["salaries"]["id"], "amount": 99, "note": NOTE + " badla"})
        assert edited.status_code == 200, edited.text
        saved = w["run"](raw_db.special_expenses.find_one({"id": made[0]}, {"_id": 0}))
        assert saved["amount"] == 99 and saved["history"][0]["amount"] == 111.0 and saved["history"][0]["expense_date"] == DAY
    finally:
        for entry_id in made:
            assert w["call"]("DELETE", f"/budget/special-expenses/{entry_id}").status_code == 200
    kept = w["run"](raw_db.special_expenses.find({"id": {"$in": made}}, {"_id": 0, "status": 1}).to_list(None))
    assert len(kept) == len(made) and all(e["status"] == "removed" for e in kept)   # removed, never deleted
    assert monthly(w) == before["month"] and ranged(w) == before["range"] and status_cards(w) == before["cards"] and insights(w) == before["kpis"]


def test_site_staff_sees_only_own_site_heads_and_no_special_expense():
    async def token():
        cid = (await raw_db.companies.find_one({"code": "FU1750"}, {"_id": 0, "id": 1}))["id"]
        u = await raw_db.users.find_one({"company_id": cid, "phone": "9017532602"}, {"_id": 0})
        return u, {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}
    user, headers = LOOP.run_until_complete(token())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120)
    try:
        call = lambda method, path, **kw: LOOP.run_until_complete(client.request(method, "/api" + path, headers=headers, **kw))  # noqa: E731
        for extra in ({}, {"as_of": "2026-11-19"}):
            r = call("GET", "/budget/monthly", params={"month": "2026-11-01", **extra})
            assert r.status_code == 200, r.text
            rows = r.json()["rows"]
            assert rows and all(row["category_type"] == "SITE" and row["site_id"] in user["assigned_site_ids"] for row in rows)
            assert all(row["special_expense"] == 0 for row in rows)   # Special Expense is company level
        assert call("GET", "/budget/special-expenses", params=PERIOD).status_code == 403
        assert call("POST", "/budget/special-expenses", json={"expense_date": DAY, "category_id": rows[0]["category_id"], "amount": 5, "note": NOTE}).status_code == 403
    finally:
        LOOP.run_until_complete(client.aclose())
