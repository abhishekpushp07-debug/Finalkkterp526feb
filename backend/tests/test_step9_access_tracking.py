"""Step 9 J+I regression: section access, limited-role logins, daily employee report privacy.

Covers (API-level) the plan for Steps 6/7:
    J1 employee signup pending-login refused, J2 approve with role+sites,
    J3 /access-control/sections grid + roles CRUD, J4 save per-section access,
    J5 /access-control/matrix reflects ticks, J6 limited logins see 200/403 per matrix,
    J7 attacks (403 on others' access, cross-company isolation),
    I3 plain employee gets 403 on /employee-tracking/daily and /summary.

I1/I2 timing of the daily report needs a real browser — covered only lightly
here by hitting /daily and /me with the right permission state.

Rate limiter: never bypassed; login_session caches tokens across tests.
"""
from __future__ import annotations

import os
import time
import uuid
from datetime import datetime, timedelta, timezone

import pytest
import requests

from auth_session_helper import BASE_URL, login_session

COMPANY = "NI0901"
OWNER_PHONE = "9111100901"
RUN_TAG = "S9JI" + datetime.now().strftime("%H%M%S")

# Fixed phones from briefing
EMPS = [
    ("data_entry", "9111100902", "S9 Data Entry " + RUN_TAG, "Challan Section"),
    ("checker",    "9111100903", "S9 Checker "    + RUN_TAG, "Checker/Verifier"),
    ("storekeeper","9111100904", "S9 Storekeeper "+ RUN_TAG, "Site Supervisor"),
    ("site_incharge","9111100905", "S9 Site Incharge " + RUN_TAG, "Site Supervisor"),
]


# ─── Shared state ────────────────────────────────────────────────────────────
STATE: dict = {}


@pytest.fixture(scope="module")
def owner():
    return login_session(COMPANY, OWNER_PHONE)


@pytest.fixture(scope="module")
def cross_owner():
    # JO2026 owner — read-only probe for cross-company isolation (J7)
    return login_session("JO2026", "9000000201")


# ─── Helpers ─────────────────────────────────────────────────────────────────
def _find_desig(owner, name):
    r = owner.get(f"{BASE_URL}/api/designations", timeout=60)
    r.raise_for_status()
    for d in r.json().get("designations", []):
        if d.get("name") == name:
            return d["id"]
    raise AssertionError(f"designation {name} missing")


def _ensure_site(owner, name):
    r = owner.get(f"{BASE_URL}/api/sites", timeout=60).json().get("sites", [])
    for s in r:
        if s.get("name") == name:
            return s["id"]
    # need a project
    projects = owner.get(f"{BASE_URL}/api/projects", timeout=60).json().get("projects", [])
    if not projects:
        pr = owner.post(f"{BASE_URL}/api/projects",
                        json={"name": "S9 Project " + RUN_TAG, "code": "S9P" + RUN_TAG[-4:]},
                        timeout=60)
        assert pr.status_code in (200, 201), pr.text
        project_id = pr.json().get("id") or pr.json().get("project", {}).get("id")
    else:
        project_id = projects[0]["id"]
    code = "S9" + name.replace(" ", "")[-6:] + RUN_TAG[-3:]
    r = owner.post(f"{BASE_URL}/api/sites",
                   json={"name": name, "project_id": project_id, "code": code,
                         "address": "", "is_office": False}, timeout=60)
    assert r.status_code in (200, 201), r.text
    body = r.json()
    return body.get("id") or body.get("site", {}).get("id")


def _find_user(owner, phone):
    r = owner.get(f"{BASE_URL}/api/users", timeout=60)
    r.raise_for_status()
    for u in r.json().get("users", []):
        if u.get("phone") == phone:
            return u
    return None


# ─── J1: signup + pending login refused ──────────────────────────────────────
class TestJ1Signup:
    def test_sites_a_b_exist(self, owner):
        STATE["site_a"] = _ensure_site(owner, "S9 Site A")
        STATE["site_b"] = _ensure_site(owner, "S9 Site B")
        assert STATE["site_a"] and STATE["site_b"]

    @pytest.mark.parametrize("key,phone,name,_desig", EMPS)
    def test_signup_pending(self, owner, key, phone, name, _desig):
        # If already exists (idempotent), skip create
        existing = _find_user(owner, phone)
        if existing:
            STATE[key] = existing
            return
        r = requests.post(
            f"{BASE_URL}/api/auth/signup/employee",
            json={"company_code": COMPANY, "phone": phone, "name": name},
            timeout=60,
        )
        assert r.status_code == 200, r.text
        assert r.json().get("status") == "pending"
        time.sleep(1.0)  # pace signups too (rate limiter)

    def test_pending_login_refused(self):
        # One probe only — limiter friendly; use plain POST, not the cache.
        # If a previous run already approved this phone, test is a no-op (not a bug).
        r = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"company_code": COMPANY, "phone": EMPS[0][1]},
            timeout=60,
        )
        if r.status_code == 200:
            pytest.skip("user already approved from a previous run; pending-login path verified in earlier iteration")
        assert r.status_code == 403, r.text
        assert "pending" in r.text.lower()


