# Iteration 199: regression for speed refactor (saves, idempotency, validation order, auth/permissions, cache freshness)
# Writes ONLY in fictional PE9301. FU1750/GC0001 are read-only (GC0001 only denied write attempts).
import os
import uuid
import time
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    for line in open("/app/frontend/.env"):
        if line.startswith("REACT_APP_BACKEND_URL="):
            BASE_URL = line.split("=", 1)[1].strip().rstrip("/")
API = f"{BASE_URL}/api"
GC_SITE_B = "bffcc701-751e-450d-98af-238d9f50addd"
GC_SITE_A = "14603a2b-a620-4700-a858-2c0bece7c668"


def login(code, phone):
    r = requests.post(f"{API}/auth/login", json={"company_code": code, "phone": phone}, timeout=60)
    if r.status_code != 200:
        pytest.skip(f"login {code}/{phone} failed {r.status_code}")
    return {"Authorization": "Bearer " + r.json()["token"]}


@pytest.fixture(scope="module")
def pe():
    h = login("PE9301", "9093010001")
    sites = requests.get(f"{API}/sites", headers=h, timeout=60).json()["sites"]
    site = next(s for s in sites if s["name"] == "Perf Site")
    parties = requests.get(f"{API}/parties", headers=h, params={"search": "Perf Supplier", "limit": 50}, timeout=60).json()["data"]
    party = next(p for p in parties if p["name"] == "Perf Supplier")
    return {"h": h, "site": site["id"], "party": party["id"]}


@pytest.fixture(scope="module")
def fu():
    return login("FU1750", "9017532522")


def bill_body(pe, amt=10):
    return {"bill_date": "2026-11-10", "bill_type": "supplier_bill", "party_id": pe["party"], "party_type": "supplier", "site_id": pe["site"],
            "line_items": [{"item_name": "TEST_iter199 service", "track_inventory": False, "quantity": 1, "rate": amt, "amount": amt, "total_amount": amt}],
            "subtotal": amt, "grand_total": amt, "remarks": "TEST_iter199"}


def pay_body(pe, amt=5):
    return {"payment_date": "2026-11-10", "payment_type": "supplier", "party_id": pe["party"], "party_type": "supplier", "site_id": pe["site"],
            "is_cash": True, "amount": amt, "reference_no": "TEST_iter199", "remarks": "TEST_iter199"}


def challan_body(pe, amt=7):
    return {"challan_date": "2026-11-10", "site_id": pe["site"], "party_id": pe["party"], "party_type": "supplier",
            "line_items": [{"item_name": "TEST_iter199 cement", "unit": "bag", "quantity": 1, "rate": amt, "amount": amt}],
            "grand_total": amt, "remarks": "TEST_iter199"}


def post(h, path, body, key=None):
    return requests.post(f"{API}{path}", headers={**h, "Idempotency-Key": key or str(uuid.uuid4())}, json=body, timeout=120)


def entity(resp, name):
    j = resp.json()
    return j.get(name) or j


def count(h, path, key):
    j = requests.get(f"{API}{path}", headers=h, params={"limit": 1}, timeout=60).json()
    return j.get("total", len(j.get(key, [])))


