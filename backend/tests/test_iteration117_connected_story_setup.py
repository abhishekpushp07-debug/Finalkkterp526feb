"""Iteration117: persistent setup + frozen arithmetic manifest for PHAUD117-UI story."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values

from auth_session_helper import login_session


FRONTEND_ENV = dotenv_values("/app/frontend/.env")
BASE_URL = FRONTEND_ENV["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST_PATH = Path("/app/test_reports/phaud117_manifest.json")
WRITE_SETUP = os.environ.get("WRITE_SETUP", "0") == "1"


def _req(s: requests.Session, method: str, path: str, expected, **kwargs) -> requests.Response:
    r = s.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    ex = expected if isinstance(expected, tuple) else (expected,)
    assert r.status_code in ex, f"{method} {path} => {r.status_code}, expected={ex}, body={r.text[:600]}"
    return r


def _json_write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    tmp.replace(path)


def _json_read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


@pytest.fixture(scope="module")
def setup_ctx():
    owner = login_session("XX0000", "1")
    if MANIFEST_PATH.exists() and not WRITE_SETUP:
        data = _json_read(MANIFEST_PATH)
        data["owner"] = owner
        return data

    if MANIFEST_PATH.exists() and WRITE_SETUP:
        pytest.skip("phaud117 manifest already exists; use WRITE_SETUP=0")

    if not WRITE_SETUP:
        pytest.skip("WRITE_SETUP=1 required once to initialize PHAUD117-UI story")

    sites = _req(owner, "GET", "/api/sites", 200, params={"limit": 200}).json().get("sites", [])
    active_sites = [s for s in sites if s.get("status", "active") == "active"]
    assert active_sites, "No active sites available in XX0000"
    site_id = active_sites[0]["id"]

    parties = _req(owner, "GET", "/api/parties", 200).json().get("parties", [])
    staff_party = next((p for p in parties if p.get("party_type") == "staff" and p.get("name") == "PHAUD117 UI Staff"), None)
    if not staff_party:
        staff_party = _req(owner, "POST", "/api/parties", (200, 201), json={
            "party_type": "staff",
            "name": "PHAUD117 UI Staff",
            "code": "PH117UI",
            "phone": "9000001171",
            "opening_balance": 0,
            "opening_balance_type": "cr",
        }).json()["party"]

    staff_rows = _req(owner, "GET", "/api/salary-v2/staff", 200).json().get("staff", [])
    salary_staff = next((r for r in staff_rows if r.get("masters_party_id") == staff_party["id"]), None)
    if not salary_staff:
        salary_staff = _req(owner, "POST", "/api/salary-v2/staff", (200, 201), json={
            "name": "PHAUD117 UI Salary Staff",
            "phone": "9000001171",
            "designation": "Audit Worker",
            "salary_type": "monthly",
            "base_salary": 220,
            "site_allocations": [{"site_id": site_id, "allocation_pct": 100}],
            "masters_party_id": staff_party["id"],
        }).json()["staff"]

    bank = _req(owner, "POST", "/api/bank-accounts", (200, 201), json={
        "bank_name": "PHAUD117 UI Bank",
        "account_name": "PHAUD117 Salary",
        "account_no": "1170000011",
        "ifsc_code": "SBIN0001170",
        "branch": "HQ",
        "opening_balance": 1000,
        "opening_balance_date": "2027-03-01",
    }).json()["account"]

    _req(owner, "POST", "/api/salary-v2/payroll/run", 200, json={
        "month": "2027-03",
        "staff_ids": [salary_staff["id"]],
    })
    slips = _req(owner, "GET", "/api/salary-v2/slips", 200, params={
        "month": "2027-03",
        "staff_id": salary_staff["id"],
        "limit": 20,
    }).json().get("slips", [])
    assert slips, "March 2027 salary slip missing"
    slip = slips[0]

    # Freeze arithmetic BEFORE UI writes.
    payload = {
        "story": "PHAUD117-UI",
        "company_code": "XX0000",
        "write_setup_initialized": True,
        "setup_mode": "api_setup_only_no_story_writes",
        "ids": {
            "site_id": site_id,
            "staff_party_id": staff_party["id"],
            "staff_id": salary_staff["id"],
            "bank_id": bank["id"],
            "march_slip_id": slip["id"],
        },
        "frozen_expected_before_writes": {
            "opening_bank_balance": 1000.0,
            "gross_salary_march": round(float(slip.get("gross", 0)), 2),
            "planned_flow": [
                "UI advance create: 40 bank debit on/after 2027-03-01",
                "UI salary recovery settle: 20 on 2027-03-31",
                "UI salary payout desktop: 100 bank on 2027-04-05",
                "UI salary payout mobile: 100 bank on 2027-04-06",
                "UI advance bank refund: 20 bank on 2027-04-10",
                "UI generic payment staff_advance cash: 10; UI cash_refund: 10 after 2027-04-10",
            ],
            "expected_closing": {
                "advance_remaining": 0.0,
                "salary_outstanding": 0.0,
                "bank_balance": 780.0,
                "party_ledger_closing": 0.0,
                "accrued_salary_cost": round(float(slip.get("gross", 0)), 2),
            },
        },
        "source_ids": {
            "advance_create_payment_id": None,
            "advance_create_advance_id": None,
            "salary_recovery_settlement_id": None,
            "salary_recovery_source_id": None,
            "desktop_salary_payment_id": None,
            "mobile_salary_payment_id": None,
            "bank_refund_settlement_id": None,
            "bank_refund_payment_id": None,
            "generic_cash_advance_payment_id": None,
            "generic_cash_refund_payment_id": None,
            "generic_cash_refund_settlement_id": None,
        },
    }
    _json_write(MANIFEST_PATH, payload)
    payload["owner"] = owner
    return payload


def test_manifest_initialized_for_ui_story(setup_ctx):
    assert setup_ctx["story"] == "PHAUD117-UI"
    assert setup_ctx["frozen_expected_before_writes"]["opening_bank_balance"] == 1000.0
    assert setup_ctx["ids"]["march_slip_id"]


def test_capture_current_story_source_ids_after_ui_attempt(setup_ctx):
    owner = setup_ctx["owner"]
    data = _json_read(MANIFEST_PATH)
    ids = data["ids"]

    advances = _req(owner, "GET", "/api/staff-advances", 200, params={
        "staff_party_id": ids["staff_party_id"],
        "date_from": "2027-03-01",
        "date_to": "2027-04-30",
        "limit": 100,
    }).json().get("advances", [])

    ui_adv = next((a for a in advances if float(a.get("amount", 0)) == 40.0 and "PHAUD117-UI" in (a.get("remarks") or "")), None)
    if ui_adv:
        detail = _req(owner, "GET", f"/api/staff-advances/{ui_adv['id']}", 200).json()
        data["source_ids"]["advance_create_advance_id"] = ui_adv["id"]
        data["source_ids"]["advance_create_payment_id"] = ui_adv.get("source_payment_id")
        for st in detail.get("settlements", []):
            if st.get("settlement_type") == "salary_recovery" and float(st.get("amount", 0)) == 20.0:
                data["source_ids"]["salary_recovery_settlement_id"] = st.get("id")
                data["source_ids"]["salary_recovery_source_id"] = st.get("salary_slip_id")
            if st.get("settlement_type") == "bank_refund" and float(st.get("amount", 0)) == 20.0:
                data["source_ids"]["bank_refund_settlement_id"] = st.get("id")
                data["source_ids"]["bank_refund_payment_id"] = st.get("source_payment_id")

    salary_pays = _req(owner, "GET", "/api/salary-v2/payments", 200, params={
        "staff_id": ids["staff_id"],
        "month": "2027-03",
        "limit": 100,
    }).json().get("payments", [])
    for p in salary_pays:
        rem = (p.get("remarks") or "").lower()
        if "desktop" in rem and float(p.get("amount", 0)) == 100.0:
            data["source_ids"]["desktop_salary_payment_id"] = p.get("id")
        if "mobile" in rem and float(p.get("amount", 0)) == 100.0:
            data["source_ids"]["mobile_salary_payment_id"] = p.get("id")

    # Persist current status even if steps failed (required for restart continuity).
    data["ui_capture_status"] = {
        "advance40_found": bool(data["source_ids"].get("advance_create_advance_id")),
        "salary_recovery20_found": bool(data["source_ids"].get("salary_recovery_settlement_id")),
        "desktop_pay100_found": bool(data["source_ids"].get("desktop_salary_payment_id")),
        "mobile_pay100_found": bool(data["source_ids"].get("mobile_salary_payment_id")),
        "bank_refund20_found": bool(data["source_ids"].get("bank_refund_settlement_id")),
    }
    _json_write(MANIFEST_PATH, data)