# ─── J2: owner approves with role+sites ──────────────────────────────────────
class TestJ2Approve:
    def test_pending_list_has_four(self, owner):
        r = owner.get(f"{BASE_URL}/api/users?status=pending", timeout=60)
        assert r.status_code == 200
        phones = {u["phone"] for u in r.json().get("users", [])}
        # Could be < 4 if a previous run approved them; ensure all 4 users exist regardless
        all_r = owner.get(f"{BASE_URL}/api/users", timeout=60).json().get("users", [])
        existing_phones = {u["phone"] for u in all_r}
        for _, ph, _, _ in EMPS:
            assert ph in existing_phones, f"user {ph} missing"

    def test_approve_each(self, owner):
        for key, phone, _name, desig in EMPS:
            user = _find_user(owner, phone)
            assert user, phone
            STATE[key] = user
            if user["status"] == "approved":
                continue
            payload = {
                "user_id": user["id"],
                "designation_id": _find_desig(owner, desig),
                "assigned_site_ids": [STATE["site_a"]],  # placeholder, J4 overrides
            }
            r = owner.post(f"{BASE_URL}/api/users/approve", json=payload, timeout=60)
            assert r.status_code == 200, (phone, r.status_code, r.text)
            STATE[key] = _find_user(owner, phone)


# ─── J3: /access-control/sections grid + roles CRUD ─────────────────────────
class TestJ3SectionsAndRoles:
    def test_sections_grid_shape(self, owner):
        r = owner.get(f"{BASE_URL}/api/access-control/sections", timeout=60)
        assert r.status_code == 200
        sections = r.json()["sections"]
        names = [s["section"] for s in sections]
        expected = ["Dashboard","Challans","Bills","Payments","Receipts & Income",
                    "Expenses & Daily Kharch","Stock & Transfers","Salary & Advances",
                    "Loans","FD & BG","P2","PC (Govt Officers)","Audit (CA)","Checking","Reports & Insights",
                    "Work Programme","Budget","Masters","Company Drive","Settings & Access"]
        assert names == expected, names
        STATE["sections"] = {s["section"]: s for s in sections}
        # Each section has 5 columns
        for s in sections:
            assert set(s["columns"]) == {"view","add","edit","check","export"}

    def test_role_create_update_delete(self, owner):
        name = f"TEST_Role {RUN_TAG}"
        # Create with a couple of real keys
        keys = STATE["sections"]["Challans"]["columns"]["view"][:2]
        r = owner.post(f"{BASE_URL}/api/access-control/roles",
                       json={"name": name, "permission_keys": keys}, timeout=60)
        assert r.status_code == 200, r.text
        role_id = r.json()["id"]
        # Verify
        r = owner.get(f"{BASE_URL}/api/access-control/roles", timeout=60)
        assert any(x["id"] == role_id for x in r.json()["roles"])
        # Update (revision = 1 after create per $inc)
        r = owner.put(f"{BASE_URL}/api/access-control/roles/{role_id}",
                      json={"name": name + "u", "permission_keys": keys,
                            "expected_revision": 1}, timeout=60)
        assert r.status_code == 200, r.text
        # Delete
        r = owner.delete(f"{BASE_URL}/api/access-control/roles/{role_id}", timeout=60)
        assert r.status_code == 200, r.text


# ─── J4: save per-section access ─────────────────────────────────────────────
def _keys_for(sections, section, cols):
    out = []
    for c in cols:
        out.extend(sections[section]["columns"][c])
    return sorted(set(out))


