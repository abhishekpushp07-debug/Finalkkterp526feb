"""Iteration152 focused backend story: PHAUD151 payroll setup + readonly verifier + RBAC + budget boundaries."""

from __future__ import annotations

import csv
import io
import json
import os
import uuid
from datetime import date

import pymongo
import pytest
from dotenv import dotenv_values

from auth_session_helper import login_session
from budget_actuals import budget_period, fetch_actuals
from deps import raw_db
from iteration152_payroll_story_helper import (
    EXPECTED,
    MANIFEST_PATH,
    STORY,
    employee_session,
    ensure_story_setup,
    owner_session,
    read_manifest,
    req,
)


WRITE_SETUP = os.environ.get("WRITE_SETUP", "0") == "1"
MONGO_URL = dotenv_values("/app/backend/.env")["MONGO_URL"]
DB_NAME = dotenv_values("/app/backend/.env")["DB_NAME"]


def _db():
    return pymongo.MongoClient(MONGO_URL)[DB_NAME]


def _money(value) -> float:
    return round(float(value or 0), 2)


def _save_access(owner, emp_id: str, expected_revision: int, role_ids: list[str], direct_keys: list[str]):
    for _ in range(2):
        resp = req(owner, "PUT", f"/api/access-control/users/{emp_id}", expected=(200, 409), json={
            "role_ids": role_ids,
            "direct_permission_keys": sorted(set(direct_keys)),
            "expected_revision": expected_revision,
            "confirm_super_admin": False,
        })
        if resp.status_code == 200:
            return resp
        latest = req(owner, "GET", f"/api/access-control/users/{emp_id}", 200).json()
        expected_revision = latest["access_revision"]
    return resp


def _set_sites(owner, user_row: dict, site_ids: list[str]):
    return req(owner, "POST", "/api/users/approve", 200, json={
        "user_id": user_row["id"],
        "designation_id": user_row.get("designation_id"),
        "assigned_site_ids": site_ids,
    })


def _salary_report_keys(keys: set[str]) -> list[str]:
    wanted = set()
    wanted |= {k for k in keys if k.startswith("finance.salary.") and k.endswith(("view", "create", "edit", "export"))}
    wanted |= {k for k in keys if k.startswith("reports.") and k.endswith(".view")}
    if "reports.export.export" in keys:
        wanted.add("reports.export.export")
    wanted |= {k for k in keys if k in {"audit.history.view", "finance.payment.view"}}
    return sorted(wanted)


@pytest.fixture(scope="module")
def story_ctx():
    # Module: one-time WRITE_SETUP story creation and default READONLY verifier context.
    manifest = read_manifest()
    if WRITE_SETUP:
        return ensure_story_setup(manifest)
    if not MANIFEST_PATH.exists():
        pytest.skip("WRITE_SETUP=1 must be run once to create /app/test_reports/phaud151_payroll_manifest.json")
    data = read_manifest()
    if not _db().companies.find_one({"id": data.get("company_id")}, {"_id": 1}):
        pytest.skip("Story company XX0000 was removed in the owner-approved 2026-11-14 preview cleanup (test_credentials.md)")
    data["owner"] = owner_session()
    return data


