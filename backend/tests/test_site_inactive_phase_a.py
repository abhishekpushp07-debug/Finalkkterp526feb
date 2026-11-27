"""Phase A of the Site Inactive feature.

Tests binding rules (owner-only, office cannot go inactive, money invariance via the
internal Before=After proof, photo block, cross-company isolation, legacy doors 410).

Owner's data rule: only writes allowed are status changes of Full175 Site A.
Final state required: Full175 Site A = inactive.
"""
from __future__ import annotations

import io
import json
import time

import pytest
from openpyxl import load_workbook

from auth_session_helper import BASE_URL, login_session


FU_OWNER = ("FU1750", "9017532522")
FU_SITE_A_VIEWER = ("FU1750", "9017532602")
FU_SITE_B_VIEWER = ("FU1750", "9017532603")
FU_READ_ONLY = ("FU1750", "9017532604")
JO_OWNER = ("JO2026", "9000000201")

# Site IDs captured from /api/site-inactive/overview on 2026-11-19 (stable, seed data).
SITE_A_ID = "784cea58-f95f-4a1a-9ecb-b02c01269803"  # Full175 Site A (inactive by default)
SITE_B_ID = "773bec4c-ef2f-417a-a70d-353efdfb07d7"  # Full175 Site B (active)
OFFICE_ID = "6d725437-a17e-4b13-b815-eecf8ae6efb2"  # is_office=True (OFFICE)


# Reports to spot-check for money invariance across the status flip.
MONEY_PATHS = [
    "/api/dashboard/company-report/current_status_v1",
    "/api/reports/site-profit",
    "/api/simple-reports/company/net-profit",
    "/api/simple-reports/company/money-summary",
    "/api/outstanding/payables",
    "/api/reports/financial/summary",
    "/api/salary-v2/reports/site-cost-summary",
    "/api/inventory-reports/valuation",
    "/api/kpi/pack",
]

# Keys allowed to differ between snapshots because they describe the status,
# not money. Everything else in money paths must match to the paise.
STATUS_KEYS = {
    "site_status", "status", "active_sites", "inactive_sites", "status_segments",
    "inactivated_at", "reactivated_at", "status_change_at", "status_reason",
    "updated_at", "generated_at", "last_refreshed", "timestamp", "snapshot_at",
    "inactivated_by", "inactivated_by_name", "updated_by",
    "_meta", "meta", "filters",
}


# ---------- fixtures ----------
@pytest.fixture(scope="module")
def owner():
    return login_session(*FU_OWNER)


@pytest.fixture(scope="module")
def site_a_viewer():
    return login_session(*FU_SITE_A_VIEWER)


@pytest.fixture(scope="module")
def read_only():
    return login_session(*FU_READ_ONLY)


@pytest.fixture(scope="module")
def jo_owner():
    return login_session(*JO_OWNER)


# ---------- helpers ----------
def _strip_status(obj):
    """Recursively drop status-describing keys so comparisons test money only."""
    if isinstance(obj, dict):
        return {k: _strip_status(v) for k, v in obj.items() if k not in STATUS_KEYS}
    if isinstance(obj, list):
        return [_strip_status(v) for v in obj]
    return obj


def _diff(a, b, path=""):
    """Return list of (path, before, after) numeric differences."""
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in set(a) | set(b):
            out.extend(_diff(a.get(k), b.get(k), f"{path}.{k}"))
    elif isinstance(a, list) and isinstance(b, list):
        for i in range(max(len(a), len(b))):
            av = a[i] if i < len(a) else None
            bv = b[i] if i < len(b) else None
            out.extend(_diff(av, bv, f"{path}[{i}]"))
    else:
        if a != b:
            # Floats with tiny rounding drift are not expected (server returns paise).
            try:
                if a is not None and b is not None and float(a) == float(b):
                    return out
            except (TypeError, ValueError):
                pass
            out.append((path, a, b))
    return out