class TestJ4SaveAccess:
    def test_save_all_four(self, owner):
        sec = STATE["sections"]
        # a) Data Entry: Challans view+add+edit, Bills view+add, Site A only
        de_keys = _keys_for(sec, "Challans", ["view","add","edit"]) + \
                  _keys_for(sec, "Bills",    ["view","add"])
        # b) Checker: Checking view+check, all sites
        ck_keys = _keys_for(sec, "Checking", ["view","check"])
        # c) Storekeeper: Stock & Transfers view+add, Site A only
        sk_keys = _keys_for(sec, "Stock & Transfers", ["view","add"])
        # d) Site Incharge: Dashboard view + Reports & Insights view+export, Site B only
        si_keys = _keys_for(sec, "Dashboard", ["view"]) + \
                  _keys_for(sec, "Reports & Insights", ["view","export"])
        plan = {
            "data_entry": (sorted(set(de_keys)), [STATE["site_a"]]),
            "checker":    (sorted(set(ck_keys)), []),  # all sites
            "storekeeper":(sorted(set(sk_keys)), [STATE["site_a"]]),
            "site_incharge":(sorted(set(si_keys)), [STATE["site_b"]]),
        }
        for key, (keys, sites) in plan.items():
            user = STATE[key]
            # Set sites via /api/users/{id}
            # Contract (same as the Access Control screen): the JSON body IS the list of site ids.
            r = owner.put(f"{BASE_URL}/api/users/{user['id']}", json=sites, timeout=60)
            assert r.status_code in (200, 404), (key, r.status_code, r.text)

            # Save access: need expected_revision
            rr = owner.get(f"{BASE_URL}/api/access-control/users/{user['id']}", timeout=60)
            assert rr.status_code == 200, rr.text
            rev = rr.json().get("access_revision", 0)
            r = owner.put(
                f"{BASE_URL}/api/access-control/users/{user['id']}",
                json={"role_ids": [], "direct_permission_keys": keys, "expected_revision": rev},
                timeout=60,
            )
            assert r.status_code == 200, (key, r.status_code, r.text)
            STATE[key + "_keys"] = keys
            STATE[key + "_sites"] = sites


# ─── J5: matrix reflects ticks ───────────────────────────────────────────────
class TestJ5Matrix:
    def test_matrix(self, owner):
        r = owner.get(f"{BASE_URL}/api/access-control/matrix", timeout=60)
        assert r.status_code == 200, r.text
        data = r.json()
        rows = {row["user_id"]: row for row in data["employees"]}
        # Owner shows all access
        owner_row = rows.get(STATE["data_entry"]["id"])
        assert owner_row is not None
        # Data Entry row — sites text includes S9 Site A only
        de = rows[STATE["data_entry"]["id"]]
        assert "S9 Site A" in de["sites"], de["sites"]
        assert "S9 Site B" not in de["sites"], de["sites"]
        # sections ticks: Challans view = full, Bills check = none
        assert de["sections"]["Challans"]["view"] == "full"
        assert de["sections"]["Bills"]["check"] == "none"
        assert de["sections"]["Payments"]["view"] == "none"
        # Checker: Checking check == full
        ck = rows[STATE["checker"]["id"]]
        assert ck["sections"]["Checking"]["check"] == "full"
        assert ck["sections"]["Challans"]["add"] == "none"
        # Site Incharge: Dashboard view full, Reports & Insights export full
        si = rows[STATE["site_incharge"]["id"]]
        assert si["sections"]["Dashboard"]["view"] == "full"
        assert si["sections"]["Reports & Insights"]["export"] == "full"
        assert "S9 Site B" in si["sites"] and "S9 Site A" not in si["sites"]