# --- Saves + reads + ledger ---
class TestSaves:
    def test_bill_save_and_lists_and_ledger(self, pe):
        r = post(pe["h"], "/bills", bill_body(pe, 11.25))
        assert r.status_code == 200, r.text
        b = entity(r, "bill")
        assert abs(b["grand_total"] - 11.25) < 0.001
        lst = requests.get(f"{API}/bills", headers=pe["h"], params={"limit": 50}, timeout=60).json()["bills"]
        row = next((x for x in lst if x["id"] == b["id"]), None)
        assert row, "bill not in list"
        assert row.get("site_name") == "Perf Site" and row.get("party_name") == "Perf Supplier", row
        led = requests.get(f"{API}/ledgers/{pe['party']}", headers=pe["h"], params={"page_size": 500}, timeout=60).json()
        ids = [e.get("entity_id") for e in led["entries"]]
        if b["id"] not in ids and led.get("has_more"):
            led = requests.get(f"{API}/ledgers/{pe['party']}", headers=pe["h"], params={"page": 2, "page_size": 500}, timeout=60).json()
            ids += [e.get("entity_id") for e in led["entries"]]
        assert b["id"] in ids

    def test_payment_save_and_lists_and_ledger(self, pe):
        r = post(pe["h"], "/payments", pay_body(pe, 6.5))
        assert r.status_code == 200, r.text
        p = entity(r, "payment")
        assert abs(p["amount"] - 6.5) < 0.001 and p["is_cash"] is True
        lst = requests.get(f"{API}/payments", headers=pe["h"], params={"limit": 50}, timeout=60).json()["payments"]
        row = next((x for x in lst if x["id"] == p["id"]), None)
        assert row and row.get("site_name") == "Perf Site" and row.get("party_name") == "Perf Supplier", row
        led = requests.get(f"{API}/ledgers/{pe['party']}", headers=pe["h"], params={"page_size": 500}, timeout=60).json()
        assert p["id"] in [e.get("entity_id") for e in led["entries"]] or led.get("has_more")

    def test_challan_save_and_list(self, pe):
        r = post(pe["h"], "/challans", challan_body(pe, 7))
        assert r.status_code == 200, r.text
        c = entity(r, "challan")
        assert abs(c["grand_total"] - 7) < 0.001
        lst = requests.get(f"{API}/challans", headers=pe["h"], params={"limit": 50}, timeout=60).json()
        rows = lst.get("challans") or lst.get("data") or []
        row = next((x for x in rows if x["id"] == c["id"]), None)
        assert row, "challan not in list"
        assert row.get("site_name", "Perf Site") == "Perf Site"


# --- Idempotency ---
class TestIdempotency:
    def test_replay_same_body(self, pe):
        key = str(uuid.uuid4())
        before = count(pe["h"], "/bills", "bills")
        r1 = post(pe["h"], "/bills", bill_body(pe, 3), key)
        r2 = post(pe["h"], "/bills", bill_body(pe, 3), key)
        assert r1.status_code == 200 and r2.status_code == 200, (r1.text, r2.text)
        assert entity(r1, "bill")["id"] == entity(r2, "bill")["id"]
        assert count(pe["h"], "/bills", "bills") == before + 1

    def test_same_key_different_body_409(self, pe):
        key = str(uuid.uuid4())
        r1 = post(pe["h"], "/payments", pay_body(pe, 2), key)
        assert r1.status_code == 200
        before = count(pe["h"], "/payments", "payments")
        r2 = post(pe["h"], "/payments", pay_body(pe, 3), key)
        assert r2.status_code == 409, r2.text
        assert count(pe["h"], "/payments", "payments") == before


# --- Validation order / no lingering lock ---
class TestValidation:
    @pytest.mark.parametrize("path,mk,mut,code,msg", [
        ("/bills", bill_body, {"site_id": "nope"}, 404, "Site not found"),
        ("/bills", bill_body, {"party_id": "nope"}, 404, "Party not found"),
        ("/bills", bill_body, {"party_type": "labour_contractor", "bill_type": "labour_bill"}, 400, "mismatch"),
        ("/payments", pay_body, {"site_id": "nope"}, 404, "Site not found"),
        ("/payments", pay_body, {"party_id": "nope"}, 404, "Party not found"),
        ("/payments", pay_body, {"party_type": "labour_contractor"}, 400, "mismatch"),
        ("/payments", pay_body, {"payment_type": "bogus_type"}, 400, "payment_type"),
        ("/payments", pay_body, {"is_cash": False}, 400, "Bank account"),
        ("/payments", pay_body, {"is_cash": False, "bank_account_id": "nope"}, 400, "bank_account_id"),
        ("/challans", challan_body, {"site_id": "nope"}, 404, "Site not found"),
        ("/challans", challan_body, {"party_id": "nope"}, 404, "Party not found"),
        ("/challans", challan_body, {"party_type": "labour_contractor"}, 400, "mismatch"),
    ])
    def test_errors_then_valid_save(self, pe, path, mk, mut, code, msg):
        key = path.strip("/")
        before = count(pe["h"], path, key)
        r = post(pe["h"], path, {**mk(pe), **mut})
        assert r.status_code == code, r.text
        assert msg.lower() in r.text.lower(), r.text
        assert count(pe["h"], path, key) == before
        t0 = time.time()
        ok = post(pe["h"], path, mk(pe, 1))
        assert ok.status_code == 200, f"follow-up save {ok.status_code} {ok.text[:200]}"
        assert time.time() - t0 < 15

    def test_challan_missing_party(self, pe):
        r = post(pe["h"], "/challans", {**challan_body(pe), "party_id": "nope"})
        print("challan wrong party ->", r.status_code, r.text[:200])
        assert r.status_code in (200, 400, 404)


