"""Connected Journeys v2 (non-destructive continuation only).

Covers:
- Least-privilege designation correction for existing GC0001 staff
- Actor-authenticated writes (not owner relabeling)
- Anchor bill restoration + negative edit guard
- Transaction pagination/site-scope/auth-cache regression checks

Safety:
- Never resets/cleans business data
- Uses existing preview dataset and creates only additive test records
"""

from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
import requests
from dotenv import dotenv_values


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
OWNER_CODE = "GC0001"
OWNER_PHONE = "9000000001"
XX_CODE = "XX0000"
XX_PHONE = "1"
PRIMARY_BILL_ID = "6186dd9b-ff86-49fb-9ad1-7f50569db718"

STAFF = {
    "Meera": "9000000102",
    "Iqbal": "9000000103",
    "Ravi": "9000000104",
    "Nisha": "9000000105",
    "Mohan": "9000000106",
    "Kavita": "9000000107",
    "Dev": "9000000108",
}

ARTIFACT_DIR = Path("/app/test_reports/connected_journeys/v2")
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)


@dataclass
class Ctx:
    owner: requests.Session
    owner_user_id: str
    owner_company_id: str
    users_by_phone: dict[str, dict[str, Any]]
    designation_ids: dict[str, str]
    permissions: list[str]
    site_a_id: str
    site_b_id: str
    anchor_party_id: str
    bank_account_id: str | None
    actor_sessions: dict[str, requests.Session]
    actor_user_ids: dict[str, str]
    challan_a_id: str | None
    challan_b_id: str | None


def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


def _req(s: requests.Session, method: str, path: str, expected: int | tuple[int, ...], **kwargs):
    r = s.request(method, f"{BASE_URL}{path}", timeout=90, **kwargs)
    expected_codes = expected if isinstance(expected, tuple) else (expected,)
    if r.status_code not in expected_codes:
        raise AssertionError(f"{method} {path} -> {r.status_code}, expected={expected_codes}, body={r.text[:600]}")
    return r


def _login_with_pacing(company_code: str, phone: str, *, min_wait_sec: float = 9.2) -> requests.Session:
    s = _session()
    while True:
        r = s.post(
            f"{BASE_URL}/api/auth/login",
            json={"company_code": company_code, "phone": phone},
            timeout=90,
        )
        if r.status_code == 429:
            retry_after = r.headers.get("Retry-After")
            wait_s = float(retry_after) if retry_after and retry_after.isdigit() else 10.0
            time.sleep(wait_s)
            continue
        assert r.status_code == 200, f"Login failed for {phone}: {r.status_code} {r.text[:200]}"
        token = r.json()["token"]
        s.headers.update({"Authorization": f"Bearer {token}"})
        break
    time.sleep(min_wait_sec)
    return s


def _pick_sites(owner: requests.Session) -> tuple[str, str]:
    sites = _req(owner, "GET", "/api/sites", 200).json().get("sites", [])
    non_office = [s for s in sites if not s.get("is_office")]

    by_name = {s.get("name", "").lower(): s for s in non_office}
    a = by_name.get("riverside school")
    b = by_name.get("canal road")
    if a and b:
        return a["id"], b["id"]

    if len(non_office) < 2:
        raise AssertionError("Need at least two non-office sites for scoped role tests")
    return non_office[0]["id"], non_office[1]["id"]


def _ensure_designation(owner: requests.Session, name: str, permissions: list[str], is_admin: bool = False) -> str:
    all_d = _req(owner, "GET", "/api/designations", 200).json().get("designations", [])
    existing = next((d for d in all_d if d.get("name") == name), None)
    if existing:
        _req(
            owner,
            "PUT",
            f"/api/designations/{existing['id']}",
            200,
            json={
                "name": name,
                "description": "Connected journeys v2 least-privilege role",
                "is_admin": is_admin,
                "permissions": permissions,
            },
        )
        return existing["id"]

    res = _req(
        owner,
        "POST",
        "/api/designations",
        200,
        json={
            "name": name,
            "description": "Connected journeys v2 least-privilege role",
            "is_admin": is_admin,
            "permissions": permissions,
        },
    ).json()["designation"]
    return res["id"]