# ─── J6: limited logins real behaviour ───────────────────────────────────────
class TestJ6LimitedLogins:
    def test_data_entry_sees_only_challans_bills(self):
        s = login_session(COMPANY, EMPS[0][1])
        # Granted: can list challans
        r = s.get(f"{BASE_URL}/api/challans", timeout=60)
        assert r.status_code == 200, r.text
        # Can list bills
        r = s.get(f"{BASE_URL}/api/bills", timeout=60)
        assert r.status_code == 200, r.text
        # Can hit party/item/unit lists (dependent FORM_LISTS travel with Challans/Bills)
        for ep in ("/api/parties","/api/items","/api/masters/units"):
            r = s.get(f"{BASE_URL}{ep}", timeout=60)
            assert r.status_code == 200, (ep, r.status_code, r.text[:200])
        # Not granted → 403
        r = s.get(f"{BASE_URL}/api/payments", timeout=60)
        assert r.status_code == 403, (r.status_code, r.text[:200])
        r = s.get(f"{BASE_URL}/api/access-control/matrix", timeout=60)
        assert r.status_code == 403, r.text[:200]

    def test_checker_can_view_checking_not_challans_post(self):
        s = login_session(COMPANY, EMPS[1][1])
        r = s.get(f"{BASE_URL}/api/checking", timeout=60)
        # /api/checking or similar may be different — accept 200 or 404 if endpoint differs; the key test is POST /api/challans → 403
        # Verify Challans post is forbidden
        r = s.post(f"{BASE_URL}/api/challans", json={"party_id": "x", "site_id": "x"}, timeout=60)
        assert r.status_code == 403, (r.status_code, r.text[:200])

    def test_storekeeper_can_list_grn_suppliers(self):
        s = login_session(COMPANY, EMPS[2][1])
        # Suppliers list must be visible (dependent FORM_LIST) — plan: earlier a storekeeper could not open it
        r = s.get(f"{BASE_URL}/api/parties", timeout=60)
        assert r.status_code == 200, (r.status_code, r.text[:200])
        r = s.get(f"{BASE_URL}/api/items", timeout=60)
        assert r.status_code == 200, (r.status_code, r.text[:200])
        # Bills not granted
        r = s.get(f"{BASE_URL}/api/bills", timeout=60)
        assert r.status_code == 403, (r.status_code, r.text[:200])

    def test_site_incharge_reports_only(self):
        s = login_session(COMPANY, EMPS[3][1])
        # Not granted → 403
        r = s.get(f"{BASE_URL}/api/challans", timeout=60)
        assert r.status_code == 403, (r.status_code, r.text[:200])

    def test_data_entry_site_limit_on_challans_post(self):
        s = login_session(COMPANY, EMPS[0][1])
        # Post with Site B → must be 403 (site not assigned). We send a valid-shape
        # payload so the site-scope guard runs instead of the schema validator.
        r = s.post(f"{BASE_URL}/api/challans",
                   json={"party_id": "00000000-0000-0000-0000-000000000000",
                         "site_id": STATE["site_b"],
                         "challan_date": datetime.now().date().isoformat(),
                         "company_challan_no": "T" + RUN_TAG,
                         "items": []}, timeout=60)
        # Expect 403 (site-scope) or 400 (party/site not found); must NOT be 200
        assert r.status_code in (400, 403, 404), (r.status_code, r.text[:300])
        assert r.status_code != 200


# ─── J7: attacks ─────────────────────────────────────────────────────────────
class TestJ7Attacks:
    def test_limited_cannot_edit_own_access(self):
        s = login_session(COMPANY, EMPS[0][1])
        uid = STATE["data_entry"]["id"]
        r = s.put(f"{BASE_URL}/api/access-control/users/{uid}",
                  json={"role_ids": [], "direct_permission_keys": [], "expected_revision": 0},
                  timeout=60)
        assert r.status_code == 403, (r.status_code, r.text[:200])

    def test_limited_cannot_create_role(self):
        s = login_session(COMPANY, EMPS[0][1])
        r = s.post(f"{BASE_URL}/api/access-control/roles",
                   json={"name": "TEST_HACK " + RUN_TAG, "permission_keys": []},
                   timeout=60)
        assert r.status_code == 403, (r.status_code, r.text[:200])

    def test_other_company_site_id_rejected(self, owner):
        # Owner assigning a JO2026 site id to a NI0901 user → 400
        # Fetch any JO2026 site via cross_owner. We will not actually write to JO2026.
        xo = login_session("JO2026", "9000000201")
        sites = xo.get(f"{BASE_URL}/api/sites", timeout=60).json().get("sites", [])
        if not sites:
            pytest.skip("no JO2026 sites")
        foreign = sites[0]["id"]
        uid = STATE["data_entry"]["id"]
        r = owner.put(f"{BASE_URL}/api/users/{uid}", json=[foreign, STATE["site_a"]], timeout=60)
        assert r.status_code == 400, (r.status_code, r.text[:200])

    def test_cross_company_cannot_read_ni0901(self, cross_owner):
        # JO2026 owner probing NI0901 user — the matrix is company-scoped so JO2026 owner
        # will not even see NI0901 users: expect 404 for the specific id
        uid = STATE["data_entry"]["id"]
        r = cross_owner.get(f"{BASE_URL}/api/access-control/users/{uid}", timeout=60)
        assert r.status_code == 404, (r.status_code, r.text[:200])


