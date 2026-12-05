"""Iter 396: Phase 3 opening balance Rejected rule (ST7301, new TEST masters; ~2 min, two 31 s Checking rounds).
A final Rejected posted opening counts nowhere: its native entries are withdrawn (bank / wallet / party figure, loan / FD basis, loan
interest opening, stock movement, staff advance) or it leaves its readers (government, supplier retention, salary arrears). The final
Reject waits while something stands on it (wallet money spent, stock used). Edit posts it again with corrected figures (same date).
A Rejected opening cannot be verified, posted or settled. Stock and wallet money are put back as found."""
import time
import uuid
from datetime import date, timedelta

import pytest
from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY, _db

API = f"{BASE_URL}/api"
TAG = f"T396{uuid.uuid4().hex[:5].upper()}"
LATER = (date.fromisoformat(TODAY) + timedelta(days=365)).isoformat()


def call(method, url, **kw):
    for attempt in range(2):
        r = method(url, timeout=120, **kw)
        if r.status_code < 500 or "Worker" not in r.text or attempt:
            return r
        time.sleep(3)


def ok(r):
    assert r.status_code == 200, (r.status_code, r.text[:400])
    return r.json()


def one(collection, eid):
    async def go(db):
        return await db[collection].find_one({"id": eid}, {"_id": 0})
    return _db(go)


def free_govt_site(cid, candidates):
    """A site + component with no live Govt opening (one live Govt opening per site + component)."""
    async def go(db):
        rows = await db.opening_balances.find({"company_id": cid, "kind": "government", "status": {"$in": ["draft", "posted"]},
                                               "checked_status": {"$ne": "rejected"}}, {"_id": 0, "entity_id": 1, "component": 1}).to_list(None)
        taken = {(r["entity_id"], r.get("component")) for r in rows}
        return next(((s, c) for s in candidates for c in ("retention", "tds", "gst", "other") if (s, c) not in taken), None)
    return _db(go)


def verify(person, module, eid, status, comment):
    return call(person.post, f"{API}/checking/{module}/{eid}/verify", json={"checked_status": status, "checkbox_confirmed": True, "comment": comment})


def opening(owner, kind, entity, amount, post=True, **extra):
    body = {"kind": kind, "entity_id": entity, "effective_date": TODAY, "amount": amount, "direction": "credit",
            "reference": f"TEST {TAG} {kind}", "notes": f"TEST {TAG}", **extra}
    entry = ok(call(owner.post, f"{API}/opening-balances", json=body, headers={"Idempotency-Key": str(uuid.uuid4())}))["entry"]
    if post:
        entry = ok(call(owner.post, f"{API}/opening-balances/{entry['id']}/post", json={"confirmed": True}))["entry"]
    return entry


def edit(owner, entry, amount, **extra):
    body = {"site_id": entry.get("site_id"), "effective_date": entry["effective_date"], "amount": amount, "direction": "credit",
            "reference": f"TEST {TAG} fixed", "notes": f"TEST {TAG}", "component": entry.get("component", "other"),
            "retention_basis": entry.get("retention_basis", "earned"), "unit": entry.get("unit"), **extra}
    return call(owner.put, f"{API}/opening-balances/{entry['id']}", json=body)


def stock_qty(owner, site, item):
    rows = ok(call(owner.get, f"{API}/site-transfers/available-stock/{site}"))["items"]
    return round(sum(r["available_quantity"] for r in rows if r["item_id"] == item), 4)


