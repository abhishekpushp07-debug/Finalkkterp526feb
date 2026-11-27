"""Cash Day Book over the public URL (iter 286): owner totals, site filter, one-day, all-time, edge dates, checker denied."""
import os
import pytest
import requests

BASE = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE:
    for line in open("/app/frontend/.env"):
        if line.startswith("REACT_APP_BACKEND_URL="):
            BASE = line.split("=", 1)[1].strip().rstrip("/")
URL = f"{BASE}/api/reports/cash-day-book"
PIN = "4643"


def login(phone):
    r = requests.post(f"{BASE}/api/auth/login", json={"company_code": "WA2606", "phone": phone, "pin": PIN}, timeout=30)
    assert r.status_code == 200, r.text
    d = r.json()
    return {"Authorization": f"Bearer {d.get('access_token') or d.get('token')}"}


@pytest.fixture(scope="module")
def owner():
    return login("9111102606")


@pytest.fixture(scope="module")
def nov(owner):
    r = requests.get(URL, params={"date_from": "2026-11-01", "date_to": "2026-11-30"}, headers=owner, timeout=60)
    assert r.status_code == 200, r.text
    return r.json()


def m(x):
    return round(x + 0.0, 2)


# Summary maths
def test_tiles_math(nov):
    s = nov["summary"]
    assert m(s["net_cash"]) == m(s["cash_in"] - s["cash_out"])
    assert m(s["closing"]) == m(s["opening"] + s["net_cash"])
    assert m(s["cash_in"]) == m(sum(g["cash_in"] for g in nov["segments"]))
    assert m(s["cash_out"]) == m(sum(g["cash_out"] for g in nov["segments"]))
    assert "'_id'" not in str(nov)


# Transfers apart and wallet roll
def test_transfers_and_wallets(nov):
    t = {(x["from_wallet"], x["to_wallet"], x["amount"], x["date"]) for x in nov["transfers"]}
    assert ("WK Factory Cash", "WK Staff Wallet", 20000, "2026-11-02") in t, t
    assert ("WK Factory Cash", "WK Site Wallet", 5000, "2026-11-02") in t, t
    for w in nov["wallets"]:
        assert m(w["opening"] + w["cash_in"] - w["cash_out"] + w["transfer_in"] - w["transfer_out"]) == m(w["closing"]), w
    assert all("transfer" not in r["kind"].lower() for g in nov["segments"] for r in g["rows"])


# Govt cheque rows
def test_cheque_rows(nov):
    rows = [r for g in nov["segments"] for r in g["rows"] if r["mode"] != "Cash"]
    govt = [r for r in rows if r["kind"].startswith("Govt receipt")]
    assert govt and all(r["mode"] == "Cheque" for r in govt)
    signed = sum(r["amount"] if r["direction"] == "in" else -r["amount"] for r in rows)
    assert m(signed) == m(nov["summary"]["cheque_in"])


# Site filter
def test_site_filter(owner, nov):
    seg = next(g for g in nov["segments"] if g["site_id"])
    r = requests.get(URL, params={"date_from": "2026-11-01", "date_to": "2026-11-30", "site_ids": seg["site_id"]}, headers=owner, timeout=60).json()
    assert [g["site_id"] for g in r["segments"]] == [seg["site_id"]]
    assert r["segments"][0]["cash_in"] == seg["cash_in"] and r["segments"][0]["cash_out"] == seg["cash_out"]


# One day + all time
def test_one_day_and_all_time(owner):
    r = requests.get(URL, params={"date_from": "2026-11-27", "date_to": "2026-11-27"}, headers=owner, timeout=60)
    assert r.status_code == 200 and r.json()["period"] == {"from": "2026-11-27", "to": "2026-11-27"}
    a = requests.get(URL, params={"date_from": "0001-01-01"}, headers=owner, timeout=90)
    assert a.status_code == 200, a.text[:300]
    assert a.json()["period"]["from"] == "0001-01-01"
    # All Time from the UI sends only date_from=0001-01-01: period must run to today, not stop at 0001-01-01
    assert a.json()["period"]["to"] != "0001-01-01", a.json()["period"]
    assert a.json()["summary"]["entries"] > 0


# Bad inputs must not 500
@pytest.mark.parametrize("params", [{"date_from": "abc"}, {"date_from": "2026-11-30", "date_to": "2026-11-01"}, {"date_from": "2026-13-45"}])
def test_bad_dates(owner, params):
    r = requests.get(URL, params=params, headers=owner, timeout=60)
    assert r.status_code in (400, 422), (r.status_code, r.text[:200])


# Access
def test_checker_denied_and_unauth():
    assert requests.get(URL, timeout=30).status_code in (401, 403)
    r = requests.get(URL, params={"date_from": "2026-11-01", "date_to": "2026-11-30"}, headers=login("9111102607"), timeout=30)
    assert r.status_code == 403, r.text