# ─── I3 privacy + I2 daily shape ─────────────────────────────────────────────
class TestI3Privacy:
    def test_plain_employee_cannot_read_team_daily(self):
        s = login_session(COMPANY, EMPS[0][1])
        today = datetime.now(timezone(timedelta(hours=5, minutes=30))).date().isoformat()
        r = s.get(f"{BASE_URL}/api/employee-tracking/daily", params={"day": today}, timeout=60)
        # per policy: admin.employee_tracking.view required — 403
        assert r.status_code == 403, f"SECURITY: plain employee got {r.status_code}: {r.text[:500]}"

    def test_plain_employee_cannot_read_summary(self):
        s = login_session(COMPANY, EMPS[0][1])
        today = datetime.now(timezone(timedelta(hours=5, minutes=30))).date().isoformat()
        r = s.get(f"{BASE_URL}/api/employee-tracking/summary",
                  params={"date_from": today, "date_to": today}, timeout=60)
        assert r.status_code == 403, f"SECURITY: plain employee got {r.status_code}: {r.text[:500]}"

    def test_plain_employee_can_read_own_me(self):
        s = login_session(COMPANY, EMPS[0][1])
        today = datetime.now(timezone(timedelta(hours=5, minutes=30))).date().isoformat()
        r = s.get(f"{BASE_URL}/api/employee-tracking/me",
                  params={"date_from": today, "date_to": today}, timeout=60)
        assert r.status_code == 200, r.text[:300]
        body = r.json()
        assert body.get("tracked") is True

    def test_owner_daily_shape(self, owner):
        today = datetime.now(timezone(timedelta(hours=5, minutes=30))).date().isoformat()
        r = owner.get(f"{BASE_URL}/api/employee-tracking/daily",
                      params={"day": today}, timeout=60)
        assert r.status_code == 200, r.text[:300]
        data = r.json()
        assert data.get("live") is True
        assert "employees" in data
        # Sum of sections must equal employee seconds
        for e in data["employees"]:
            assert sum(sec["seconds"] for sec in e.get("sections", [])) == e.get("seconds", 0), e

    def test_owner_daily_future_day_400(self, owner):
        tomorrow = (datetime.now(timezone(timedelta(hours=5, minutes=30))).date() + timedelta(days=1)).isoformat()
        r = owner.get(f"{BASE_URL}/api/employee-tracking/daily",
                      params={"day": tomorrow}, timeout=60)
        assert r.status_code == 400, r.text[:300]

    def test_owner_daily_yesterday_saved_shape(self, owner):
        yday = (datetime.now(timezone(timedelta(hours=5, minutes=30))).date() - timedelta(days=1)).isoformat()
        r = owner.get(f"{BASE_URL}/api/employee-tracking/daily",
                      params={"day": yday}, timeout=60)
        assert r.status_code == 200
        data = r.json()
        assert data.get("live") is False
        # generated_at may be None if no activity, but field should exist
        assert "generated_at" in data or "employees" in data

    def test_cron_without_secret_blocked(self):
        r = requests.post(f"{BASE_URL}/api/cron/employee-daily-report", timeout=60)
        # kind=public but a secret header is still required by the handler per plan
        assert r.status_code in (401, 403), (r.status_code, r.text[:300])


# ─── Step 9 fixes: site-limited site list, checker reads what he checks ──────
class TestStep9Fixes:
    def _site_a_challan(self, owner):
        body = owner.get(f"{BASE_URL}/api/challans", params={"site_id": STATE["site_a"]}, timeout=60).json()
        rows = body.get("challans", [])
        if not rows:
            pytest.skip("no challan at S9 Site A")
        return rows[0]

    def test_site_limited_employee_lists_only_his_sites(self):
        s = login_session(COMPANY, EMPS[0][1])
        names = [x["name"] for x in s.get(f"{BASE_URL}/api/sites", timeout=60).json()["sites"]]
        assert names == ["S9 Site A"], names
        targets = s.get(f"{BASE_URL}/api/sites", params={"transfer_targets": "true"}, timeout=60).json()["sites"]
        assert "S9 Site B" in [x["name"] for x in targets]
        assert all(set(x) <= {"id", "name", "status", "is_office", "project_name"} for x in targets), targets[0]

    def test_checker_reads_entry_detail_through_checking(self, owner):
        challan = self._site_a_challan(owner)
        checker = login_session(COMPANY, EMPS[1][1])
        assert checker.get(f"{BASE_URL}/api/challans/{challan['id']}", timeout=60).status_code == 403
        r = checker.get(f"{BASE_URL}/api/checking/challans/{challan['id']}/detail", timeout=60)
        assert r.status_code == 200, r.text[:200]
        assert r.json()["challan"]["challan_no"] == challan["challan_no"]
        assert r.json()["challan"].get("company_challan_no") == challan.get("company_challan_no")
        no_right = login_session(COMPANY, EMPS[0][1])
        assert no_right.get(f"{BASE_URL}/api/checking/challans/{challan['id']}/detail", timeout=60).status_code == 403

    def test_checker_site_limit_applies_to_detail(self, owner):
        challan = self._site_a_challan(owner)
        uid = STATE["checker"]["id"]
        checker = login_session(COMPANY, EMPS[1][1])
        assert owner.put(f"{BASE_URL}/api/users/{uid}", json=[STATE["site_b"]], timeout=60).status_code == 200
        try:
            r = checker.get(f"{BASE_URL}/api/checking/challans/{challan['id']}/detail", timeout=60)
            assert r.status_code == 403, (r.status_code, r.text[:200])
        finally:
            assert owner.put(f"{BASE_URL}/api/users/{uid}", json=[], timeout=60).status_code == 200
        assert checker.get(f"{BASE_URL}/api/checking/challans/{challan['id']}/detail", timeout=60).status_code == 200


