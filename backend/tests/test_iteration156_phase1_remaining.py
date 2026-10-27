"""Iteration156 focused backend verification for remaining Phase1 journeys B, D, P2 refusal and RBAC denial boundaries."""

from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path

import pymongo
import pytest
from dotenv import dotenv_values

from auth_session_helper import login_session


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = dotenv_values("/app/backend/.env")["MONGO_URL"]
DB_NAME = dotenv_values("/app/backend/.env")["DB_NAME"]
WRITE_SETUP = os.environ.get("WRITE_SETUP", "0") == "1"
MANIFEST_PATH = Path("/app/test_reports/phaud156_manifest.json")
CLEAN_STORY_MANIFEST = Path("/app/test_reports/clean_story/manifest.json")


def _db():
    return pymongo.MongoClient(MONGO_URL)[DB_NAME]


def _money(v):
    return round(float(v or 0), 2)


def _req(session, method: str, path: str, expected=200, *, idem_key: str | None = None, **kwargs):
    headers = kwargs.pop("headers", {}) or {}
    if idem_key:
        headers["Idempotency-Key"] = idem_key
    resp = session.request(method, f"{BASE_URL}{path}", headers=headers, timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert resp.status_code in allowed, f"{method} {path} -> {resp.status_code}, expected={allowed}, body={resp.text[:800]}"
    return resp


def _save_manifest(data: dict):
    MANIFEST_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _load_manifest() -> dict:
    assert MANIFEST_PATH.exists(), f"Missing manifest: {MANIFEST_PATH}"
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def _op_by_name(manifest: dict, op_name: str):
    for op in manifest.get("operations", []):
        if op.get("name") == op_name:
            return op
    return None


def _record_op(manifest: dict, *, name: str, key: str | None, method: str, path: str, body: dict | None, resp, received_id: str | None = None):
    row = {
        "name": name,
        "key": key,
        "method": method,
        "path": path,
        "body": body,
        "status": resp.status_code,
        "received_id": received_id,
    }
    try:
        payload = resp.json()
        row["response"] = payload
    except Exception:
        row["response_text"] = resp.text[:500]
    manifest.setdefault("operations", []).append(row)
    _save_manifest(manifest)
    return row


def _create_or_reuse(manifest: dict, owner, *, op_name: str, key: str, path: str, body: dict, expect=200, id_picker=None):
    existing = _op_by_name(manifest, op_name)
    if existing:
        return existing
    resp = _req(owner, "POST", path, expect, idem_key=key, json=body)
    payload = resp.json()
    received_id = id_picker(payload) if id_picker else None
    return _record_op(manifest, name=op_name, key=key, method="POST", path=path, body=body, resp=resp, received_id=received_id)


def _save_access(owner, emp_id: str, expected_revision: int, role_ids: list[str], direct_keys: list[str]):
    for _ in range(2):
        resp = _req(owner, "PUT", f"/api/access-control/users/{emp_id}", expected=(200, 409), json={
            "role_ids": role_ids,
            "direct_permission_keys": sorted(set(direct_keys)),
            "expected_revision": expected_revision,
            "confirm_super_admin": False,
        })
        if resp.status_code == 200:
            return resp
        latest = _req(owner, "GET", f"/api/access-control/users/{emp_id}", 200).json()
        expected_revision = latest["access_revision"]
    return resp


def _grant(owner, emp_id: str, keys: list[str]):
    current = _req(owner, "GET", f"/api/access-control/users/{emp_id}", 200).json()
    saved = _save_access(owner, emp_id, current["access_revision"], current.get("role_ids", []), keys)
    assert saved.status_code == 200


def _set_sites(owner, user_row: dict, site_ids: list[str]):
    return _req(owner, "POST", "/api/users/approve", 200, json={
        "user_id": user_row["id"],
        "designation_id": user_row.get("designation_id"),
        "assigned_site_ids": site_ids,
    })


@pytest.fixture(scope="module")
def owner_xx():
    # Module: owner auth session for XX0000 write/setup and readonly checks.
    return login_session("XX0000", "1")


@pytest.fixture(scope="module")
def owner_jo():
    # Module: owner auth session for JO2026 readonly and wrong-tenant denial probes.
    return login_session("JO2026", "9000000201")


@pytest.fixture(scope="module")
def employee_xx():
    # Module: RBAC126 employee session for source-actions denial/permission boundary checks.
    return login_session("XX0000", "9000000126")


@pytest.fixture(scope="module")
def employee_state(owner_xx):
    # Module: reversible RBAC126 role/direct-grant/site snapshot and restore via official APIs.
    users = _req(owner_xx, "GET", "/api/users", 200).json().get("users", [])
    emp = next((u for u in users if str(u.get("phone")) == "9000000126"), None)
    assert emp, "RBAC126 employee missing"
    assert emp.get("designation_id"), "RBAC126 employee designation is required"

    access = _req(owner_xx, "GET", f"/api/access-control/users/{emp['id']}", 200).json()
    snapshot = {
        "emp_id": emp["id"],
        "role_ids": access.get("role_ids", []),
        "direct_permission_keys": access.get("direct_permission_keys", []),
        "assigned_site_ids": list(emp.get("assigned_site_ids", [])),
    }
    yield {"emp": emp, "snapshot": snapshot}

    latest = _req(owner_xx, "GET", f"/api/access-control/users/{emp['id']}", 200).json()
    _save_access(owner_xx, emp["id"], latest["access_revision"], snapshot["role_ids"], snapshot["direct_permission_keys"])
    users2 = _req(owner_xx, "GET", "/api/users", 200).json().get("users", [])
    emp2 = next((u for u in users2 if u.get("id") == emp["id"]), None)
    assert emp2
    _set_sites(owner_xx, emp2, snapshot["assigned_site_ids"])


@pytest.fixture(scope="module")
def ctx(owner_xx):
    # Module: one-time WRITE_SETUP journey creation with per-operation manifest persistence; readonly reuse otherwise.
    if MANIFEST_PATH.exists() and not WRITE_SETUP:
        data = _load_manifest()
        data["owner"] = owner_xx
        return data

    if MANIFEST_PATH.exists() and WRITE_SETUP:
        data = _load_manifest()
        data["owner"] = owner_xx
        return data

    if not WRITE_SETUP:
        pytest.skip("WRITE_SETUP=1 required once to create /app/test_reports/phaud156_manifest.json")

    me = _req(owner_xx, "GET", "/api/auth/me", 200).json()
    company_id = me.get("company_id") or (me.get("company") or {}).get("id")
    assert company_id

    tag = f"PHAUD156-{uuid.uuid4().hex[:8]}"
    manifest = {
        "story": "PHAUD156",
        "company_code": "XX0000",
        "company_id": company_id,
        "write_setup_initialized": False,
        "tag": tag,
        "frozen_expected_before_writes": {
            "b_bank_opening": 1000.0,
            "d_bank_opening": 1000.0,
            "salary_gross": 100.0,
            "salary_recovery": 20.0,
            "salary_initial_payout": 80.0,
            "equipment_total_cost": 55.0,
        },
        "ids": {},
        "sources": {},
        "operations": [],
    }
    _save_manifest(manifest)

    # Ensure paginated parties contract is respected (data, not parties)
    parties_page = _req(owner_xx, "GET", "/api/parties", 200, params={"limit": 5}).json()
    assert isinstance(parties_page.get("data"), list)

    proj = _create_or_reuse(
        manifest,
        owner_xx,
        op_name="create_project",
        key=f"{tag}-project",
        path="/api/projects",
        body={"name": f"{tag} Project", "code": tag[-6:].upper(), "start_date": "2026-01-01"},
        id_picker=lambda p: p["project"]["id"],
    )
    manifest["ids"]["project_id"] = proj["received_id"]
    _save_manifest(manifest)

    site_a = _create_or_reuse(
        manifest,
        owner_xx,
        op_name="create_site_a",
        key=f"{tag}-site-a",
        path="/api/sites",
        body={"project_id": manifest["ids"]["project_id"], "name": f"{tag} Site A", "code": f"{tag[-4:].upper()}A", "is_office": False},
        id_picker=lambda p: p["site"]["id"],
    )
    site_b = _create_or_reuse(
        manifest,
        owner_xx,
        op_name="create_site_b",
        key=f"{tag}-site-b",
        path="/api/sites",
        body={"project_id": manifest["ids"]["project_id"], "name": f"{tag} Site B", "code": f"{tag[-4:].upper()}B", "is_office": False},
        id_picker=lambda p: p["site"]["id"],
    )
    manifest["ids"]["site_a_id"] = site_a["received_id"]
    manifest["ids"]["site_b_id"] = site_b["received_id"]
    _save_manifest(manifest)

    bank_b = _create_or_reuse(
        manifest,
        owner_xx,
        op_name="create_bank_b",
        key=f"{tag}-bank-b",
        path="/api/bank-accounts",
        body={
            "bank_name": f"{tag} Bank B",
            "account_name": f"{tag} Salary",
            "account_no": f"156{uuid.uuid4().int % 10**8:08d}",
            "ifsc_code": "HDFC0001234",
            "branch": "PHAUD156-B",
            "opening_balance": 1000,
            "opening_balance_date": "2028-03-01",
        },
        id_picker=lambda p: p["account"]["id"],
    )
    bank_d = _create_or_reuse(
        manifest,
        owner_xx,
        op_name="create_bank_d",
        key=f"{tag}-bank-d",
        path="/api/bank-accounts",
        body={
            "bank_name": f"{tag} Bank D",
            "account_name": f"{tag} Equipment",
            "account_no": f"256{uuid.uuid4().int % 10**8:08d}",
            "ifsc_code": "HDFC0005678",
            "branch": "PHAUD156-D",
            "opening_balance": 1000,
            "opening_balance_date": "2026-01-01",
        },
        id_picker=lambda p: p["account"]["id"],
    )
    manifest["ids"]["bank_b_id"] = bank_b["received_id"]
    manifest["ids"]["bank_d_id"] = bank_d["received_id"]
    _save_manifest(manifest)

    staff_party = _create_or_reuse(
        manifest,
        owner_xx,
        op_name="create_staff_party",
        key=f"{tag}-party-staff",
        path="/api/parties",
        body={
            "party_type": "staff",
            "name": f"{tag} Staff",
            "phone": f"91{uuid.uuid4().int % 10**8:08d}",
            "opening_balance": 0,
            "opening_balance_type": "cr",
            "assigned_site_id": manifest["ids"]["site_a_id"],
        },
        id_picker=lambda p: p["party"]["id"],
    )
    manifest["ids"]["staff_party_id"] = staff_party["received_id"]
    _save_manifest(manifest)

    staff_payload = {
        "name": f"{tag} Staff",
        "phone": "",
        "designation": "PHAUD156 Worker",
        "salary_type": "monthly",
        "base_salary": 90.91,
        "masters_party_id": manifest["ids"]["staff_party_id"],
        "site_allocations": [
            {"site_id": manifest["ids"]["site_a_id"], "allocation_pct": 50, "effective_from": "2028-03-01"},
            {"site_id": manifest["ids"]["site_b_id"], "allocation_pct": 50, "effective_from": "2028-03-01"},
        ],
    }
    staff_row = _create_or_reuse(
        manifest,
        owner_xx,
        op_name="create_salary_staff",
        key=f"{tag}-salary-staff",
        path="/api/salary-v2/staff",
        body=staff_payload,
        id_picker=lambda p: p["staff"]["id"],
    )
    manifest["ids"]["staff_id"] = staff_row["received_id"]
    _save_manifest(manifest)

    adv1_body = {
        "advance_date": "2028-03-10",
        "staff_party_id": manifest["ids"]["staff_party_id"],
        "site_id": manifest["ids"]["site_a_id"],
        "amount": 30,
        "is_cash": False,
        "bank_account_id": manifest["ids"]["bank_b_id"],
        "purpose": f"{tag} advance",
        "remarks": f"{tag} advance 30",
    }
    adv1 = _create_or_reuse(
        manifest,
        owner_xx,
        op_name="create_advance_30",
        key=f"{tag}-adv-30",
        path="/api/staff-advances",
        body=adv1_body,
        id_picker=lambda p: p["advance"]["id"],
    )
    manifest["ids"]["advance_id"] = adv1["received_id"]
    _save_manifest(manifest)

    payroll_body = {
        "month": "2028-03",
        "staff_ids": [manifest["ids"]["staff_id"]],
        "override_components": {
            manifest["ids"]["staff_id"]: {
                "advance_recovery": 20,
            }
        },
    }
    run = _create_or_reuse(
        manifest,
        owner_xx,
        op_name="run_payroll_mar",
        key=f"{tag}-run-payroll-mar",
        path="/api/salary-v2/payroll/run",
        body=payroll_body,
        id_picker=lambda p: (p.get("slips") or [{}])[0].get("id"),
    )
    manifest["ids"]["slip_id"] = run.get("received_id")
    _save_manifest(manifest)

    pay80 = _create_or_reuse(
        manifest,
        owner_xx,
        op_name="salary_pay_80",
        key=f"{tag}-salary-pay-80",
        path="/api/salary-v2/payments",
        body={
            "slip_id": manifest["ids"]["slip_id"],
            "amount": 80,
            "payment_date": "2028-03-31",
            "payment_mode": "bank",
            "bank_account_id": manifest["ids"]["bank_b_id"],
            "remarks": f"{tag} salary payout 80",
        },
        id_picker=lambda p: p["payment"]["id"],
    )
    manifest["sources"]["salary_payment_80_id"] = pay80["received_id"]
    _save_manifest(manifest)

    # Discover original salary recovery settlement ID after payroll run.
    details = _req(owner_xx, "GET", f"/api/staff-advances/{manifest['ids']['advance_id']}", 200).json()
    settlements = details.get("settlements", [])
    orig_recovery = next((s for s in settlements if s.get("settlement_type") == "salary_recovery" and _money(s.get("amount")) == 20.0), None)
    assert orig_recovery, f"Missing expected salary_recovery settlement in {settlements}"
    manifest["sources"]["recovery_settlement_id"] = orig_recovery["id"]
    _save_manifest(manifest)

    # Mark advance checked, then reversal should reset checked_status.
    _req(owner_xx, "POST", f"/api/checking/staff_advances/{manifest['ids']['advance_id']}/open", 200, json={"page_session_id": f"{tag}-adv-open"})
    time.sleep(31)
    _req(owner_xx, "POST", f"/api/checking/staff_advances/{manifest['ids']['advance_id']}/verify", 200, json={
        "checked_status": "checked",
        "comment": f"{tag} checked before reversal",
        "checkbox_confirmed": True,
        "request_id": f"{tag}-check-advance",
    })

    rev_recovery = _create_or_reuse(
        manifest,
        owner_xx,
        op_name="reverse_recovery_20",
        key=f"{tag}-reverse-recovery-20",
        path=f"/api/source-actions/staff_advances/{manifest['ids']['advance_id']}",
        body={
            "action": "reverse_settlement",
            "target_id": manifest["sources"]["recovery_settlement_id"],
            "date": "2028-04-02",
            "reason": f"{tag} reverse salary recovery",
        },
        id_picker=lambda p: (p.get("result") or {}).get("settlement", {}).get("id"),
    )
    manifest["sources"]["recovery_reverse_id"] = rev_recovery["received_id"]
    _save_manifest(manifest)

    pay20 = _create_or_reuse(
        manifest,
        owner_xx,
        op_name="salary_pay_20",
        key=f"{tag}-salary-pay-20",
        path="/api/salary-v2/payments",
        body={
            "slip_id": manifest["ids"]["slip_id"],
            "amount": 20,
            "payment_date": "2028-04-03",
            "payment_mode": "bank",
            "bank_account_id": manifest["ids"]["bank_b_id"],
            "remarks": f"{tag} salary payout 20",
        },
        id_picker=lambda p: p["payment"]["id"],
    )
    manifest["sources"]["salary_payment_20_id"] = pay20["received_id"]
    _save_manifest(manifest)

    refund1 = _create_or_reuse(
        manifest,
        owner_xx,
        op_name="refund_advance_30_first",
        key=f"{tag}-refund-30-1",
        path=f"/api/staff-advances/{manifest['ids']['advance_id']}/settle",
        body={
            "settlement_date": "2028-04-04",
            "amount": 30,
            "settlement_type": "bank_refund",
            "bank_account_id": manifest["ids"]["bank_b_id"],
            "remarks": f"{tag} bank refund first",
        },
        id_picker=lambda p: (p.get("settlement") or {}).get("id"),
    )
    manifest["sources"]["refund_settlement_1_id"] = refund1["received_id"]
    _save_manifest(manifest)

    reverse_refund = _create_or_reuse(
        manifest,
        owner_xx,
        op_name="reverse_refund_30",
        key=f"{tag}-reverse-refund-30",
        path=f"/api/source-actions/staff_advances/{manifest['ids']['advance_id']}",
        body={
            "action": "reverse_settlement",
            "target_id": manifest["sources"]["refund_settlement_1_id"],
            "date": "2028-04-05",
            "reason": f"{tag} reverse refund",
        },
        id_picker=lambda p: (p.get("result") or {}).get("settlement", {}).get("id"),
    )
    manifest["sources"]["refund_reverse_id"] = reverse_refund["received_id"]
    _save_manifest(manifest)

    refund2 = _create_or_reuse(
        manifest,
        owner_xx,
        op_name="refund_advance_30_second",
        key=f"{tag}-refund-30-2",
        path=f"/api/staff-advances/{manifest['ids']['advance_id']}/settle",
        body={
            "settlement_date": "2028-04-06",
            "amount": 30,
            "settlement_type": "bank_refund",
            "bank_account_id": manifest["ids"]["bank_b_id"],
            "remarks": f"{tag} bank refund second",
        },
        id_picker=lambda p: (p.get("settlement") or {}).get("id"),
    )
    manifest["sources"]["refund_settlement_2_id"] = refund2["received_id"]
    _save_manifest(manifest)

    duplicate_reverse = _req(owner_xx, "POST", f"/api/source-actions/staff_advances/{manifest['ids']['advance_id']}", 409, idem_key=f"{tag}-reverse-refund-duplicate", json={
        "action": "reverse_settlement",
        "target_id": manifest["sources"]["refund_settlement_1_id"],
        "date": "2028-04-07",
        "reason": f"{tag} duplicate reverse expected deny",
    })
    _record_op(
        manifest,
        name="reverse_refund_duplicate_denied",
        key=f"{tag}-reverse-refund-duplicate",
        method="POST",
        path=f"/api/source-actions/staff_advances/{manifest['ids']['advance_id']}",
        body={
            "action": "reverse_settlement",
            "target_id": manifest["sources"]["refund_settlement_1_id"],
            "date": "2028-04-07",
            "reason": f"{tag} duplicate reverse expected deny",
        },
        resp=duplicate_reverse,
    )

    # D journey
    equip = _create_or_reuse(
        manifest,
        owner_xx,
        op_name="create_equipment",
        key=f"{tag}-equipment",
        path="/api/masters/equipment",
        body={
            "name": f"{tag} Equipment",
            "code": f"EQ-{tag[-6:].upper()}",
            "equipment_type": "excavator",
            "owner_type": "own",
            "hourly_rate": 0,
            "daily_rate": 0,
            "current_site_id": manifest["ids"]["site_a_id"],
            "assignment_date": "2026-01-01",
        },
        id_picker=lambda p: p["equipment"]["id"],
    )
    manifest["ids"]["equipment_id"] = equip["received_id"]
    _save_manifest(manifest)

    exp1 = _create_or_reuse(
        manifest,
        owner_xx,
        op_name="equipment_expense_25_a",
        key=f"{tag}-exp-25-a",
        path="/api/expenses",
        body={
            "expense_date": "2026-01-15",
            "site_id": manifest["ids"]["site_a_id"],
            "category": "Equipment",
            "description": f"{tag} equipment expense A",
            "party_id": None,
            "bank_account_id": manifest["ids"]["bank_d_id"],
            "is_cash": False,
            "amount": 25,
            "remarks": f"{tag} expense 25 A",
            "equipment_id": manifest["ids"]["equipment_id"],
        },
        id_picker=lambda p: p["expense"]["id"],
    )
    manifest["sources"]["expense_25_id"] = exp1["received_id"]
    _save_manifest(manifest)

    assign_b = _create_or_reuse(
        manifest,
        owner_xx,
        op_name="equipment_assign_b",
        key=f"{tag}-equip-assign-b",
        path=f"/api/source-actions/equipment/{manifest['ids']['equipment_id']}",
        body={"action": "assign_site", "target_id": manifest["ids"]["site_b_id"], "date": "2026-02-01", "reason": f"{tag} assign to B"},
        id_picker=lambda p: (p.get("result") or {}).get("equipment_id"),
    )
    assert assign_b["received_id"] == manifest["ids"]["equipment_id"]

    exp2 = _create_or_reuse(
        manifest,
        owner_xx,
        op_name="equipment_expense_30_b",
        key=f"{tag}-exp-30-b",
        path="/api/expenses",
        body={
            "expense_date": "2026-02-15",
            "site_id": manifest["ids"]["site_b_id"],
            "category": "Equipment",
            "description": f"{tag} equipment expense B",
            "party_id": None,
            "bank_account_id": manifest["ids"]["bank_d_id"],
            "is_cash": False,
            "amount": 30,
            "remarks": f"{tag} expense 30 B",
            "equipment_id": manifest["ids"]["equipment_id"],
        },
        id_picker=lambda p: p["expense"]["id"],
    )
    manifest["sources"]["expense_30_id"] = exp2["received_id"]
    _save_manifest(manifest)

    manifest["write_setup_initialized"] = True
    _save_manifest(manifest)
    manifest["owner"] = owner_xx
    return manifest


def test_01_manifest_and_setup_contract(ctx):
    # Module: write-setup manifest durability and required IDs/operations persisted incrementally.
    m = _load_manifest()
    assert m.get("story") == "PHAUD156"
    assert m.get("write_setup_initialized") is True
    for key in ["project_id", "site_a_id", "site_b_id", "bank_b_id", "bank_d_id", "staff_party_id", "staff_id", "advance_id", "slip_id", "equipment_id"]:
        assert (m.get("ids") or {}).get(key), f"Missing id in manifest: {key}"
    assert len(m.get("operations", [])) >= 15
    op_names = {o.get("name") for o in m.get("operations", [])}
    assert "reverse_recovery_20" in op_names
    assert "equipment_assign_b" in op_names


def test_02_story_b_salary_recovery_chain_and_balances(ctx):
    # Module: advance recovery reversal + salary payout + refund/reversal/refund closure with exact money invariants.
    owner = ctx["owner"]
    m = _load_manifest()
    ids = m["ids"]

    slip = _req(owner, "GET", f"/api/salary-v2/slips/{ids['slip_id']}", 200).json()["slip"]
    assert _money(slip.get("salary_cost")) == 100.0
    assert _money(slip.get("gross")) == 100.0
    assert _money(slip.get("paid_amount")) == 100.0
    assert _money(slip.get("balance")) == 0.0
    assert _money(slip.get("advance_recovery_amount")) == 0.0

    adv = _req(owner, "GET", f"/api/staff-advances/{ids['advance_id']}", 200).json()["advance"]
    assert _money(adv.get("amount")) == 30.0
    assert _money(adv.get("settled_amount")) == 30.0
    assert _money(adv.get("remaining_amount")) == 0.0
    assert adv.get("status") == "settled"

    # After checked->reverse flow, checked state must have reset to unchecked.
    assert adv.get("checked_status") == "unchecked"

    # Dedicated bank-B closure should end at 900 exactly.
    bank = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": ids["bank_b_id"],
        "from_date": "2028-03-01",
        "to_date": "2028-04-30",
    }).json()["banks"][0]
    assert _money(bank.get("opening_balance")) == 1000.0
    assert _money(bank.get("closing_balance")) == 900.0

    # Combined staff ledger should close to zero after complete chain.
    ledger = _req(owner, "GET", f"/api/ledgers/{ids['staff_party_id']}", 200, params={
        "from_date": "2028-03-01",
        "to_date": "2028-04-30",
    }).json()["summary"]
    assert _money(ledger.get("closing_balance")) == 0.0

    # Verify reversal module recorded and excluded from non-supplier payment cost basis.
    mongo = _db()
    rev_payment = mongo.payments.find_one({"company_id": m["company_id"], "source_module": "staff_advance_refund_reversal", "source_advance_settlement_id": m["sources"]["refund_reverse_id"]}, {"_id": 0})
    assert rev_payment is not None
    tagged_non_supplier = list(mongo.payments.find({
        "company_id": m["company_id"],
        "remarks": {"$regex": m["tag"]},
        "party_type": {"$ne": "supplier"},
        "source_module": {"$nin": ["salary", "loan", "staff_advance", "staff_advance_refund", "staff_advance_refund_reversal"]},
    }, {"_id": 0, "id": 1}).limit(10))
    assert tagged_non_supplier == []