@pytest.fixture(scope="module")
def employee_state(story_ctx):
    # Module: reversible RBAC126 grants + assigned-site changes via official APIs.
    owner = story_ctx["owner"]
    users = req(owner, "GET", "/api/users", 200).json().get("users", [])
    employee = next((u for u in users if str(u.get("phone")) == "9000000126"), None)
    assert employee, "RBAC126 employee missing"
    assert employee.get("designation_id"), "Employee designation required for reversible site assignment"

    access = req(owner, "GET", f"/api/access-control/users/{employee['id']}", 200).json()
    snapshot = {
        "emp_id": employee["id"],
        "role_ids": access.get("role_ids", []),
        "direct_permission_keys": access.get("direct_permission_keys", []),
        "assigned_site_ids": list(employee.get("assigned_site_ids", [])),
    }

    yield {"emp_id": employee["id"], "user_row": employee, "snapshot": snapshot}

    latest = req(owner, "GET", f"/api/access-control/users/{employee['id']}", 200).json()
    _save_access(owner, employee["id"], latest["access_revision"], snapshot["role_ids"], snapshot["direct_permission_keys"])
    users2 = req(owner, "GET", "/api/users", 200).json().get("users", [])
    now = next((u for u in users2 if u.get("id") == employee["id"]), None)
    assert now
    _set_sites(owner, now, snapshot["assigned_site_ids"])

    restored = req(owner, "GET", f"/api/access-control/users/{employee['id']}", 200).json()
    assert restored.get("role_ids", []) == snapshot["role_ids"]
    assert restored.get("direct_permission_keys", []) == snapshot["direct_permission_keys"]


def test_01_manifest_and_story_ids_ready(story_ctx):
    # Module: frozen expectation contract + deterministic IDs persisted for resume safety.
    m = read_manifest()
    assert m.get("story") == "PHAUD151-payroll"
    assert m.get("write_setup_initialized") is True
    assert m.get("frozen_expected_before_writes", {}).get("gross_jan") == 100.01
    for key in ["project_id", "site_a_id", "site_b_id", "bank_id", "staff_party_id", "staff_id", "jan_slip_id"]:
        assert (m.get("ids") or {}).get(key), f"Missing manifest id: {key}"
    for key in ["salary_payment_40_id", "salary_payment_60_01_id"]:
        assert (m.get("source_ids") or {}).get(key), f"Missing source id: {key}"


def test_02_slip_and_payment_mirror_integrity(story_ctx):
    # Module: source/slip/payment mirrors and effects reconciliation are matched.
    owner = story_ctx["owner"]
    ids = story_ctx["ids"]
    source_ids = story_ctx["source_ids"]
    mongo = _db()

    slip = req(owner, "GET", f"/api/salary-v2/slips/{ids['jan_slip_id']}", 200).json()["slip"]
    assert slip["staff_id"] == ids["staff_id"]
    assert slip.get("salary_date") == EXPECTED["salary_date"]
    assert _money(slip.get("gross")) == 100.01
    assert _money(slip.get("net_salary")) == 100.01
    assert _money(slip.get("salary_cost")) == 100.01
    assert _money(slip.get("paid_amount")) == 100.01
    assert _money(slip.get("balance")) == 0.0

    site_costs = {row.get("site_id"): _money(row.get("cost")) for row in slip.get("site_costs", [])}
    # See preserved PHAUD151_EVIDENCE_AMENDMENT.md: tie break is site_id,
    # not user-facing site name or creation order. Original failed plan retained.
    assert site_costs[ids["site_a_id"]] == 50.00
    assert site_costs[ids["site_b_id"]] == 50.01

    payments = req(owner, "GET", "/api/salary-v2/payments", 200, params={"staff_id": ids["staff_id"], "month": "2028-01", "limit": 100}).json().get("payments", [])
    story_payments = [p for p in payments if p.get("id") in {source_ids["salary_payment_40_id"], source_ids["salary_payment_60_01_id"]}]
    assert len(story_payments) == 2
    by_amount = {(_money(p.get("amount")), p.get("payment_date")): p for p in story_payments}
    assert (40.00, "2028-01-31") in by_amount
    assert (60.01, "2028-02-01") in by_amount
    assert all(p.get("source_payment_id") for p in story_payments)

    mirror_ids = {p.get("source_payment_id") for p in story_payments}
    mirror_rows = list(mongo.payments.find({"company_id": story_ctx["company_id"], "id": {"$in": list(mirror_ids)}}, {"_id": 0}))
    assert len(mirror_rows) == 2
    assert all(r.get("source_salary_slip_id") == ids["jan_slip_id"] for r in mirror_rows)
    assert all(r.get("source_salary_payment_id") in {source_ids["salary_payment_40_id"], source_ids["salary_payment_60_01_id"]} for r in mirror_rows)

    effects = req(owner, "GET", "/api/global-audit/effects", 200, params={"module": "salary_slips", "record_id": ids["jan_slip_id"]}).json()
    checks = {c.get("key"): c for c in effects.get("reconciliation", {}).get("checks", [])}
    assert checks.get("salary-paid", {}).get("status") == "matched"
    assert checks.get("salary-cash", {}).get("status") == "matched"