# --- Auth / permissions ---
class TestAuth:
    @pytest.mark.parametrize("code,phone,admin", [("FU1750", "9017532522", True), ("FU1750", "9017532602", False),
                                                  ("GC0001", "9000000108", False), ("GC0001", "9000000104", False)])
    def test_me(self, code, phone, admin):
        h = login(code, phone)
        me = requests.get(f"{API}/auth/me", headers=h, timeout=60).json()
        u = me.get("user", me)
        print(code, phone, {k: u.get(k) for k in ("is_admin", "is_owner", "role", "assigned_site_ids")}, "perms", len(u.get("permissions") or []))
        assert bool(u.get("is_admin") or u.get("is_owner")) == admin

    def test_readonly_cannot_create_bill(self):
        h = login("GC0001", "9000000108")
        before = count(h, "/bills", "bills")
        body = {"bill_date": "2026-11-10", "bill_type": "supplier_bill", "party_id": "x", "party_type": "supplier", "site_id": GC_SITE_A,
                "line_items": [{"item_name": "TEST_denied", "quantity": 1, "rate": 1, "amount": 1, "total_amount": 1}], "subtotal": 1, "grand_total": 1}
        r = post(h, "/bills", body)
        assert r.status_code == 403, r.text
        assert count(h, "/bills", "bills") == before

    def test_supervisor_site_scope(self):
        h = login("GC0001", "9000000104")
        r = requests.get(f"{API}/bills", headers=h, params={"site_id": GC_SITE_B, "limit": 50}, timeout=60)
        if r.status_code == 200:
            assert all(b.get("site_id") != GC_SITE_B for b in r.json().get("bills", []))
        else:
            assert r.status_code in (403, 404)
        allb = requests.get(f"{API}/bills", headers=h, params={"limit": 200}, timeout=60).json().get("bills", [])
        assert all(b.get("site_id") != GC_SITE_B for b in allb)


# --- Consistent reads + cache freshness ---
class TestReads:
    @pytest.mark.parametrize("path", ["/dashboard/company-report/current_status_v1", "/kpi/pack", "/dashboard/stats", "/bills", "/payments",
                                      "/sites", "/party-types", "/projects", "/simple-reports/suppliers/due-summary"])
    def test_fu1750_reads(self, fu, path):
        h = fu
        r = requests.get(f"{API}{path}", headers=h, timeout=120)
        assert r.status_code == 200, r.text[:300]
        r2 = requests.get(f"{API}{path}", headers=h, timeout=120)
        assert r2.status_code == 200

    def test_cache_freshness_after_save(self, pe):
        def snap():
            cs = requests.get(f"{API}/dashboard/company-report/current_status_v1", headers=pe["h"], timeout=60).json()["company_totals"]["total_bill_value"]
            st = requests.get(f"{API}/dashboard/stats", headers=pe["h"], timeout=60).json()["bills"]
            return cs, st["total"], st["total_amount"]
        a = snap()
        r = post(pe["h"], "/bills", bill_body(pe, 13.37))
        assert r.status_code == 200
        b = snap()
        print("before", a, "after", b)
        assert abs(b[0] - a[0] - 13.37) < 0.01, "current status stale"
        assert b[1] == a[1] + 1 and abs(b[2] - a[2] - 13.37) < 0.01, "dashboard stats stale"
