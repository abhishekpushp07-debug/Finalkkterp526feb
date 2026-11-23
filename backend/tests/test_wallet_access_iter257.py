"""Wallet Access (owner rule 2026-11-24): a person who is not owner / Super Admin sees only the wallets ticked for them,
a balance only where ticked, never the Factory Cash Wallet; short cash is reported without any amount.

In-process against the preview database, company WA2606 (wallet test company). The checker's grant is restored at the end."""
import os
import sys

import httpx
import pytest

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402

CODE, OWNER, CHECKER = "WA2606", "9111102606", "9111102607"
SHORT, FACTORY_SHORT = "Rakam chune hue wallet ke balance se zyada hai.", "Factory Wallet me paisa bahut kam hai."


@pytest.fixture(scope="module")
def loop():
    from tests.inprocess_loop import LOOP
    return LOOP


@pytest.fixture(scope="module")
def world(loop):
    async def build():
        company = await raw_db.companies.find_one({"code": CODE}, {"_id": 0, "id": 1})
        people = {u["phone"]: u async for u in raw_db.users.find({"company_id": company["id"]}, {"_id": 0})}
        heads = {phone: {"Authorization": "Bearer " + create_access_token(
            {"user_id": u["id"], "company_id": company["id"], "pv": u.get("pin_version", 0)})} for phone, u in people.items()}
        wallets = {("FACTORY" if w.get("is_factory_cash") else w["wallet_type"]): w
                   async for w in raw_db.roznamcha_wallets.find({"company_id": company["id"], "active": True}, {"_id": 0})}
        site = await raw_db.sites.find_one({"company_id": company["id"], "name": "WK Site A"}, {"_id": 0, "id": 1})
        saved = await raw_db.wallet_access.find_one({"company_id": company["id"], "user_id": people[CHECKER]["id"]}, {"_id": 0})
        return {"cid": company["id"], "people": people, "heads": heads, "wallets": wallets, "site": site["id"], "saved": saved}
    data = loop.run_until_complete(build())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=60)
    data["call"] = lambda method, path, who, **kw: loop.run_until_complete(client.request(method, "/api" + path, headers=data["heads"][who], **kw))
    yield data

    async def restore():
        key = {"company_id": data["cid"], "user_id": data["people"][CHECKER]["id"]}
        before = data["saved"] or {}   # no row before = nothing ticked: put that back (never a hard delete)
        await raw_db.wallet_access.update_one(key, {"$set": {"wallet_ids": before.get("wallet_ids") or [],
                                                             "balance_wallet_ids": before.get("balance_wallet_ids") or []}}, upsert=True)
        await client.aclose()
    loop.run_until_complete(restore())


def give(world, use=(), balance=()):
    r = world["call"]("PUT", f"/wallet-access/{world['people'][CHECKER]['id']}", OWNER,
                      json={"wallet_ids": [world["wallets"][k]["id"] for k in use], "balance_wallet_ids": [world["wallets"][k]["id"] for k in balance]})
    assert r.status_code == 200, r.text
    return r.json()


def listed(world, who):
    r = world["call"]("GET", "/roznamcha/wallets", who)
    assert r.status_code == 200, r.text
    return {w["id"]: w for w in r.json()["wallets"]}, r.json()


def test_owner_sees_every_wallet_with_balance(world):
    wallets, body = listed(world, OWNER)
    assert {world["wallets"][k]["id"] for k in ("FACTORY", "STAFF", "SITE")} <= set(wallets)
    assert all(w["current_balance"] is not None and w["balance_hidden"] is False for w in wallets.values())
    assert body["can_manage_access"] is True


def test_nothing_is_visible_until_the_owner_ticks(world):
    give(world)
    wallets, body = listed(world, CHECKER)
    assert wallets == {} and body["can_manage_access"] is False and body["low_count"] == 0
    assert world["call"]("GET", "/daily-kharch/options", CHECKER).json()["wallets"] == []
    assert world["call"]("GET", f"/roznamcha/wallets/{world['wallets']['STAFF']['id']}", CHECKER).status_code == 403
    assert world["call"]("GET", f"/roznamcha/ledger/{world['wallets']['STAFF']['id']}", CHECKER).status_code == 403


def test_ticked_wallet_is_usable_but_its_balance_stays_hidden(world):
    give(world, use=("STAFF", "SITE"), balance=("STAFF",))
    wallets, _ = listed(world, CHECKER)
    staff, site = wallets[world["wallets"]["STAFF"]["id"]], wallets[world["wallets"]["SITE"]["id"]]
    assert set(wallets) == {staff["id"], site["id"]}
    assert staff["balance_hidden"] is False and staff["current_balance"] is not None
    assert site["balance_hidden"] is True and site["current_balance"] is None and site["opening_balance"] is None and site["is_low"] is False
    options = {w["id"]: w for w in world["call"]("GET", "/daily-kharch/options", CHECKER).json()["wallets"]}
    assert options[staff["id"]]["balance"] is not None and options[site["id"]]["balance"] is None
    ledger = world["call"]("GET", f"/roznamcha/ledger/{site['id']}", CHECKER).json()
    assert ledger["balance_hidden"] is True and ledger["summary"]["current_balance"] is None
    assert all(e["created_by"] == world["people"][CHECKER]["id"] and e["running_balance"] is None for e in ledger["entries"])
    full = world["call"]("GET", f"/roznamcha/ledger/{staff['id']}", CHECKER).json()
    assert full["summary"]["current_balance"] is not None and not full.get("balance_hidden")


