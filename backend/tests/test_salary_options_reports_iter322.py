"""Pocket S2 (2026-11-29): HRA, Salary TDS and Others show as their own lines on the slip, the salary reports and the salary CSV.
Real HTTP, ST7301 only. TEST staff are made inactive at the end."""
import csv
import datetime
import io

import pytest

from auth_session_helper import BASE_URL, login_session

TAG = datetime.datetime.now().strftime("%d%H%M%S")
SITE_A = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site
SITE_B = "4784f552-7518-428b-9b16-f7ef423f3cf7"   # S1 Site 230741
MONTH = "2026-10"


@pytest.fixture(scope="module")
def st():
    owner = login_session("ST7301", "9111107301")

    def staff(name, base, sites, **options):
        body = {"name": f"TEST S2 {name} {TAG}", "designation": f"S2 {TAG}", "salary_type": "monthly", "base_salary": base, "joining_date": "2026-01-01",
                "site_allocations": [{"site_id": s, "allocation_pct": p, "effective_from": "2026-01-01"} for s, p in sites], **options}
        r = owner.post(f"{BASE_URL}/api/salary-v2/staff", json=body, timeout=60)
        assert r.status_code == 200, r.text
        return r.json()["staff"]

    people = {
        "a": staff("HraTds", 30000, [(SITE_A, 100)], hra_enabled=True, hra_value=3000, salary_tds_enabled=True, salary_tds_value=1500),
        "b": staff("OtherAdd", 20000, [(SITE_A, 100)], other_enabled=True, other_name="Mobile allowance", other_effect="add", other_value=500),
        "c": staff("OtherCut", 10000, [(SITE_A, 100)], pf_enabled=True, other_enabled=True, other_name="Mess", other_effect="cut", other_value=250),
        "d": staff("TwoSites", 9999.99, [(SITE_A, 60), (SITE_B, 40)], hra_enabled=True, hra_type="pct_of_basic", hra_value=7.5,
                   salary_tds_enabled=True, salary_tds_value=1000.01),
    }
    ids = [p["id"] for p in people.values()]
    r = owner.post(f"{BASE_URL}/api/salary-v2/payroll/run", json={"month": MONTH, "staff_ids": ids}, timeout=120)
    assert r.status_code == 200 and r.json()["created"] == 4, r.text
    slips = {s["staff_id"]: s for s in r.json()["slips"]}

    def get(path, **params):
        r = owner.get(f"{BASE_URL}/api/salary-v2{path}", params={"month": MONTH, "staff_id": ",".join(ids), **params}, timeout=120)
        assert r.status_code == 200, r.text
        return r

    yield {"owner": owner, "people": people, "ids": ids, "slips": slips, "get": get}
    for staff_id in ids:
        owner.put(f"{BASE_URL}/api/salary-v2/staff/{staff_id}", json={"status": "inactive"}, timeout=60)


def by_name(rows, key="component"):
    return {r[key]: r["amount"] for r in rows}


def test_slip_carries_own_lines(st):
    slip = st["owner"].get(f"{BASE_URL}/api/salary-v2/slips/{st['slips'][st['people']['a']['id']]['id']}", timeout=60).json()["slip"]
    assert [(r["name"], r.get("code"), r["amount"]) for r in slip["earnings"]] == [("Basic", None, 30000), ("HRA", "hra", 3000)]
    assert [(r["name"], r.get("code"), r["amount"]) for r in slip["deductions"]] == [("Salary TDS", "salary_tds", 1500)]
    listed = st["owner"].get(f"{BASE_URL}/api/salary-v2/slips", params={"staff_id": st["people"]["c"]["id"]}, timeout=60).json()["slips"][0]
    assert {r["name"]: r["amount"] for r in listed["deductions"]} == {"PF": 1200, "Mess": 250}


def test_salary_register_shows_lines_and_tds_total(st):
    body = st["get"]("/reports/salary-register").json()["sections"]
    rows = {r["staff_name"].split()[2]: r for r in body["salary_slips"]}
    assert len(rows) == 4
    a = rows["HraTds"]
    assert a["earnings"] == {"Basic": 30000, "HRA": 3000} and a["employee_deduction_components"] == {"Salary TDS": 1500}
    assert (a["gross"], a["employee_deductions"], a["salary_tds"], a["entitlement_before_recovery"], a["net_payable"]) == (33000, 1500, 1500, 31500, 31500)
    assert rows["OtherAdd"]["earnings"] == {"Basic": 20000, "Mobile allowance": 500} and rows["OtherAdd"]["salary_tds"] == 0
    assert rows["OtherCut"]["employee_deduction_components"] == {"PF": 1200, "Mess": 250}
    d = rows["TwoSites"]
    assert d["earnings"] == {"Basic": 9999.99, "HRA": 750.0} and d["salary_tds"] == 1000.01
    summary = body["summary"]
    assert summary["salary_tds"] == 2500.01
    assert summary["gross"] == 33000 + 20500 + 10000 + 10749.99
    assert summary["employee_deductions"] == 1500 + 0 + 1450 + 1000.01
    assert summary["net_payable"] == round(summary["gross"] - summary["employee_deductions"], 2)