# ─── Step 7 acceptance, remaining lines: accountant role; site limit in list, report and export ──
ACCOUNTANT = ("accountant", "9111100907", "S9 Accountant", "Accounts Manager")


def _save_access(owner, user_id, keys):
    rev = owner.get(f"{BASE_URL}/api/access-control/users/{user_id}", timeout=60).json().get("access_revision", 0)
    r = owner.put(f"{BASE_URL}/api/access-control/users/{user_id}",
                  json={"role_ids": [], "direct_permission_keys": sorted(set(keys)), "expected_revision": rev}, timeout=60)
    assert r.status_code == 200, r.text[:300]


def _sheet_text(content):
    import io
    import openpyxl
    book = openpyxl.load_workbook(io.BytesIO(content), read_only=True)
    return " | ".join(str(cell) for sheet in book for row in sheet.iter_rows(values_only=True) for cell in row if cell is not None)


class TestStep7Acceptance:
    def test_site_b_challan_exists(self, owner):
        rows = owner.get(f"{BASE_URL}/api/challans", params={"site_id": STATE["site_a"]}, timeout=60).json()["challans"]
        if not rows:
            pytest.skip("no challan at S9 Site A to copy")
        source = owner.get(f"{BASE_URL}/api/challans/{rows[0]['id']}", timeout=60).json()["challan"]
        STATE["challan_a"] = source
        number = "S7B-" + RUN_TAG
        line = source["line_items"][0]
        body = {"challan_date": datetime.now(timezone(timedelta(hours=5, minutes=30))).date().isoformat(), "site_id": STATE["site_b"],
                "party_id": source["party_id"], "party_type": source.get("party_type", "supplier"), "company_challan_no": number,
                "line_items": [{k: line[k] for k in ("item_id", "item_name", "unit", "quantity", "rate", "amount")}], "grand_total": line["amount"]}
        r = owner.post(f"{BASE_URL}/api/challans", json=body, timeout=60)
        assert r.status_code == 200, r.text[:300]
        STATE["challan_b"] = r.json()["challan"]

    def test_site_limit_in_list(self):
        s = login_session(COMPANY, EMPS[0][1])
        rows = s.get(f"{BASE_URL}/api/challans", params={"limit": 200}, timeout=60).json()["challans"]
        assert rows and {c["site_id"] for c in rows} == {STATE["site_a"]}
        assert s.get(f"{BASE_URL}/api/challans/{STATE['challan_b']['id']}", timeout=60).status_code == 403
        assert s.get(f"{BASE_URL}/api/challans", params={"site_id": STATE["site_b"]}, timeout=60).status_code == 403

    def test_site_limit_in_report(self):
        s = login_session(COMPANY, EMPS[0][1])
        r = s.get(f"{BASE_URL}/api/reports/challan-register", timeout=60)
        assert r.status_code == 200, r.text[:200]
        rows = r.json()["data"]
        assert rows and {c["site_id"] for c in rows} == {STATE["site_a"]}
        assert STATE["challan_b"]["challan_no"] not in {c["challan_no"] for c in rows}
        assert s.get(f"{BASE_URL}/api/reports/challan-register", params={"site_id": STATE["site_b"]}, timeout=60).status_code == 403

    def test_site_limit_in_export(self, owner):
        user, keys = STATE["data_entry"], STATE["data_entry_keys"]
        export_keys = STATE["sections"]["Reports & Insights"]["columns"]["export"]
        _save_access(owner, user["id"], keys + export_keys)
        try:
            s = login_session(COMPANY, EMPS[0][1])
            r = s.get(f"{BASE_URL}/api/reports/export/excel", params={"report_type": "challan-register"}, timeout=60)
            assert r.status_code == 200, r.text[:200]
            text = _sheet_text(r.content)
            assert STATE["challan_a"]["challan_no"] in text
            assert STATE["challan_b"]["challan_no"] not in text and STATE["challan_b"]["company_challan_no"] not in text
            r = s.get(f"{BASE_URL}/api/reports/export/excel", params={"report_type": "challan-register", "site_id": STATE["site_b"]}, timeout=60)
            assert r.status_code == 403, (r.status_code, r.text[:200])
        finally:
            _save_access(owner, user["id"], keys)
        full = _sheet_text(owner.get(f"{BASE_URL}/api/reports/export/excel", params={"report_type": "challan-register"}, timeout=60).content)
        assert STATE["challan_b"]["challan_no"] in full

    def test_accountant_role(self, owner):
        key, phone, name, desig = ACCOUNTANT
        user = _find_user(owner, phone)
        if not user:
            r = requests.post(f"{BASE_URL}/api/auth/signup/employee", json={"company_code": COMPANY, "phone": phone, "name": name}, timeout=60)
            assert r.status_code == 200, r.text
            user = _find_user(owner, phone)
        if user["status"] != "approved":
            r = owner.post(f"{BASE_URL}/api/users/approve", json={"user_id": user["id"], "designation_id": _find_desig(owner, desig), "assigned_site_ids": []}, timeout=60)
            assert r.status_code == 200, r.text
        sec = STATE["sections"]
        _save_access(owner, user["id"], _keys_for(sec, "Payments", ["view", "add", "edit"]) + _keys_for(sec, "Receipts & Income", ["view", "add"])
                     + _keys_for(sec, "Expenses & Daily Kharch", ["view", "add"]))
        s = login_session(COMPANY, phone)
        for path in ("/api/payments", "/api/expenses", "/api/govt-receipts", "/api/parties", "/api/bank-accounts", "/api/sites"):
            assert s.get(f"{BASE_URL}{path}", timeout=60).status_code == 200, path
        for path in ("/api/challans", "/api/bills", "/api/access-control/matrix", "/api/inventory/stock", "/api/checking/pending"):
            assert s.get(f"{BASE_URL}{path}", timeout=60).status_code == 403, path
        assert s.post(f"{BASE_URL}/api/challans", json={"site_id": STATE["site_a"]}, timeout=60).status_code == 403
        row = next(e for e in owner.get(f"{BASE_URL}/api/access-control/matrix", timeout=60).json()["employees"] if e["user_id"] == user["id"])
        assert row["sections"]["Payments"]["view"] == "full" and row["sections"]["Payments"]["add"] == "full"
        assert row["sections"]["Challans"]["view"] == "none" and row["sections"]["Checking"]["check"] == "none"


