# Phase 1 (iter343) API spot checks: BG purposes, free FDs, BG needs FD + purpose, FD/BG delete rights + reason, masters guards, owner-app guide zip
import io
import os
import zipfile

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL") or [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0]
BASE_URL = BASE_URL.rstrip("/")
PIN = "4643"
SITE_NO_FD = "3015d68c-bc67-494b-92a5-a0541a1fcf35"  # ST7301 TEST P14 Screen Site (no FD)


def _login(code, phone):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": code, "phone": phone, "pin": PIN}, timeout=60)
    if r.status_code != 200:
        pytest.skip(f"login {code}/{phone} failed {r.status_code}")
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {r.json()['token']}", "User-Agent": "Mozilla/5.0 t1-pytest"})
    return s


@pytest.fixture(scope="module")
def owner():
    return _login("ST7301", "9111107301")


@pytest.fixture(scope="module")
def checker():
    return _login("ST7301", "9111107303")


# BG purposes seeded in order
def test_purposes_order(owner):
    r = owner.get(f"{BASE_URL}/api/fd-bg/purposes", timeout=60)
    assert r.status_code == 200
    names = [p["name"] for p in r.json()["purposes"]]
    assert names[:6] == ["Tender", "Performance Guarantee", "APG", "Material Advance", "Retention Swap", "Others"]


# free FD list empty -> message
def test_free_fds_empty_message(owner):
    r = owner.get(f"{BASE_URL}/api/fd-bg/free-fds", params={"site_id": SITE_NO_FD}, timeout=60)
    assert r.status_code == 200
    assert r.json()["fds"] == [] and r.json()["message"] == "Is site par koi khaali FD nahi hai. Pehle FD banaiye"


# BG without FD refused
def test_bg_without_fd_refused(owner):
    p = owner.get(f"{BASE_URL}/api/fd-bg/purposes", timeout=60).json()["purposes"][0]["id"]
    bank = owner.get(f"{BASE_URL}/api/bank-accounts", timeout=60).json()
    bank = (bank.get("bank_accounts") or bank.get("data") or bank.get("accounts") or bank)[0]["id"] if isinstance(bank, dict) else bank[0]["id"]
    r = owner.post(f"{BASE_URL}/api/fd-bg/bg", json={"site_id": SITE_NO_FD, "bg_number": "TEST-T1-NOFD", "bank_account_id": bank, "bg_amount": 10,
                                                     "issue_date": "2026-12-01", "expiry_date": "2027-12-01", "purpose_id": p}, timeout=60)
    assert r.status_code == 400


# checker has FD&BG view only -> delete/edit refused
def test_checker_cannot_delete_fd(checker):
    r = checker.post(f"{BASE_URL}/api/fd-bg/fd/00000000-0000-0000-0000-000000000000/delete", json={"reason": "TEST T1 rights"}, timeout=60)
    assert r.status_code == 403


def test_checker_cannot_edit_bg(checker):
    r = checker.put(f"{BASE_URL}/api/fd-bg/bg/00000000-0000-0000-0000-000000000000", json={}, timeout=60)
    assert r.status_code in (403, 422)


# delete reason needs 3 letters
def test_delete_reason_min(owner):
    r = owner.post(f"{BASE_URL}/api/fd-bg/bg/00000000-0000-0000-0000-000000000000/delete", json={"reason": "ab"}, timeout=60)
    assert r.status_code == 422


# Others purpose and Payment kharch never deleted
def test_others_never_deleted(owner):
    others = next(p for p in owner.get(f"{BASE_URL}/api/fd-bg/purposes", timeout=60).json()["purposes"] if p["is_others"])
    assert owner.delete(f"{BASE_URL}/api/masters/bg-purposes/{others['id']}", timeout=60).status_code == 409


def test_payment_never_deleted(owner):
    cats = owner.get(f"{BASE_URL}/api/masters/expense-categories", timeout=60).json()
    cats = cats if isinstance(cats, list) else next(v for v in cats.values() if isinstance(v, list))
    pay = next(c for c in cats if c["name"] == "Payment")
    assert owner.delete(f"{BASE_URL}/api/masters/expense-categories/{pay['id']}", timeout=60).status_code == 409


# owner-app guide zip (owner only)
def test_guide_zip_owner_and_checker(owner, checker):
    r = owner.get(f"{BASE_URL}/api/owner-app-links/guide", timeout=90)
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/zip")
    assert any(n.endswith("START-HERE.md") for n in zipfile.ZipFile(io.BytesIO(r.content)).namelist())
    assert checker.get(f"{BASE_URL}/api/owner-app-links/guide", timeout=60).status_code == 403
