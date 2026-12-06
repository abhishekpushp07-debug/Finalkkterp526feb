# Rejected rows (GET /api/rejected-counts/{module}) - read-only checks over the PUBLIC URL, ST7301 Owner + site-limited person.
import sys

import pytest
import requests

sys.path.insert(0, "/app/backend/tests/tools/lean")
from perm_people import database, people  # noqa: E402
from auth_session_helper import BASE_URL, login_session  # noqa: E402

API = f"{BASE_URL}/api"
MODS = ["fd_master", "fd_cash_movements", "bg_master", "bg_charges", "loan_disbursements_v2", "loan_payments_v2",
        "loan_rate_events", "p2_deals", "p2_receipts"]
ROW_KEYS = {"id", "date", "no", "kind", "amount", "amount_kind", "site", "reason", "parent_id"}


@pytest.fixture(scope="module")
def actors():
    db = database()
    owner = people(db, ["ST7301"], owners=True)
    limited = people(db, ["ST7301"], limited_only=True)
    if not owner:
        pytest.skip("no ST7301 owner")
    return {"owner": owner[0], "limited": limited[0] if limited else None, "db": db}


def sess(pair):
    return login_session(pair[0]["code"], pair[1]["phone"])


# Auth
@pytest.mark.parametrize("module", ["fd_master", "p2_receipts"])
def test_no_token_401(module):
    r = requests.get(f"{API}/rejected-counts/{module}", timeout=30)
    assert r.status_code in (401, 403)


# Owner: every module shape + count == pill
def test_owner_rows_match_pills(actors):
    s = sess(actors["owner"])
    pills = s.get(f"{API}/rejected-counts", timeout=60).json()
    have = {m["key"]: m["count"] for m in pills["modules"]}
    for m in MODS:
        r = s.get(f"{API}/rejected-counts/{m}", timeout=60)
        assert r.status_code == 200, (m, r.status_code)
        d = r.json()
        assert d["module"] == m and d["days"] == 30
        assert (d["from"], d["to"]) == (pills["from"], pills["to"])
        assert d["count"] == have[m], (m, d["count"], have[m])
        assert len(d["rows"]) == min(d["count"], 200)
        dates = [x["date"] for x in d["rows"]]
        assert dates == sorted(dates, reverse=True), m
        for row in d["rows"]:
            assert set(row) == ROW_KEYS, (m, set(row) ^ ROW_KEYS)
            assert pills["from"] <= str(row["date"]) <= pills["to"]
            assert row["amount_kind"] == ("rate" if m == "loan_rate_events" else "money")
            assert isinstance(row["id"], str) and row["id"]
        print(m, d["count"], "parent_empty", sum(1 for x in d["rows"] if not x["parent_id"]),
              "no_empty", sum(1 for x in d["rows"] if not x["no"]))


# Other modules -> 404
@pytest.mark.parametrize("module", ["bills", "staff_advances", "nope"])
def test_owner_other_module_404(actors, module):
    r = sess(actors["owner"]).get(f"{API}/rejected-counts/{module}", timeout=30)
    assert r.status_code == 404


# Site-limited person: 404 without pill, only own-site rows
def test_limited_person(actors):
    if not actors["limited"]:
        pytest.skip("no limited person")
    company, user = actors["limited"]
    s = sess(actors["limited"])
    pills = s.get(f"{API}/rejected-counts", timeout=60).json()
    have = {m["key"]: m["count"] for m in pills["modules"]}
    mine = set(user.get("assigned_site_ids") or [])
    print("limited pills", {k: v for k, v in have.items() if k in MODS})
    for m in MODS:
        r = s.get(f"{API}/rejected-counts/{m}", timeout=60)
        if m not in have:
            assert r.status_code == 404, (m, r.status_code)
            continue
        assert r.status_code == 200
        d = r.json()
        assert d["count"] == have[m]
        ids = [x["id"] for x in d["rows"]]
        for doc in actors["db"][m].find({"id": {"$in": ids}}, {"_id": 0}):
            site = doc.get("site_id") or doc.get("office_site_id")
            assert site in mine, (m, doc["id"][:8])
    for m in ["loan_disbursements_v2", "loan_payments_v2", "loan_rate_events"]:
        if m not in have:
            assert s.get(f"{API}/rejected-counts/{m}", timeout=30).status_code == 404
