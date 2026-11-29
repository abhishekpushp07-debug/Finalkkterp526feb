"""Salary TDS pocket T4 (2026-11-29): a slip that carries Salary TDS never takes "Payment + Individual TDS" on its payment (TDS is not cut twice).
Real HTTP, ST7301 only. Every payment the run makes is cancelled at the end and the TEST staff are made inactive."""
import datetime

import pytest

from auth_session_helper import BASE_URL, login_session

TAG = datetime.datetime.now().strftime("%d%H%M%S")
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site
S = {"staff": [], "paid": []}


def api(session, method, path, **kw):
    return session.request(method, f"{BASE_URL}/api{path}", timeout=120, **kw)


def staff_slip(owner, name, **options):
    body = {"name": f"TEST T4 {name} {TAG}", "designation": "Supervisor", "salary_type": "monthly", "base_salary": 12000, "joining_date": "2026-01-01",
            "site_allocations": [{"site_id": SITE, "allocation_pct": 100, "effective_from": "2026-01-01"}], **options}
    staff = api(owner, "POST", "/salary-v2/staff", json=body).json()["staff"]
    S["staff"].append(staff["id"])
    r = api(owner, "POST", "/salary-v2/payroll/run", json={"month": "2026-10", "staff_ids": [staff["id"]]})
    assert r.status_code == 200, r.text
    return staff, r.json()["slips"][0]


def pay(owner, staff, slip, amount, **extra):
    body = {"payment_date": TODAY, "payment_type": "staff_salary", "site_id": SITE, "party_id": staff["masters_party_id"], "party_type": "staff",
            "bank_account_id": S["bank"], "amount": amount, "reference_no": f"T4-{TAG}", "remarks": f"TEST T4 {TAG}",
            **({"source_salary_slip_id": slip["id"]} if slip else {}), **extra}
    return api(owner, "POST", "/payments", json=body)


def slip_now(owner, slip):
    return api(owner, "GET", f"/salary-v2/slips/{slip['id']}").json()["slip"]


@pytest.fixture(scope="module")
def owner():
    session = login_session("ST7301", "9111107301")
    S["bank"] = api(session, "GET", "/bank-accounts", params={"limit": 200}).json()["accounts"][0]["id"]
    S["e"] = staff_slip(session, "E with tds", salary_tds_enabled=True, salary_tds_type="fixed", salary_tds_value=600)
    S["f"] = staff_slip(session, "F no tds")
    yield session
    for payment in S["paid"]:
        source = payment.get("source_salary_payment_id")
        path = f"/salary-v2/payments/{source}/reverse" if source else f"/payments/{payment['id']}/reverse"
        r = api(session, "POST", path, json={"reversal_date": TODAY, "reason": f"TEST T4 cleanup {TAG}"})
        if r.status_code != 200:
            print("cleanup could not cancel", payment["id"], r.status_code, r.text[:160])
    for staff_id in S["staff"]:
        api(session, "PUT", f"/salary-v2/staff/{staff_id}", json={"status": "inactive"})


def test_payment_form_is_told_which_slip_carries_salary_tds(owner):
    (e_staff, e_slip), (f_staff, f_slip) = S["e"], S["f"]
    e = api(owner, "GET", f"/salary-v2/pending-slips-by-party/{e_staff['masters_party_id']}").json()["slips"]
    f = api(owner, "GET", f"/salary-v2/pending-slips-by-party/{f_staff['masters_party_id']}").json()["slips"]
    assert [(s["id"], s["salary_tds"], s["balance"]) for s in e] == [(e_slip["id"], 600, 11400)]
    assert [(s["id"], s["salary_tds"], s["balance"]) for s in f] == [(f_slip["id"], 0, 12000)]
    assert all("earnings" not in s and "deductions" not in s for s in e + f)                    # the form gets the amount, not the slip's lines


def test_slip_with_salary_tds_refuses_payment_plus_tds_and_saves_nothing(owner):
    staff, slip = S["e"]
    r = pay(owner, staff, slip, 1000, payment_kind="payment_tds", tds_amount=100, tds_challan_no=f"T4CH{TAG}")
    assert r.status_code == 409 and "Salary TDS is already cut" in r.json()["detail"], r.text
    now = slip_now(owner, slip)
    assert (now["paid_amount"], now["balance"], now["payment_status"]) == (0, 11400, "unpaid")
    listed = api(owner, "GET", "/salary-v2/payments", params={"staff_id": staff["id"]}).json()["payments"]
    assert listed == []


def test_plain_payment_on_that_slip_works_as_before(owner):
    staff, slip = S["e"]
    r = pay(owner, staff, slip, 1000)
    assert r.status_code == 200, r.text
    payment = r.json()["payment"]
    S["paid"].append(payment)
    assert not payment.get("tds_amount") and (payment.get("payment_kind") or "payment") == "payment"
    now = slip_now(owner, slip)
    assert (now["paid_amount"], now["balance"], now["payment_status"]) == (1000, 10400, "partial")
    again = pay(owner, staff, slip, 500, payment_kind="payment_tds", tds_amount=50, tds_challan_no=f"T4CH{TAG}")
    assert again.status_code == 409, again.text                                                  # a part-paid slip is refused the same way


def test_only_individual_tds_for_that_staff_works_as_before(owner):
    staff, _ = S["e"]
    assert pay(owner, staff, None, 75).status_code == 409                                        # "Staff Salary" still needs its slip, as before
    r = pay(owner, staff, None, 75, payment_type="supplier", payment_kind="tds_only", tds_amount=75, tds_challan_no=f"T4ONLY{TAG}")
    assert r.status_code == 200, r.text
    payment = r.json()["payment"]
    S["paid"].append(payment)
    assert (payment["payment_kind"], payment["tds_amount"], payment["party_amount"]) == ("tds_only", 75, 0)


def test_slip_without_salary_tds_takes_payment_plus_tds_as_before(owner):
    staff, slip = S["f"]
    r = pay(owner, staff, slip, 2000, payment_kind="payment_tds", tds_amount=200, tds_challan_no=f"T4F{TAG}")
    assert r.status_code == 200, r.text
    payment = r.json()["payment"]
    S["paid"].append(payment)
    assert (payment["payment_kind"], payment["tds_amount"], payment["party_amount"]) == ("payment_tds", 200, 1800)
    now = slip_now(owner, slip)
    assert (now["paid_amount"], now["balance"], now["payment_status"]) == (2000, 10000, "partial")