def test_03_ledger_bank_homekpi_profit_csv_and_audit(story_ctx):
    # Module: independent story assertions across ledger/bank/home-kpi/profit/site-cost/csv/audit.
    owner = story_ctx["owner"]
    ids = story_ctx["ids"]
    mongo = _db()

    jan_ledger = req(owner, "GET", f"/api/ledgers/{ids['staff_party_id']}", 200, params={"from_date": "2028-01-01", "to_date": "2028-01-31"}).json()["summary"]
    assert _money(jan_ledger.get("opening_balance")) == 0.0
    assert _money(jan_ledger.get("total_debit")) == 100.01
    assert _money(jan_ledger.get("total_credit")) == 40.0
    assert _money(jan_ledger.get("closing_balance")) == 60.01

    feb_ledger = req(owner, "GET", f"/api/ledgers/{ids['staff_party_id']}", 200, params={"from_date": "2028-02-01", "to_date": "2028-02-29"}).json()["summary"]
    assert _money(feb_ledger.get("opening_balance")) == 60.01
    assert _money(feb_ledger.get("total_credit")) == 60.01
    assert _money(feb_ledger.get("closing_balance")) == 0.0

    jan_bank = req(owner, "GET", "/api/reports/bank-book", 200, params={"bank_account_id": ids["bank_id"], "from_date": "2028-01-01", "to_date": "2028-01-31"}).json()["banks"][0]
    feb_bank = req(owner, "GET", "/api/reports/bank-book", 200, params={"bank_account_id": ids["bank_id"], "from_date": "2028-02-01", "to_date": "2028-02-29"}).json()["banks"][0]
    assert _money(jan_bank.get("opening_balance")) == 1000.0
    # Cleanup160 removed the duplicate first-branch diagnostics; only the primary
    # retained payroll branch must remain.
    assert _money(jan_bank.get("closing_balance")) == 960.0
    assert _money(feb_bank.get("opening_balance")) == 960.0
    assert _money(feb_bank.get("closing_balance")) == 899.99
    assert jan_bank["source_totals"] == {"payments": {"debit": 40.0, "transactions": 1}}
    assert feb_bank["source_totals"]["payments"] == {"debit": 60.01, "transactions": 1}
    native = list(mongo.salary_payments.find({"company_id": story_ctx["company_id"], "bank_account_id": ids["bank_id"]}, {"_id": 0}))
    assert {p["id"] for p in native} == {story_ctx["source_ids"]["salary_payment_40_id"], story_ctx["source_ids"]["salary_payment_60_01_id"]}

    # Removed duplicate first-branch IDs must be absent after cleanup.
    assert mongo.parties.count_documents({"company_id": story_ctx["company_id"], "id": "9b32099a-2af9-4986-8665-ba8d95b465bc"}) == 0
    assert mongo.salary_staff.count_documents({"company_id": story_ctx["company_id"], "id": "9fd199aa-717a-408b-a4e5-38f5cc51a837"}) == 0
    assert mongo.salary_slips.count_documents({"company_id": story_ctx["company_id"], "id": "566fdcdd-64b3-4729-8426-fd5b278b2e26"}) == 0

    jan_kpi = req(owner, "GET", "/api/salary-v2/home-kpis", 200, params={
        "staff_id": ids["staff_id"], "date_from": "2028-01-01", "date_to": "2028-01-31"
    }).json()
    feb_kpi = req(owner, "GET", "/api/salary-v2/home-kpis", 200, params={
        "staff_id": ids["staff_id"], "date_from": "2028-02-01", "date_to": "2028-02-29"
    }).json()
    assert _money(jan_kpi.get("cost_to_company")) == 100.01
    assert _money(jan_kpi.get("total_dues")) == 60.01
    assert _money(feb_kpi.get("cost_to_company")) == 0.0
    assert _money(feb_kpi.get("total_dues")) == 0.0

    site_cost = req(owner, "GET", "/api/salary-v2/reports/site-cost-summary", 200, params={"month": "2028-01"}).json().get("data", [])
    row_a = next((r for r in site_cost if r.get("site_id") == ids["site_a_id"]), None)
    row_b = next((r for r in site_cost if r.get("site_id") == ids["site_b_id"]), None)
    assert row_a and row_b
    assert _money(row_a.get("total_cost")) == 50.00
    assert _money(row_b.get("total_cost")) == 50.01
    assert _money((row_a.get("total_cost") or 0) + (row_b.get("total_cost") or 0)) == 100.01

    profit_jan = req(owner, "GET", "/api/reports/financial/profitability", 200, params={"period": "custom", "from_date": "2028-01-01", "to_date": "2028-01-31"}).json()
    profit_feb = req(owner, "GET", "/api/reports/financial/profitability", 200, params={"period": "custom", "from_date": "2028-02-01", "to_date": "2028-02-29"}).json()
    site_rows_jan = profit_jan.get("sections", {}).get("by_site", [])
    site_rows_feb = profit_feb.get("sections", {}).get("by_site", [])
    jan_a = next((r for r in site_rows_jan if r.get("site_name") == STORY["site_a_name"]), None)
    jan_b = next((r for r in site_rows_jan if r.get("site_name") == STORY["site_b_name"]), None)
    feb_a = next((r for r in site_rows_feb if r.get("site_name") == STORY["site_a_name"]), None)
    feb_b = next((r for r in site_rows_feb if r.get("site_name") == STORY["site_b_name"]), None)
    assert jan_a and jan_b and feb_a and feb_b
    assert _money(jan_a.get("salary")) == 50.00
    assert _money(jan_b.get("salary")) == 50.01
    assert _money(feb_a.get("salary")) == 0.0
    assert _money(feb_b.get("salary")) == 0.0

    csv_resp = req(owner, "GET", "/api/salary-v2/export/salary-register", 200, params={"month": "2028-01"})
    assert csv_resp.headers.get("content-type", "").startswith("text/csv")
    rows = list(csv.DictReader(io.StringIO(csv_resp.text)))
    staff_rows = [r for r in rows if r.get("Staff Name") == STORY["staff_party_name"]]
    assert len(staff_rows) == 1
    assert all(_money(row.get("Gross")) == 100.01 for row in staff_rows)

    aud_slip = mongo.audit_logs.count_documents({"company_id": story_ctx["company_id"], "module_name": "salary_slips", "record_id": ids["jan_slip_id"], "action": "created", "audit_version": 2})
    aud_pay = mongo.audit_logs.count_documents({
        "company_id": story_ctx["company_id"],
        "module_name": "salary_payments",
        "action": "created",
        "audit_version": 2,
        "record_id": {
            "$in": [
                story_ctx["source_ids"]["salary_payment_40_id"],
                story_ctx["source_ids"]["salary_payment_60_01_id"],
            ]
        },
    })
    assert aud_slip >= 1
    assert aud_pay >= 2