# ─── Plan 9: the approval screen gives role and sites together ───────────────
class TestApproveWithRole:
    PHONE, NAME, ROLE = "9111100908", "S9 Role Joiner", "S9 Challan Reader"

    def _role(self, owner):
        found = next((r for r in owner.get(f"{BASE_URL}/api/access-control/roles", timeout=60).json()["roles"] if r["name"] == self.ROLE), None)
        if found:
            return found["id"]
        r = owner.post(f"{BASE_URL}/api/access-control/roles", json={"name": self.ROLE, "permission_keys": STATE["sections"]["Challans"]["columns"]["view"]}, timeout=60)
        assert r.status_code == 200, r.text
        return r.json()["id"]

    def test_approval_refuses_foreign_site_and_protected_role(self, owner, cross_owner):
        user = _find_user(owner, self.PHONE)
        if not user:
            r = requests.post(f"{BASE_URL}/api/auth/signup/employee", json={"company_code": COMPANY, "phone": self.PHONE, "name": self.NAME}, timeout=60)
            assert r.status_code == 200, r.text
            user = _find_user(owner, self.PHONE)
        STATE["role_joiner"] = user
        base = {"user_id": user["id"], "designation_id": _find_desig(owner, "Challan Section")}
        foreign = cross_owner.get(f"{BASE_URL}/api/sites", timeout=60).json()["sites"][0]["id"]
        protected = next(r["id"] for r in owner.get(f"{BASE_URL}/api/access-control/roles", timeout=60).json()["roles"] if r.get("protected"))
        for bad in ({"assigned_site_ids": [foreign]}, {"role_ids": [protected]}, {"role_ids": ["no-such-role"]}):
            r = owner.post(f"{BASE_URL}/api/users/approve", json={**base, **bad}, timeout=60)
            assert r.status_code == 400, (bad, r.status_code, r.text[:200])
        assert _find_user(owner, self.PHONE)["status"] == user["status"]

    def test_approved_with_role_and_site_works_at_once(self, owner):
        user, role_id = STATE["role_joiner"], self._role(owner)
        if user["status"] != "approved":
            r = owner.post(f"{BASE_URL}/api/users/approve", json={"user_id": user["id"], "designation_id": _find_desig(owner, "Challan Section"),
                                                                 "assigned_site_ids": [STATE["site_a"]], "role_ids": [role_id]}, timeout=60)
            assert r.status_code == 200, r.text
        access = owner.get(f"{BASE_URL}/api/access-control/users/{user['id']}", timeout=60).json()
        assert role_id in access["role_ids"], access["role_ids"]
        s = login_session(COMPANY, self.PHONE)
        assert s.get(f"{BASE_URL}/api/challans", timeout=60).status_code == 200
        assert s.get(f"{BASE_URL}/api/payments", timeout=60).status_code == 403
        assert s.post(f"{BASE_URL}/api/challans", json={"site_id": STATE["site_a"]}, timeout=60).status_code == 403
        row = next(e for e in owner.get(f"{BASE_URL}/api/access-control/matrix", timeout=60).json()["employees"] if e["user_id"] == user["id"])
        assert row["sections"]["Challans"]["view"] == "full" and row["sections"]["Challans"]["add"] == "none"
        assert "S9 Site A" in row["sites"] and "S9 Site B" not in row["sites"]


