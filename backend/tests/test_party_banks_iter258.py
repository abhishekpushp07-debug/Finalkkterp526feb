"""Party bank accounts (owner rule 2026-11-24): several accounts per party with exactly one main; optional on Payment and Bill;
a saved payment / bill keeps its own copy of the chosen account.

In-process against the preview database, test company WA2606. Entries made here stay in that fictional company (no deletes)."""
import os
import sys
import uuid

import httpx
import pytest

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402

CODE, OWNER, CHECKER, PARTY = "WA2606", "9111102606", "9111102607", "TEST PB Supplier"
A1 = {"banking_name": "Ramesh Traders", "bank_name": "SBI", "account_no": "1111 2222 3333", "ifsc": "sbin0001234"}
A2 = {"banking_name": "Ramesh Kumar (HUF)", "bank_name": "HDFC", "account_no": "50100444455556", "ifsc": "HDFC0000123", "is_main": True}


@pytest.fixture(scope="module")
def loop():
    from tests.inprocess_loop import LOOP
    return LOOP


@pytest.fixture(scope="module")
def world(loop):
    async def build():
        company = await raw_db.companies.find_one({"code": CODE}, {"_id": 0, "id": 1})
        cid = company["id"]
        heads = {u["phone"]: {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}
                 async for u in raw_db.users.find({"company_id": cid}, {"_id": 0})}
        site = await raw_db.sites.find_one({"company_id": cid, "name": "WK Site A"}, {"_id": 0, "id": 1})
        bank = await raw_db.bank_accounts.find_one({"company_id": cid, "status": "active"}, {"_id": 0, "id": 1})
        item = await raw_db.items.find_one({"company_id": cid, "name": "OPC WK"}, {"_id": 0, "id": 1, "category_id": 1})
        kind = await raw_db.payment_types.find_one({"company_id": cid, "is_active": True, "name": "Supplier Payment"}, {"_id": 0, "code": 1})
        return {"cid": cid, "heads": heads, "site": site["id"], "bank": bank["id"], "item": item, "kind": kind["code"]}
    data = loop.run_until_complete(build())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=60)
    data["call"] = lambda method, path, who=OWNER, **kw: loop.run_until_complete(client.request(method, "/api" + path, headers=data["heads"][who], **kw))
    yield data
    loop.run_until_complete(client.aclose())


@pytest.fixture(scope="module")
def party(world):
    """One fictional supplier, reused across runs; each run starts it with the same two accounts (second one main)."""
    found = world["call"]("GET", "/parties", params={"party_type": "supplier", "search": PARTY}).json()["data"]
    body = {"party_type": "supplier", "name": PARTY, "item_category_ids": [world["item"]["category_id"]], "bank_accounts": [A1, A2]}
    if found:
        r = world["call"]("PUT", f"/parties/{found[0]['id']}", json=body)
    else:
        r = world["call"]("POST", "/parties", json=body)
    assert r.status_code == 200, r.text
    return r.json()["party"]


def accounts(world, party_id, who=OWNER):
    r = world["call"]("GET", f"/parties/{party_id}/bank-accounts", who)
    assert r.status_code == 200, r.text
    return r.json()["accounts"]


def pay(world, party, **extra):
    body = {"payment_date": "2026-11-20", "payment_type": world["kind"], "site_id": world["site"], "party_id": party["id"], "party_type": "supplier",
            "bank_account_id": world["bank"], "is_cash": False, "amount": 11, "reference_no": f"PB-{uuid.uuid4().hex[:8]}", **extra}
    return world["call"]("POST", "/payments", json=body)


def test_several_accounts_one_main_and_old_fields_follow_main(world, party):
    rows = party["bank_accounts"]
    assert [a["is_main"] for a in rows] == [False, True]
    assert rows[0]["account_no"] == "111122223333" and rows[0]["ifsc"] == "SBIN0001234"     # spaces removed, IFSC upper-case
    assert (party["bank_name"], party["bank_account_no"], party["bank_ifsc"]) == ("HDFC", "50100444455556", "HDFC0000123")
    assert len(accounts(world, party["id"])) == 2


def test_bad_rows_are_refused(world, party):
    base = {"party_type": "supplier", "name": PARTY, "item_category_ids": [world["item"]["category_id"]]}
    for rows, word in (([A1, {**A1, "banking_name": "Other"}], "do baar"), ([{**A1, "ifsc": "BAD"}], "IFSC"),
                       ([{**A1, "bank_name": ""}], "Bank ka naam"), ([{**A1, "account_no": "12"}], "Account no.")):
        r = world["call"]("PUT", f"/parties/{party['id']}", json={**base, "bank_accounts": rows})
        assert r.status_code == 400 and word in r.json()["detail"], r.text
    assert len(accounts(world, party["id"])) == 2


