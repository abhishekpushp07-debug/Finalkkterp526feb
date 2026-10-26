"""Iteration117: staff-advance idempotency and mirror-protection contracts (public APIs)."""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values

from auth_session_helper import login_session


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST_PATH = Path("/app/test_reports/phaud117_manifest.json")


def _req(s: requests.Session, method: str, path: str, expected, **kwargs) -> requests.Response:
    r = s.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    exp = expected if isinstance(expected, tuple) else (expected,)
    assert r.status_code in exp, f"{method} {path} => {r.status_code}, expected={exp}, body={r.text[:700]}"
    return r


@pytest.fixture(scope="module")
def ctx():
    if not MANIFEST_PATH.exists():
        pytest.skip("Missing /app/test_reports/phaud117_manifest.json")
    m = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    s = login_session("XX0000", "1")
    return {
        "owner": s,
        "site_id": m["ids"]["site_id"],
        "party_id": m["ids"]["staff_party_id"],
    }


@pytest.mark.skipif(os.environ.get("WRITE_SETUP") != "1", reason="Financial mutation requires explicit one-time setup; use saved story verifier")
def test_generic_staff_advance_payment_and_refund_idempotency(ctx):
    s: requests.Session = ctx["owner"]
    marker = f"PHAUD117-B-{uuid.uuid4().hex[:8]}"

    # 1) Generic payment path: same key+body replay -> same id; changed body -> 409
    p_key = f"{marker}-pay"
    pay_payload = {
        "payment_date": "2027-04-12",
        "payment_type": "staff_advance",
        "site_id": ctx["site_id"],
        "party_id": ctx["party_id"],
        "party_type": "staff",
        "is_cash": True,
        "bank_account_id": None,
        "amount": 10,
        "remarks": f"{marker} generic cash advance10",
        "bill_references": [],
        "reference_no": "",
    }
    a = _req(s, "POST", "/api/payments", (200, 201), json=pay_payload, headers={"Idempotency-Key": p_key}).json()
    b = _req(s, "POST", "/api/payments", (200, 201), json=pay_payload, headers={"Idempotency-Key": p_key}).json()
    assert a["payment"]["id"] == b["payment"]["id"]
    _req(s, "POST", "/api/payments", 409, json={**pay_payload, "amount": 11}, headers={"Idempotency-Key": p_key})

    # 2) Native advance/refund path: close cash advance fully; replay key no duplicate
    adv = _req(s, "POST", "/api/staff-advances", (200, 201), json={
        "advance_date": "2027-04-12",
        "staff_party_id": ctx["party_id"],
        "site_id": ctx["site_id"],
        "amount": 10,
        "is_cash": True,
        "remarks": f"{marker} native cash advance10",
    }).json()["advance"]

    r_key = f"{marker}-refund"
    settle_payload = {
        "settlement_date": "2027-04-13",
        "amount": 10,
        "settlement_type": "cash_refund",
        "remarks": f"{marker} native cash refund10",
    }
    r1 = _req(
        s,
        "POST",
        f"/api/staff-advances/{adv['id']}/settle",
        (200, 201),
        json=settle_payload,
        headers={"Idempotency-Key": r_key},
    ).json()
    r2 = _req(
        s,
        "POST",
        f"/api/staff-advances/{adv['id']}/settle",
        (200, 201),
        json=settle_payload,
        headers={"Idempotency-Key": r_key},
    ).json()
    assert r1["settlement"]["id"] == r2["settlement"]["id"]
    assert r1["payment"]["id"] == r2["payment"]["id"]

    _req(
        s,
        "POST",
        f"/api/staff-advances/{adv['id']}/settle",
        409,
        json={**settle_payload, "amount": 9},
        headers={"Idempotency-Key": r_key},
    )

    adv_after = _req(s, "GET", f"/api/staff-advances/{adv['id']}", 200).json()["advance"]
    assert round(float(adv_after["remaining_amount"]), 2) == 0.0

    # 3) Mirror protections: source-linked refund payment is immutable and non-reversible
    linked_payment_id = r1["payment"]["id"]
    update_attempt = s.put(
        f"{BASE_URL}/api/payments/{linked_payment_id}",
        json={
            "payment_date": "2027-04-13",
            "payment_type": "staff_advance",
            "site_id": ctx["site_id"],
            "party_id": ctx["party_id"],
            "party_type": "staff",
            "is_cash": True,
            "bank_account_id": None,
            "amount": 10,
            "reference_no": "",
            "bill_references": [],
            "remarks": f"{marker} should-block-update",
        },
        timeout=120,
    )
    assert update_attempt.status_code == 409

    reverse_attempt = s.post(
        f"{BASE_URL}/api/payments/{linked_payment_id}/reverse",
        json={"reversal_date": "2027-04-14", "reason": "test block linked payment"},
        timeout=120,
    )
    assert reverse_attempt.status_code == 400

    post = _req(s, "GET", f"/api/staff-advances/{adv['id']}", 200).json()["advance"]
    assert round(float(post["remaining_amount"]), 2) == 0.0
