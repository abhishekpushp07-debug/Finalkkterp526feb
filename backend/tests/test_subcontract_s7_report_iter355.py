"""Iter355 S7 Subcontract report extra checks (read only): totals add up, filters, period rules, ledger consistency. ST7301 owner."""
import os

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        BASE_URL = next(line.split("=", 1)[1].strip() for line in f if line.startswith("REACT_APP_BACKEND_URL"))
API = f"{BASE_URL}/api"
REP = f"{API}/labour-register/subcontracts/report"
SITE = "deb974e0-4e0b-4090-aeaf-5a6a9a5b902f"
PARTY = "75781069-e88d-4795-a3ab-a9d3648a7933"
S5 = "175df923-3f3b-4db7-a8d8-caf2329f1ca9"
MONEY = ("billed_gross", "billed_gross_to_date", "katauti", "gst", "bill_net", "retention_kept", "retention_held")


@pytest.fixture(scope="module")
def s():
    r = requests.post(f"{API}/auth/login", json={"company_code": "ST7301", "phone": "9111107301", "pin": "4643"}, timeout=60)
    if r.status_code != 200:
        pytest.skip("login failed")
    ss = requests.Session()
    ss.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return ss


def rep(s, **p):
    r = s.get(REP, params=p, timeout=90)
    assert r.status_code == 200, r.text
    return r.json()


def cents(v):
    return round((v or 0) * 100)


# Whole-company report: contractor totals = sum of theka rows; summary = sum of contractors (paise exact)
def test_totals_add_up_company(s):
    d = rep(s)
    assert d["summary"]["contractors"] == len(d["contractors"])
    assert d["summary"]["thekas"] == sum(len(c["thekas"]) for c in d["contractors"])
    for k in MONEY:
        assert sum(cents(c["totals"][k]) for c in d["contractors"]) == cents(d["summary"][k]), k
        for c in d["contractors"]:
            assert sum(cents(t["money"][k]) for t in c["thekas"]) == cents(c["totals"][k]), (k, c["party_name"])
    for c in d["contractors"]:
        assert sum(cents(t["kimat"]["total"]) for t in c["thekas"]) == cents(c["totals"]["kimat"])
        assert set(c["ledger"] or {}) >= {"billed", "paid", "retention_held", "payable_now", "advance", "liability", "balance"} or c["ledger"] is None
        for t in c["thekas"]:
            assert t["party_id"] == c["party_id"]
            assert t["money"]["retention_held"] >= -0.01
            assert t["money"]["billed_gross"] <= t["money"]["billed_gross_to_date"] + 0.01


# Party + site filters narrow the list; status=active only active thekas
def test_party_site_status_filters(s):
    d = rep(s, party_ids=PARTY, site_ids=SITE)
    assert [c["party_id"] for c in d["contractors"]] == [PARTY]
    assert all(t["site_id"] == SITE for t in d["contractors"][0]["thekas"])
    assert any(t["id"] == S5 for t in d["contractors"][0]["thekas"])
    a = rep(s, status="active", party_ids=PARTY)
    assert all(t["status"] == "active" for c in a["contractors"] for t in c["thekas"])
    allr = rep(s, status="all", party_ids=PARTY)
    assert sum(len(c["thekas"]) for c in allr["contractors"]) >= sum(len(c["thekas"]) for c in a["contractors"])
    # options still list every party (not narrowed by party filter)
    assert len(d["options"]["parties"]) >= 1 and len(d["options"]["works"]) >= 1


# Unknown ids -> empty list, not an error
def test_unknown_filter_empty(s):
    d = rep(s, party_ids="nope-xyz")
    assert d["contractors"] == [] and d["summary"]["thekas"] == 0


# Period: retention_held / to-date / baaki / unbilled independent of From; period money only from bills inside
def test_period_from_does_not_change_as_of_values(s):
    full = rep(s, party_ids=PARTY, site_ids=SITE)
    later = rep(s, party_ids=PARTY, site_ids=SITE, date_from="2026-12-01")
    f = {t["id"]: t for t in full["contractors"][0]["thekas"]}
    for t in later["contractors"][0]["thekas"]:
        o = f[t["id"]]
        for k in ("billed_gross_to_date", "retention_held", "baaki"):
            assert t["money"][k] == o["money"][k], (k, t["work_name"])
        assert t["unbilled"] == o["unbilled"]
        assert cents(t["money"]["bill_net"]) == sum(cents(b["bill_net"]) for b in t["bills"] if b["in_period"])
        assert all((b["bill_date"] >= "2026-12-01") == b["in_period"] for b in t["bills"])
    assert later["period"]["from"] == "2026-12-01"


# Ledger consistency vs theka bills
def test_ledger_bounds(s):
    d = rep(s, party_ids=PARTY)
    c = d["contractors"][0]
    assert c["ledger"]["billed"] >= c["totals"]["bill_net"] - 0.01
    assert c["totals"]["retention_held"] <= c["ledger"]["retention_held"] + 0.01


# Bad inputs -> 400; no auth -> 401/403
@pytest.mark.parametrize("p", [{"status": "open"}, {"date_from": "abc"}, {"date_to": "2026-02-30"}, {"date_from": "2026-12-10", "date_to": "2026-12-01"}])
def test_bad_inputs(s, p):
    r = s.get(REP, params=p, timeout=60)
    assert r.status_code == 400, (p, r.status_code, r.text)
    assert isinstance(r.json().get("detail"), str)


def test_no_auth():
    assert requests.get(REP, timeout=60).status_code in (401, 403)


# Regression: old subcontract endpoints still respond
def test_regression_endpoints(s):
    r = s.get(f"{API}/labour-register/subcontracts/site/{SITE}", timeout=60)
    assert r.status_code == 200 and len(r.json()["thekas"]) > 0