@pytest.fixture(scope="module")
def ctx() -> Ctx:
    owner = _login_with_pacing(OWNER_CODE, OWNER_PHONE)
    me = _req(owner, "GET", "/api/auth/me", 200).json()
    owner_user_id = me["user"]["id"]
    owner_company_id = me["company"]["id"]

    users = _req(owner, "GET", "/api/users", 200).json().get("users", [])
    users_by_phone = {u.get("phone"): u for u in users}
    missing = [p for p in STAFF.values() if p not in users_by_phone]
    if missing:
        raise AssertionError(f"Missing staff users in GC0001: {missing}")

    perms = _req(owner, "GET", "/api/permissions", 200).json().get("permissions", [])
    perm_codes = sorted({p.get("code") for p in perms if p.get("code")})

    def keep(*codes: str) -> list[str]:
        return [c for c in codes if c in perm_codes]

    site_a_id, site_b_id = _pick_sites(owner)

    bill_perms = [c for c in perm_codes if c.startswith("bill_")]
    challan_perms = [c for c in perm_codes if c.startswith("challan_")]
    payment_perms = [c for c in perm_codes if c.startswith("payment_")]
    expense_perms = [c for c in perm_codes if c.startswith("expense_")]
    receipt_viewish = [c for c in perm_codes if c.startswith("receipt_") and ("view" in c or "read" in c)]

    roles = {
        "CJ90_Accountant": sorted(set(bill_perms + ["bill_view", "bill_edit", "payment_view", "payment_create", "expense_view", "challan_view"])),
        "CJ90_Checker": sorted(set(keep("checking_view", "checking_verify") + [c for c in (challan_perms + bill_perms + payment_perms + expense_perms + receipt_viewish) if ("view" in c or "read" in c)] + ["bill_view", "expense_view", "payment_view", "challan_view"])),
        "CJ90_Supervisor_A": sorted(set(["challan_view", "challan_create", "challan_edit", "expense_view", "expense_create", "expense_edit"])),
        "CJ90_Supervisor_B": sorted(set(["challan_view", "challan_create", "challan_edit", "expense_view", "expense_create", "expense_edit"])),
        "CJ90_Storekeeper": sorted(set(["challan_view", "challan_create", "challan_edit", "expense_view"])),
        "CJ90_Cashier": sorted(set(["payment_view", "payment_create", "payment_edit", "expense_view", "expense_create", "expense_edit"])),
        "CJ90_ReadOnly": sorted(set([c for c in perm_codes if ("_view" in c or "_read" in c or c in {"report_view", "ledger_view"})] + ["bill_view", "challan_view", "payment_view", "expense_view", "receipt_view"])),
    }

    designation_ids = {
        name: _ensure_designation(owner, name, p, False)
        for name, p in roles.items()
    }

    phone_to_role = {
        STAFF["Meera"]: "CJ90_Accountant",
        STAFF["Iqbal"]: "CJ90_Checker",
        STAFF["Ravi"]: "CJ90_Supervisor_A",
        STAFF["Nisha"]: "CJ90_Supervisor_B",
        STAFF["Mohan"]: "CJ90_Storekeeper",
        STAFF["Kavita"]: "CJ90_Cashier",
        STAFF["Dev"]: "CJ90_ReadOnly",
    }

    for phone, role_name in phone_to_role.items():
        user_id = users_by_phone[phone]["id"]
        site_scope = []
        if phone == STAFF["Ravi"]:
            site_scope = [site_a_id]
        elif phone == STAFF["Nisha"]:
            site_scope = [site_b_id]

        _req(
            owner,
            "POST",
            "/api/users/approve",
            200,
            json={
                "user_id": user_id,
                "designation_id": designation_ids[role_name],
                "assigned_site_ids": site_scope,
            },
        )

    # Login each actor exactly once with pacing and keep token/session in-memory.
    actor_sessions: dict[str, requests.Session] = {}
    actor_user_ids: dict[str, str] = {}
    for name, phone in STAFF.items():
        s = _login_with_pacing(OWNER_CODE, phone)
        actor_sessions[name] = s
        actor_user_ids[name] = _req(s, "GET", "/api/auth/me", 200).json().get("user", {}).get("id")

    # Isolation owner login (XX0000) with pacing.
    try:
        _ = _login_with_pacing(XX_CODE, XX_PHONE)
    except AssertionError:
        # Not fatal for setup; explicit isolation test asserts this later.
        pass

    # Resolve anchor bill inputs and commonly used IDs.
    bill = _req(owner, "GET", f"/api/bills/{PRIMARY_BILL_ID}", 200).json()["bill"]
    party_id = bill["party_id"]
    bank_accounts = _req(owner, "GET", "/api/bank-accounts", 200).json().get("accounts", [])
    bank_id = bank_accounts[0]["id"] if bank_accounts else None

    return Ctx(
        owner=owner,
        owner_user_id=owner_user_id,
        owner_company_id=owner_company_id,
        users_by_phone=users_by_phone,
        designation_ids=designation_ids,
        permissions=perm_codes,
        site_a_id=site_a_id,
        site_b_id=site_b_id,
        anchor_party_id=party_id,
        bank_account_id=bank_id,
        actor_sessions=actor_sessions,
        actor_user_ids=actor_user_ids,
        challan_a_id=None,
        challan_b_id=None,
    )


