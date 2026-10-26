"""Reusable setup/helpers for Iteration152 focused payroll story (PHAUD151)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import requests
from dotenv import dotenv_values

from auth_session_helper import login_session


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST_PATH = Path("/app/test_reports/phaud151_payroll_manifest.json")

STORY = {
    "story_key": "PHAUD151",
    "project_name": "PHAUD151 Payroll Project",
    "project_code": "PH151PRJ",
    "site_a_name": "PHAUD151 Site A",
    "site_a_code": "PH151A",
    "site_b_name": "PHAUD151 Site B",
    "site_b_code": "PH151B",
    "bank_name": "PHAUD151 Salary Bank",
    "bank_account_name": "PHAUD151 Payroll",
    "bank_account_no": "1510000001",
    "bank_ifsc": "SBIN0001510",
    "staff_party_name": "PHAUD151 Payroll Staff",
    "staff_party_code": "PH151ST",
    "staff_phone": "9000001511",
    "staff_designation": "PHAUD151 Worker",
}

EXPECTED = {
    "bank_opening": 1000.0,
    "gross_jan": 100.01,
    "site_split": {"site_a": 50.01, "site_b": 50.00},
    "salary_date": "2028-01-31",
    "payments": [
        {"date": "2028-01-31", "amount": 40.00, "remarks": "PHAUD151 Jan payout 40"},
        {"date": "2028-02-01", "amount": 60.01, "remarks": "PHAUD151 Feb payout 60.01"},
    ],
    "bank_jan": {"opening": 1000.0, "closing": 960.0},
    "bank_feb": {"opening": 960.0, "closing": 899.99},
    "cash_paid": {"jan": 40.00, "feb": 60.01},
}


def req(session: requests.Session, method: str, path: str, expected=200, **kwargs) -> requests.Response:
    resp = session.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert resp.status_code in allowed, f"{method} {path} -> {resp.status_code}, expected={allowed}, body={resp.text[:900]}"
    return resp


def read_manifest() -> dict[str, Any]:
    if not MANIFEST_PATH.exists():
        return {}
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def write_manifest(payload: dict[str, Any]) -> None:
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = MANIFEST_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    tmp.replace(MANIFEST_PATH)


def owner_session() -> requests.Session:
    return login_session("XX0000", "1")


def employee_session() -> requests.Session:
    return login_session("XX0000", "9000000126")


def _find_or_create_project(owner: requests.Session, manifest: dict[str, Any]) -> dict[str, Any]:
    project_id = (manifest.get("ids") or {}).get("project_id")
    if project_id:
        rows = req(owner, "GET", "/api/projects", 200, params={"limit": 500}).json().get("projects", [])
        hit = next((p for p in rows if p.get("id") == project_id), None)
        if hit:
            return hit

    rows = req(owner, "GET", "/api/projects", 200, params={"limit": 500, "search": STORY["project_name"]}).json().get("projects", [])
    found = next((p for p in rows if p.get("name") == STORY["project_name"]), None)
    if found:
        return found
    return req(owner, "POST", "/api/projects", (200, 201), json={
        "name": STORY["project_name"],
        "code": STORY["project_code"],
        "description": "PHAUD151 dedicated two-site payroll story",
        "client_name": "PHAUD151",
        "work_order_no": "PHAUD151-WO",
        "work_order_value": 100000,
        "start_date": "2028-01-01",
        "expected_end_date": "2028-12-31",
    }).json()["project"]


def _find_or_create_site(owner: requests.Session, project_id: str, name: str, code: str) -> dict[str, Any]:
    rows = req(owner, "GET", "/api/sites", 200, params={"project_id": project_id, "limit": 500}).json().get("sites", [])
    found = next((s for s in rows if s.get("name") == name), None)
    if found:
        return found
    return req(owner, "POST", "/api/sites", (200, 201), json={
        "project_id": project_id,
        "name": name,
        "code": code,
        "address": f"{name} dedicated payroll site",
        "is_office": False,
    }).json()["site"]


def _find_or_create_bank(owner: requests.Session) -> dict[str, Any]:
    rows = req(owner, "GET", "/api/bank-accounts", 200).json().get("accounts", [])
    found = next((b for b in rows if b.get("bank_name") == STORY["bank_name"] and b.get("account_no") == STORY["bank_account_no"]), None)
    if found:
        return found
    return req(owner, "POST", "/api/bank-accounts", (200, 201), json={
        "bank_name": STORY["bank_name"],
        "account_name": STORY["bank_account_name"],
        "account_no": STORY["bank_account_no"],
        "ifsc_code": STORY["bank_ifsc"],
        "branch": "HQ",
        "opening_balance": EXPECTED["bank_opening"],
        "opening_balance_date": "2028-01-01",
    }).json()["account"]


def _find_or_create_staff_party(owner: requests.Session) -> dict[str, Any]:
    rows = req(owner, "GET", "/api/parties", 200, params={"limit": 500, "search": STORY["staff_party_name"]}).json()["data"]
    assert len(rows) <= 1, "Ambiguous diagnostic parties: use frozen manifest, never first name match"
    found = next((p for p in rows if p.get("party_type") == "staff" and p.get("name") == STORY["staff_party_name"]), None)
    if found:
        return found
    return req(owner, "POST", "/api/parties", (200, 201), json={
        "party_type": "staff",
        "name": STORY["staff_party_name"],
        "code": STORY["staff_party_code"],
        "phone": STORY["staff_phone"],
        "opening_balance": 0,
        "opening_balance_type": "cr",
    }).json()["party"]


def _find_or_create_staff(owner: requests.Session, party_id: str, site_a_id: str, site_b_id: str) -> dict[str, Any]:
    rows = req(owner, "GET", "/api/salary-v2/staff", 200, params={"limit": 500}).json().get("staff", [])
    found = next((s for s in rows if s.get("masters_party_id") == party_id), None)
    allocs = [
        {"site_id": site_a_id, "allocation_pct": 50},
        {"site_id": site_b_id, "allocation_pct": 50},
    ]
    if found:
        current = found.get("site_allocations") or []
        normalized = sorted([(r.get("site_id"), float(r.get("allocation_pct", 0))) for r in current])
        target = sorted([(r["site_id"], float(r["allocation_pct"])) for r in allocs])
        if normalized != target:
            req(owner, "PUT", f"/api/salary-v2/staff/{found['id']}", 200, json={"site_allocations": allocs})
            found = req(owner, "GET", f"/api/salary-v2/staff/{found['id']}", 200).json()["staff"]
        return found

    # base_salary=90.92 -> HRA(10%)=9.09 => gross=100.01 exactly.
    return req(owner, "POST", "/api/salary-v2/staff", (200, 201), json={
        "name": STORY["staff_party_name"],
        "phone": STORY["staff_phone"],
        "designation": STORY["staff_designation"],
        "salary_type": "monthly",
        "base_salary": 90.92,
        "site_allocations": allocs,
        "masters_party_id": party_id,
    }).json()["staff"]


def _ensure_jan_slip(owner: requests.Session, staff_id: str) -> dict[str, Any]:
    req(owner, "POST", "/api/salary-v2/payroll/run", 200, json={"month": "2028-01", "staff_ids": [staff_id]})
    slips = req(owner, "GET", "/api/salary-v2/slips", 200, params={"month": "2028-01", "staff_id": staff_id, "limit": 20}).json().get("slips", [])
    assert slips, "Expected Jan 2028 salary slip after payroll run"
    return slips[0]


def _ensure_salary_payment(owner: requests.Session, slip_id: str, bank_id: str, amount: float, payment_date: str, remarks: str) -> dict[str, Any]:
    existing = req(owner, "GET", "/api/salary-v2/payments", 200, params={"month": "2028-01", "limit": 200}).json().get("payments", [])
    for row in existing:
        if row.get("slip_id") == slip_id and round(float(row.get("amount", 0)), 2) == round(amount, 2) and row.get("payment_date") == payment_date:
            return row
    return req(owner, "POST", "/api/salary-v2/payments", (200, 201), json={
        "slip_id": slip_id,
        "amount": amount,
        "payment_date": payment_date,
        "payment_mode": "bank",
        "bank_account_id": bank_id,
        "remarks": remarks,
    }).json()["payment"]


def ensure_story_setup(manifest: dict[str, Any]) -> dict[str, Any]:
    owner = owner_session()
    if manifest.get("write_setup_initialized"):
        # Frozen financial sources cannot be reprovisioned by a rerun.
        for key in ("staff_id", "jan_slip_id", "bank_id"):
            assert manifest.get("ids", {}).get(key), f"Incomplete frozen manifest: {key}"
        return {**manifest, "owner": owner}
    me = req(owner, "GET", "/api/auth/me", 200).json()
    company_id = me["company"]["id"]

    data = manifest or {
        "story": "PHAUD151-payroll",
        "company_code": "XX0000",
        "write_setup_initialized": False,
        "frozen_expected_before_writes": EXPECTED,
        "ids": {},
        "source_ids": {},
    }
    data.setdefault("frozen_expected_before_writes", EXPECTED)
    data.setdefault("ids", {})
    data.setdefault("source_ids", {})
    data["company_id"] = company_id
    write_manifest(data)

    project = _find_or_create_project(owner, data)
    data["ids"]["project_id"] = project["id"]
    write_manifest(data)

    site_a = _find_or_create_site(owner, project["id"], STORY["site_a_name"], STORY["site_a_code"])
    site_b = _find_or_create_site(owner, project["id"], STORY["site_b_name"], STORY["site_b_code"])
    data["ids"].update({"site_a_id": site_a["id"], "site_b_id": site_b["id"]})
    write_manifest(data)

    bank = _find_or_create_bank(owner)
    data["ids"]["bank_id"] = bank["id"]
    write_manifest(data)

    party = (req(owner, "GET", f"/api/parties/{data['ids']['staff_party_id']}", 200).json()["party"]
             if data["ids"].get("staff_party_id") else _find_or_create_staff_party(owner))
    data["ids"]["staff_party_id"] = party["id"]
    write_manifest(data)

    staff = (req(owner, "GET", f"/api/salary-v2/staff/{data['ids']['staff_id']}", 200).json()["staff"]
             if data["ids"].get("staff_id") else _find_or_create_staff(owner, party["id"], site_a["id"], site_b["id"]))
    data["ids"]["staff_id"] = staff["id"]
    write_manifest(data)

    slip = _ensure_jan_slip(owner, staff["id"])
    data["ids"]["jan_slip_id"] = slip["id"]
    write_manifest(data)

    p40 = _ensure_salary_payment(owner, slip["id"], bank["id"], 40.00, "2028-01-31", EXPECTED["payments"][0]["remarks"])
    data["source_ids"].update({
        "salary_payment_40_id": p40["id"],
        "mirror_payment_40_id": p40.get("source_payment_id"),
    })
    write_manifest(data)

    p6001 = _ensure_salary_payment(owner, slip["id"], bank["id"], 60.01, "2028-02-01", EXPECTED["payments"][1]["remarks"])
    data["source_ids"].update({
        "salary_payment_60_01_id": p6001["id"],
        "mirror_payment_60_01_id": p6001.get("source_payment_id"),
    })

    data["write_setup_initialized"] = True
    write_manifest(data)
    data["owner"] = owner
    return data