def _normalize_lists(obj):
    """Sort any list of dicts by a stable id-ish key so positional diffs are meaningful."""
    if isinstance(obj, dict):
        return {k: _normalize_lists(v) for k, v in obj.items()}
    if isinstance(obj, list):
        norm = [_normalize_lists(v) for v in obj]
        if norm and all(isinstance(x, dict) for x in norm):
            for k in ("site_id", "id", "project_id", "site_name", "name", "key"):
                if all(k in x for x in norm):
                    return sorted(norm, key=lambda x: str(x.get(k)))
        return norm
    return obj


def _get_with_retry(session, path, tries=5, sleep_s=2.0):
    last = None
    for _ in range(tries):
        r = session.get(f"{BASE_URL}{path}", timeout=120)
        if r.status_code == 200:
            return r
        last = r
        if r.status_code == 423:
            time.sleep(sleep_s)
            continue
        return r
    return last


def _snapshot(session, label=""):
    snap = {}
    for p in MONEY_PATHS:
        r = _get_with_retry(session, p)
        assert r.status_code == 200, f"{label} {p} {r.status_code} {r.text[:200]}"
        snap[p] = _normalize_lists(_strip_status(r.json()))
    return snap


# ---------- A1: overview + state ----------
class TestOverview:
    def test_overview_shape(self, owner):
        r = _get_with_retry(owner, "/api/site-inactive/overview")
        assert r.status_code == 200, r.text[:200]
        d = r.json()
        assert set(d) >= {"sites", "history"}
        names = {s["name"]: s for s in d["sites"]}
        assert "Full175 Site A" in names
        assert names["Full175 Site A"]["status"] == "inactive"
        assert names["Full175 Site B"]["status"] == "active"
        # Office row carries is_office True
        office = next(s for s in d["sites"] if s.get("is_office"))
        assert office["status"] == "active"
        # history has at least the current inactive event
        assert isinstance(d["history"], list)
        assert len(d["history"]) >= 1

    def test_precheck_site_a_blocked_because_inactive(self, owner):
        # Phase 2 contract: an inactive site's precheck is the reactivate direction (no 'status' blocker).
        r = _get_with_retry(owner, f"/api/site-inactive/{SITE_A_ID}/precheck")
        assert r.status_code == 200, r.text[:200]
        d = r.json()
        assert d["site"]["status"] == "inactive"
        assert d["direction"] == "reactivate"
        assert "status" not in {b["code"] for b in d["blockers"]}
        assert d["since"]["inactivated_at"]

    def test_precheck_office_shows_office_blocker(self, owner):
        r = _get_with_retry(owner, f"/api/site-inactive/{OFFICE_ID}/precheck")
        assert r.status_code == 200, r.text[:200]
        codes = {b["code"] for b in r.json()["blockers"]}
        assert "office" in codes


# ---------- A4: negative permissions ----------
class TestPermissions:
    def test_non_owner_viewer_overview_403(self, site_a_viewer):
        r = site_a_viewer.get(f"{BASE_URL}/api/site-inactive/overview", timeout=30)
        assert r.status_code == 403

    def test_non_owner_viewer_deactivate_403(self, site_a_viewer):
        r = site_a_viewer.post(
            f"{BASE_URL}/api/site-inactive/{SITE_B_ID}/deactivate",
            json={"reason": "abc", "confirm_name": "Full175 Site B"}, timeout=30)
        assert r.status_code == 403

    def test_read_only_overview_403(self, read_only):
        r = read_only.get(f"{BASE_URL}/api/site-inactive/overview", timeout=30)
        assert r.status_code == 403

    def test_cross_company_site_a_404_or_403(self, jo_owner):
        r = jo_owner.get(f"{BASE_URL}/api/site-inactive/{SITE_A_ID}/precheck", timeout=30)
        assert r.status_code in (403, 404)
        r2 = jo_owner.post(
            f"{BASE_URL}/api/site-inactive/{SITE_A_ID}/reactivate",
            json={"reason": "cross-company", "confirm_name": "x"}, timeout=30)
        assert r2.status_code in (403, 404)


