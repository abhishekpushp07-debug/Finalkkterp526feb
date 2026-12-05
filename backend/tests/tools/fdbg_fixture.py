"""Phase 3 FD / BG fixture (ST7301 "S1 Site", TEST data, kept Rejected for the rejected-vs-absent twin). Run `make` once
(writes /app/test_reports/salrj/fdbg.json), then `reject` (Step Checker first reject, Step Checker Two final).
Z funded FD 250 (Rejected: bank debit and FD asset out); Y funded FD 350 with release Y1 120 + interest 4 (Y1 Rejected);
X funded FD 200 backing BG X1 180 (X1 Rejected: exposure and lien out) with charge X1c 25 + GST 4.5 (Rejected)."""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import BASE_URL, login_session  # noqa: E402
from rj_fixture import decide  # noqa: E402

OUT = "/app/test_reports/salrj/fdbg.json"
API = f"{BASE_URL}/api"
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
LATER = (datetime.date.fromisoformat(TODAY) + datetime.timedelta(days=365)).isoformat()


def ok(r):
    assert r.status_code == 200, f"{r.status_code} {r.text[:300]}"
    return r.json()


if sys.argv[1] == "make":
    if os.path.exists(OUT):
        sys.exit(f"{OUT} exists")
    owner = login_session("ST7301", "9111107301")
    sites = ok(owner.get(f"{API}/sites", params={"limit": 50}))
    site = next(s for s in (sites.get("sites") or sites.get("data") or sites) if s["name"] == "S1 Site")["id"]
    bank = ok(owner.get(f"{API}/bank-accounts", params={"limit": 200}))["accounts"][0]["id"]
    tender = ok(owner.get(f"{API}/fd-bg/purposes"))["purposes"][0]["id"]

    def fd(name, amount):
        return ok(owner.post(f"{API}/fd-bg/fd", json={"site_id": site, "bank_account_id": bank, "fd_number": f"TESTRJ{name}", "principal_amount": amount,
                                                       "start_date": TODAY, "maturity_date": LATER, "funding_basis": "funded"}))["fd"]
    fx = {"Z": fd("FDZ", 250), "Y": fd("FDY", 350), "X": fd("FDX", 200)}
    fx["Y1"] = ok(owner.post(f"{API}/source-actions/fd_master/{fx['Y']['id']}", json={"action": "release", "date": TODAY, "reason": "TEST fdbgrj fixture",
                                                                                        "amount": 120, "interest": 4}))["result"]["cash_movement"]
    fx["X1"] = ok(owner.post(f"{API}/fd-bg/bg", json={"site_id": site, "bg_number": "TESTRJBGX1", "bank_account_id": bank, "bg_amount": 180, "issue_date": TODAY,
                                                       "expiry_date": LATER, "linked_fd_id": fx["X"]["id"], "purpose_id": tender}))["bg"]
    fx["X1c"] = ok(owner.post(f"{API}/fd-bg/bg/{fx['X1']['id']}/charges", json={"charge_date": TODAY, "charge_type": "COMMISSION", "amount": 25, "gst_amount": 4.5,
                                                                                  "remarks": "TEST fdbgrj fixture"}))["charge"]
    json.dump({k: v["id"] for k, v in fx.items()}, open(OUT, "w"), indent=1)
    print(open(OUT).read())
else:
    fx = json.load(open(OUT))
    picks = [("fd_master", fx["Z"]), ("fd_cash_movements", fx["Y1"]), ("bg_master", fx["X1"]), ("bg_charges", fx["X1c"])]
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    decide(first, picks, "first reject")
    decide(second, picks, "second opinion, final")