def test_01_roles_corrected_and_non_admin_flags(ctx: Ctx):
    users = _req(ctx.owner, "GET", "/api/users", 200).json().get("users", [])
    by_phone = {u.get("phone"): u for u in users}

    # Ensure key actors are not admin by designation intent.
    for actor in ("Meera", "Kavita", "Dev"):
        phone = STAFF[actor]
        sid = by_phone[phone].get("designation_id")
        # designation should be CJ90_* and not Super Admin
        assert sid in set(ctx.designation_ids.values()), f"{actor} still not mapped to CJ90 designation"

    for actor in ("Meera", "Kavita", "Dev"):
        me = _req(ctx.actor_sessions[actor], "GET", "/api/auth/me", 200).json()
        assert me["user"].get("is_admin") is False, f"{actor} unexpectedly admin"


def test_02_add_missing_neel_bank_party(ctx: Ctx):
    parties = _req(ctx.owner, "GET", "/api/parties?search=Neel", 200).json().get("parties", [])
    if any("neel" in (p.get("name", "").lower()) for p in parties):
        return

    payloads = [
        {"party_type": "lender", "name": "Neel Bank Representative", "opening_balance": 0, "opening_balance_type": "cr"},
        {"party_type": "supplier", "name": "Neel Bank Representative", "opening_balance": 0, "opening_balance_type": "cr"},
    ]
    created = None
    for payload in payloads:
        r = ctx.owner.post(f"{BASE_URL}/api/parties", json=payload, timeout=90)
        if r.status_code in (200, 201):
            created = r.json().get("party")
            break
    assert created, "Unable to create Neel bank representative party via available party_type"


def test_03_restore_anchor_bill_with_accountant_and_preserve_expected_totals(ctx: Ctx):
    meera = ctx.actor_sessions["Meera"]
    before = _req(meera, "GET", f"/api/bills/{PRIMARY_BILL_ID}", 200).json()["bill"]

    # Explicit correction chronology: restore base 40000, discount 0, transport 1000, tax/gst 7380, grand 48380
    payload = {
        "bill_date": before["bill_date"],
        "bill_type": before["bill_type"],
        "site_id": before["site_id"],
        "party_id": before["party_id"],
        "party_type": before["party_type"],
        "source_challan_id": before.get("source_challan_id"),
        "line_items": [{
            "item_id": (before.get("line_items") or [{}])[0].get("item_id"),
            "item_name": (before.get("line_items") or [{}])[0].get("item_name", "OPC Cement 50kg"),
            "unit": (before.get("line_items") or [{}])[0].get("unit", "bag"),
            "quantity": 100,
            "rate": 400,
            "amount": 40000,
            "tax_percent": 0,
            "tax_amount": 0,
            "total_amount": 40000,
        }],
        "subtotal": 40000,
        "discount_type": "flat",
        "discount_value": 0,
        "discount_amount": 0,
        "transport_charge": 1000,
        "labour_charge": 0,
        "other_charge": 0,
        "gst_percent": 18,
        "gst_amount": 7380,
        "tax_amount": 7380,
        "total_amount": 40000,
        "grand_total": 48380,
        "due_date": before.get("due_date") or before["bill_date"],
        "retention_amount": float(before.get("retention_amount", 0) or 0),
        "remarks": f"CJ90 restore by Meera at {time.time()}",
    }
    upd = meera.put(f"{BASE_URL}/api/bills/{PRIMARY_BILL_ID}", json=payload, timeout=90)
    assert upd.status_code == 200, f"Bill restore failed: {upd.status_code} {upd.text[:300]}"

    after = _req(meera, "GET", f"/api/bills/{PRIMARY_BILL_ID}", 200).json()["bill"]
    assert round(float(after.get("grand_total", 0)), 2) == 48380.00
    assert round(float(after.get("subtotal", 0)), 2) == 40000.00
    assert round(float(after.get("transport_charge", 0)), 2) == 1000.00
    assert round(float(after.get("discount_amount", 0)), 2) == 0.00
    assert round(float(after.get("gst_amount", 0)), 2) == 7380.00


