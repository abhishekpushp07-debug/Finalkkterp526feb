"""Phase 2 (owner rules 2026-11-22): an inactive site is view only, and a changed Other Income entry goes back to Checking.
ALL writes in the throwaway company ST7301; the test site is switched back to active and its entries are removed at the end."""
from __future__ import annotations

import time
from datetime import date

import pytest

from auth_session_helper import BASE_URL, login_session

TAG = f"L47{int(time.time()) % 100000}"
TODAY = date.today().isoformat()
SITE_NAME = "Lock Test Site"
INCOME = f"{BASE_URL}/api/other-income/entries"


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


@pytest.fixture(scope="module")
def checker():
    """'Step Checker' (Checking + Receipts & Income view), made by test_step3_4_5_checking_intent.py."""
    return login_session("ST7301", "9111107303")


def site_row(owner, site_id):
    return next(s for s in owner.get(f"{BASE_URL}/api/site-inactive/overview").json()["sites"] if s["id"] == site_id)


def income(owner, site_id, amount=100.0):
    return owner.post(INCOME, json={"site_id": site_id, "income_source": "Other", "received_from": f"{TAG} test", "income_date": TODAY,
                                    "payment_mode": "cash", "cash_amount": amount, "remarks": f"{TAG} lock test"})


@pytest.fixture(scope="module")
def lock_site(owner):
    """One reusable test site; a run that broke half-way leaves it inactive, so it is opened first."""
    sites = owner.get(f"{BASE_URL}/api/site-inactive/overview").json()["sites"]
    site = next((s for s in sites if s["name"] == SITE_NAME), None)
    if not site:
        project = next(s["project_id"] for s in owner.get(f"{BASE_URL}/api/sites").json()["sites"] if not s.get("is_office"))
        r = owner.post(f"{BASE_URL}/api/sites", json={"project_id": project, "name": SITE_NAME, "code": "LOCKT"})
        assert r.status_code == 200, r.text
        site = next(s for s in owner.get(f"{BASE_URL}/api/site-inactive/overview").json()["sites"] if s["name"] == SITE_NAME)
    if site["status"] == "inactive":
        r = owner.post(f"{BASE_URL}/api/site-inactive/{site['id']}/reactivate", json={"reason": f"{TAG} reset before test"})
        assert r.status_code == 200, r.text
    return site["id"]


@pytest.fixture(scope="module")
def state():
    return {}


class TestInactiveSiteIsViewOnly:
    def test_active_site_takes_an_entry(self, owner, lock_site, state):
        r = income(owner, lock_site)
        assert r.status_code == 200, r.text
        state["entry"] = r.json()["entry"]["id"]
        assert r.json()["entry"]["checked_status"] == "unchecked"

    def test_make_inactive_with_proof(self, owner, lock_site):
        r = owner.post(f"{BASE_URL}/api/site-inactive/{lock_site}/deactivate", json={"reason": f"{TAG} view-only test", "confirm_name": SITE_NAME}, timeout=180)
        assert r.status_code == 200, r.text
        assert site_row(owner, lock_site)["status"] == "inactive"

    def test_new_entry_is_refused(self, owner, lock_site):
        r = income(owner, lock_site)
        assert r.status_code == 409, r.text
        assert "inactive" in r.json()["detail"] and SITE_NAME in r.json()["detail"]

    def test_change_and_delete_are_refused(self, owner, state):
        r = owner.put(f"{INCOME}/{state['entry']}", json={"remarks": f"{TAG} changed"})
        assert r.status_code == 409, r.text
        r = owner.delete(f"{INCOME}/{state['entry']}")
        assert r.status_code == 409, r.text

    def test_entry_cannot_be_moved_onto_the_inactive_site(self, owner, lock_site, state):
        open_site = next(s["id"] for s in owner.get(f"{BASE_URL}/api/sites").json()["sites"] if s["id"] != lock_site and not s.get("is_office"))
        r = income(owner, open_site)
        assert r.status_code == 200, r.text   # other sites keep working
        state["other"] = r.json()["entry"]["id"]
        r = owner.put(f"{INCOME}/{state['other']}", json={"site_id": lock_site})
        assert r.status_code == 409, r.text

    def test_ledger_stays_readable_and_unchanged(self, owner, lock_site, state):
        r = owner.get(INCOME, params={"site_id": lock_site, "auto_sync_fd": "false"})
        assert r.status_code == 200, r.text
        row = next(e for e in r.json()["entries"] if e["id"] == state["entry"])
        assert row["remarks"] == f"{TAG} lock test" and row["total_amount"] == 100.0
        assert owner.get(f"{BASE_URL}/api/site-inactive/{lock_site}/precheck").status_code == 200

    def test_checking_marks_stay_open(self, checker, state):
        r = checker.post(f"{BASE_URL}/api/checking/other_income/{state['entry']}/open", json={"page_session_id": TAG})
        assert r.status_code == 200, r.text

    def test_reactivated_site_takes_entries_again(self, owner, lock_site, state):
        r = owner.post(f"{BASE_URL}/api/site-inactive/{lock_site}/reactivate", json={"reason": f"{TAG} test over"}, timeout=180)
        assert r.status_code == 200, r.text
        r = owner.put(f"{INCOME}/{state['entry']}", json={"remarks": f"{TAG} changed after reopen"})
        assert r.status_code == 200, r.text


class TestChangedEntryGoesBackToChecking:
    def test_checked_then_changed_is_unchecked_again(self, owner, checker, state):
        entry_id = state["other"]
        r = checker.post(f"{BASE_URL}/api/checking/other_income/{entry_id}/open", json={"page_session_id": f"{TAG}-b"})
        assert r.status_code == 200, r.text
        time.sleep(31)
        r = checker.post(f"{BASE_URL}/api/checking/other_income/{entry_id}/verify", json={"checked_status": "checked", "checkbox_confirmed": True})
        assert r.status_code == 200, r.text
        assert owner.get(f"{INCOME}/{entry_id}").json()["entry"]["checked_status"] == "checked"

        r = owner.put(f"{INCOME}/{entry_id}", json={"cash_amount": 150.0})
        assert r.status_code == 200, r.text
        entry = owner.get(f"{INCOME}/{entry_id}").json()["entry"]
        assert entry["checked_status"] == "unchecked" and entry["total_amount"] == 150.0
        assert entry.get("updated_by") and not entry.get("checked_by") and not entry.get("first_opened_at")
        pending = owner.get(f"{BASE_URL}/api/checking/pending", params={"module": "other_income"}).json()["entries"]
        assert entry_id in {e["id"] for e in pending}

    def test_the_person_who_changed_it_cannot_check_it(self, owner, state):
        r = owner.post(f"{BASE_URL}/api/checking/other_income/{state['other']}/verify", json={"checked_status": "checked", "checkbox_confirmed": True})
        assert r.status_code == 403, r.text


@pytest.fixture(scope="module", autouse=True)
def cleanup(owner, state):
    yield
    for key in ("entry", "other"):
        if state.get(key):
            owner.delete(f"{INCOME}/{state[key]}")