@pytest.mark.skipif(os.environ.get("VERIFY_STAFF_EDIT") != "1", reason="Opt-in edit/restore already executed in152; ordinary verifier must not rewrite financial masters")
def test_04_staff_allocation_edit_restore_old_slip_immutable(story_ctx):
    # Module: current staff allocation edit via official PUT must not rewrite immutable old slip allocations.
    owner = story_ctx["owner"]
    ids = story_ctx["ids"]
    staff_before = req(owner, "GET", f"/api/salary-v2/staff/{ids['staff_id']}", 200).json()["staff"]
    original_allocs = staff_before.get("site_allocations", [])
    assert len(original_allocs) == 2

    before_slip = req(owner, "GET", f"/api/salary-v2/slips/{ids['jan_slip_id']}", 200).json()["slip"]
    before_costs = sorted([(x.get("site_id"), _money(x.get("cost"))) for x in before_slip.get("site_costs", [])])
    assert sorted(v for _, v in before_costs) == [50.0, 50.01]

    try:
        req(owner, "PUT", f"/api/salary-v2/staff/{ids['staff_id']}", 200, json={
            "site_allocations": [{"site_id": ids["site_a_id"], "allocation_pct": 100}],
        })
        after_edit_slip = req(owner, "GET", f"/api/salary-v2/slips/{ids['jan_slip_id']}", 200).json()["slip"]
        after_costs = sorted([(x.get("site_id"), _money(x.get("cost"))) for x in after_edit_slip.get("site_costs", [])])
        assert after_costs == before_costs
    finally:
        req(owner, "PUT", f"/api/salary-v2/staff/{ids['staff_id']}", 200, json={"site_allocations": original_allocs})