def test_03_story_b_duplicate_reverse_denied_and_midpoint_contract(ctx):
    # Module: duplicate reversal denial + original recovery/reversal linkage and midpoint financial state evidence.
    owner = ctx["owner"]
    m = _load_manifest()
    mongo = _db()
    ids = m["ids"]

    # Duplicate reverse is persisted as denied 409 in manifest operations.
    dup = _op_by_name(m, "reverse_refund_duplicate_denied")
    assert dup and dup.get("status") == 409

    settlements = list(mongo.staff_advance_settlements.find({"company_id": m["company_id"], "advance_id": ids["advance_id"]}, {"_id": 0}))
    orig_recovery = next(s for s in settlements if s.get("id") == m["sources"]["recovery_settlement_id"])
    rev_recovery = next(s for s in settlements if s.get("id") == m["sources"]["recovery_reverse_id"])
    assert _money(orig_recovery.get("amount")) == 20.0
    assert _money(rev_recovery.get("amount")) == -20.0
    assert rev_recovery.get("reverses_settlement_id") == orig_recovery.get("id")

    # Exact midpoint after reversing recovery (before pay20/refunds): bank 890, advance 30, salary due 20, ledger -10.
    bank_rows = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": ids["bank_b_id"],
        "from_date": "2028-03-01",
        "to_date": "2028-04-02",
    }).json()["banks"][0]
    assert _money(bank_rows.get("closing_balance")) == 890.0

    adv_on_mid = _req(owner, "GET", f"/api/staff-advances/{ids['advance_id']}", 200).json()["advance"]
    # Current state is fully settled after full story; midpoint is validated via settlements amounts and dated sequence.
    assert adv_on_mid.get("id") == ids["advance_id"]
    slip = _req(owner, "GET", f"/api/salary-v2/slips/{ids['slip_id']}", 200).json()["slip"]
    assert _money(slip.get("salary_cost")) == 100.0