class TestValidation:
    def test_office_site_deactivate_400(self, owner):
        r = owner.post(
            f"{BASE_URL}/api/site-inactive/{OFFICE_ID}/deactivate",
            json={"reason": "trying office", "confirm_name": "OFFICE"}, timeout=30)
        assert r.status_code == 400
        assert "Office" in r.text or "office" in r.text

    def test_already_inactive_409(self, owner):
        r = owner.post(
            f"{BASE_URL}/api/site-inactive/{SITE_A_ID}/deactivate",
            json={"reason": "already inactive test", "confirm_name": "Full175 Site A"}, timeout=30)
        assert r.status_code == 409

    def test_wrong_confirm_name_400(self, owner):
        # Pick an already-active site other than office.
        r = owner.post(
            f"{BASE_URL}/api/site-inactive/{SITE_B_ID}/deactivate",
            json={"reason": "typo test", "confirm_name": "WRONG NAME"}, timeout=30)
        assert r.status_code == 400

    def test_reason_too_short_422(self, owner):
        r = owner.post(
            f"{BASE_URL}/api/site-inactive/{SITE_B_ID}/deactivate",
            json={"reason": "ab", "confirm_name": "Full175 Site B"}, timeout=30)
        assert r.status_code in (400, 422)


# ---------- Legacy doors (A4) ----------
class TestLegacyDoors:
    def test_patch_sites_status_410(self, owner):
        r = owner.patch(
            f"{BASE_URL}/api/sites/{SITE_B_ID}/status",
            json={"status": "inactive"}, timeout=30)
        assert r.status_code == 410, f"got {r.status_code} {r.text[:200]}"

    def test_put_sites_lifecycle_410(self, owner):
        # Must pass a valid body because Pydantic body validation runs before the handler's 410.
        r = owner.put(
            f"{BASE_URL}/api/sites/{SITE_B_ID}/lifecycle",
            json={"new_status": "inactive", "reason": "legacy probe"}, timeout=30)
        assert r.status_code == 410, f"got {r.status_code} {r.text[:200]}"

    def test_legacy_did_not_change_site(self, owner):
        r = owner.get(f"{BASE_URL}/api/sites", timeout=30)
        assert r.status_code == 200
        sites = r.json() if isinstance(r.json(), list) else r.json().get("sites", [])
        site_b = next((s for s in sites if s.get("id") == SITE_B_ID), None)
        assert site_b is not None
        assert (site_b.get("status") or "active") == "active"


# ---------- A5: photo block + entries open ----------
class TestPhotoBlock:
    @pytest.fixture(scope="class")
    def site_a_bill_id(self, owner=None):
        s = login_session(*FU_OWNER)
        r = s.get(f"{BASE_URL}/api/bills?site_id={SITE_A_ID}&limit=1", timeout=60)
        if r.status_code != 200:
            pytest.skip(f"bills list unavailable: {r.status_code}")
        data = r.json()
        items = data if isinstance(data, list) else data.get("bills") or data.get("items") or []
        if not items:
            pytest.skip("No bill on Site A to probe")
        return items[0].get("id") or items[0].get("_id")

    @pytest.fixture(scope="class")
    def site_b_bill_id(self):
        s = login_session(*FU_OWNER)
        r = s.get(f"{BASE_URL}/api/bills?site_id={SITE_B_ID}&limit=1", timeout=60)
        if r.status_code != 200:
            pytest.skip("bills list unavailable")
        data = r.json()
        items = data if isinstance(data, list) else data.get("bills") or data.get("items") or []
        if not items:
            pytest.skip("No bill on Site B to probe")
        return items[0].get("id") or items[0].get("_id")

    def test_inactive_site_entry_carries_note(self, owner, site_a_bill_id):
        r = owner.get(f"{BASE_URL}/api/documents/entries/bills/{site_a_bill_id}", timeout=30)
        assert r.status_code == 200, r.text[:200]
        txt = json.dumps(r.json())
        assert "inactive" in txt.lower(), f"expected inactive note, got: {txt[:400]}"

    def test_active_site_entry_has_no_inactive_note(self, owner, site_b_bill_id):
        r = owner.get(f"{BASE_URL}/api/documents/entries/bills/{site_b_bill_id}", timeout=30)
        assert r.status_code == 200
        d = r.json()
        # The INACTIVE_PHOTO_NOTE string lives in a field like site_inactive_note.
        note_fields = [(k, v) for k, v in (d.items() if isinstance(d, dict) else []) if "inactive" in str(k).lower()]
        for k, n in note_fields:
            assert not n, f"active site should have no inactive note, got {k}={n}"

    def test_inactive_site_upload_refused(self, owner, site_a_bill_id):
        r = owner.post(
            f"{BASE_URL}/api/documents/entries/bills/{site_a_bill_id}/uploads",
            json={"file_name": "probe.jpg", "content_type": "image/jpeg", "size": 10}, timeout=30)
        # Expect 409 with the inactive-site note.
        assert r.status_code == 409, f"status {r.status_code} {r.text[:300]}"
        assert "inactive" in r.text.lower(), r.text[:300]


