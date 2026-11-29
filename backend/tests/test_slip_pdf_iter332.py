"""Salary Slip PDF pockets D1 / D2 (2026-11-29): "Slip PDF" = every line and the Net; "Slip PDF + payments" = also each payment, Paid so far and Balance.
One page, company name (and logo when the Owner has set one), nothing stored. Real HTTP, ST7301 only.
The run's payments are cancelled, its TEST staff made inactive and the company logo is left as it was found (none)."""
import datetime
import io
import time

import pymupdf
import pytest
from PIL import Image

from auth_session_helper import BASE_URL, login_session

TAG = datetime.datetime.now().strftime("%d%H%M%S")
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site
S = {"staff": [], "paid": []}


def api(session, method, path, **kw):
    return session.request(method, f"{BASE_URL}/api{path}", timeout=120, **kw)


def pdf(session, slip_id, payments=False):
    r = api(session, "GET", f"/salary-v2/slips/{slip_id}/pdf", params={"payments": "true"} if payments else {})
    assert r.status_code == 200, r.text[:200]
    assert r.headers["content-type"] == "application/pdf" and "no-store" in r.headers.get("cache-control", "")
    doc = pymupdf.open(stream=r.content, filetype="pdf")
    return doc, " ".join(doc[0].get_text().split()), r


def slip_now(session):
    return api(session, "GET", f"/salary-v2/slips/{S['slip']}").json()["slip"]


def rupees(value):
    whole, paise = f"{abs(value):.2f}".split(".")
    head, tail, groups = whole[:-3], whole[-3:], []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return ("−" if value < 0 else "") + "₹" + ",".join(([head] if head else []) + groups + [tail]) + "." + paise


def upload(session, name, data, kind):
    return api(session, "PUT", "/company/logo", files={"file": (name, data, kind)}, headers={"Content-Type": None})   # requests writes the multipart header itself


def logo_file(kind="PNG"):
    out = io.BytesIO()
    Image.new("RGB", (800, 300), (11, 59, 74)).save(out, kind)
    return out.getvalue()


@pytest.fixture(scope="module")
def owner():
    session = login_session("ST7301", "9111107301")
    assert api(session, "GET", "/company/logo").json()["logo"] is None, "ST7301 must start without a company logo"
    S["bank"] = api(session, "GET", "/bank-accounts", params={"limit": 200}).json()["accounts"][0]["id"]
    body = {"name": f"TEST D1 Slip & Co {TAG}", "designation": "Site Engineer", "salary_type": "monthly", "base_salary": 20000, "joining_date": "2026-01-01",
            "site_allocations": [{"site_id": SITE, "allocation_pct": 100, "effective_from": "2026-01-01"}], "pf_enabled": True,
            "hra_enabled": True, "hra_type": "pct_of_basic", "hra_value": 15, "salary_tds_enabled": True, "salary_tds_type": "fixed", "salary_tds_value": 1500}
    made = api(session, "POST", "/salary-v2/staff", json=body)
    assert made.status_code == 200, made.text
    staff = made.json()["staff"]
    S["staff"].append(staff["id"])
    run = api(session, "POST", "/salary-v2/payroll/run", json={"month": "2026-10", "staff_ids": [staff["id"]]})
    assert run.status_code == 200, run.text
    S["slip"] = run.json()["slips"][0]["id"]
    yield session
    for pay_id in S["paid"]:
        api(session, "POST", f"/salary-v2/payments/{pay_id}/reverse", json={"reversal_date": TODAY, "reason": f"TEST D2 cleanup {TAG}"})
    for staff_id in S["staff"]:
        api(session, "PUT", f"/salary-v2/staff/{staff_id}", json={"status": "inactive"})
    if api(session, "GET", "/company/logo").json()["logo"]:
        api(session, "DELETE", "/company/logo")


def test_slip_pdf_has_every_line_and_the_net_on_one_page(owner):
    slip = slip_now(owner)
    doc, text, r = pdf(owner, S["slip"])
    assert doc.page_count == 1 and len(doc[0].get_images()) == 0
    assert "Step One Test Co" in text and "SALARY SLIP" in text and "October 2026" in text
    assert slip["staff_name"] in text and "Site Engineer" in text and "Not checked yet" in text
    assert len(slip["earnings"]) >= 2 and any(row.get("code") == "salary_tds" for row in slip["deductions"])
    for row in slip["earnings"] + slip["deductions"]:
        assert row["name"] in text and rupees(row["amount"]) in text, row
    for label, key in (("Gross", "gross"), ("Total deductions", "total_deductions"), ("NET SALARY", "net_salary")):
        assert f"{label} {rupees(slip[key])}" in text, (label, text)
    assert "Rupees " in text and " Only" in text and "Made on " in text
    for hidden in ("Paid so far", "Balance", "Employer", "S1 Site", "Bank", "PAYMENTS"):
        assert hidden not in text, hidden
    assert "Salary Slip TEST D1 Slip  Co" in r.headers["content-disposition"] and r.headers["content-disposition"].endswith('October 2026.pdf"')


