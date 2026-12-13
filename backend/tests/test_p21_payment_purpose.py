"""Phase 2.1a (owner 2026-12-07, Kharcha ka Ek Niyam §3): a payment to a non-supplier individual is Payment, Advance or Jama (wapas milega).
All three are kharcha on the day given; supplier / lender / staff keep their own flows. Writes small TEST entries in ST7301 only."""
import os
import sys

import pytest
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import BASE_URL, login_session

with open("/app/backend/.env") as fh:
    env = dict(line.strip().split("=", 1) for line in fh if "=" in line and not line.startswith("#"))
DB = MongoClient(env["MONGO_URL"].strip('"'))[env["DB_NAME"].strip('"')]
CID = "c3e85d16-fede-4ce2-ab36-468fde877400"   # ST7301
DAY = "2026-12-06"
BACK = "2027-03-31"   # Plan 10 Dec pocket 4: a new EMD / Security jama needs its expected return date
_S = {}


def s():
    if "s" not in _S:
        _S["s"] = login_session("ST7301", "9111107301")
    return _S["s"]


def ids():
    party = lambda t: DB.parties.find_one({"company_id": CID, "party_type": t}, {"_id": 0, "id": 1})["id"]
    site = DB.sites.find_one({"company_id": CID, "name": "S1 Site"}, {"_id": 0, "id": 1})["id"]
    bank = DB.bank_accounts.find_one({"company_id": CID}, {"_id": 0, "id": 1})["id"]
    return party("subcontractor"), party("supplier"), site, bank


def pay(party, ptype, site, bank, **extra):
    body = {"payment_date": DAY, "payment_type": "supplier", "site_id": site, "party_id": party, "party_type": ptype,
            "bank_account_id": bank, "amount": 11, "remarks": "TEST p21 purpose", **extra}
    return s().post(f"{BASE_URL}/api/payments", json=body, timeout=60)


def card_nsc(site):
    t = s().get(f"{BASE_URL}/api/dashboard/company-report/current_status_v1", params={"from_date": DAY, "to_date": DAY}, timeout=200).json()
    return next(r["non_supplier_cost"] for r in t["site_table"] if r["site_id"] == site)


def test_jama_payment_is_stored_listed_labelled_and_kharcha():
    sub, _, site, bank = ids()
    before = card_nsc(site)
    r = pay(sub, "subcontractor", site, bank, payment_purpose="deposit", deposit_kind="security", expected_return_date=BACK)
    assert r.status_code == 200, r.text[:300]
    p = r.json()["payment"]
    assert (p["payment_purpose"], p["deposit_kind"]) == ("deposit", "security")
    assert abs(card_nsc(site) - before - 11) < 0.01                      # Jama is kharcha on the day given
    listed = s().get(f"{BASE_URL}/api/payments", params={"payment_purpose": "deposit", "party_id": sub, "limit": 200}, timeout=60).json()["payments"]
    assert p["id"] in [x["id"] for x in listed] and all(x.get("payment_purpose") == "deposit" for x in listed)
    ledger = s().get(f"{BASE_URL}/api/ledgers/{sub}", params={"from_date": DAY, "to_date": DAY}, timeout=60).text
    assert "Jama (Security)" in ledger
    # an edit from an older screen (no purpose fields) keeps the Jama
    body = {"payment_date": DAY, "payment_type": "supplier", "site_id": site, "party_id": sub, "party_type": "subcontractor",
            "bank_account_id": bank, "amount": 12, "remarks": "TEST p21 purpose edit", "correction_reason": "TEST p21 edit"}
    assert s().put(f"{BASE_URL}/api/payments/{p['id']}", json=body, timeout=60).status_code == 200
    kept = DB.payments.find_one({"id": p["id"]}, {"_id": 0, "payment_purpose": 1, "deposit_kind": 1, "amount": 1})
    assert kept == {"payment_purpose": "deposit", "deposit_kind": "security", "amount": 12}
    assert s().put(f"{BASE_URL}/api/payments/{p['id']}", json={**body, "payment_purpose": "advance"}, timeout=60).status_code == 200
    assert DB.payments.find_one({"id": p["id"]}, {"_id": 0, "payment_purpose": 1, "deposit_kind": 1}) == {"payment_purpose": "advance", "deposit_kind": None}