def test_factory_wallet_is_never_given_or_seen(world):
    factory = world["wallets"]["FACTORY"]["id"]
    r = world["call"]("PUT", f"/wallet-access/{world['people'][CHECKER]['id']}", OWNER, json={"wallet_ids": [factory], "balance_wallet_ids": []})
    assert r.status_code == 409 and "Factory" in r.json()["detail"]
    wallets, _ = listed(world, CHECKER)
    assert factory not in wallets
    assert world["call"]("GET", f"/roznamcha/ledger/{factory}", CHECKER).status_code == 403
    status = world["call"]("GET", "/roznamcha/factory-cash", CHECKER).json()
    assert status["balance"] is None and status["wallet"]["name"]
    assert world["call"]("GET", "/roznamcha/factory-cash", OWNER).json()["balance"] is not None
    low = world["call"]("GET", "/roznamcha/low-limit", CHECKER).json()
    assert all(w["id"] != factory for w in low["low_wallets"])


def test_short_cash_messages_never_show_an_amount(world):
    give(world, use=("STAFF", "SITE"), balance=("STAFF",))
    site, staff = world["wallets"]["SITE"], world["wallets"]["STAFF"]
    today = __import__("datetime").date.today().isoformat()
    body = {"wallet_id": site["id"], "amount": 99999999, "entry_date": today, "site_id": world["site"], "spend_type": "category",
            "paid_to_name": "Test", "remarks": "wallet access test", "payment_mode": "cash"}
    cats = world["call"]("GET", "/roznamcha/kharch-categories", CHECKER).json()["categories"]
    body["kharch_category_id"] = next(c["id"] for c in cats if not c.get("individual_only"))
    hidden = world["call"]("POST", "/roznamcha/expense", CHECKER, json=body)
    assert hidden.status_code == 409 and hidden.json()["detail"] == SHORT
    seen = world["call"]("POST", "/roznamcha/expense", CHECKER, json={**body, "wallet_id": staff["id"]})
    assert seen.status_code == 409 and "₹" in seen.json()["detail"]          # own balance: the amount left is still told
    moved = world["call"]("POST", "/roznamcha/transfer", CHECKER, json={"from_wallet_id": site["id"], "to_wallet_id": staff["id"],
                                                                         "amount": 99999999, "entry_date": today})
    assert moved.status_code == 409 and moved.json()["detail"] == SHORT
    owner = world["call"]("POST", "/roznamcha/transfer", OWNER, json={"from_wallet_id": site["id"], "to_wallet_id": staff["id"],
                                                                       "amount": 99999999, "entry_date": today})
    assert owner.status_code == 409 and "Available" in owner.json()["detail"]


def test_factory_short_cash_says_only_that_it_is_low(world, loop):
    from factory_cash import check_wallet_cash
    from fastapi import HTTPException
    factory = world["wallets"]["FACTORY"]
    today = __import__("datetime").date.today().isoformat()
    for phone, expect in ((CHECKER, lambda d: d == FACTORY_SHORT), (OWNER, lambda d: "Available" in d)):
        person = {**world["people"][phone], "is_super_admin": bool(world["people"][phone].get("is_owner")), "permission_keys": []}
        with pytest.raises(HTTPException) as stop:
            loop.run_until_complete(check_wallet_cash(person, factory, 99999999, today))
        assert stop.value.status_code == 409 and expect(stop.value.detail), stop.value.detail


def test_a_wallet_not_ticked_cannot_be_used(world):
    give(world, use=("STAFF",))
    site = world["wallets"]["SITE"]
    today = __import__("datetime").date.today().isoformat()
    r = world["call"]("POST", "/roznamcha/transfer", CHECKER, json={"from_wallet_id": world["wallets"]["STAFF"]["id"], "to_wallet_id": site["id"],
                                                                     "amount": 1, "entry_date": today})
    assert r.status_code == 403 and "diya nahi" in r.json()["detail"]


def test_only_owner_or_super_admin_sets_wallet_access(world):
    assert world["call"]("GET", "/wallet-access", CHECKER).status_code == 403
    r = world["call"]("PUT", f"/wallet-access/{world['people'][CHECKER]['id']}", CHECKER, json={"wallet_ids": [world["wallets"]["SITE"]["id"]]})
    assert r.status_code == 403
    board = world["call"]("GET", "/wallet-access", OWNER).json()
    assert all(not w.get("is_factory_cash") for w in board["wallets"]) and board["factory_wallet"]["id"] == world["wallets"]["FACTORY"]["id"]
    people = {p["phone"]: p for p in board["people"]}
    assert people[OWNER]["sees_all"] is True and people[CHECKER]["sees_all"] is False
    bad = world["call"]("PUT", f"/wallet-access/{world['people'][CHECKER]['id']}", OWNER,
                        json={"wallet_ids": [], "balance_wallet_ids": [world["wallets"]["SITE"]["id"]]})
    assert bad.status_code == 400


def test_wallet_reports_cover_only_ticked_wallets(world, loop):
    """The checker has no wallet-report right in this company, so the report reader is called the way the route calls it."""
    from routers.roznamcha_reports import scoped_filters
    from wallet_report_views import wallet_view
    give(world, use=("STAFF", "SITE"), balance=("STAFF",))
    blank = {k: None for k in ("site_ids", "staff_ids", "wallet_type", "categories", "date_from", "date_to", "keyword", "amount_min", "amount_max")}

    def names(phone):
        person = {**world["people"][phone], "is_super_admin": bool(world["people"][phone].get("is_owner")), "permission_keys": []}
        async def run():
            return await wallet_view("wallet-balances", person, await scoped_filters(person, blank))
        return {r["wallet_name"] for r in loop.run_until_complete(run())["data"]}
    assert names(CHECKER) == {world["wallets"]["STAFF"]["name"]}
    owner = names(OWNER)
    assert world["wallets"]["FACTORY"]["name"] in owner and len(owner) >= 3