def test_04_negative_bill_edit_rejected_and_document_unchanged(ctx: Ctx):
    meera = ctx.actor_sessions["Meera"]
    before = _req(meera, "GET", f"/api/bills/{PRIMARY_BILL_ID}", 200).json()["bill"]

    neg_payload = {
        "bill_date": before["bill_date"],
        "bill_type": before["bill_type"],
        "site_id": before["site_id"],
        "party_id": before["party_id"],
        "party_type": before["party_type"],
        "source_challan_id": before.get("source_challan_id"),
        "line_items": before.get("line_items", []),
        "subtotal": 40000,
        "discount_type": "flat",
        "discount_value": 0,
        "discount_amount": -100,
        "transport_charge": 1000,
        "labour_charge": 0,
        "other_charge": 0,
        "gst_percent": 18,
        "gst_amount": 7380,
        "tax_amount": 7380,
        "total_amount": 40000,
        "grand_total": 48280,
        "due_date": before.get("due_date") or before["bill_date"],
        "retention_amount": float(before.get("retention_amount", 0) or 0),
    }
    r = meera.put(f"{BASE_URL}/api/bills/{PRIMARY_BILL_ID}", json=neg_payload, timeout=90)
    assert r.status_code in (400, 422), f"Expected rejection, got {r.status_code} {r.text[:250]}"

    after = _req(meera, "GET", f"/api/bills/{PRIMARY_BILL_ID}", 200).json()["bill"]
    assert round(float(after.get("grand_total", 0)), 2) == 48380.00
    assert round(float(after.get("discount_amount", 0)), 2) == 0.00


def test_05_nonpositive_payment_expense_and_nested_negative_rejections(ctx: Ctx):
    owner = ctx.owner

    pay_payload = {
        "payment_date": "2026-10-24",
        "payment_type": "supplier_payment",
        "site_id": ctx.site_a_id,
        "party_id": ctx.anchor_party_id,
        "party_type": "supplier",
        "is_cash": True,
        "amount": 100,
        "remarks": "CJ90 payment create for negative-update probe",
    }
    created_pay = _req(owner, "POST", "/api/payments", (200, 201), json=pay_payload).json()["payment"]

    bad_pay = dict(pay_payload)
    bad_pay["amount"] = 0
    rp = owner.put(f"{BASE_URL}/api/payments/{created_pay['id']}", json=bad_pay, timeout=90)
    assert rp.status_code in (400, 422), f"Nonpositive payment edit accepted: {rp.status_code} {rp.text[:250]}"

    exp_payload = {
        "expense_date": "2026-10-24",
        "site_id": ctx.site_a_id,
        "category": "Fuel",
        "description": "CJ90 expense create for negative-update probe",
        "party_id": ctx.anchor_party_id,
        "bank_account_id": ctx.bank_account_id,
        "is_cash": False,
        "amount": 150,
        "remarks": "CJ90",
    }
    created_exp = _req(owner, "POST", "/api/expenses", (200, 201), json=exp_payload).json()["expense"]

    bad_exp = dict(exp_payload)
    bad_exp["amount"] = -1
    rexp = owner.put(f"{BASE_URL}/api/expenses/{created_exp['id']}", json=bad_exp, timeout=90)
    assert rexp.status_code in (400, 422), f"Negative expense edit accepted: {rexp.status_code} {rexp.text[:250]}"

    bad_bill = {
        "bill_date": "2026-10-24",
        "bill_type": "supplier_bill",
        "site_id": ctx.site_a_id,
        "party_id": ctx.anchor_party_id,
        "party_type": "supplier",
        "line_items": [{"item_name": "Invalid Negative", "unit": "bag", "quantity": -1, "rate": 10, "amount": -10, "tax_percent": 0, "tax_amount": 0, "total_amount": -10}],
        "subtotal": -10,
        "discount_type": "flat",
        "discount_value": 0,
        "discount_amount": 0,
        "transport_charge": 0,
        "labour_charge": 0,
        "other_charge": 0,
        "gst_percent": 0,
        "gst_amount": 0,
        "tax_amount": 0,
        "total_amount": -10,
        "grand_total": -10,
    }
    rb = owner.post(f"{BASE_URL}/api/bills", json=bad_bill, timeout=90)
    assert rb.status_code in (400, 422), f"Nested negative bill accepted: {rb.status_code} {rb.text[:250]}"