@pytest.mark.parametrize("extra,code", [
    ({"payment_purpose": "deposit"}, 400),                                                          # Jama needs its kind
    ({"payment_purpose": "deposit", "deposit_kind": "emd", "payment_kind": "payment_tds", "tds_amount": 1, "tds_challan_no": "T1"}, 409),
    ({"payment_purpose": "advance", "bill_references": ["no-such-bill"]}, 409),                    # Advance / Jama never settles a bill
    ({"payment_purpose": "loan"}, 400)])
def test_wrong_purpose_combinations_are_refused(extra, code):
    sub, _, site, bank = ids()
    before = DB.payments.count_documents({"company_id": CID, "party_id": sub})
    r = pay(sub, "subcontractor", site, bank, **extra)
    assert r.status_code == code, r.text[:300]
    assert DB.payments.count_documents({"company_id": CID, "party_id": sub}) == before


def test_supplier_keeps_its_own_way():
    _, sup, site, bank = ids()
    r = pay(sup, "supplier", site, bank, payment_purpose="advance")
    assert r.status_code == 409 and "supplier" in r.json()["detail"]


def test_wallet_money_to_a_party_carries_its_purpose():
    sub, _, site, _ = ids()
    wallets = s().get(f"{BASE_URL}/api/roznamcha/wallets", timeout=60).json()["wallets"]
    wallet = next((w for w in wallets if w.get("active", True) and (w.get("balance") or w.get("current_balance") or 0) >= 20), None)
    if not wallet:
        pytest.skip("no ST7301 wallet with ₹20")
    body = {"wallet_id": wallet["id"], "site_id": site, "amount": 7, "entry_date": DAY, "payment_mode": "cash", "spend_type": "individual",
            "linked_party_id": sub, "remarks": "TEST p21 wallet advance", "payment_purpose": "advance"}
    r = s().post(f"{BASE_URL}/api/roznamcha/expense", json=body, timeout=60)
    assert r.status_code == 200, r.text[:300]
    spend = DB.roznamcha_expenses.find_one({"company_id": CID, "id": r.json()["expense_id"]}, {"_id": 0})
    payment = DB.payments.find_one({"company_id": CID, "source_wallet_expense_id": spend["id"]}, {"_id": 0})
    assert spend["payment_purpose"] == payment["payment_purpose"] == "advance"
    bad = s().post(f"{BASE_URL}/api/roznamcha/expense", json={**body, "spend_type": "category", "linked_party_id": None, "paid_to_name": "TEST x",
                                                              "kharch_category_id": spend.get("kharch_category_id")}, timeout=60)
    assert bad.status_code == 400


def test_advance_never_links_to_a_bill_and_one_field_edit_keeps_the_other():
    sub, _, site, bank = ids()
    adv = pay(sub, "subcontractor", site, bank, payment_purpose="advance").json()["payment"]
    r = s().put(f"{BASE_URL}/api/supplier-settlements/payments/{adv['id']}/allocations",
                json={"allocations": [{"bill_id": "any-bill", "amount": 1}], "reason": "TEST p21 link"}, timeout=60)
    assert r.status_code == 409 and "bill" in r.json()["detail"]
    jama = pay(sub, "subcontractor", site, bank, payment_purpose="deposit", deposit_kind="security", expected_return_date=BACK).json()["payment"]
    body = {"payment_date": DAY, "payment_type": "supplier", "site_id": site, "party_id": sub, "party_type": "subcontractor",
            "bank_account_id": bank, "amount": 11, "remarks": "TEST p21 kind only", "correction_reason": "TEST p21 kind", "deposit_kind": "emd"}
    assert s().put(f"{BASE_URL}/api/payments/{jama['id']}", json=body, timeout=60).status_code == 200
    assert DB.payments.find_one({"id": jama["id"]}, {"_id": 0, "payment_purpose": 1, "deposit_kind": 1}) == {"payment_purpose": "deposit", "deposit_kind": "emd"}