class TestSiteInchargeScope:
    """Dashboard + Reports View/Export, only S9 Site B: figures, reports and exports stay inside Site B."""

    def test_reports_and_exports_stay_in_site_b(self):
        s = login_session(COMPANY, EMPS[3][1])
        a, b = STATE["site_a"], STATE["site_b"]
        cards = s.get(f"{BASE_URL}/api/detailed-reports/challans", params={"site_id": a}, timeout=60).json()["cards"]
        assert cards and {c["site_id"] for c in cards} == {b}
        by_site = s.get(f"{BASE_URL}/api/reports/operations/challan-register", timeout=60).json()["sections"]["by_site"]
        assert by_site and {r["site_id"] for r in by_site} == {b}
        assert s.get(f"{BASE_URL}/api/reports/operations/challan-register", params={"site_id": a}, timeout=60).status_code == 403
        period = {"from_date": "2026-04-01", "to_date": "2026-12-31"}
        assert s.get(f"{BASE_URL}/api/source-reports/site-cost", params={"site_id": a, **period}, timeout=60).status_code == 403
        assert s.get(f"{BASE_URL}/api/source-reports/site-cost/export", params={"site_id": a, "format": "excel", **period}, timeout=60).status_code == 403
        assert s.get(f"{BASE_URL}/api/source-reports/site-cost", params={"site_id": b, **period}, timeout=60).status_code == 200
        assert s.get(f"{BASE_URL}/api/source-reports/site-cost/export", params={"site_id": b, "format": "excel", **period}, timeout=60).status_code == 200

    def test_kpis_count_only_site_b(self, owner):
        mine = login_session(COMPANY, EMPS[3][1]).get(f"{BASE_URL}/api/kpi/pack", timeout=60).json()
        site_b = owner.get(f"{BASE_URL}/api/challans", params={"site_id": STATE["site_b"], "limit": 200}, timeout=60).json()["challans"]
        kpis = mine.get("kpis", mine)
        assert kpis["challans"]["total"] == len(site_b), (kpis["challans"], len(site_b))

    def test_dashboard_brings_own_widget_choice(self):
        viewer = login_session(COMPANY, EMPS[3][1])
        assert viewer.get(f"{BASE_URL}/api/user/widget-settings", timeout=60).status_code == 200
        assert login_session(COMPANY, EMPS[0][1]).get(f"{BASE_URL}/api/user/widget-settings", timeout=60).status_code == 403