def test_05_rbac_a_only_excludes_mixed_and_ab_reveals(story_ctx, employee_state):
    # Module: RBAC126 site/grant matrix for mixed-site salary source list/detail/home-kpi/csv/effects.
    owner = story_ctx["owner"]
    emp = employee_session()
    ids = story_ctx["ids"]

    catalog = req(owner, "GET", "/api/access-control/catalog", 200).json()
    keys = {p.get("key") for p in catalog.get("permissions", []) if p.get("key")}
    grant_keys = _salary_report_keys(keys)

    _set_sites(owner, employee_state["user_row"], [ids["site_a_id"]])
    current = req(owner, "GET", f"/api/access-control/users/{employee_state['emp_id']}", 200).json()
    _save_access(owner, employee_state["emp_id"], current["access_revision"], current.get("role_ids", []), grant_keys)

    list_a = req(emp, "GET", "/api/salary-v2/slips", 200, params={"staff_id": ids["staff_id"], "month": "2028-01", "limit": 20}).json().get("slips", [])
    assert ids["jan_slip_id"] not in {r.get("id") for r in list_a}

    detail_a = req(emp, "GET", f"/api/salary-v2/slips/{ids['jan_slip_id']}", expected=(403, 404))
    assert detail_a.status_code in (403, 404)

    kpi_a_resp = req(emp, "GET", "/api/salary-v2/home-kpis", expected=(200, 403), params={"staff_id": ids["staff_id"], "date_from": "2028-01-01", "date_to": "2028-01-31"})
    if kpi_a_resp.status_code == 200:
        kpi_a = kpi_a_resp.json()
        assert _money(kpi_a.get("cost_to_company")) == 0.0

    csv_a = req(emp, "GET", "/api/salary-v2/export/salary-register", 200, params={"month": "2028-01"}).text
    assert STORY["staff_party_name"] not in csv_a

    effects_a = req(emp, "GET", "/api/global-audit/effects", expected=(403, 404), params={"module": "salary_slips", "record_id": ids["jan_slip_id"]})
    assert effects_a.status_code in (403, 404)

    _set_sites(owner, employee_state["user_row"], [ids["site_a_id"], ids["site_b_id"]])
    list_ab = req(emp, "GET", "/api/salary-v2/slips", 200, params={"staff_id": ids["staff_id"], "month": "2028-01", "limit": 20}).json().get("slips", [])
    assert ids["jan_slip_id"] in {r.get("id") for r in list_ab}

    req(emp, "GET", f"/api/salary-v2/slips/{ids['jan_slip_id']}", 200)
    kpi_ab = req(emp, "GET", "/api/salary-v2/home-kpis", 200, params={"staff_id": ids["staff_id"], "date_from": "2028-01-01", "date_to": "2028-01-31"}).json()
    assert _money(kpi_ab.get("cost_to_company")) == 100.01
    csv_ab = req(emp, "GET", "/api/salary-v2/export/salary-register", 200, params={"month": "2028-01"}).text
    assert STORY["staff_party_name"] in csv_ab
    eff_ab = req(emp, "GET", "/api/global-audit/effects", 200, params={"module": "salary_slips", "record_id": ids["jan_slip_id"]}).json()
    assert eff_ab.get("source", {}).get("id") == ids["jan_slip_id"]


