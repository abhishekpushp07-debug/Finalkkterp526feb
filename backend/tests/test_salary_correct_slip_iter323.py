"""Pocket S3 (2026-11-29): "Correct slip" takes a wrong HRA / Salary TDS / Others line off a slip that is not fully paid.
Real HTTP, ST7301 only. TEST staff are made inactive at the end; the TEST part payments stay (salary payouts are never deleted)."""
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


@pytest.fixture(scope="module")
def bank(owner):
    return owner.get(f"{BASE_URL}/api/bank-accounts", params={"limit": 200}, timeout=60).json()["accounts"][0]["id"]


def slip_for(owner, name, base, **options):
    body = {"name": f"TEST S3 {name} {TAG}", "designation": "Supervisor", "salary_type": "monthly", "base_salary": base, "joining_date": "2026-01-01",
            "site_allocations": [{"site_id": SITE, "allocation_pct": 100, "effective_from": "2026-01-01"}], **options}
    staff = owner.post(f"{BASE_URL}/api/salary-v2/staff", json=body, timeout=60).json()["staff"]
    MADE.append(staff["id"])
    r = owner.post(f"{BASE_URL}/api/salary-v2/payroll/run", json={"month": MONTH, "staff_ids": [staff["id"]]}, timeout=120)
    assert r.status_code == 200, r.text
    return staff, r.json()["slips"][0]


def read(owner, slip):
    return owner.get(f"{BASE_URL}/api/salary-v2/slips/{slip['id']}", timeout=60).json()["slip"]


def correct(owner, slip, **body):
    return owner.post(f"{BASE_URL}/api/salary-v2/slips/{slip['id']}/correct-options", json=body, timeout=60)


def pay(owner, slip, amount, bank):
    r = owner.post(f"{BASE_URL}/api/salary-v2/payments", json={"slip_id": slip["id"], "amount": amount, "payment_date": "2026-11-05",
        "payment_mode": "bank", "bank_account_id": bank, "remarks": f"TEST S3 {TAG}"}, timeout=120)
    assert r.status_code == 200, r.text


def due(owner, staff):
    rows = owner.get(f"{BASE_URL}/api/salary-v2/reports/total-report", params={"staff_id": staff["id"]}, timeout=120).json()["data"]
    return rows[0]["balance"]


def names(rows):
    return {r["name"]: r["amount"] for r in rows}


def test_remove_hra_from_part_paid_slip(owner, bank):
    staff, slip = slip_for(owner, "Hra", 20000, pf_enabled=True, hra_enabled=True, hra_type="pct_of_basic", hra_value=10)
    assert (slip["gross"], slip["net_salary"]) == (22000, 19600)
    pay(owner, slip, 5000, bank)
    before_due = due(owner, staff)
    assert before_due == 14600
    r = correct(owner, slip, hra=0, reason="TEST S3 wrong auto HRA")
    assert r.status_code == 200 and r.json()["message"] == "Slip corrected. It is in Checking again.", r.text
    after = read(owner, slip)
    assert names(after["earnings"]) == {"Basic": 20000} and names(after["deductions"]) == {"PF": 2400}
    assert (after["gross"], after["total_deductions"], after["net_salary"], after["paid_amount"], after["balance"], after["payment_status"]) == (20000, 2400, 17600, 5000, 12600, "partial")
    assert after["salary_cost"] == 20000 and after["salary_entitlement"] == 17600 and after["site_costs"][0]["cost"] == 20000
    assert after["employer_contributions"] == slip["employer_contributions"]
    assert (after["checked_status"], after["correction_reason"], after["revision"]) == ("unchecked", "TEST S3 wrong auto HRA", slip["revision"] + 1)
    assert due(owner, staff) == before_due - 2000   # staff ka baaki falls by exactly what was taken off


def test_slip_goes_back_to_checking_with_its_change(owner):
    staff, slip = slip_for(owner, "Checking", 10000, hra_enabled=True, hra_value=1000)
    assert correct(owner, slip, hra=400, salary_tds=150.5, reason="TEST S3 lines set").status_code == 200
    after = read(owner, slip)
    assert names(after["earnings"]) == {"Basic": 10000, "HRA": 400} and names(after["deductions"]) == {"Salary TDS": 150.5}
    assert (after["gross"], after["net_salary"]) == (10400, 10249.5)
    assert (after["checked_status"], after.get("checked_by")) == ("unchecked", None)
    waiting = owner.get(f"{BASE_URL}/api/checking/pending", params={"search": staff["name"]}, timeout=120).json()
    assert slip["id"] in str(waiting)   # the corrected slip waits in Checking
    history = owner.get(f"{BASE_URL}/api/global-audit/record", params={"module": "salary_slips", "record_id": slip["id"]}, timeout=60)
    assert history.status_code == 200, history.text
    events = history.json()["events"]
    assert len(events) >= 2, events   # made by payroll, then corrected
    print("HISTORY", [(e.get("action"), e.get("user_name"), sorted((e.get("changed_fields") or {}).keys())[:8]) for e in events][:3])