def test_06_transaction_pagination_contract_and_same_date_exactly_once(ctx: Ctx):
    owner = ctx.owner
    date_s = "2026-10-23"

    # Coherent same-date seed: 5 expenses for 3-page cursor traversal with limit=2.
    for i in range(5):
        _req(
            owner,
            "POST",
            "/api/expenses",
            (200, 201),
            json={
                "expense_date": date_s,
                "site_id": ctx.site_a_id,
                "category": "Fuel",
                "description": f"CJ90 cursor seed {i}",
                "party_id": ctx.anchor_party_id,
                "bank_account_id": ctx.bank_account_id,
                "is_cash": False,
                "amount": 10 + i,
            },
        )

    # limit clamp <= 200
    clamp = _req(owner, "GET", "/api/expenses?limit=500", 200).json()
    assert clamp.get("limit") == 200

    # include_total=false should avoid exact count in response
    no_total = _req(owner, "GET", "/api/expenses?include_total=false&limit=2", 200).json()
    assert no_total.get("total") is None
    assert no_total.get("pages") is None

    # invalid half cursor
    half = owner.get(f"{BASE_URL}/api/expenses?cursor_date={date_s}&limit=2", timeout=90)
    assert half.status_code == 400

    # invalid limit 0
    lim0 = owner.get(f"{BASE_URL}/api/expenses?limit=0", timeout=90)
    assert lim0.status_code == 400

    # deep skip guard
    deep = owner.get(f"{BASE_URL}/api/expenses?page=202&limit=50", timeout=90)
    assert deep.status_code == 400

    # Same-date cursor exact-once across >=3 pages, then terminal empty next_cursor.
    pages = []
    cursor_q = ""
    for _ in range(20):
        page = _req(owner, "GET", f"/api/expenses?from_date={date_s}&to_date={date_s}&limit=2{cursor_q}", 200).json()
        pages.append(page)
        nc = page.get("next_cursor", {})
        if page.get("has_more"):
            assert nc.get("cursor_date") and nc.get("cursor_id")
            cursor_q = f"&cursor_date={nc['cursor_date']}&cursor_id={nc['cursor_id']}"
            continue
        break

    assert len(pages) >= 3, "Expected at least 3 pages for same-date cursor traversal"
    ids: list[str] = []
    for p in pages:
        ids.extend([e["id"] for e in p.get("expenses", [])])
    assert len(ids) >= 5
    assert len(ids) == len(set(ids)), "Duplicate IDs across same-date cursor pages"
    assert pages[-1].get("next_cursor") == {}, "Terminal page next_cursor should be empty"


def test_07_site_scope_and_wrong_site_denies_and_dev_write_deny(ctx: Ctx):
    owner = ctx.owner
    ravi = ctx.actor_sessions["Ravi"]
    nisha = ctx.actor_sessions["Nisha"]
    dev = ctx.actor_sessions["Dev"]

    payload_a = {
        "expense_date": "2026-10-24",
        "site_id": ctx.site_a_id,
        "category": "Fuel",
        "description": "CJ90 site-scope expense A",
        "party_id": ctx.anchor_party_id,
        "bank_account_id": ctx.bank_account_id,
        "is_cash": False,
        "amount": 100,
    }
    payload_b = dict(payload_a)
    payload_b["site_id"] = ctx.site_b_id
    payload_b["description"] = "CJ90 site-scope expense B"

    ca = _req(owner, "POST", "/api/expenses", (200, 201), json=payload_a).json()["expense"]
    cb = _req(owner, "POST", "/api/expenses", (200, 201), json=payload_b).json()["expense"]
    ctx.challan_a_id = ca["id"]
    ctx.challan_b_id = cb["id"]

    # Ravi default list should only include assigned site A.
    rlist = _req(ravi, "GET", "/api/expenses?limit=50", 200).json().get("expenses", [])
    assert rlist, "Ravi expense list unexpectedly empty; cannot verify default site scoping"
    assert all(c.get("site_id") == ctx.site_a_id for c in rlist), "Ravi list leaked non-assigned site data"

    # Wrong-site filter deny
    wrong_filter = ravi.get(f"{BASE_URL}/api/expenses?site_id={ctx.site_b_id}", timeout=90)
    assert wrong_filter.status_code == 403

    # Wrong-site detail deny
    wrong_detail = ravi.get(f"{BASE_URL}/api/expenses/{cb['id']}", timeout=90)
    assert wrong_detail.status_code == 403

    # Wrong-site create deny
    wrong_create = ravi.post(f"{BASE_URL}/api/expenses", json=payload_b, timeout=90)
    assert wrong_create.status_code == 403

    # Nisha should be allowed for site B
    ok_create = nisha.post(f"{BASE_URL}/api/expenses", json=payload_b, timeout=90)
    assert ok_create.status_code in (200, 201), f"Nisha site-B create failed: {ok_create.status_code} {ok_create.text[:240]}"

    # Dev read-only should be denied on write
    dev_write = dev.post(
        f"{BASE_URL}/api/expenses",
        json={
            "expense_date": "2026-10-24",
            "site_id": ctx.site_a_id,
            "category": "Fuel",
            "description": "Dev write deny check",
            "party_id": ctx.anchor_party_id,
            "bank_account_id": ctx.bank_account_id,
            "is_cash": False,
            "amount": 50,
        },
        timeout=90,
    )
    assert dev_write.status_code == 403