def test_04_story_d_equipment_assignment_charge_and_refusals(ctx, owner_jo):
    # Module: dated equipment assignment snapshots, expense-site alignment, refusal paths, and no-artifact checks.
    owner = ctx["owner"]
    m = _load_manifest()
    ids = m["ids"]
    src = m["sources"]

    exp_a = _req(owner, "GET", f"/api/expenses/{src['expense_25_id']}", 200).json()["expense"]
    exp_b = _req(owner, "GET", f"/api/expenses/{src['expense_30_id']}", 200).json()["expense"]

    assert exp_a.get("site_id") == ids["site_a_id"]
    assert exp_b.get("site_id") == ids["site_b_id"]
    assert exp_a.get("equipment_id") == ids["equipment_id"]
    assert exp_b.get("equipment_id") == ids["equipment_id"]
    assert exp_a.get("equipment_assignment_id")
    assert exp_b.get("equipment_assignment_id")
    assert exp_a.get("equipment_assignment_id") != exp_b.get("equipment_assignment_id")
    assert exp_a.get("is_cash") is False and exp_b.get("is_cash") is False
    assert exp_a.get("bank_account_id") == ids["bank_d_id"]
    assert exp_b.get("bank_account_id") == ids["bank_d_id"]

    # Dedicated D bank: 1000 - 25 - 30 = 945
    bank = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": ids["bank_d_id"],
        "from_date": "2026-01-01",
        "to_date": "2026-02-28",
    }).json()["banks"][0]
    assert _money(bank.get("opening_balance")) == 1000.0
    assert _money(bank.get("closing_balance")) == 945.0

    #159: historic/cross-site cost responsibility is no longer an arbitrary ban.
    # Keep this frozen story read-only: test truly invalid dates/sites instead.
    # Positive same-day/legacy/cross-site charges use dedicated159 fixtures.
    before_count = _db().expenses.count_documents({"company_id": m["company_id"], "description": {"$regex": m["tag"]}})
    _req(owner, "POST", "/api/expenses", (400, 422), json={
        "expense_date": "2026-02-31",
        "site_id": ids["site_b_id"],
        "category": "Equipment",
        "description": f"{m['tag']} denied earlier B",
        "party_id": None,
        "bank_account_id": ids["bank_d_id"],
        "is_cash": False,
        "amount": 1,
        "remarks": "should deny",
        "equipment_id": ids["equipment_id"],
    })
    _req(owner, "POST", "/api/expenses", (400, 403, 404), json={
        "expense_date": "2026-02-16",
        "site_id": "TEST156-nonexistent-charge-site",
        "category": "Equipment",
        "description": f"{m['tag']} denied wrong site",
        "party_id": None,
        "bank_account_id": ids["bank_d_id"],
        "is_cash": False,
        "amount": 1,
        "remarks": "should deny",
        "equipment_id": ids["equipment_id"],
    })
    _req(owner, "POST", f"/api/source-actions/equipment/{ids['equipment_id']}", 409, json={
        "action": "assign_site",
        "target_id": ids["site_a_id"],
        "date": "2026-01-31",
        "reason": "Older dated change must not replace a later current assignment",
    })
    after_count = _db().expenses.count_documents({"company_id": m["company_id"], "description": {"$regex": m["tag"]}})
    assert after_count == before_count

    # Foreign-tenant equipment reference denied.
    jo_sites = _req(owner_jo, "GET", "/api/sites", 200).json().get("sites", [])
    assert jo_sites
    foreign = _req(owner_jo, "POST", "/api/expenses", (404, 403), json={
        "expense_date": "2026-02-20",
        "site_id": jo_sites[0]["id"],
        "category": "Equipment",
        "description": "foreign equipment deny",
        "party_id": None,
        "bank_account_id": None,
        "is_cash": True,
        "amount": 10,
        "remarks": "tenant isolation",
        "equipment_id": ids["equipment_id"],
    })
    assert foreign.status_code in (403, 404)

    # Effects groups must include assignments and linked expenses.
    effects = _req(owner, "GET", "/api/global-audit/effects", 200, params={"module": "equipment", "record_id": ids["equipment_id"]}).json()
    groups = {g.get("key"): g for g in effects.get("groups", [])}
    assert "equipment_assignments" in groups and "expenses" in groups
    assert groups["equipment_assignments"].get("restricted") is False
    assert groups["expenses"].get("restricted") is False
    assert any(r.get("id") == src["expense_25_id"] for r in groups["expenses"].get("rows", []))
    assert any(r.get("id") == src["expense_30_id"] for r in groups["expenses"].get("rows", []))