def party(owner, kind, site, name):
    body = {"party_type": kind, "name": f"TEST {TAG} {name}", "phone": f"9{uuid.uuid4().int % 10**9:09d}", "assigned_site_id": site}
    r = ok(call(owner.post, f"{API}/parties", json=body))
    return r.get("party") or r


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    sites = ok(call(owner.get, f"{API}/sites"))
    sites = {s["name"]: s["id"] for s in (sites.get("sites", sites) if isinstance(sites, dict) else sites)}
    site, other = sites["S1 Site"], sites["S1 Site 230741"]
    fx = {"owner": owner, "first": first, "second": second, "site": site, "other": other, "o": {}}
    o = fx["o"]
    # masters
    bank = ok(call(owner.post, f"{API}/bank-accounts", json={"bank_name": f"TEST {TAG} Bank", "account_name": f"TEST {TAG}", "ifsc_code": "SBIN0001700",
                                                                 "account_no": f"396{uuid.uuid4().int % 10**8:08d}", "branch": "HQ", "opening_balance": 0}))["account"]
    staff1, staff2 = party(owner, "staff", site, "Staff1"), party(owner, "staff", site, "Staff2")
    w1 = ok(call(owner.post, f"{API}/roznamcha/wallets", json={"wallet_type": "STAFF", "owner_id": staff1["id"], "name": f"TEST {TAG} W1", "opening_balance": 0}))
    w2 = ok(call(owner.post, f"{API}/roznamcha/wallets", json={"wallet_type": "STAFF", "owner_id": staff2["id"], "name": f"TEST {TAG} W2", "opening_balance": 0}))
    w1, w2 = w1.get("wallet", w1), w2.get("wallet", w2)
    supplier = party(owner, "supplier", site, "Supplier")
    lender = party(owner, "lender", site, "Lender")
    loan = ok(call(owner.post, f"{API}/loans-v2", json={"lender_type": "PARTY", "lender_party_id": lender["id"], "loan_name": f"TEST {TAG} Loan",
        "start_date": TODAY, "principal_amount": 1000, "principal_basis": "drawdowns", "interest_rate": 0, "interest_frequency": "MONTHLY",
        "repayment_type": "INTEREST_ONLY", "day_count_convention": "ACTUAL/365", "tenure_months": 12, "site_id": site}))["loan"]
    fd = ok(call(owner.post, f"{API}/fd-bg/fd", json={"site_id": site, "bank_account_id": bank["id"], "fd_number": f"TEST{TAG}FD", "principal_amount": 500,
                                                      "start_date": TODAY, "maturity_date": LATER, "funding_basis": "record_only"}))["fd"]
    salary_staff = ok(call(owner.post, f"{API}/salary-v2/staff", json={"name": f"TEST {TAG} Payroll", "phone": f"95{uuid.uuid4().int % 10**8:08d}",
        "designation": "Worker", "joining_date": TODAY, "salary_type": "monthly", "base_salary": 0, "status": "active",
        "site_allocations": [{"site_id": site, "allocation_pct": 100, "effective_from": TODAY}], "masters_party_id": staff1["id"]}))["staff"]
    stock_row = next(r for r in ok(call(owner.get, f"{API}/site-transfers/available-stock/{site}"))["items"] if not r["source_wp_stage_id"])
    category = one("items", stock_row["item_id"]).get("category_id")
    items = [ok(call(owner.post, f"{API}/items", json={"name": f"TEST {TAG} Item{i}", "unit": "bag", "category_id": category})) for i in (1, 2)]
    items = [i.get("item", i) for i in items]
    fx.update(bank=bank, w1=w1, w2=w2, supplier=supplier, loan=loan, fd=fd, items=items, staff1=staff1)
    # openings
    o["bank"] = opening(owner, "bank", bank["id"], 1000)
    o["w1"] = opening(owner, "wallet", w1["id"], 500)
    o["w2"] = opening(owner, "wallet", w2["id"], 300)
    o["party"] = opening(owner, "party", supplier["id"], 700, site_id=site)
    o["stock1"] = opening(owner, "stock", items[0]["id"], 1000, site_id=site, quantity=10, unit="bag")
    o["stock2"] = opening(owner, "stock", items[1]["id"], 500, site_id=site, quantity=5, unit="bag")
    o["advance"] = opening(owner, "staff_advance", staff2["id"], 200, site_id=site)
    o["arrears"] = opening(owner, "salary_arrears", salary_staff["id"], 300, site_id=site)
    o["retention"] = opening(owner, "supplier_retention", supplier["id"], 100, site_id=site)
    govt_site = free_govt_site(one("sites", site)["company_id"], [site, other, *sites.values()])
    if govt_site:
        o["govt"] = opening(owner, "government", govt_site[0], 150, site_id=govt_site[0], component=govt_site[1], retention_basis="earned")
    o["loan"] = opening(owner, "loan", loan["id"], 1000)
    o["interest"] = opening(owner, "loan_interest_due", loan["id"], 200)
    o["fd"] = opening(owner, "fd", fd["id"], 500)
    o["draft"] = opening(owner, "party", party(owner, "supplier", site, "Draft")["id"], 50, post=False, site_id=site)
    # things that stand on two openings: W1 money spent, stock1 sent away
    ok(call(owner.post, f"{API}/roznamcha/transfer", json={"from_wallet_id": w1["id"], "to_wallet_id": w2["id"], "amount": 400, "entry_date": TODAY,
                                                           "narration": f"TEST {TAG} spend"}))
    line = {"item_id": items[0]["id"], "item_name": items[0]["name"], "unit": "bag", "quantity": 4}
    fx["move"] = ok(call(owner.post, f"{API}/site-transfers", json={"transfer_date": TODAY, "source_site_id": site, "destination_site_id": other,
                                                                   "remarks": f"TEST {TAG}", "line_items": [line]}))["transfer"]["id"]
    for action in ("approve", "dispatch"):
        ok(call(owner.post, f"{API}/site-transfers/{fx['move']}/{action}", json={}))
    fx["answers"] = {}
    for person, round_ in ((first, 1), (second, 2)):
        sid = str(uuid.uuid4())
        for entry in o.values():
            ok(call(person.post, f"{API}/checking/opening_balances/{entry['id']}/open", json={"page_session_id": sid}))
        time.sleep(31)
        for key, entry in o.items():
            fx["answers"][(round_, key)] = verify(person, "opening_balances", entry["id"], "rejected", f"TEST {TAG} reject round {round_}")
    return fx