def test_06_unauthorized_write_batch_no_partial_create(story_ctx, employee_state):
    # Module: mixed in/out-of-scope payroll batch must reject and save no partial slips.
    owner = story_ctx["owner"]
    emp = employee_session()
    ids = story_ctx["ids"]
    mongo = _db()

    _set_sites(owner, employee_state["user_row"], [ids["site_a_id"]])

    outsider = mongo.salary_staff.find_one({
        "company_id": story_ctx["company_id"],
        "record_type": "staff_master",
        "id": {"$ne": ids["staff_id"]},
        "site_allocations": {"$elemMatch": {"site_id": {"$ne": ids["site_a_id"]}}},
    }, {"_id": 0, "id": 1})
    if not outsider:
        pytest.skip("No outsider staff found for mixed-batch deny contract")

    month = "2031-12"
    before = mongo.salary_slips.count_documents({"company_id": story_ctx["company_id"], "month": month})
    denied = req(emp, "POST", "/api/salary-v2/payroll/run", expected=(400, 403), json={"month": month, "staff_ids": [ids["staff_id"], outsider["id"]]})
    after = mongo.salary_slips.count_documents({"company_id": story_ctx["company_id"], "month": month})
    assert denied.status_code in (400, 403)
    assert after == before


@pytest.mark.asyncio(loop_scope="session")
async def test_07_budget_period_and_fetch_actuals_boundaries():
    # Module: budget actuals boundaries (Jan/Feb story cash, first-day/Dec/future cutoffs) in isolated namespace.
    cid = f"ISO152-{uuid.uuid4().hex[:8]}"
    try:
        await raw_db.salary_payments.insert_many([
            {"id": f"ISO152-P1-{uuid.uuid4().hex[:6]}", "company_id": cid, "amount": 40.0, "payment_date": "2028-01-31"},
            {"id": f"ISO152-P2-{uuid.uuid4().hex[:6]}", "company_id": cid, "amount": 60.01, "payment_date": "2028-02-01"},
        ])

        jan_prev, jan_today = await fetch_actuals(cid, "salaries", None, "2028-01-01", "2028-03-01", "2028-01-31")
        feb_prev, feb_today = await fetch_actuals(cid, "salaries", None, "2028-02-01", "2028-03-01", "2028-02-29")
        assert _money(jan_prev) == 40.0 and _money(jan_today) == 0.0
        assert _money(feb_prev) == 60.01 and _money(feb_today) == 0.0

        dec_start, dec_cutoff = budget_period("2028-12-01", "2029-01-10")
        assert dec_start == "2028-12-01"
        assert dec_cutoff == "2028-12-31"

        first_day_start, first_day_cutoff = budget_period("2028-02-01", "2028-02-01")
        assert first_day_start == "2028-02-01"
        assert first_day_cutoff is None

        fut_start, fut_cutoff = budget_period("2099-01-01", "2028-03-01")
        assert fut_start == "2099-01-01"
        assert fut_cutoff is None
    finally:
        await raw_db.salary_payments.delete_many({"company_id": cid})
