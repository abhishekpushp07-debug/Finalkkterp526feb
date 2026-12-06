# Checking pending: 2nd Opinion (flagged) entries always listed, counts independent of order (iter421). Read-only.
import os
import sys
import pytest
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests.auth_session_helper import BASE_URL, login_session  # noqa: E402

MODS = ["challans", "bills", "payments", "expenses", "govt_receipts", "staff_advances", "salary_slips"]


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


@pytest.fixture(scope="module")
def both(owner):
    a = owner.get(f"{BASE_URL}/api/checking/pending", params={"light": "true"}, timeout=90)
    b = owner.get(f"{BASE_URL}/api/checking/pending", params={"light": "true", "newest": "true"}, timeout=90)
    assert a.status_code == 200 and b.status_code == 200
    return a.json(), b.json()


@pytest.fixture(scope="module")
def dbc():
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def _flagged(d):
    return [e for e in d["entries"] if e.get("checked_status") == "flagged"]


def test_total_same_both_orders(both):
    a, b = both
    print("total", a["total"], b["total"], "entries", len(a["entries"]), len(b["entries"]))
    assert a["total"] == b["total"]


def test_flagged_same_both_orders(both):
    a, b = both
    fa = {(e["_module"], e["id"]) for e in _flagged(a)}
    fb = {(e["_module"], e["id"]) for e in _flagged(b)}
    print("flagged", len(fa), len(fb))
    assert fa == fb


def test_entry_count_same_both_orders(both):
    a, b = both
    assert len(a["entries"]) == len(b["entries"])


def test_types_same_both_orders(both):
    a, b = both
    ta = {t["key"]: t["count"] for t in a["types"]}
    tb = {t["key"]: t["count"] for t in b["types"]}
    print(ta)
    assert ta == tb


def test_payments_flagged_vs_db(both, dbc):
    a, b = both
    comp = dbc.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}) or dbc.companies.find_one({"company_code": "ST7301"}, {"_id": 0, "id": 1})
    cid = comp["id"]
    for mod in MODS:
        nf = dbc[mod].count_documents({"company_id": cid, "checked_status": "flagged", **({"status": {"$ne": "converted"}} if mod == "challans" else {})})
        nu = dbc[mod].count_documents({"company_id": cid, "checked_status": "unchecked", **({"status": {"$ne": "converted"}} if mod == "challans" else {})})
        for d in (a, b):
            shown = [e for e in d["entries"] if e["_module"] == mod]
            sf = sum(1 for e in shown if e.get("checked_status") == "flagged")
            su = len(shown) - sf
            print(mod, "db flagged", nf, "unchecked", nu, "shown flagged", sf, "unchecked", su)
            assert sf == nf
            assert su == min(nu, 500)


def test_total_matches_capped(both):
    a, _ = both
    caps = a["capped"]
    print("capped", caps)
    assert "payments" in caps


def test_newest_payments_first(both):
    a, b = both
    pa = [e["created_at"] for e in a["entries"] if e["_module"] == "payments" and e.get("checked_status") == "unchecked"]
    pb = [e["created_at"] for e in b["entries"] if e["_module"] == "payments" and e.get("checked_status") == "unchecked"]
    assert max(pb) >= max(pa) and min(pb) >= min(pa)
    assert max(pb) > max(pa)