def test_party_form_without_bank_details_keeps_accounts(world, party):
    r = world["call"]("PUT", f"/parties/{party['id']}", json={"party_type": "supplier", "name": PARTY, "phone": None,
                                                             "item_category_ids": [world["item"]["category_id"]]})
    assert r.status_code == 200, r.text
    saved = r.json()["party"]
    assert len(saved["bank_accounts"]) == 2 and saved["bank_account_no"] == "50100444455556"


def test_add_from_payment_form_and_main_switch(world, party):
    new = {"banking_name": "Ramesh Traders CC", "bank_name": "PNB", "account_no": f"77{uuid.uuid4().int % 10**10:010d}", "ifsc": "PUNB0123400"}
    r = world["call"]("POST", f"/parties/{party['id']}/bank-accounts", json=new)
    assert r.status_code == 200, r.text
    assert r.json()["account"]["is_main"] is False                       # a main already exists
    assert world["call"]("POST", f"/parties/{party['id']}/bank-accounts", json=new).status_code == 400   # same account twice
    r = world["call"]("POST", f"/parties/{party['id']}/bank-accounts", json={**new, "account_no": new["account_no"] + "9", "is_main": True})
    assert r.status_code == 200, r.text
    rows = accounts(world, party["id"])
    assert [a["is_main"] for a in rows].count(True) == 1 and rows[-1]["is_main"] is True
    saved = world["call"]("GET", f"/parties/{party['id']}").json()["party"]
    assert saved["bank_name"] == "PNB"                                   # old single-account fields follow the new main


def test_payment_keeps_its_own_copy(world, party):
    chosen = accounts(world, party["id"])[0]
    r = pay(world, party, party_bank_account_id=chosen["id"])
    assert r.status_code == 200, r.text
    payment = r.json()["payment"]
    assert payment["party_bank"] == {k: chosen[k] for k in ("id", "banking_name", "bank_name", "account_no", "ifsc")}
    # the master changes afterwards: the saved payment still shows what was chosen that day
    rows = [{**a, "banking_name": "Changed Later"} if a["id"] == chosen["id"] else a for a in accounts(world, party["id"])]
    r = world["call"]("PUT", f"/parties/{party['id']}", json={"party_type": "supplier", "name": PARTY, "item_category_ids": [world["item"]["category_id"]],
                                                             "bank_accounts": rows})
    assert r.status_code == 200, r.text
    again = world["call"]("GET", f"/payments/{payment['id']}").json()["payment"]
    assert again["party_bank"]["banking_name"] == "Ramesh Traders"


def test_party_account_is_optional_and_cash_has_none(world, party):
    r = pay(world, party)
    assert r.status_code == 200 and r.json()["payment"]["party_bank"] is None, r.text
    r = pay(world, party, party_bank_account_id="not-an-account")
    assert r.status_code == 400 and "master me nahi mila" in r.json()["detail"], r.text


def test_bill_carries_both_optional_accounts(world, party, monkeypatch):
    import bill_switch

    async def switched_on(_cid):
        return True
    monkeypatch.setattr(bill_switch, "direct_bill_on", switched_on)  # owner has switched direct New Bill on (OFF by default since 2026-11-27)
    chosen = accounts(world, party["id"])[0]
    line = {"item_id": world["item"]["id"], "item_name": "OPC WK", "unit": "bgwk", "quantity": 1, "rate": 10, "amount": 10, "tax_percent": 0, "tax_amount": 0, "total_amount": 10}
    body = {"bill_date": "2026-11-20", "bill_type": "supplier_bill", "site_id": world["site"], "party_id": party["id"], "party_type": "supplier",
            "line_items": [line], "challan_refs": [], "party_bank_account_id": chosen["id"], "pay_from_bank_account_id": world["bank"]}
    r = world["call"]("POST", "/bills", json=body)
    assert r.status_code == 200, r.text
    bill = world["call"]("GET", f"/bills/{r.json()['bill']['id']}").json()["bill"]
    assert bill["party_bank"]["id"] == chosen["id"] and bill["pay_from_bank_account_id"] == world["bank"] and bill["pay_from_bank_name"]
    plain = world["call"]("POST", "/bills", json={**body, "party_bank_account_id": None, "pay_from_bank_account_id": None})
    assert plain.status_code == 200, plain.text
    plain = world["call"]("GET", f"/bills/{plain.json()['bill']['id']}").json()["bill"]
    assert plain["party_bank"] is None and plain["pay_from_bank_account_id"] is None
    bad = world["call"]("POST", "/bills", json={**body, "pay_from_bank_account_id": "not-a-bank"})
    assert bad.status_code == 400, bad.text


def test_person_without_party_master_right_cannot_add_account(world, party):
    r = world["call"]("POST", f"/parties/{party['id']}/bank-accounts", CHECKER, json={**A1, "account_no": "999900001111"})
    assert r.status_code == 403, r.text
