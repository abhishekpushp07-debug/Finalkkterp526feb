"""2026-12-02 pockets: masters in-use before Delete, friendly FD/BG Checking window (main rows + More details)."""
import os
import re

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        BASE_URL = next(line.split("=", 1)[1].strip() for line in f if line.startswith("REACT_APP_BACKEND_URL"))
PIN = "4643"
ISO = re.compile(r"^\d{4}-\d{2}-\d{2}")
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-")


def _login(code, phone):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": code, "phone": phone, "pin": PIN}, timeout=60)
    if r.status_code != 200:
        pytest.skip(f"login {code}/{phone} failed {r.status_code}")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def owner():
    return _login("ST7301", "9111107301")


@pytest.fixture(scope="module")
def checker():
    return _login("ST7301", "9111107303")


@pytest.mark.parametrize("kind", ["units", "item-categories", "expense-categories", "hsn-codes"])
def test_in_use_owner_and_checker(owner, checker, kind):
    r = owner.get(f"{BASE_URL}/api/masters/{kind}/in-use", timeout=60)
    assert r.status_code == 200
    for words in r.json()["in_use"].values():
        assert "is still in use —" in words and words.endswith("Remove it there first, then delete.")
    assert checker.get(f"{BASE_URL}/api/masters/{kind}/in-use", timeout=60).status_code == 403


@pytest.mark.parametrize("kind", ["units", "item-categories"])
def test_in_use_matches_delete_answer(owner, kind):
    in_use = owner.get(f"{BASE_URL}/api/masters/{kind}/in-use", timeout=60).json()["in_use"]
    if not in_use:
        pytest.skip("nothing in use")
    for record_id, words in list(in_use.items())[:5]:
        r = owner.delete(f"{BASE_URL}/api/masters/{kind}/{record_id}", timeout=60)
        assert r.status_code == 409 and r.json()["detail"] == words


@pytest.mark.parametrize("module", ["fd_master", "bg_master"])
def test_fd_bg_checking_window_friendly(checker, module):
    entries = checker.get(f"{BASE_URL}/api/checking/pending?module={module}", timeout=60).json()["entries"][:10]
    if not entries:
        pytest.skip("nothing pending")
    for e in entries:
        d = checker.get(f"{BASE_URL}/api/checking/{module}/{e['id']}/detail", timeout=60).json()
        labels = [f["label"] for f in d["fields"]]
        assert labels[0] == ("FD number" if module == "fd_master" else "BG number")
        assert "Checked status" not in labels and "Created at" not in labels and "Party name" not in labels
        for f in d["fields"] + d["more"]:
            if isinstance(f["value"], str):
                assert not ISO.match(f["value"]), f
                assert not UUID.match(f["value"]), f
                assert f["value"] != "record_only"
        assert any(f["label"] == "Checked status" for f in d["more"])


def test_other_kinds_keep_plain_fields(checker):
    entries = checker.get(f"{BASE_URL}/api/checking/pending?module=fd_bg_deleted", timeout=60).json()["entries"][:1]
    if not entries:
        pytest.skip("nothing pending")
    d = checker.get(f"{BASE_URL}/api/checking/fd_bg_deleted/{entries[0]['id']}/detail", timeout=60).json()
    assert d["fields"][0]["label"] == "What" and d["more"] == []