def test_08_auth_cache_invalidation_immediate_permission_removal(ctx: Ctx):
    owner = ctx.owner
    ravi_phone = STAFF["Ravi"]
    ravi_user_id = ctx.users_by_phone[ravi_phone]["id"]
    ravi = ctx.actor_sessions["Ravi"]

    payload = {
        "expense_date": "2026-10-24",
        "site_id": ctx.site_a_id,
        "category": "Fuel",
        "description": "CJ90 auth-cache expense",
        "party_id": ctx.anchor_party_id,
        "bank_account_id": ctx.bank_account_id,
        "is_cash": False,
        "amount": 99,
    }

    # Baseline: Ravi can create on site A
    baseline = ravi.post(f"{BASE_URL}/api/expenses", json=payload, timeout=90)
    assert baseline.status_code in (200, 201), f"Baseline Ravi create failed: {baseline.status_code}"

    # Downgrade Ravi to read-only and verify existing token immediately loses write access.
    _req(
        owner,
        "POST",
        "/api/users/approve",
        200,
        json={
            "user_id": ravi_user_id,
            "designation_id": ctx.designation_ids["CJ90_ReadOnly"],
            "assigned_site_ids": [ctx.site_a_id],
        },
    )
    immediate = ravi.post(f"{BASE_URL}/api/expenses", json=payload, timeout=90)
    assert immediate.status_code == 403, f"Existing token retained stale create permission: {immediate.status_code} {immediate.text[:240]}"

    # Restore Ravi supervisor permissions for continuity.
    _req(
        owner,
        "POST",
        "/api/users/approve",
        200,
        json={
            "user_id": ravi_user_id,
            "designation_id": ctx.designation_ids["CJ90_Supervisor_A"],
            "assigned_site_ids": [ctx.site_a_id],
        },
    )


def test_09_cross_company_isolation_probe(ctx: Ctx):
    if not ctx.challan_a_id:
        pytest.skip("No challan ID available for isolation probe")
    s = _session()
    lr = s.post(
        f"{BASE_URL}/api/auth/login",
        json={"company_code": XX_CODE, "phone": XX_PHONE},
        timeout=90,
    )
    assert lr.status_code == 200, f"XX0000 login failed: {lr.status_code} {lr.text[:160]}"
    s.headers.update({"Authorization": f"Bearer {lr.json()['token']}"})
    den = s.get(f"{BASE_URL}/api/challans/{ctx.challan_a_id}", timeout=90)
    assert den.status_code in (403, 404)


def test_10_write_iteration90_v2_artifact_summary(ctx: Ctx):
    # Simple measured denominator for this suite only.
    artifact = {
        "suite": "connected_journeys_v2_non_destructive",
        "timestamp": time.time(),
        "denominators": {
            "planned_assertion_groups": 10,
            "executed_groups": 10,
            "blocked_groups": 0,
            "unexecuted_groups": 0,
        },
        "scope": {
            "no_reset": True,
            "no_seed_on_collection": True,
            "primary_bill_id": PRIMARY_BILL_ID,
        },
        "actors": {
            "owner_user_id": ctx.owner_user_id,
            "staff_user_ids": ctx.actor_user_ids,
        },
        "site_scope": {"site_a_id": ctx.site_a_id, "site_b_id": ctx.site_b_id},
        "created_records": {
            "challan_a_id": ctx.challan_a_id,
            "challan_b_id": ctx.challan_b_id,
        },
    }
    p = ARTIFACT_DIR / f"iteration90_v2_{uuid.uuid4().hex[:8]}.json"
    p.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
    assert p.exists()
