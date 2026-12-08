"""Phase 2.2 (owner 2026-12-07 §2): challan sirf Supplier ka; every party type has its 'hisaab ka tareeka'. ST7301 only; created TEST types are
switched off at the end (nothing deleted)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_p21_payment_purpose import BASE_URL, CID, DB, s

FIXED = {"supplier": "maal", "labour_contractor": "kaam", "subcontractor": "kaam", "staff": "staff", "lender": "lender", "bank": "bank", "government": "govt"}


def challan(party_type, site="no-such-site"):
    party = DB.parties.find_one({"company_id": CID, "party_type": party_type}, {"_id": 0, "id": 1})["id"]
    return {"challan_date": "2026-12-06", "site_id": site, "party_id": party, "party_type": party_type,
            "line_items": [], "remarks": "TEST p22 challan"}


def test_challan_only_for_supplier():
    r = s().post(f"{BASE_URL}/api/challans", json=challan("subcontractor"), timeout=60)
    assert r.status_code == 409 and "Supplier" in r.json()["detail"]
    ok = s().post(f"{BASE_URL}/api/challans", json=challan("supplier"), timeout=60)
    assert ok.status_code != 409                                   # a supplier challan passes this rule (fails later: no such site)
    old = DB.challans.find_one({"company_id": CID, "party_type": "supplier"}, {"_id": 0, "id": 1, "site_id": 1})
    moved = s().put(f"{BASE_URL}/api/challans/{old['id']}", json=challan("subcontractor", old["site_id"]), timeout=60)
    assert moved.status_code == 409


def test_every_type_has_its_hisaab():
    types = {t["code"]: t for t in s().get(f"{BASE_URL}/api/party-types", timeout=60).json()["party_types"]}
    for code, model in FIXED.items():
        assert types[code]["hisaab_model"] == model and types[code]["hisaab_fixed"]
    sup = types["supplier"]
    assert s().put(f"{BASE_URL}/api/party-types/{sup['id']}", json={"hisaab_model": "kaam"}, timeout=60).status_code == 409


def test_new_type_picks_its_hisaab():
    made = s().post(f"{BASE_URL}/api/party-types", json={"code": "test_p22_transporter", "label": "TEST p22 Transporter"}, timeout=60)
    assert made.status_code == 200, made.text[:200]
    picked = s().post(f"{BASE_URL}/api/party-types", json={"code": "test_p22_vendor", "label": "TEST p22 Vendor", "hisaab_model": "fees"}, timeout=60)
    assert picked.status_code == 200, picked.text[:200]
    bad = s().post(f"{BASE_URL}/api/party-types", json={"code": "test_p22_bad", "label": "TEST p22 Bad", "hisaab_model": "maal"}, timeout=60)
    assert bad.status_code == 400
    types = {t["code"]: t for t in s().get(f"{BASE_URL}/api/party-types", timeout=60).json()["party_types"]}
    assert types["test_p22_transporter"]["hisaab_model"] == "trip"   # from its name
    assert types["test_p22_vendor"]["hisaab_model"] == "fees" and not types["test_p22_vendor"]["hisaab_fixed"]
    vid = types["test_p22_vendor"]["id"]
    assert s().put(f"{BASE_URL}/api/party-types/{vid}", json={"hisaab_model": "kiraya"}, timeout=60).status_code == 200
    assert s().put(f"{BASE_URL}/api/party-types/{vid}", json={"hisaab_model": "staff"}, timeout=60).status_code == 400
    assert DB.party_types.find_one({"id": vid}, {"_id": 0, "hisaab_model": 1}) == {"hisaab_model": "kiraya"}
    for code in ("test_p22_transporter", "test_p22_vendor"):
        assert s().put(f"{BASE_URL}/api/party-types/{types[code]['id']}", json={"is_active": False}, timeout=60).status_code == 200