def test_every_first_reject_is_second_opinion(env):
    for key in env["o"]:
        assert env["answers"][(1, key)].status_code == 200, (key, env["answers"][(1, key)].text[:300])


def test_final_reject_waits_where_something_stands_on_it(env):
    for key, word in (("w1", "kharch"), ("stock1", "use")):
        r = env["answers"][(2, key)]
        assert r.status_code == 409 and "Final Reject tab tak ruka" in r.text and word in r.text, (key, r.text[:300])
        assert one("opening_balances", env["o"][key]["id"])["checked_status"] == "flagged"


def test_final_rejects_withdraw_native_entries(env):
    o = env["o"]
    for key in o:
        if key not in ("w1", "stock1"):
            assert env["answers"][(2, key)].status_code == 200, (key, env["answers"][(2, key)].text[:300])
            entry = one("opening_balances", o[key]["id"])
            assert entry["checked_status"] == "rejected" and (entry["status"] == "draft" or entry.get("withdrawn_at")), (key, entry)
    bank, w2, supplier = one("bank_accounts", env["bank"]["id"]), one("roznamcha_wallets", env["w2"]["id"]), one("parties", env["supplier"]["id"])
    assert bank["opening_balance"] == 0 and not bank.get("opening_events") and not bank.get("source_opening_balance_id")
    assert w2["opening_balance"] == 0 and w2["current_balance"] == 400     # only the 400 it received
    assert supplier["opening_balance"] == 0 and not supplier.get("opening_events")
    loan, fd = one("loans_v2", env["loan"]["id"]), one("fd_master", env["fd"]["id"])
    assert loan["principal_basis"] == "drawdowns" and not loan.get("opening_events") and not loan.get("interest_openings")
    assert fd["funding_basis"] == "record_only" and not fd.get("opening_events")
    move = one("stock_transactions", o["stock2"]["native_source_id"])
    assert move["checked_status"] == "rejected" and move["source_rejected"]
    assert stock_qty(env["owner"], env["site"], env["items"][1]["id"]) == 0
    assert one("staff_advances", o["advance"]["id"])["checked_status"] == "rejected"


def test_bank_book_and_positions_leave_it_out(env):
    owner = env["owner"]
    banks = ok(call(owner.get, f"{API}/reports/bank-book", params={"bank_account_id": env["bank"]["id"], "from_date": TODAY, "to_date": TODAY}))["banks"]
    assert not banks or float(banks[0].get("closing_balance") or 0) == 0, banks
    pos = ok(call(owner.get, f"{API}/opening-balances/{env['o']['arrears']['id']}/position"))
    assert pos["remaining"] == 0 and pos.get("effective") is False
    if "govt" not in env["o"]:
        pytest.skip("every site already has a live Govt opening")
    r = call(owner.get, f"{API}/govt-receipts/{env['o']['govt']['id']}/position")
    assert r.status_code == 409 and "Rejected" in r.text, r.text[:300]


