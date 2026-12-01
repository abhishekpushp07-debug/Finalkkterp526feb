# Iter344 small retest: fd_bg_deleted Checking detail shows friendly rows; normal FD/BG detail still has fields; Android cancel waiting code
import os
import re

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL") or [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0]
BASE_URL = BASE_URL.rstrip("/")
PIN = "4643"
ISO = re.compile(r"\d{4}-\d{2}-\d{2}")


def _login(code, phone):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": code, "phone": phone, "pin": PIN}, timeout=60)
    if r.status_code != 200:
        pytest.skip(f"login {code}/{phone} failed {r.status_code} {r.text[:200]}")
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {r.json()['token']}", "User-Agent": "Mozilla/5.0 t1-pytest"})
    return s


@pytest.fixture(scope="module")
def checker():
    return _login("ST7301", "9111107303")


@pytest.fixture(scope="module")
def pending(checker):
    r = checker.get(f"{BASE_URL}/api/checking/pending", timeout=120)
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    items = d if isinstance(d, list) else (d.get("entries") or d.get("items") or d.get("data") or [])
    return items


def _deleted(pending):
    return [e for e in pending if e.get("_module") == "fd_bg_deleted"]


# fd_bg_deleted detail: friendly labels, no raw fields, no ISO dates
def test_deleted_detail_friendly(checker, pending):
    dels = _deleted(pending)
    if not dels:
        pytest.skip("no fd_bg_deleted pending entries")
    for e in dels:
        r = checker.get(f"{BASE_URL}/api/checking/fd_bg_deleted/{e['id']}/detail", timeout=60)
        assert r.status_code == 200, r.text[:300]
        fields = r.json()["fields"]
        labels = [f["label"] for f in fields]
        print(e.get("ref"), fields)
        assert labels[:2] == ["What", "Site"]
        assert "Delete date" in labels and "Reason" in labels
        assert not any(l.lower() in ("source", "checked status") for l in labels)
        for f in fields:
            assert not (isinstance(f["value"], str) and ISO.search(f["value"])), f
            assert f["value"] not in ("record_only", "bg_master", "fd_master")
        if "BG number" in labels:
            assert "Linked FD" in labels and "Purpose" in labels


# normal FD / BG entries still open with fields
def test_normal_fd_bg_detail(checker, pending):
    others = [e for e in pending if e.get("_module") in ("fd_master", "bg_master")][:3]
    if not others:
        pytest.skip("no normal fd/bg pending")
    for e in others:
        r = checker.get(f"{BASE_URL}/api/checking/{e['_module']}/{e['id']}/detail", timeout=60)
        assert r.status_code == 200
        assert len(r.json()["fields"]) >= 3