def test_others_line_add_change_cut_remove(owner):
    staff, slip = slip_for(owner, "Others", 10000, other_enabled=True, other_name="Mobile allowance", other_effect="add", other_value=500)
    assert correct(owner, slip, other_amount=300, reason="TEST S3 others less").status_code == 200
    assert names(read(owner, slip)["earnings"]) == {"Basic": 10000, "Mobile allowance": 300}
    assert correct(owner, slip, other_amount=200, other_name="Mess", other_effect="cut", reason="TEST S3 others cut").status_code == 200
    after = read(owner, slip)
    assert names(after["earnings"]) == {"Basic": 10000} and names(after["deductions"]) == {"Mess": 200} and after["net_salary"] == 9800
    assert correct(owner, slip, other_amount=0, reason="TEST S3 others off").status_code == 200
    after = read(owner, slip)
    assert after["deductions"] == [] and (after["gross"], after["net_salary"]) == (10000, 10000)


def test_refusals_change_nothing(owner, bank):
    staff, slip = slip_for(owner, "Refuse", 10000, pf_enabled=True, hra_enabled=True, hra_value=1000)
    pay(owner, slip, 9000, bank)
    start = read(owner, slip)
    cases = [
        ({"hra": 0, "reason": "ab"}, 422, None),
        ({"hra": 0}, 422, None),
        ({"hra": -1, "reason": "TEST S3"}, 422, None),
        ({"reason": "TEST S3 nothing"}, 400, "Nothing to correct"),
        ({"hra": 1000, "reason": "TEST S3 same"}, 400, "Nothing to correct"),
        ({"hra": 0, "reason": "TEST S3 below paid"}, 409, "cannot be less than existing payments"),
        ({"salary_tds": 900, "reason": "TEST S3 below paid"}, 409, "cannot be less than existing payments"),
        ({"hra": 1000.555, "reason": "TEST S3 paise"}, 400, "paise"),
        ({"other_amount": 100, "reason": "TEST S3 no name"}, 400, "Others: give it a name"),
        ({"other_amount": 100, "other_name": "PF", "reason": "TEST S3 reserved"}, 400, "already a salary line"),
    ]
    for body, status, words in cases:
        r = correct(owner, slip, **body)
        assert r.status_code == status, (body, r.text)
        if words:
            assert words in r.json()["detail"], (body, r.text)
    assert read(owner, slip) == start


def test_fully_paid_and_locked_slips_do_not_change(owner, bank):
    staff, slip = slip_for(owner, "Paid", 8000, hra_enabled=True, hra_value=800)
    pay(owner, slip, 8800, bank)
    start = read(owner, slip)
    assert start["payment_status"] == "paid"
    r = correct(owner, slip, hra=900, reason="TEST S3 paid slip")
    assert r.status_code == 409 and "fully paid" in r.json()["detail"]
    assert read(owner, slip) == start

    staff2, slip2 = slip_for(owner, "Locked", 8000, hra_enabled=True, hra_value=800)
    assert owner.post(f"{BASE_URL}/api/salary-v2/slips/{slip2['id']}/lock", timeout=60).status_code == 200
    r = correct(owner, slip2, hra=0, reason="TEST S3 locked slip")
    assert r.status_code == 409 and "locked" in r.json()["detail"]
    locked = read(owner, slip2)
    assert names(locked["earnings"]) == {"Basic": 8000, "HRA": 800} and locked["revision"] == slip2["revision"]
    assert owner.post(f"{BASE_URL}/api/salary-v2/slips/{slip2['id']}/unlock", timeout=60).status_code == 200


def test_old_slip_with_auto_hra_by_name(owner):
    """A slip made before the options carries its HRA line without a code; it is found by name."""
    old = [s for s in owner.get(f"{BASE_URL}/api/salary-v2/slips", params={"limit": 200, "oldest_first": "true"}, timeout=60).json()["slips"]
           if any(r.get("name") == "HRA" and not r.get("code") for r in s["earnings"])]
    assert old, "ST7301 keeps slips made before pocket S1"
    target = next((s for s in old if s["payment_status"] == "paid"), None)
    if target:
        r = correct(owner, target, hra=0, reason="TEST S3 old paid slip")
        assert r.status_code == 409 and "fully paid" in r.json()["detail"]


def test_other_company_and_no_right_cannot_correct(owner):
    staff, slip = slip_for(owner, "Scope", 5000, hra_enabled=True, hra_value=500)
    other = login_session("JO2026", "9000000201")
    assert correct(other, slip, hra=0, reason="TEST S3 cross company").status_code == 404
    checker = login_session("ST7301", "9111107303")
    assert correct(checker, slip, hra=0, reason="TEST S3 no right").status_code == 403
    assert names(read(owner, slip)["earnings"]) == {"Basic": 5000, "HRA": 500}