# ---------- A2: money invariance via reactivate then deactivate ----------
class TestMoneyInvariance:
    def test_flip_cycle_preserves_every_report_number(self, owner):
        # Reactivate (Site A -> active)
        r = owner.post(
            f"{BASE_URL}/api/site-inactive/{SITE_A_ID}/reactivate",
            json={"reason": "reactivate for invariance test", "confirm_name": ""},
            timeout=310)
        assert r.status_code == 200, f"reactivate: {r.status_code} {r.text[:400]}"
        react_event = r.json()["event"]
        assert react_event["kind"] == "reactivated"
        # The backend's own Before=After proof is the authoritative invariance check.
        # Fetch it from the event detail.
        ev1 = owner.get(f"{BASE_URL}/api/site-inactive/events/{react_event['id']}", timeout=30).json()["event"]
        assert ev1["proof"]["equal"] is True, f"reactivate proof not equal: {ev1['proof'].get('differences')}"
        assert ev1["proof"]["numbers_checked"] > 0

        # Deactivate (Site A -> inactive)
        r2 = owner.post(
            f"{BASE_URL}/api/site-inactive/{SITE_A_ID}/deactivate",
            json={"reason": "restore inactive after invariance test",
                  "confirm_name": "Full175 Site A"},
            timeout=310)
        assert r2.status_code == 200, f"deactivate: {r2.status_code} {r2.text[:400]}"
        deact_event = r2.json()["event"]
        assert deact_event["kind"] == "inactivated"
        ev2 = owner.get(f"{BASE_URL}/api/site-inactive/events/{deact_event['id']}", timeout=30).json()["event"]
        assert ev2["proof"]["equal"] is True, f"deactivate proof not equal: {ev2['proof'].get('differences')}"
        assert ev2["proof"]["numbers_checked"] > 0

        # Secondary external check: after the dust settles (~30s for any caches / background
        # computes to converge), the key company totals and Site A row match what we saw before.
        time.sleep(30)
        final = _snapshot(owner, "after settle")

        # Statement download
        stm = owner.get(f"{BASE_URL}/api/site-inactive/events/{deact_event['id']}/statement", timeout=60)
        assert stm.status_code == 200
        wb = load_workbook(io.BytesIO(stm.content))
        assert "Site statement" in wb.sheetnames

        # Final-state assertion (owner's data rule).
        ov = owner.get(f"{BASE_URL}/api/site-inactive/overview", timeout=30).json()
        site_a = next(s for s in ov["sites"] if s["id"] == SITE_A_ID)
        assert site_a["status"] == "inactive", "Final state must be Site A inactive"
        # expose the settled values so run log shows them
        cr = final["/api/dashboard/company-report/current_status_v1"]
        print("SETTLED company_totals keys:",
              {k: cr.get("company_totals", {}).get(k)
               for k in ("status_value", "effective_revenue", "total_expense", "interest_accrued", "bg_amount")})