def test_site_shares_add_up(st):
    one = {"staff_id": st["people"]["d"]["id"]}
    whole = st["get"]("/reports/salary-register", **one).json()["sections"]["summary"]
    a = st["get"]("/reports/salary-register", site_id=SITE_A, **one).json()["sections"]
    b = st["get"]("/reports/salary-register", site_id=SITE_B, **one).json()["sections"]
    assert a["salary_slips"][0]["slip_part"] == "Site share"
    for key in ("gross", "employee_deductions", "salary_tds", "net_payable"):
        assert round(a["summary"][key] + b["summary"][key], 2) == whole[key], key
    assert (a["summary"]["salary_tds"], b["summary"]["salary_tds"]) == (600.01, 400.0)
    assert round(sum(a["salary_slips"][0]["earnings"].values()), 2) == a["summary"]["gross"]


def test_components_breakdown(st):
    body = st["get"]("/reports/components-breakdown").json()["sections"]
    earnings, deductions = by_name(body["earnings"]), by_name(body["employee_deductions"])
    assert earnings == {"Basic": 69999.99, "HRA": 3750.0, "Mobile allowance": 500}
    assert deductions == {"Salary TDS": 2500.01, "PF": 1200, "Mess": 250}
    summary = body["summary"]
    assert summary["salary_tds"] == 2500.01
    assert summary["total_earnings"] == summary["gross"] == 74249.99
    assert summary["employee_deductions"] == summary["employee_deductions_by_component"] == 3950.01


def test_cost_reports_count_hra_and_others_added(st):
    gross = 74249.99
    site = st["get"]("/reports/site-cost-summary").json()["sections"]["summary"]
    assert site["gross_salary_cost"] == gross
    ctc = st["owner"].get(f"{BASE_URL}/api/salary-v2/ctc-reports/period-wise", params={"month": MONTH, "staff_id": ",".join(st["ids"])}, timeout=120).json()
    assert ctc["tiles"]["total_gross"] == gross
    assert ctc["tiles"]["total_ctc"] == round(gross + 1200, 2)   # employer PF of the one PF staff; Salary TDS and Mess never add cost
    total = st["owner"].get(f"{BASE_URL}/api/salary-v2/reports/total-report", params={"staff_id": ",".join(st["ids"])}, timeout=120).json()["tiles"]
    assert total["total_salary_due"] == round(gross - 3950.01, 2)


def test_csv_has_own_columns_and_totals(st):
    text = st["owner"].get(f"{BASE_URL}/api/salary-v2/export/salary-register", params={"month": MONTH, "designation": f"S2 {TAG}"}, timeout=120).text
    rows = list(csv.reader(io.StringIO(text)))
    assert rows[0] == ["Month", "Staff Name", "Designation", "Base Salary", "HRA", "Others (added)", "Gross", "Salary TDS", "Others (cut)",
                       "Deductions", "Net Salary", "Paid", "Balance", "Status", "Salary TDS deposit"]   # + deposit column (Salary TDS pocket)
    lines = {r[1].split()[2]: dict(zip(rows[0], r)) for r in rows[1:] if len(r) == len(rows[0]) and r[0] == MONTH}
    assert len(lines) == 4
    assert (float(lines["HraTds"]["HRA"]), float(lines["HraTds"]["Salary TDS"]), float(lines["HraTds"]["Gross"]), float(lines["HraTds"]["Net Salary"])) == (3000, 1500, 33000, 31500)
    assert float(lines["OtherAdd"]["Others (added)"]) == 500 and float(lines["OtherCut"]["Others (cut)"]) == 250
    totals = dict(zip(rows[0], next(r for r in rows if r and r[0] == "TOTALS")))   # Salary TDS lines follow the TOTALS row now
    assert totals["Month"] == "TOTALS"
    for column in ("HRA", "Others (added)", "Gross", "Salary TDS", "Others (cut)", "Net Salary"):
        assert float(totals[column]) == round(sum(float(line[column]) for line in lines.values()), 2), column


def test_slip_before_options_keeps_its_hra_in_csv(st):
    text = st["owner"].get(f"{BASE_URL}/api/salary-v2/export/salary-register", timeout=120).text
    rows = list(csv.reader(io.StringIO(text)))
    slips = st["owner"].get(f"{BASE_URL}/api/salary-v2/slips", params={"limit": 200, "oldest_first": "true"}, timeout=60).json()["slips"]
    before = {(x["month"], x["staff_name"]) for x in slips if any(e.get("name") == "HRA" and not e.get("code") for e in x["earnings"])}   # made before the options
    old = [dict(zip(rows[0], r)) for r in rows[1:] if len(r) == len(rows[0]) and "TEST P19 Staff" in r[1] and (r[0], r[1]) in before]
    assert old and all(float(r["HRA"]) == round(float(r["Base Salary"]) * 0.1, 2) and float(r["Gross"]) == round(float(r["Base Salary"]) * 1.1, 2) for r in old)