def test_rejected_opening_cannot_be_verified_posted_or_settled(env):
    owner, o = env["owner"], env["o"]
    r = call(owner.post, f"{API}/opening-balances/{o['party']['id']}/verify", json={})
    assert r.status_code == 409 and "Edit" in r.text, r.text[:300]
    r = call(owner.post, f"{API}/opening-balances/{o['w1']['id']}/verify", json={})
    assert r.status_code == 409 and "2nd Opinion" in r.text, r.text[:300]
    r = call(owner.post, f"{API}/opening-balances/{o['draft']['id']}/post", json={"confirmed": True})
    assert r.status_code == 409 and "Edit" in r.text, r.text[:300]
    r = call(owner.post, f"{API}/opening-balances/{o['arrears']['id']}/settlements",
             json={"action": "pay", "amount": 10, "date": TODAY, "bank_account_id": env["bank"]["id"], "reference": "TEST pay", "reason": "TEST pay"})
    assert r.status_code == 409 and "Edit" in r.text, r.text[:300]


def test_edit_posts_the_corrected_opening_again(env):
    owner, o = env["owner"], env["o"]
    got = ok(edit(owner, o["bank"], 1200))["entry"]
    assert got["checked_status"] == "unchecked" and not got.get("withdrawn_at") and got["amount"] == 1200
    bank = one("bank_accounts", env["bank"]["id"])
    assert bank["opening_balance"] == 1200 and bank["source_opening_balance_id"] == o["bank"]["id"]
    ok(edit(owner, o["w2"], 350))
    assert one("roznamcha_wallets", env["w2"]["id"])["current_balance"] == 750
    ok(edit(owner, o["loan"], 900))
    loan = one("loans_v2", env["loan"]["id"])
    assert loan["principal_basis"] == "opening_balance" and loan["opening_events"][0]["amount"] == 900
    old_move = o["stock2"]["native_source_id"]
    got = ok(edit(owner, o["stock2"], 600, quantity=6))["entry"]
    assert got["native_source_id"] != old_move and one("stock_transactions", old_move)["checked_status"] == "rejected"
    assert stock_qty(owner, env["site"], env["items"][1]["id"]) == 6
    ok(edit(owner, o["advance"], 250))
    advance = one("staff_advances", o["advance"]["id"])
    assert advance["checked_status"] == "unchecked" and advance["amount"] == 250 and advance["remaining_amount"] == 250 and not advance.get("source_rejected")
    r = edit(owner, o["party"], 700, effective_date=(date.fromisoformat(TODAY) - timedelta(days=1)).isoformat())
    assert r.status_code == 409, r.text[:300]                     # the date stays
    got = ok(edit(owner, o["draft"], 60))["entry"]
    assert got["status"] == "draft" and got["checked_status"] == "unchecked"
    assert ok(call(owner.post, f"{API}/opening-balances/{o['draft']['id']}/post", json={"confirmed": True}))["entry"]["status"] == "posted"


def test_put_back_and_approve_the_waiting_ones(env):
    owner, o = env["owner"], env["o"]
    ok(call(owner.post, f"{API}/roznamcha/transfer", json={"from_wallet_id": env["w2"]["id"], "to_wallet_id": env["w1"]["id"], "amount": 400,
                                                           "entry_date": TODAY, "narration": f"TEST {TAG} back"}))
    ok(call(owner.post, f"{API}/site-transfers/{env['move']}/return", json={"receipt_date": TODAY, "items": [{"line_index": 0, "quantity": 4}],
                                                                            "reason": f"TEST {TAG} back"}))
    assert stock_qty(owner, env["site"], env["items"][0]["id"]) == 10
    for key in ("w1", "stock1"):
        r = verify(env["second"], "opening_balances", o[key]["id"], "checked", f"TEST {TAG} approve after test")
        assert r.status_code == 200, (key, r.text[:300])
