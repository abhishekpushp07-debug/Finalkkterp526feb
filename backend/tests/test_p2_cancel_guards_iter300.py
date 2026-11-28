"""Pocket 9 follow-up, public URL, throwaway company ST7301 only.
A P2 cancel cannot be dated after today (IST), and cancels pressed at the same moment make exactly one minus entry.
Leaves one TEST deal (cancelled), its collection and its cancel waiting for the checker: run tests/tools/p9_pass_waiting.py afterwards."""
import datetime
import os
import sys
import threading

import pytest
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

TAG = datetime.datetime.now().strftime("%H%M%S")
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date()
TOMORROW, AHEAD, TODAY = (TODAY + datetime.timedelta(days=1)).isoformat(), (TODAY + datetime.timedelta(days=40)).isoformat(), TODAY.isoformat()
LATE = "aaj ke baad ki nahi ho sakti"


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


def get(s, path, **params):
    r = s.get(f"{BASE_URL}{path}", params=params, timeout=110)
    assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"
    return r.json()


def register(s):
    return {day: get(s, "/api/p2-reports/receipts", date_from=TODAY, date_to=day)["tiles"]["total_received"] for day in (TODAY, AHEAD)}


@pytest.fixture(scope="module")
def box(owner):
    supplier = next(p["id"] for p in get(owner, "/api/parties", search="TEST P9 P2 Supplier", limit=50)["data"] if p["name"] == "TEST P9 P2 Supplier")
    bank = get(owner, "/api/bank-accounts", limit=200)["accounts"][0]["id"]
    deal = owner.post(f"{BASE_URL}/api/p2/deals", json={"deal_date": TODAY, "counterparty_party_id": supplier, "bill_amount": 2000, "commission_type": "FLAT",
                      "commission_rate_or_amount": 100, "notes": f"TEST P9 date guard {TAG}"}, timeout=110).json()["deal"]
    got = owner.post(f"{BASE_URL}/api/p2/receipts", json={"p2_deal_id": deal["id"], "receipt_date": TODAY, "amount_received": 300, "mode": "bank",
                     "bank_account_id": bank, "reference_no": f"P9G-{TAG}"}, timeout=110).json()["receipt"]
    return {"deal": deal, "receipt": got}


def cancel_collection(s, receipt_id, day):
    return s.post(f"{BASE_URL}/api/p2/receipts/{receipt_id}/cancel", json={"action": "cancel_collection", "date": day, "reason": "TEST p9 date guard"}, timeout=110)


def cancel_deal(s, deal_id, day):
    return s.post(f"{BASE_URL}/api/p2/deals/{deal_id}/cancel", json={"action": "cancel_recorded_posting", "date": day, "reason": "TEST p9 date guard"}, timeout=110)


def test_collection_cancel_dated_after_today_is_refused_and_writes_nothing(owner, box):
    before = register(owner)
    for day in (TOMORROW, AHEAD):
        r = cancel_collection(owner, box["receipt"]["id"], day)
        assert r.status_code == 409 and LATE in r.json()["detail"], f"{day}: {r.status_code} {r.text[:200]}"
    rows = get(owner, f"/api/p2/deals/{box['deal']['id']}")["receipts"]
    assert len(rows) == 1 and not rows[0].get("reversal_date") and not rows[0].get("reversal_id"), rows
    assert register(owner) == before


def test_cancels_pressed_together_make_one_minus_entry(owner, box):
    replies = []

    def press():
        s = requests.Session()
        s.headers.update(owner.headers)
        replies.append(cancel_collection(s, box["receipt"]["id"], TODAY).status_code)

    threads = [threading.Thread(target=press) for _ in range(4)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert replies.count(200) == 1 and set(replies) <= {200, 409, 423}, replies
    rows = get(owner, f"/api/p2/deals/{box['deal']['id']}")["receipts"]
    assert sorted(x["amount_received"] for x in rows) == [-300, 300], rows
    assert cancel_collection(owner, box["receipt"]["id"], TODAY).status_code == 409


def test_deal_cancel_dated_after_today_is_refused_then_today_goes_through(owner, box):
    for day in (TOMORROW, AHEAD):
        r = cancel_deal(owner, box["deal"]["id"], day)
        assert r.status_code == 409 and LATE in r.json()["detail"], f"{day}: {r.status_code} {r.text[:200]}"
    assert get(owner, f"/api/p2/deals/{box['deal']['id']}")["deal"]["status"] == "OPEN"
    r = cancel_deal(owner, box["deal"]["id"], TODAY)
    assert r.status_code == 200, r.text[:200]
