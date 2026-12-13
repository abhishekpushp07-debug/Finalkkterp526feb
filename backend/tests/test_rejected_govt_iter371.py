"""Iter 371: Checking golden rule, Phase 2, pocket 2.6 Govt receipts (ST7301; makes decisions on kept TEST receipts; ~70 s).

A final Rejected receipt counts nowhere (summary, positions, money reports) but stays in its list, named Rejected.
Reverse rules (same as payments): a settlement already reversed is not rejected (409; reject the reverse if it is wrong);
a rejected receipt reverse never happened (its receipt is live again); a settlement reverse is not rejected while the
receipt itself stays reversed (409), because that would bring a settlement back on a cancelled receipt.
Fixtures: REC00026 original (made final Rejected), REC00008 receipt reverse of REC00001 (made final Rejected),
REC00003 collection reversed by REC00005 and REC00016 collection reverse under receipt reverse REC00017 (both refused, then approved)."""
import asyncio
import os
import time
import uuid

import pytest
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

from auth_session_helper import BASE_URL, login_session
from rejected_rule import RULE_ON

API = f"{BASE_URL}/api"
load_dotenv("/app/backend/.env")
PICKS = ("REC00026/2026-27", "REC00008/2026-27", "REC00003/2026-27", "REC00016/2026-27")


def docs():
    async def read():
        db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
        co = await db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1})
        found = {d["receipt_no"]: d for d in await db.govt_receipts.find({"company_id": co["id"], "receipt_no": {"$in": list(PICKS) + ["REC00001/2026-27"]}},
                                                                            {"_id": 0}).to_list(10)}
        events = {e["id"]: e for e in await db.govt_receipt_events.find({"company_id": co["id"]}, {"_id": 0}).to_list(100)}
        return found, events
    return asyncio.run(read())


def decide(person, ids, status="rejected", wait=True):
    sid = str(uuid.uuid4())
    if wait:
        for eid in ids:
            assert person.post(f"{API}/checking/govt_receipts/{eid}/open", json={"page_session_id": sid}).status_code == 200
        time.sleep(31)
    return [person.post(f"{API}/checking/govt_receipts/{eid}/verify", json={"checked_status": status, "checkbox_confirmed": True,
            "comment": "TEST RJ govt receipt pocket 2.6"}) for eid in ids]


@pytest.fixture(scope="module")
def flow():
    owner, first, second = (login_session("ST7301", p) for p in ("9111107301", "9111107303", "9111107304"))
    found, _ = docs()
    ids = [found[no]["id"] for no in PICKS]
    summary_before = owner.get(f"{API}/govt-receipts-summary").json()["summary"]
    position_before = owner.get(f"{API}/govt-receipts/{found['REC00001/2026-27']['id']}/position").json()
    state = {i: found[no].get("checked_status") for i, no in zip(ids, PICKS)}   # REC00026 / REC00008 were made final Rejected on 2026-11-28 (a run since only looks)
    firsts = decide(first, [i for i in ids if state[i] not in ("flagged", "rejected")])
    todo = [i for i in ids if state[i] != "rejected"]
    finals = dict(zip(todo, decide(second, todo)))
    finals = [finals.get(i) for i in ids]
    approve = decide(second, ids[2:], "checked", wait=False)
    return dict(owner=owner, ids=ids, found=found, firsts=firsts, finals=finals, approve=approve,
                summary_before=summary_before, position_before=position_before)


def test_govt_receipts_switched_on():
    assert "govt_receipts" in RULE_ON


def test_final_decisions(flow):
    assert all(r.status_code == 200 for r in flow["firsts"]), [r.text for r in flow["firsts"]]
    rec26, rec8, rec3, rec16 = flow["finals"]
    now, _ = docs()
    for got, no in ((rec26, "REC00026/2026-27"), (rec8, "REC00008/2026-27")):
        assert (got is None or (got.status_code == 200 and got.json()["checked_status"] == "rejected")) and now[no]["checked_status"] == "rejected", no
    assert rec3.status_code == 409 and "reverse ho chuka hai" in rec3.json()["detail"], rec3.text
    assert rec16.status_code == 409 and "Receipt ka reverse" in rec16.json()["detail"], rec16.text
    assert [r.status_code for r in flow["approve"]] == [200, 200], [r.text for r in flow["approve"]]


def test_rejected_receipt_out_of_summary_but_listed(flow):
    owner, rec26 = flow["owner"], flow["found"]["REC00026/2026-27"]
    after = owner.get(f"{API}/govt-receipts-summary").json()["summary"]
    listed = owner.get(f"{API}/govt-receipts", params={"checked_status": "rejected", "limit": 100}).json()
    assert rec26["id"] in str(listed)
    if flow["finals"][0] is None:
        assert after["gross"] == flow["summary_before"]["gross"]   # already out since 2026-11-28 (the drop was proven that day)
        return
    assert round(flow["summary_before"]["gross"] - after["gross"], 2) == round(rec26["gross_amount"] + (-10000.0), 2)   # REC00026 out, REC00008 (-10000) out


def test_rejected_receipt_reverse_makes_receipt_live_again(flow):
    found = flow["found"]
    assert flow["position_before"]["status"] == "reversed" or flow["finals"][1] is None   # REC00008 already Rejected: REC00001 was live before this run
    now = flow["owner"].get(f"{API}/govt-receipts/{found['REC00001/2026-27']['id']}/position").json()
    assert now["status"] != "reversed" and now["cash_received"] == found["REC00001/2026-27"]["net_amount"]
    _, events = docs()
    assert events[found["REC00008/2026-27"]["source_event_id"]]["source_rejected"] is True
