"""Phase 4 regression (iter 255) - backend-only checks covering Section A/B of the brief.

Each test is a lightweight GET/POST that must not 5xx and must respect ACL for the
listed users. We do NOT create or modify any data here (writes are the UI job on ST7301).
"""
from __future__ import annotations

import pytest
import requests

from auth_session_helper import BASE_URL, login_session  # type: ignore


# ---------- A. Auth / session basics ----------

class TestAuthBasics:
    def test_login_owner_ni0901(self):
        s = login_session("NI0901", "9111100901")
        r = s.get(f"{BASE_URL}/api/auth/me", timeout=30)
        assert r.status_code == 200, r.text[:300]
        me = r.json()
        assert me.get("company", {}).get("code") == "NI0901"

    def test_me_contains_permission_keys_for_data_entry(self):
        """NI0901 9111100902 must carry operations.challan.convert in permissions."""
        s = login_session("NI0901", "9111100902")
        r = s.get(f"{BASE_URL}/api/auth/me", timeout=30)
        assert r.status_code == 200
        body = r.json()
        # scan every string-looking field for the key
        flat = repr(body)
        assert "operations.challan.convert" in flat, (
            "operations.challan.convert missing from /auth/me for NI0901 data-entry 9111100902"
        )

    def test_garbage_token_returns_401(self):
        r = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": "Bearer bad.token.value"},
            timeout=30,
        )
        assert r.status_code == 401

    def test_no_token_returns_401(self):
        r = requests.get(f"{BASE_URL}/api/auth/me", timeout=30)
        assert r.status_code in (401, 403)


# ---------- B(1). Company Insights detailed-analysis for 3 owners ----------

@pytest.mark.parametrize(
    "company,phone",
    [
        ("NI0901", "9111100901"),
        ("FU1750", "9017532522"),
        ("JO2026", "9000000201"),
    ],
)
def test_company_detailed_analysis_opens_for_owner(company, phone):
    s = login_session(company, phone)
    r = s.get(f"{BASE_URL}/api/simple-reports/company/detailed-analysis", timeout=90)
    assert r.status_code == 200, f"{company}: {r.status_code} {r.text[:400]}"
    body = r.json()
    assert isinstance(body, (dict, list)), "unexpected shape"


# ---------- B(2). /checking renders for 4 users ----------

@pytest.mark.parametrize(
    "company,phone,label",
    [
        ("NI0901", "9111100901", "NI0901 owner"),
        ("NI0901", "9111100903", "NI0901 checker"),
        ("ST7301", "9111107303", "ST7301 checker"),
        ("JO2026", "9000000203", "JO2026 checker"),
    ],
)
def test_checking_api_opens(company, phone, label):
    s = login_session(company, phone)
    # Checking page uses several endpoints; try the modules/types listing first.
    # Fall back to any OK /api/checking* response.
    endpoints = [
        "/api/checking/pending",
        "/api/checking/audit",
    ]
    hits = []
    for ep in endpoints:
        r = s.get(f"{BASE_URL}{ep}", timeout=30)
        hits.append((ep, r.status_code))
        # Should not 5xx for any of them for a user who has checking access.
        assert r.status_code < 500, f"{label} {ep} -> {r.status_code}: {r.text[:200]}"
    # At least one endpoint should answer 200 for a checker/owner.
    assert any(code == 200 for _, code in hits), f"{label} got no 200 from {hits}"


# ---------- B(3). Convert-to-bill ACL negative paths ----------

@pytest.mark.parametrize(
    "company,phone,label",
    [
        ("JO2026", "9000000206", "JO2026 storekeeper (no Bill Add)"),
        ("FU1750", "9017532604", "FU1750 read-only (no Bill Add)"),
    ],
)
def test_convert_forbidden_without_bill_add(company, phone, label):
    s = login_session(company, phone)
    # Attempt convert with a fake challan id. Should be rejected by ACL (403) BEFORE
    # the handler looks up the record, not 404 and not 500.
    r = s.post(
        f"{BASE_URL}/api/challans/does-not-exist/convert-to-bill",
        json={},
        timeout=30,
    )
    assert r.status_code == 403, f"{label}: expected 403 got {r.status_code} - {r.text[:300]}"


# ---------- B(4). POST /api/client-errors ----------

def test_client_errors_accepts_signed_in_employee():
    s = login_session("JO2026", "9000000209")  # no-access employee
    r = s.post(
        f"{BASE_URL}/api/client-errors",
        json={
            "message": "TEST_iter255 phase4 regression probe",
            "url": "/dashboard",
            "stack": "n/a",
        },
        timeout=30,
    )
    assert r.status_code in (200, 201, 202, 204), f"{r.status_code} {r.text[:300]}"


def test_client_errors_requires_auth():
    r = requests.post(
        f"{BASE_URL}/api/client-errors",
        json={"message": "TEST_iter255 no-auth probe"},
        timeout=30,
    )
    assert r.status_code == 401, f"expected 401, got {r.status_code}"


# ---------- Cross-company isolation smoke ----------

def test_non_ceo_cannot_hit_ceo_route():
    s = login_session("NI0901", "9111100901")
    # /api/ceo/* should be forbidden to a normal owner
    r = s.get(f"{BASE_URL}/api/ceo/companies", timeout=30)
    assert r.status_code in (401, 403, 404), f"owner reached /api/ceo/companies with {r.status_code}"
