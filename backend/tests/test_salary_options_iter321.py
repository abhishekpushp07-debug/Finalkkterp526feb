"""Pocket S1 (2026-11-29): payroll adds no HRA on its own; staff carry 5 salary options (PF, ESI, HRA, Salary TDS, Others).
Real HTTP, ST7301 only. TEST staff are made inactive at the end (they have slips, so they are never deleted)."""
import datetime

import pytest

from auth_session_helper import BASE_URL, login_session

TAG = datetime.datetime.now().strftime("%d%H%M%S")
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site
MONTH = "2026-10"
MADE = []


@pytest.fixture(scope="module")
def owner():
    session = login_session("ST7301", "9111107301")
    yield session
    for staff_id in MADE:
        session.put(f"{BASE_URL}/api/salary-v2/staff/{staff_id}", json={"status": "inactive"}, timeout=60)


def staff_body(name, base, **options):
    return {"name": f"TEST S1 {name} {TAG}", "designation": "Supervisor", "salary_type": "monthly", "base_salary": base,
            "joining_date": "2026-01-01", "site_allocations": [{"site_id": SITE, "allocation_pct": 100, "effective_from": "2026-01-01"}], **options}


def make_staff(owner, name, base, **options):
    r = owner.post(f"{BASE_URL}/api/salary-v2/staff", json=staff_body(name, base, **options), timeout=60)
    assert r.status_code == 200, r.text
    MADE.append(r.json()["staff"]["id"])
    return r.json()["staff"]


def run(owner, staff):
    r = owner.post(f"{BASE_URL}/api/salary-v2/payroll/run", json={"month": MONTH, "staff_ids": [staff["id"]]}, timeout=120)
    assert r.status_code == 200, r.text
    assert r.json()["created"] == 1
    return r.json()["slips"][0]


def lines(rows):
    return {row["name"]: row["amount"] for row in rows}


def test_no_tick_means_base_only(owner):
    staff = make_staff(owner, "Plain", 20000)
    assert staff["hra_enabled"] is False and staff["salary_tds_enabled"] is False and staff["other_enabled"] is False
    slip = run(owner, staff)
    assert lines(slip["earnings"]) == {"Basic": 20000}
    assert slip["deductions"] == []
    assert (slip["gross"], slip["total_deductions"], slip["net_salary"], slip["balance"]) == (20000, 0, 20000, 20000)
    assert slip["salary_cost"] == 20000 and slip["salary_entitlement"] == 20000
    assert slip["site_costs"][0]["cost"] == 20000


def test_fixed_hra_and_salary_tds(owner):
    staff = make_staff(owner, "Fixed", 30000, hra_enabled=True, hra_type="fixed", hra_value=3000,
                       salary_tds_enabled=True, salary_tds_type="fixed", salary_tds_value=1500)
    slip = run(owner, staff)
    assert lines(slip["earnings"]) == {"Basic": 30000, "HRA": 3000}
    assert lines(slip["deductions"]) == {"Salary TDS": 1500}
    assert [row.get("code") for row in slip["earnings"]] == [None, "hra"]
    assert slip["deductions"][0]["code"] == "salary_tds"
    assert (slip["gross"], slip["total_deductions"], slip["net_salary"]) == (33000, 1500, 31500)
    assert slip["salary_cost"] == 33000 and slip["salary_entitlement"] == 31500 and slip["advance_recovery_amount"] == 0


def test_percent_options_with_pf_esi_and_others_add(owner):
    staff = make_staff(owner, "Percent", 18333.33, pf_enabled=True, esi_enabled=True,
                       hra_enabled=True, hra_type="pct_of_basic", hra_value=10,
                       salary_tds_enabled=True, salary_tds_type="pct_of_basic", salary_tds_value=2.5,
                       other_enabled=True, other_name="  Mobile   allowance ", other_effect="add", other_type="fixed", other_value=500.25)
    assert staff["other_name"] == "Mobile allowance"
    slip = run(owner, staff)
    assert lines(slip["earnings"]) == {"Basic": 18333.33, "HRA": 1833.33, "Mobile allowance": 500.25}
    assert lines(slip["deductions"]) == {"PF": 2200.0, "ESI": 137.5, "Salary TDS": 458.33}
    assert slip["gross"] == 20666.91 and slip["total_deductions"] == 2795.83 and slip["net_salary"] == 17871.08
    assert slip["employer_contributions"]["pf"] == 2200.0 and slip["employer_contributions"]["esi"] == 595.83