def test_slip_pdf_with_payments_shows_each_payment_paid_so_far_and_balance(owner):
    first = api(owner, "POST", "/salary-v2/payments", json={"slip_id": S["slip"], "amount": 5000, "payment_date": TODAY, "payment_mode": "bank", "bank_account_id": S["bank"], "remarks": f"TEST D2 {TAG}"})
    second = api(owner, "POST", "/salary-v2/payments", json={"slip_id": S["slip"], "amount": 2500.5, "payment_date": TODAY, "payment_mode": "bank", "bank_account_id": S["bank"], "remarks": f"TEST D2 {TAG}"})
    assert first.status_code == 200 and second.status_code == 200, (first.text, second.text)
    S["paid"] = [first.json()["payment"]["id"]]
    undo = api(owner, "POST", f"/salary-v2/payments/{second.json()['payment']['id']}/reverse", json={"reversal_date": TODAY, "reason": f"TEST D2 wrong amount {TAG}"})
    assert undo.status_code == 200, undo.text
    slip = slip_now(owner)
    assert (slip["paid_amount"], slip["balance"]) == (5000, round(slip["net_salary"] - 5000, 2))
    doc, text, r = pdf(owner, S["slip"], payments=True)
    assert doc.page_count == 1
    for amount in (5000, 2500.5, -2500.5):
        assert rupees(amount) in text, amount
    assert "payment cancelled" in text and first.json()["payment"]["pay_no"] in text
    assert f"Paid so far {rupees(slip['paid_amount'])}" in text and f"Balance {rupees(slip['balance'])}" in text
    assert "do not show every part" not in text                       # the dated payments add up to the slip's Paid
    assert f"NET SALARY {rupees(slip['net_salary'])}" in text and 'with payments.pdf"' in r.headers["content-disposition"]
    _, plain, _ = pdf(owner, S["slip"])
    assert "Paid so far" not in plain and "PAYMENTS" not in plain


def test_checked_slip_loses_the_not_checked_line(owner):
    checker = login_session("ST7301", "9111107303")
    assert api(checker, "POST", f"/checking/salary_slips/{S['slip']}/open", json={"page_session_id": f"t332 {TAG}"}).status_code == 200
    time.sleep(31)
    r = api(checker, "POST", f"/checking/salary_slips/{S['slip']}/verify", json={"checked_status": "checked", "checkbox_confirmed": True})
    assert r.status_code == 200, r.text
    _, text, _ = pdf(checker, S["slip"])             # whoever can see Salary can take the PDF
    assert "Not checked yet" not in text


def test_company_logo_only_owner_sets_it_and_it_prints_on_the_slip(owner):
    checker = login_session("ST7301", "9111107303")
    assert upload(checker, "logo.png", logo_file(), "image/png").status_code == 403
    assert api(checker, "DELETE", "/company/logo").status_code == 403
    assert upload(owner, "logo.png", b"not a picture", "image/png").status_code == 400
    assert api(owner, "GET", "/company/logo/image").status_code == 404
    saved = upload(owner, "logo.jpg", logo_file("JPEG"), "image/jpeg")
    assert saved.status_code == 200, saved.text
    assert (saved.json()["logo"]["width"], saved.json()["logo"]["height"]) == (600, 225)
    picture = api(checker, "GET", "/company/logo/image")
    assert picture.status_code == 200 and picture.content[:8] == b"\x89PNG\r\n\x1a\n"
    doc, text, _ = pdf(owner, S["slip"])
    assert doc.page_count == 1 and len(doc[0].get_images()) == 1 and "Step One Test Co" in text
    assert api(owner, "DELETE", "/company/logo").status_code == 200
    assert api(owner, "GET", "/company/logo").json()["logo"] is None
    doc, text, _ = pdf(owner, S["slip"])
    assert len(doc[0].get_images()) == 0 and "Step One Test Co" in text
    assert api(owner, "DELETE", "/company/logo").status_code == 404


def test_another_company_and_a_person_without_salary_right_get_no_pdf(owner):
    stranger = login_session("JO2026", "9000000201")
    assert api(stranger, "GET", f"/salary-v2/slips/{S['slip']}/pdf").status_code == 404
    no_right = login_session("ST7301", "9111107302")     # site supervisor: no Salary right
    assert api(no_right, "GET", f"/salary-v2/slips/{S['slip']}/pdf").status_code == 403
    assert api(owner, "GET", "/salary-v2/slips/no-such-slip/pdf").status_code == 404
