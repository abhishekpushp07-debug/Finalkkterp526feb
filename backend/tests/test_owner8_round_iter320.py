# Owner 8-point round (iter320): govt receipt named deductions (G6), checking receipt detail (G2),
# checking edit history endpoint (G3), BG/FD bank labels (G1). Read-only except none: all POSTs here are invalid (422).
import pytest
import requests
from auth_session_helper import BASE_URL, login_session

ST = "ST7301"
OWNER, CHECKER = "9111107301", "9111107303"
REC26 = "cfd37299-9459-4792-8fca-e703fc2b204b"
REC01 = "f064d2e3-69fb-4738-843b-f4f8ed05f9ee"
PAY_TDS_EDIT = "9c84c9b8-6998-4a7c-9546-18ead4c504d6"
PAY_3_EDITS = "843de7ef-5f1c-44dd-b5da-a2d45c62c341"
BANK_ID = "655a7ef4-1c96-4f8e-9ea6-37d462d5d757"
SITE_ID = "19d839b6-160b-4059-a39b-fbf5d0488528"
NOISE = {"checked_status", "checked_at", "checked_by", "first_opened_at", "opened_by", "updated_at", "updated_by"}


@pytest.fixture(scope="module")
def checker():
    return login_session(ST, CHECKER)


@pytest.fixture(scope="module")
def owner():
    return login_session(ST, OWNER)


# G2: checking detail of a govt receipt with named parts and bank label
def test_receipt_checking_detail_named_parts(checker):
    r = checker.get(f"{BASE_URL}/api/checking/govt_receipts/{REC26}/detail", timeout=60)
    assert r.status_code == 200, r.text
    d = r.json()["receipt"]
    assert d["receipt_no"] == "REC00026/2026-27"
    assert (d["gross_amount"], d["tds_deduction"], d["other_deduction"], d["net_amount"]) == (10000, 200, 600, 9200)
    assert (d["seigniorage_fee"], d["time_extension_charge"], d["labour_cess"]) == (300, 100, 100)
    assert d.get("bank_label") == "S4T19358 Bank · A/C ••••9368"
    assert d.get("site_name") == "S1 Site"
    assert d["deduction_expense"] == 800  # tds + gst + other, unchanged accounting
    assert "_id" not in d


# G6: old receipt without named fields still loads
def test_old_receipt_loads(checker):
    r = checker.get(f"{BASE_URL}/api/checking/govt_receipts/{REC01}/detail", timeout=60)
    assert r.status_code == 200, r.text
    assert r.json()["receipt"]["receipt_no"].startswith("REC00001")


# G3: changes endpoint returns real edits with noise removed
def test_changes_tds_edit(checker):
    r = checker.get(f"{BASE_URL}/api/checking/payments/{PAY_TDS_EDIT}/changes", timeout=60)
    assert r.status_code == 200, r.text
    edits = r.json()["edits"]
    assert len(edits) >= 1
    names = {f["field"]: f for e in edits for f in e["fields"]}
    assert names["tds_amount"]["old"] == 20 and names["tds_amount"]["new"] == 30
    assert names["party_amount"]["old"] == 1980 and names["party_amount"]["new"] == 1970
    assert "correction_reason" in names
    assert not (set(names) & NOISE), set(names) & NOISE
    assert all(e["by"] for e in edits) and all(e["at"] for e in edits)


def test_changes_newest_first(checker):
    r = checker.get(f"{BASE_URL}/api/checking/payments/{PAY_3_EDITS}/changes", timeout=60)
    assert r.status_code == 200, r.text
    ats = [e["at"] for e in r.json()["edits"]]
    assert len(ats) >= 3
    assert ats == sorted(ats, reverse=True)


def test_changes_no_edits_empty(checker):
    r = checker.get(f"{BASE_URL}/api/checking/govt_receipts/{REC26}/changes", timeout=60)
    assert r.status_code == 200, r.text
    assert isinstance(r.json()["edits"], list)


def test_changes_invalid_module(checker):
    r = checker.get(f"{BASE_URL}/api/checking/nonsense/{REC26}/changes", timeout=60)
    assert r.status_code == 400


def test_changes_unknown_id(checker):
    r = checker.get(f"{BASE_URL}/api/checking/payments/00000000-0000-0000-0000-000000000000/changes", timeout=60)
    assert r.status_code == 404


def test_changes_no_auth():
    r = requests.get(f"{BASE_URL}/api/checking/payments/{PAY_TDS_EDIT}/changes", timeout=60)
    assert r.status_code == 401


def test_changes_cross_company():
    jo = login_session("JO2026", "9000000201")
    for mod, eid in (("payments", PAY_TDS_EDIT), ("govt_receipts", REC26)):
        r = jo.get(f"{BASE_URL}/api/checking/{mod}/{eid}/changes", timeout=60)
        assert r.status_code == 404, (mod, r.status_code, r.text)
        r = jo.get(f"{BASE_URL}/api/checking/{mod}/{eid}/detail", timeout=60)
        assert r.status_code == 404, (mod, r.status_code)


# G6: validation of named parts (no bank_account_id -> nothing can ever be created by these)
def _payload(**kw):
    p = {"receipt_date": "2026-11-29", "site_id": SITE_ID, "gross_amount": 1000, "tds_deduction": 0, "gst_deduction": 0,
         "retention_deduction": 0, "other_deduction": 100, "net_amount": 900, "payment_mode": "neft", "cheque_no": "TEST",
         "remarks": "TEST invalid"}
    p.update(kw)
    return p


@pytest.mark.parametrize("kw,needle", [
    ({"seigniorage_fee": 60, "time_extension_charge": 30, "labour_cess": 20}, "Seigniorage"),
    ({"labour_cess": -5}, "nonnegative"),
    ({"seigniorage_fee": 10.123}, "two decimal"),
])
def test_receipt_named_parts_rejected(owner, kw, needle):
    r = owner.post(f"{BASE_URL}/api/govt-receipts", json=_payload(**kw), timeout=60)
    assert r.status_code == 422, r.text
    assert needle.lower() in r.text.lower(), r.text


# G1: bank account list carries account identity
def test_bank_accounts_identity(owner):
    r = owner.get(f"{BASE_URL}/api/bank-accounts", timeout=60)
    assert r.status_code == 200, r.text
    body = r.json()
    rows = body if isinstance(body, list) else body.get("accounts") or body.get("bank_accounts") or body.get("items") or []
    acc = next(a for a in rows if a["id"] == BANK_ID)
    assert acc["bank_name"] == "S4T19358 Bank"
    assert str(acc.get("account_no", ""))[-4:] == "9368"
