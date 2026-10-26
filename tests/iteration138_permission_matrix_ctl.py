from __future__ import annotations

import json
import sys
from pathlib import Path

import requests
from dotenv import dotenv_values


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
M124 = Path("/app/test_reports/phaud124_manifest.json")
OUT = Path("/app/test_reports/phaud138_permissions_manifest.json")

OWNER_CODE = "XX0000"
OWNER_PHONE = "1"
EMP_PHONE = "9000000126"
LOAN_NAME = "PHAUD138 Permission Loan Limit"
CLOSE_REASON = "Permission verification complete; unused limit closed"


def _req(sess: requests.Session, method: str, path: str, expected=200, **kwargs):
    res = sess.request(method, f"{BASE_URL}{path}", timeout=90, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    if res.status_code not in allowed:
        raise AssertionError(f"{method} {path} -> {res.status_code}, expected={allowed}, body={res.text[:900]}")
    return res


def _login(company_code: str, phone: str) -> requests.Session:
    s = requests.Session()
    r = _req(s, "POST", "/api/auth/login", 200, json={"company_code": company_code, "phone": phone})
    token = r.json().get("token")
    assert token, "Login token missing"
    s.headers.update({"Authorization": f"Bearer {token}"})
    return s


def _read_json(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict):
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _find_employee(owner: requests.Session) -> dict:
    rows = _req(owner, "GET", "/api/users", 200).json().get("users", [])
    row = next((u for u in rows if u.get("phone") == EMP_PHONE), None)
    assert row and row.get("id"), "RBAC126 employee not found"
    assert row.get("designation_id"), "RBAC126 designation_id missing"
    return row


def _load_emp_access(owner: requests.Session, emp_id: str) -> dict:
    return _req(owner, "GET", f"/api/access-control/users/{emp_id}", 200).json()


def _save_access(owner: requests.Session, emp_id: str, expected_revision: int, role_ids: list[str], direct_keys: list[str]):
    for _ in range(3):
        res = _req(
            owner,
            "PUT",
            f"/api/access-control/users/{emp_id}",
            expected=(200, 409),
            json={
                "role_ids": role_ids,
                "direct_permission_keys": sorted(set(direct_keys)),
                "expected_revision": expected_revision,
                "confirm_super_admin": False,
            },
        )
        if res.status_code == 200:
            return
        expected_revision = _load_emp_access(owner, emp_id)["access_revision"]
    raise AssertionError("Failed to save access after retries")


def _set_sites(owner: requests.Session, user_row: dict, site_ids: list[str]):
    _req(
        owner,
        "POST",
        "/api/users/approve",
        200,
        json={
            "user_id": user_row["id"],
            "designation_id": user_row.get("designation_id"),
            "assigned_site_ids": site_ids,
        },
    )


def _find_loan(owner: requests.Session, status: str) -> dict | None:
    rows = _req(owner, "GET", "/api/loans-v2", 200, params={"status": status, "search": LOAN_NAME, "limit": 100}).json().get("loans", [])
    for row in rows:
        if row.get("loan_name") == LOAN_NAME:
            return row
    return None


def _bank_snapshot(owner: requests.Session, bank_id: str) -> dict:
    data = _req(
        owner,
        "GET",
        "/api/source-reports/bank-book",
        200,
        params={"bank_account_id": bank_id, "from_date": "2029-04-01", "to_date": "2029-04-30"},
    ).json()
    row = (data.get("banks") or [None])[0]
    assert row and row.get("bank_id") == bank_id
    return {
        "opening_balance": round(float(row.get("opening_balance", 0)), 2),
        "closing_balance": round(float(row.get("closing_balance", 0)), 2),
    }


def _loan_zero_cash_assertions(owner: requests.Session, loan_id: str):
    detail = _req(owner, "GET", f"/api/loans-v2/{loan_id}", 200, params={"as_of": "2029-04-01"}).json()
    assert detail.get("interest_contract_version") == 2
    assert detail.get("principal_basis") == "drawdowns"
    assert round(float(detail.get("principal_amount", 0)), 2) == 100.00
    assert round(float(detail.get("interest_rate", 0)), 4) == 0.0

    position = _req(owner, "GET", f"/api/loans-v2/{loan_id}/position", 200, params={"as_of": "2029-04-01"}).json()["stats"]
    assert round(float(position.get("principal_outstanding", 0)), 2) == 0.0
    assert round(float(position.get("interest_accrued_total", 0)), 2) == 0.0
    assert round(float(position.get("interest_paid_total", 0)), 2) == 0.0
    assert round(float(position.get("prepaid_interest", 0)), 2) == 0.0

    disb = _req(owner, "GET", f"/api/loans-v2/{loan_id}/disbursements", 200).json().get("disbursements", [])
    pays = _req(owner, "GET", f"/api/loans-v2/{loan_id}/payments", 200).json().get("payments", [])
    rates = _req(owner, "GET", f"/api/loans-v2/{loan_id}/history", 200, params={"kind": "rates", "limit": 50}).json().get("entries", [])
    overrides = _req(owner, "GET", f"/api/loans-v2/{loan_id}/history", 200, params={"kind": "overrides", "limit": 50}).json().get("entries", [])

    assert disb == []
    assert pays == []
    assert rates == []
    assert overrides == []


def prepare():
    assert M124.exists(), f"Missing manifest: {M124}"
    m124 = _read_json(M124)
    bank_id = m124["ids"]["bank_id"]
    site_id = m124["ids"]["site_id"]

    owner = _login(OWNER_CODE, OWNER_PHONE)
    out = _read_json(OUT)
    if out.get("closed"):
        # Closed-fixture reruns are verify-only. Never overwrite the original
        # bank baseline or mint another loan just to repeat a UI matrix.
        loan_id = out["ids"]["loan_id"]
        loan = _req(owner, "GET", f"/api/loans-v2/{loan_id}", 200, params={"as_of": "2029-04-01"}).json()
        assert loan.get("status") == "closed"
        _loan_zero_cash_assertions(owner, loan_id)
        assert _bank_snapshot(owner, out["ids"]["bank_id"]) == out["bank_before"] == out["bank_after"]
        print("Existing closed fixture verified; manifest and source unchanged")
        return
    out.setdefault("campaign", "PHAUD138 permission loan matrix")
    out.setdefault("company_code", OWNER_CODE)
    out.setdefault("loan_name", LOAN_NAME)
    out.setdefault("ids", {})
    out["ids"]["bank_id"] = bank_id
    out["ids"]["site_id"] = site_id

    emp = _find_employee(owner)
    access = _load_emp_access(owner, emp["id"])
    out["employee"] = {
        "phone": EMP_PHONE,
        "id": emp["id"],
        "designation_id": emp.get("designation_id"),
    }
    if "employee_snapshot" not in out:
        out["employee_snapshot"] = {
            "role_ids": access.get("role_ids", []),
            "direct_permission_keys": access.get("direct_permission_keys", []),
            "assigned_site_ids": list(emp.get("assigned_site_ids", [])),
        }

    out["bank_before"] = _bank_snapshot(owner, bank_id)

    active = _find_loan(owner, "active")
    closed = _find_loan(owner, "closed")
    loan = active or closed
    created = False
    if not loan:
        payload = {
            "loan_name": LOAN_NAME,
            "lender_type": "BANK",
            "lender_bank_id": bank_id,
            "site_id": site_id,
            "start_date": "2029-04-01",
            "principal_basis": "drawdowns",
            "principal_amount": 100,
            "interest_rate": 0,
            "interest_frequency": "MONTHLY",
            "day_count_convention": "ACTUAL/365",
            "tenure_months": 12,
        }
        c = _req(owner, "POST", "/api/loans-v2", expected=(200, 201), json=payload).json()
        loan = c.get("loan") or {}
        created = True

    assert loan and loan.get("id"), "Loan fixture missing after prepare"
    out["ids"]["loan_id"] = loan["id"]
    out["loan_status_after_prepare"] = loan.get("status")
    out["created_in_this_run"] = created

    if loan.get("status") == "active":
        _loan_zero_cash_assertions(owner, loan["id"])

    _write_json(OUT, out)
    print(f"Prepared manifest: {OUT}")
    print(json.dumps({"loan_id": loan["id"], "status": loan.get("status"), "created": created}, indent=2))


def set_grants(mode: str):
    out = _read_json(OUT)
    owner = _login(OWNER_CODE, OWNER_PHONE)
    emp = _find_employee(owner)
    emp_id = emp["id"]
    access = _load_emp_access(owner, emp_id)

    loan_site = out.get("ids", {}).get("site_id")
    assert loan_site, "Loan site_id missing in manifest; run prepare first"
    _set_sites(owner, emp, [loan_site])

    base = ["finance.loan.view", "masters.site.view", "masters.bank.view"]
    if mode == "create":
        keys = base + ["finance.loan.create"]
    elif mode == "edit":
        keys = base + ["finance.loan.edit"]
    else:
        raise AssertionError("mode must be create or edit")

    _save_access(owner, emp_id, access["access_revision"], access.get("role_ids", []), keys)
    out[f"grants_{mode}"] = sorted(keys)
    _write_json(OUT, out)
    print(f"Applied {mode} grants for RBAC126 employee")


def close_fixture():
    out = _read_json(OUT)
    loan_id = out.get("ids", {}).get("loan_id")
    assert loan_id, "Loan fixture id missing; run prepare first"

    owner = _login(OWNER_CODE, OWNER_PHONE)
    loan = _req(owner, "GET", f"/api/loans-v2/{loan_id}", 200, params={"as_of": "2029-04-01"}).json()
    if loan.get("status") == "active":
        _req(owner, "POST", f"/api/loans-v2/{loan_id}/close", 200, json={"date": "2029-04-01", "reason": CLOSE_REASON})

    final = _req(owner, "GET", f"/api/loans-v2/{loan_id}", 200, params={"as_of": "2029-04-01"}).json()
    assert final.get("status") == "closed"
    assert final.get("closed_date") == "2029-04-01"
    _loan_zero_cash_assertions(owner, loan_id)

    bank_after = _bank_snapshot(owner, out["ids"]["bank_id"])
    before = out.get("bank_before") or {}
    assert bank_after == before, f"Bank changed: before={before}, after={bank_after}"

    out["closed"] = {
        "date": "2029-04-01",
        "reason": CLOSE_REASON,
        "status": final.get("status"),
    }
    out["bank_after"] = bank_after
    _write_json(OUT, out)
    print("Closed fixture and verified zero-cash invariants")


def restore():
    out = _read_json(OUT)
    owner = _login(OWNER_CODE, OWNER_PHONE)
    emp = _find_employee(owner)
    emp_id = emp["id"]
    access = _load_emp_access(owner, emp_id)
    snap = out.get("employee_snapshot")
    assert snap, "employee_snapshot missing in manifest"

    _save_access(owner, emp_id, access["access_revision"], snap.get("role_ids", []), snap.get("direct_permission_keys", []))
    _set_sites(owner, emp, snap.get("assigned_site_ids", []))
    print("Restored employee grants and sites from snapshot")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "prepare":
        prepare()
    elif cmd == "set-create":
        set_grants("create")
    elif cmd == "set-edit":
        set_grants("edit")
    elif cmd == "close":
        close_fixture()
    elif cmd == "restore":
        restore()
    else:
        raise SystemExit("Usage: python /app/tests/iteration138_permission_matrix_ctl.py [prepare|set-create|set-edit|close|restore]")