def test_others_cut(owner):
    staff = make_staff(owner, "Cut", 12000, other_enabled=True, other_name="Mess", other_effect="cut", other_type="pct_of_basic", other_value=5)
    slip = run(owner, staff)
    assert lines(slip["earnings"]) == {"Basic": 12000}
    assert lines(slip["deductions"]) == {"Mess": 600}
    assert slip["deductions"][0]["code"] == "other_cut"
    assert (slip["gross"], slip["net_salary"], slip["salary_entitlement"]) == (12000, 11400, 11400)


@pytest.mark.parametrize("options, words", [
    ({"hra_enabled": True}, "HRA: enter an amount above 0"),
    ({"hra_enabled": True, "hra_value": -5}, "HRA: enter an amount above 0"),
    ({"salary_tds_enabled": True, "salary_tds_type": "pct_of_basic", "salary_tds_value": 100.5}, "Salary TDS: percent cannot be more than 100"),
    ({"hra_enabled": True, "hra_value": 10.555}, "HRA: use at most two decimal places"),
    ({"other_enabled": True, "other_value": 100}, "Others: give it a name"),
    ({"other_enabled": True, "other_value": 100, "other_name": "pf"}, "already a salary line"),
    ({"other_enabled": True, "other_value": 100, "other_name": "Salary TDS"}, "already a salary line"),
])
def test_wrong_options_refused_nothing_saved(owner, options, words):
    body = staff_body("Refused", 10000, **options)
    r = owner.post(f"{BASE_URL}/api/salary-v2/staff", json=body, timeout=60)
    assert r.status_code == 400 and words in r.json()["detail"], r.text
    found = owner.get(f"{BASE_URL}/api/salary-v2/staff", params={"search": body["name"], "status": ""}, timeout=60).json()
    assert found["total"] == 0


def test_wrong_type_refused(owner):
    r = owner.post(f"{BASE_URL}/api/salary-v2/staff", json=staff_body("Refused", 10000, hra_enabled=True, hra_type="weekly", hra_value=5), timeout=60)
    assert r.status_code == 422


def test_edit_ticks_and_unticks(owner):
    staff = make_staff(owner, "Edit", 15000)
    url = f"{BASE_URL}/api/salary-v2/staff/{staff['id']}"
    r = owner.put(url, json={"hra_enabled": True}, timeout=60)
    assert r.status_code == 400 and "HRA: enter an amount above 0" in r.json()["detail"]
    assert owner.get(url, timeout=60).json()["staff"]["hra_enabled"] is False
    assert owner.put(url, json={"hra_enabled": True, "hra_type": "fixed", "hra_value": 2000}, timeout=60).status_code == 200
    assert owner.put(url, json={"designation": "Senior Supervisor"}, timeout=60).status_code == 200
    saved = owner.get(url, timeout=60).json()["staff"]
    assert (saved["hra_enabled"], saved["hra_value"], saved["designation"]) == (True, 2000, "Senior Supervisor")
    assert owner.put(url, json={"hra_enabled": False}, timeout=60).status_code == 200
    saved = owner.get(url, timeout=60).json()["staff"]
    assert (saved["hra_enabled"], saved["hra_value"]) == (False, 2000)
    slip = run(owner, saved)
    assert lines(slip["earnings"]) == {"Basic": 15000} and slip["gross"] == 15000


def test_negative_net_refused_no_slip(owner):
    staff = make_staff(owner, "Negative", 1000, salary_tds_enabled=True, salary_tds_type="fixed", salary_tds_value=1500)
    r = owner.post(f"{BASE_URL}/api/salary-v2/payroll/run", json={"month": MONTH, "staff_ids": [staff["id"]]}, timeout=120)
    assert r.status_code == 400 and "negative" in r.json()["detail"]
    assert owner.get(f"{BASE_URL}/api/salary-v2/slips", params={"staff_id": staff["id"]}, timeout=60).json()["total"] == 0


def test_old_staff_have_no_hra_tick(owner):
    staff = owner.get(f"{BASE_URL}/api/salary-v2/staff", params={"status": ""}, timeout=60).json()["staff"]
    old = [s for s in staff if str(s.get("created_at") or "") < "2026-11-29T11:00"]   # made before the HRA option came (later tests tick it)
    assert old and not any(s.get("hra_enabled") for s in old)
