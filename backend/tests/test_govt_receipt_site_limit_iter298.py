"""Pocket 8: a site-limited person WITH the receipt right sees and touches only his own site's govt receipts.
Throwaway company ST7301 only. The supervisor gets the receipt rights for this test and loses them again in `finally`.
R1 / R2 come from the last journal of tests/tools/p8_govt_receipt_journey.py that kept a live R2."""
import glob
import json

import pytest

from auth_session_helper import BASE_URL, login_session

RIGHTS = {"finance.receipt.view", "finance.receipt.create", "finance.receipt.edit"}
TODAY = "2026-11-28"


def journal():
    for path in sorted(glob.glob("/app/test_reports/pocket8/journey_*.json"), reverse=True):
        data = json.load(open(path))
        if data.get("r2"):
            return data
    pytest.skip("run tests/tools/p8_govt_receipt_journey.py first")


@pytest.fixture(scope="module")
def people():
    owner = login_session("ST7301", "9111107301")
    users = owner.get(f"{BASE_URL}/api/access-control/users", params={"limit": 100}, timeout=60).json()["users"]
    uid = next(u["id"] for u in users if u["phone"] == "9111107302")

    def put(keys):
        now = owner.get(f"{BASE_URL}/api/access-control/users/{uid}", timeout=60).json()
        keep = set(now["direct_permission_keys"]) - RIGHTS
        reply = owner.put(f"{BASE_URL}/api/access-control/users/{uid}", timeout=60,
                          json={"role_ids": now["role_ids"], "direct_permission_keys": sorted(keep | keys), "expected_revision": now["access_revision"]})
        assert reply.status_code == 200, reply.text

    put(RIGHTS)
    try:
        yield owner, login_session("ST7301", "9111107302")
    finally:
        put(set())
        left = owner.get(f"{BASE_URL}/api/access-control/users/{uid}", timeout=60).json()
        assert not RIGHTS & set(left["direct_permission_keys"])


def test_list_and_summary_show_only_his_site(people):
    owner, limited = people
    data = journal()
    mine = limited.get(f"{BASE_URL}/api/govt-receipts", params={"limit": 100}, timeout=60)
    assert mine.status_code == 200, mine.text
    rows = mine.json()["receipts"]
    sites = {r["site_id"] for r in rows}
    assert len(sites) == 1 and data["r2"]["id"] in {r["id"] for r in rows} and data["r1"]["id"] not in {r["id"] for r in rows}
    site = sites.pop()
    his = limited.get(f"{BASE_URL}/api/govt-receipts-summary", timeout=60).json()["summary"]
    same = owner.get(f"{BASE_URL}/api/govt-receipts-summary", params={"site_id": site}, timeout=60).json()["summary"]
    whole = owner.get(f"{BASE_URL}/api/govt-receipts-summary", timeout=60).json()["summary"]
    assert his == same and whole["count"] > his["count"]


def test_other_site_receipt_is_closed_to_him(people):
    _, limited = people
    r1 = journal()["r1"]["id"]
    act = {"date": TODAY, "reason": "TEST p8 site limit", "reference": "P8-SITE-LIMIT"}
    assert limited.get(f"{BASE_URL}/api/govt-receipts/{r1}", timeout=60).status_code == 403
    assert limited.get(f"{BASE_URL}/api/govt-receipts/{r1}/position", timeout=60).status_code == 403
    assert limited.post(f"{BASE_URL}/api/govt-receipts/{r1}/reverse", json=act, timeout=60).status_code == 403
    assert limited.post(f"{BASE_URL}/api/govt-receipts/{r1}/settlements", timeout=60,
                        json={**act, "component": "retention", "kind": "writeoff", "amount": 1}).status_code == 403
    listed = limited.get(f"{BASE_URL}/api/govt-receipts", params={"site_id": journal()["r1"].get("site_id", "x"), "limit": 10}, timeout=60)
    assert listed.status_code in (200, 403) and (listed.status_code == 403 or all(r["id"] != r1 for r in listed.json()["receipts"]))


def test_he_cannot_save_a_receipt_on_another_site(people):
    owner, limited = people
    sites = owner.get(f"{BASE_URL}/api/sites", timeout=60).json()
    sites = sites if isinstance(sites, list) else sites.get("sites") or sites.get("data") or []
    other = next(s["id"] for s in sites if s["name"] == "S1 Site")
    bank = owner.get(f"{BASE_URL}/api/bank-accounts", params={"limit": 5}, timeout=60).json()["accounts"][0]["id"]
    before = owner.get(f"{BASE_URL}/api/govt-receipts-summary", timeout=60).json()["summary"]
    reply = limited.post(f"{BASE_URL}/api/govt-receipts", timeout=60, json={"receipt_date": TODAY, "site_id": other, "gross_amount": 100, "net_amount": 100,
                         "cheque_no": "P8-SITE-LIMIT-NEVER", "bank_account_id": bank})
    assert reply.status_code == 403, reply.text
    assert owner.get(f"{BASE_URL}/api/govt-receipts-summary", timeout=60).json()["summary"] == before


def test_his_own_site_receipt_opens_with_its_position(people):
    _, limited = people
    r2 = journal()["r2"]["id"]
    assert limited.get(f"{BASE_URL}/api/govt-receipts/{r2}", timeout=60).json()["receipt"]["net_amount"] == 4650
    pos = limited.get(f"{BASE_URL}/api/govt-receipts/{r2}/position", params={"as_of": TODAY}, timeout=60).json()
    assert pos["balances"]["retention"] == 250 and pos["cash_received"] == 4650