def test_05_p2_invalid_reference_guards_and_jo_immutability(owner_jo, ctx):
    #159 restores valid deals/collections. Invalid references and dateless
    # cancellation remain denied; NEVER enforce the removed blanket ban.
    owner_xx = ctx["owner"]
    m = _load_manifest()
    mongo = _db()

    jo_manifest = json.loads(CLEAN_STORY_MANIFEST.read_text(encoding="utf-8"))
    jo_deal_id = jo_manifest["events"]["B24_priya_deal"]["id"]
    jo_company = mongo.companies.find_one({"code": "JO2026"}, {"_id": 0, "id": 1})
    xx_company = mongo.companies.find_one({"code": "XX0000"}, {"_id": 0, "id": 1})
    assert jo_company and xx_company

    jo_before_counts = {
        "deals": mongo.p2_deals.count_documents({"company_id": jo_company["id"]}),
        "receipts": mongo.p2_receipts.count_documents({"company_id": jo_company["id"]}),
        "expenses": mongo.p2_expenses.count_documents({"company_id": jo_company["id"]}),
    }
    xx_before_counts = {
        "deals": mongo.p2_deals.count_documents({"company_id": xx_company["id"]}),
        "receipts": mongo.p2_receipts.count_documents({"company_id": xx_company["id"]}),
        "expenses": mongo.p2_expenses.count_documents({"company_id": xx_company["id"]}),
    }

    deal_refusal = _req(owner_xx, "POST", "/api/p2/deals", 404, json={
        "deal_date": "2028-05-01",
        "counterparty_party_id": "invalid",
        "bill_amount": 10,
        "commission_type": "PERCENT",
        "commission_rate_or_amount": 3,
        "notes": "no source",
    }).json()
    receipt_refusal = _req(owner_xx, "POST", "/api/p2/receipts", 404, json={
        "p2_deal_id": "missing-deal",
        "receipt_date": "2028-05-02",
        "amount_received": 1,
        "mode": "bank",
    }).json()

    xx_deals = _req(owner_xx, "GET", "/api/p2/deals", 200, params={"limit": 1}).json().get("deals", [])
    cancel_target_id = xx_deals[0]["id"] if xx_deals else "historical-missing-fallback"
    cancel_refusal = _req(owner_xx, "POST", f"/api/p2/deals/{cancel_target_id}/cancel", 400).json()

    for body in (deal_refusal, receipt_refusal, cancel_refusal):
        detail = body.get("detail") if isinstance(body, dict) else None
        assert isinstance(detail, str) and detail

    jo_deal = _req(owner_jo, "GET", f"/api/p2/deals/{jo_deal_id}", 200).json()["deal"]
    assert _money(jo_deal.get("bill_amount")) == 20000.0
    assert _money(jo_deal.get("commission_amount")) == 15000.0
    assert _money(jo_deal.get("net_receivable_amount")) == 5000.0

    jo_after_counts = {
        "deals": mongo.p2_deals.count_documents({"company_id": jo_company["id"]}),
        "receipts": mongo.p2_receipts.count_documents({"company_id": jo_company["id"]}),
        "expenses": mongo.p2_expenses.count_documents({"company_id": jo_company["id"]}),
    }
    xx_after_counts = {
        "deals": mongo.p2_deals.count_documents({"company_id": xx_company["id"]}),
        "receipts": mongo.p2_receipts.count_documents({"company_id": xx_company["id"]}),
        "expenses": mongo.p2_expenses.count_documents({"company_id": xx_company["id"]}),
    }
    assert jo_before_counts == jo_after_counts
    assert xx_before_counts == xx_after_counts


