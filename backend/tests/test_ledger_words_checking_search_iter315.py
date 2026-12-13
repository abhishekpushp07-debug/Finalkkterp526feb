"""Pockets C1 + C3 (2026-11-29). C1: party ledger says how a party was paid (cash / bank) — words only. C3: Checking search finds a
waiting entry past the oldest 500 of its type. Read-only, in-process, ST7301 (539 payments waiting)."""
import os
import sys

import httpx
import pytest

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402

from tests.inprocess_loop import LOOP  # noqa: E402  (one loop shared by every in-process test file)
CID = "c3e85d16-fede-4ce2-ab36-468fde877400"
WAITING = {"company_id": CID, "checked_status": {"$in": ["unchecked", "flagged"]}}


@pytest.fixture(scope="module")
def call():
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=180)

    def token(phone):
        u = db(lambda: raw_db.users.find_one({"company_id": CID, "phone": phone}, {"_id": 0}))
        return {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": CID, "pv": u.get("pin_version", 0)})}, u
    heads = {"owner": token("9111107301"), "checker": token("9111107303")}

    def get(who, path, **params):
        return LOOP.run_until_complete(client.get("/api" + path, headers=heads[who][0], params=params))
    get.user = lambda who: heads[who][1]
    get.raw = lambda h, path, **params: LOOP.run_until_complete(client.get("/api" + path, headers=h, params=params))
    return get


def db(make):
    async def run():   # motor futures must be made inside the shared loop
        return await make()
    return LOOP.run_until_complete(run())


def test_ledger_words_follow_how_the_party_was_paid(call):
    seen = set()
    for code in ("ST7301", "WA2606", "FU1750"):   # read-only: party ledgers only
        cid = db(lambda: raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1}))["id"]
        owner = db(lambda: raw_db.users.find_one({"company_id": cid, "is_owner": True}, {"_id": 0}))
        h = {"Authorization": "Bearer " + create_access_token({"user_id": owner["id"], "company_id": cid, "pv": owner.get("pin_version", 0)})}
        parties = db(lambda: raw_db.parties.find({"company_id": cid, "party_type": {"$in": ["supplier", "labour_contractor", "subcontractor"]}}, {"_id": 0, "id": 1}).to_list(400))
        pays = {p["id"]: p for p in db(lambda: raw_db.payments.find({"company_id": cid}, {"_id": 0, "id": 1, "is_cash": 1, "bank_account_id": 1, "payment_purpose": 1,
                                                                                           "source_module": 1}).to_list(None))}
        for party in parties:
            for e in call.raw(h, f"/ledgers/{party['id']}", page_size=10000).json().get("entries", []):
                if e.get("type") == "payment" and e.get("credit", 0) > 0 and e["entity_id"] in pays and pays[e["entity_id"]].get("source_module") != "deposit_refund":
                    p = pays[e["entity_id"]]
                    want = "Party cash payment" if p.get("is_cash") else "Party bank payment" if p.get("bank_account_id") else "Party payment"
                    words = {"advance": [" · Advance"], "deposit": [" · Jama ("]}.get(p.get("payment_purpose"), [""])[0]   # Phase 2.1a (2026-12-07): the purpose follows
                    assert e["description"] == want + words or (words.endswith("(") and e["description"].startswith(want + words)), (code, e["ref_no"], e["description"], want)
                    seen.add(want)
    assert {"Party cash payment", "Party bank payment"} <= seen, seen


def test_search_finds_a_payment_past_the_oldest_500(call):
    assert db(lambda: raw_db.payments.count_documents(WAITING)) > 500
    newest = db(lambda: raw_db.payments.find(WAITING, {"_id": 0, "id": 1, "payment_no": 1}).sort("created_at", -1).limit(1).to_list(1))[0]
    plain = call("owner", "/checking/pending", module="payments").json()
    waiting = [e for e in plain["entries"] if e["checked_status"] == "unchecked"]   # 2nd Opinion (flagged) entries are always listed on top of the 500
    assert len(waiting) == 500 and plain["capped"]["payments"] > 500
    assert newest["id"] not in {e["id"] for e in plain["entries"]}
    for text in (newest["payment_no"], newest["payment_no"].lower()[:8]):
        hits = call("owner", "/checking/pending", module="payments", search=text).json()["entries"]
        assert newest["id"] in {e["id"] for e in hits}, text
        assert all(e["checked_status"] in ("unchecked", "flagged") for e in hits)


def test_search_by_party_name_and_short_text_is_ignored(call):
    rows = db(lambda: raw_db.payments.find(WAITING, {"_id": 0, "id": 1, "party_id": 1}).sort("created_at", -1).to_list(None))
    many = {pid for pid in {r["party_id"] for r in rows} if sum(r["party_id"] == pid for r in rows) >= 500}   # a party's own list is capped at 500 too
    newest = next(r for r in rows if r["party_id"] not in many)
    party = db(lambda: raw_db.parties.find_one({"id": newest["party_id"]}, {"_id": 0, "name": 1}))["name"]
    hits = call("owner", "/checking/pending", module="payments", search=party[2:12]).json()["entries"]
    assert newest["id"] in {e["id"] for e in hits}
    one = call("owner", "/checking/pending", module="payments", search="P").json()
    assert sum(e["checked_status"] == "unchecked" for e in one["entries"]) == 500 and one["capped"]   # one letter = the normal list (the page filters it itself)


def test_search_keeps_the_checkers_site_limit(call):
    user = call.user("checker")
    sites = set(user.get("assigned_site_ids") or [])
    r = call("checker", "/checking/pending", search="PAY")
    assert r.status_code == 200, r.text
    if sites and not (user.get("is_owner") or user.get("is_admin")):
        assert all((e.get("site_id") in sites) for e in r.json()["entries"] if e.get("site_id") and e["_module"] != "salary_slips")
