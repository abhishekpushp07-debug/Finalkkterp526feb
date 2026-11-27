"""Cash Day Book (owner 2026-11-27): site-wise cash in/out with wallet, whom and purpose; transfers apart; cheques in."""
import pytest

from tests import test_cash_rules_lender_iter281 as base
from deps import raw_db
from cash_day_book import cash_day_book
from supplier_settlement import money

w = base.w   # shared module fixture (WA2606 owner)
FROM, TO = "2026-11-01", "2026-11-30"


@pytest.fixture(scope="module")
def book(w):
    r = w["call"]("GET", f"/reports/cash-day-book?date_from={FROM}&date_to={TO}")
    assert r.status_code == 200, r.text
    return r.json()


def test_every_wallet_balances_and_totals_add_up(book):
    for wl in book["wallets"]:
        assert money(wl["opening"] + wl["cash_in"] - wl["cash_out"] + wl["transfer_in"] - wl["transfer_out"]) == wl["closing"], wl
    s, segs = book["summary"], book["segments"]
    assert s["cash_in"] == money(sum(g["cash_in"] for g in segs)) and s["cash_out"] == money(sum(g["cash_out"] for g in segs))
    assert s["net_cash"] == money(s["cash_in"] - s["cash_out"])
    assert s["closing"] == money(s["opening"] + s["cash_in"] - s["cash_out"])   # no money outside wallets in WA2606 this month
    assert s["transfers"] == money(sum(t["amount"] for t in book["transfers"])) and s["transfer_count"] == 2
    assert all(r["kind"] != "Transfer" and "WALLET_TRANSFER" not in r["kind"] for g in segs for r in g["rows"])   # transfers never in site cash


def test_rows_say_wallet_whom_and_purpose(book):
    rows = [r for g in book["segments"] for r in g["rows"]]
    kinds = {r["kind"] for r in rows}
    assert {"Kharch", "Loan cash mila", "Loan kisht", "Staff advance", "Salary", "Govt receipt (cheque)"} <= kinds, kinds
    loan = next(r for r in rows if r["kind"] == "Loan cash mila")
    assert loan["direction"] == "in" and loan["wallet"] == "WK Factory Cash" and loan["whom"].startswith("TEST28")
    kharch = next(r for r in rows if r["kind"] == "Kharch")
    assert kharch["direction"] == "out" and kharch["whom"] != "—" and kharch["purpose"] != "—"
    cheque = next(r for r in rows if r["kind"] == "Govt receipt (cheque)")
    assert cheque["mode"] == "Cheque" and cheque["direction"] == "in"


def test_cheque_in_is_net_cheque_amount(w, book):
    q = {"company_id": w["cid"], "receipt_date": {"$gte": FROM, "$lte": TO}}
    net = w["run"](raw_db.govt_receipts.aggregate([{"$match": q}, {"$group": {"_id": None, "n": {"$sum": "$net_amount"}}}]).to_list(1))
    p2 = w["run"](raw_db.p2_receipts.aggregate([{"$match": {**q, "mode": {"$ne": "cash"}}}, {"$group": {"_id": None, "n": {"$sum": "$amount_received"}}}]).to_list(1))
    assert book["summary"]["cheque_in"] == money((net[0]["n"] if net else 0) + (p2[0]["n"] if p2 else 0))


def test_site_filter_keeps_only_that_site(w, book):
    site = next(g for g in book["segments"] if g["site_id"])
    r = w["call"]("GET", f"/reports/cash-day-book?date_from={FROM}&date_to={TO}&site_ids={site['site_id']}").json()
    assert [g["site_id"] for g in r["segments"]] == [site["site_id"]]
    assert r["segments"][0]["cash_out"] == site["cash_out"]


def test_one_day_is_a_slice(w, book):
    day = next(r["date"] for g in book["segments"] for r in g["rows"])
    r = w["call"]("GET", f"/reports/cash-day-book?date_from={day}&date_to={day}").json()
    assert r["period"] == {"from": day, "to": day}
    assert all(row["date"] == day for g in r["segments"] for row in g["rows"])


def test_others_see_only_their_wallets_and_need_the_permission(w):
    checker = w["run"](raw_db.users.find_one({"company_id": w["cid"], "phone": "9111102607"}, {"_id": 0}))
    from auth import create_access_token
    h = {"Authorization": "Bearer " + create_access_token({"user_id": checker["id"], "company_id": w["cid"], "pv": checker.get("pin_version", 0)})}
    from tests.inprocess_loop import LOOP
    import httpx, server
    async def get():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t") as c:
            return await c.get(f"/api/reports/cash-day-book?date_from={FROM}&date_to={TO}", headers=h)
    assert LOOP.run_until_complete(get()).status_code == 403   # not ticked in Role Access yet
    grant = w["run"](raw_db.wallet_access.find_one({"company_id": w["cid"], "user_id": checker["id"]}, {"_id": 0})) or {}
    seen = set(grant.get("wallet_ids") or []) & set(grant.get("balance_wallet_ids") or [])
    person = {**checker, "is_owner": False, "is_super_admin": False, "permission_keys": ["reports.cash_day_book.view"]}
    book = w["run"](cash_day_book(person, FROM, TO))
    assert {x["wallet_id"] for x in book["wallets"]} <= seen and not book["scope"]["all_wallets"]
    assert all(r["mode"] == "Cash" and r["wallet_id"] in seen for g in book["segments"] for r in g["rows"])   # no cheques / outside cash without those rights
    assert "WK Factory Cash" not in {x["wallet"] for x in book["wallets"]}