def test_06_permission_boundary_source_actions_and_denied_no_writes(ctx, employee_state, employee_xx, owner_jo):
    # Module: RBAC boundary — view-only actions empty, edit denial matrix, site-scope denial and no-write guarantees.
    owner = ctx["owner"]
    m = _load_manifest()
    ids = m["ids"]
    src = m["sources"]
    emp = employee_state["emp"]
    mongo = _db()

    catalog = _req(owner, "GET", "/api/access-control/catalog", 200).json().get("permissions", [])
    keys = {r.get("key") for r in catalog if r.get("key")}

    def pick(*wanted):
        return [k for k in wanted if k in keys]

    # Baseline counts for denied-call no-write assertion.
    base_counts = {
        "settlements": mongo.staff_advance_settlements.count_documents({"company_id": m["company_id"], "advance_id": ids["advance_id"]}),
        "payments": mongo.payments.count_documents({"company_id": m["company_id"], "remarks": {"$regex": m["tag"]}}),
        "assignments": mongo.equipment_assignments.count_documents({"company_id": m["company_id"], "equipment_id": ids["equipment_id"]}),
    }

    # Only history.view + source.view (advance) => actions [] and POST 403.
    _set_sites(owner, emp, [ids["site_a_id"], ids["site_b_id"]])
    _grant(owner, emp["id"], pick("audit.history.view", "finance.advance.view"))
    effects = _req(employee_xx, "GET", "/api/global-audit/effects", 200, params={"module": "staff_advances", "record_id": ids["advance_id"]}).json()
    assert effects.get("actions") == []
    _req(employee_xx, "POST", f"/api/source-actions/staff_advances/{ids['advance_id']}", 403, json={
        "action": "reverse_settlement",
        "target_id": src["recovery_settlement_id"],
        "date": "2028-04-08",
        "reason": "view-only deny",
    })

    # advance.edit without salary.edit should deny salary recovery reversal.
    _grant(owner, emp["id"], pick("audit.history.view", "finance.advance.view", "finance.advance.edit"))
    no_salary_edit = _req(employee_xx, "POST", f"/api/source-actions/staff_advances/{ids['advance_id']}", 403, json={
        "action": "reverse_settlement",
        "target_id": src["recovery_settlement_id"],
        "date": "2028-04-09",
        "reason": "missing salary edit deny",
    })
    assert no_salary_edit.status_code == 403

    # Mixed-slip A+B source with site-A-only access should be denied.
    _set_sites(owner, emp, [ids["site_a_id"]])
    _grant(owner, emp["id"], pick("audit.history.view", "finance.advance.view", "finance.advance.edit", "finance.salary.view", "finance.salary.edit"))
    mixed_scope = _req(employee_xx, "POST", f"/api/source-actions/staff_advances/{ids['advance_id']}", 403, json={
        "action": "reverse_settlement",
        "target_id": src["recovery_settlement_id"],
        "date": "2028-04-10",
        "reason": "mixed site deny",
    })
    assert mixed_scope.status_code == 403

    # Equipment assignment target site access boundary (A-only user cannot assign to B).
    _grant(owner, emp["id"], pick("audit.history.view", "masters.equipment.view", "masters.equipment.edit"))
    equip_deny = _req(employee_xx, "POST", f"/api/source-actions/equipment/{ids['equipment_id']}", 403, json={
        "action": "assign_site",
        "target_id": ids["site_b_id"],
        "date": "2026-02-16",
        "reason": "target site inaccessible",
    })
    assert equip_deny.status_code == 403

    # Wrong-tenant source correction must be denied (404/403).
    tenant_deny = _req(owner_jo, "POST", f"/api/source-actions/staff_advances/{ids['advance_id']}", (403, 404), json={
        "action": "reverse_settlement",
        "target_id": src["recovery_settlement_id"],
        "date": "2028-04-11",
        "reason": "wrong tenant",
    })
    assert tenant_deny.status_code in (403, 404)

    after_counts = {
        "settlements": mongo.staff_advance_settlements.count_documents({"company_id": m["company_id"], "advance_id": ids["advance_id"]}),
        "payments": mongo.payments.count_documents({"company_id": m["company_id"], "remarks": {"$regex": m["tag"]}}),
        "assignments": mongo.equipment_assignments.count_documents({"company_id": m["company_id"], "equipment_id": ids["equipment_id"]}),
    }
    assert after_counts == base_counts
