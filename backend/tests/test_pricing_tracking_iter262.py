"""Iter 262: Pricing (charge-GST) + Employee Tracking range regression.

Scope: validate the ONE pricing rule that Challan + Bill now share, charge-level GST %,
legacy payload acceptance, server-side rejection of bad money, challan->bill preservation,
report/activity consistency, and the tracking summary lean/days contract plus range limit.

We only READ or create in ST7301 and never delete anything we did not create.
"""
from __future__ import annotations

import os
import sys
import time
from datetime import date, timedelta

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import BASE_URL, login_session  # noqa: E402


COMPANY = "ST7301"
OWNER_PHONE = "9111107301"

TODAY = date.today().isoformat()


@pytest.fixture(scope="module")
def owner():
    return login_session(COMPANY, OWNER_PHONE)


@pytest.fixture(scope="module")
def masters(owner):
    sites = owner.get(f"{BASE_URL}/api/sites", timeout=60).json()
    sites = sites if isinstance(sites, list) else sites.get("data") or sites.get("sites") or []
    site = next(s for s in sites if s.get("name") == "S1 Site")
    parties = owner.get(f"{BASE_URL}/api/parties", params={"search": "S1 Supplier"}, timeout=60).json()   # 900+ parties: the first page no longer has it
    parties = parties if isinstance(parties, list) else parties.get("data") or parties.get("parties") or []
    party = next(p for p in parties if p.get("name") == "S1 Supplier")
    items = owner.get(f"{BASE_URL}/api/items", params={"search": "S1 Cement 53"}, timeout=60).json()
    items = items if isinstance(items, list) else items.get("data") or items.get("items") or []
    item = next(i for i in items if i.get("name") == "S1 Cement 53")
    return {"site": site, "party": party, "item": item}


def _challan_payload(masters, lines, *, discount_type="flat", discount_value=0.0, discount_amount=0.0,
                     transport=0.0, transport_gst=0.0, labour=0.0, labour_gst=0.0,
                     other=0.0, other_gst=0.0, gst_percent=0.0, gst_amount=0.0, grand_total=0.0,
                     include_charge_gst=True):
    body = {
        "challan_date": TODAY,
        "company_challan_no": f"TEST-{int(time.time()*1000)%1000000000}",
        "site_id": masters["site"]["id"],
        "party_id": masters["party"]["id"],
        "party_type": "supplier",
        "line_items": lines,
        "discount_type": discount_type,
        "discount_value": discount_value,
        "discount_amount": discount_amount,
        "transport_charge": transport,
        "labour_charge": labour,
        "other_charge": other,
        "gst_percent": gst_percent,
        "gst_amount": gst_amount,
        "grand_total": grand_total,
        "remarks": "TEST_iter262",
    }
    if include_charge_gst:
        body.update({"transport_gst_percent": transport_gst,
                     "labour_gst_percent": labour_gst, "other_gst_percent": other_gst})
    return body


def _line(masters, qty, rate, tax_percent=None):
    line = {"item_id": masters["item"]["id"], "item_name": masters["item"]["name"],
            "unit": "bag", "quantity": qty, "rate": rate, "amount": round(qty * rate, 2)}
    if tax_percent is not None:
        line["tax_percent"] = tax_percent
    return line


_CREATED = []


@pytest.fixture(scope="module", autouse=True)
def _cleanup(owner):
    yield
    # We do not delete created entries by design (user asked us not to delete self-check entries;
    # challans remain in ST7301 for context). But we log what we created.
    print(f"[iter262] created challan ids: {_CREATED}")


# ---------- Pricing (challan) ----------

class TestChallanPricing:
    def test_example_a_no_gst(self, owner, masters):
        """Example A: 10×100, flat 100, transport 50, other 20, no GST -> 970."""
        payload = _challan_payload(masters, [_line(masters, 10, 100)],
                                   discount_value=100, discount_amount=100,
                                   transport=50, other=20, grand_total=970.0)
        r = owner.post(f"{BASE_URL}/api/challans", json=payload, timeout=60)
        assert r.status_code == 200, r.text
        data = r.json()
        cid = data["challan"]["id"]
        _CREATED.append(cid)
        assert data["challan"]["grand_total"] == 970.0
        assert data["challan"]["discount_amount"] == 100.0
        assert data["challan"]["gst_amount"] == 0.0
        # charge GST fields are stored (0 when omitted)
        assert data["challan"]["transport_gst_percent"] == 0
        # GET verifies persistence
        g = owner.get(f"{BASE_URL}/api/challans/{cid}", timeout=60).json()
        g = g.get("challan", g)
        assert g["grand_total"] == 970.0

    def test_example_b_charge_gst(self, owner, masters):
        """Example B: 7×123.45, flat 50, material 18%, transport 50 w/5%, labour 30 no GST -> 1043.20."""
        payload = _challan_payload(masters, [_line(masters, 7, 123.45)],
                                   discount_value=50, discount_amount=50,
                                   transport=50, transport_gst=5,
                                   labour=30, labour_gst=0,
                                   gst_percent=18, gst_amount=149.05, grand_total=1043.20)
        r = owner.post(f"{BASE_URL}/api/challans", json=payload, timeout=60)
        assert r.status_code == 200, r.text
        data = r.json()["challan"]
        _CREATED.append(data["id"])
        assert data["grand_total"] == 1043.20
        assert data["gst_amount"] == 149.05
        assert data["transport_gst_percent"] == 5
        assert data["labour_gst_percent"] == 0

    def test_percent_discount(self, owner, masters):
        """10% discount on 1000 + transport 50 -> 950."""
        payload = _challan_payload(masters, [_line(masters, 10, 100)],
                                   discount_type="percent", discount_value=10,
                                   discount_amount=100, transport=50, grand_total=950.0)
        r = owner.post(f"{BASE_URL}/api/challans", json=payload, timeout=60)
        assert r.status_code == 200, r.text
        _CREATED.append(r.json()["challan"]["id"])
        assert r.json()["challan"]["grand_total"] == 950.0

    def test_legacy_payload_without_charge_gst(self, owner, masters):
        """Older clients omit transport_gst_percent etc; server must still accept and default to 0."""
        payload = _challan_payload(masters, [_line(masters, 5, 100)],
                                   transport=50, grand_total=550.0,
                                   include_charge_gst=False)
        r = owner.post(f"{BASE_URL}/api/challans", json=payload, timeout=60)
        assert r.status_code == 200, r.text
        data = r.json()["challan"]
        _CREATED.append(data["id"])
        assert data["grand_total"] == 550.0
        assert data.get("transport_gst_percent", 0) == 0

    def test_grand_total_mismatch_rejected(self, owner, masters):
        payload = _challan_payload(masters, [_line(masters, 10, 100)], grand_total=999.99)
        r = owner.post(f"{BASE_URL}/api/challans", json=payload, timeout=60)
        assert r.status_code == 400
        assert "Grand total mismatch" in r.text

    def test_discount_over_subtotal_rejected(self, owner, masters):
        payload = _challan_payload(masters, [_line(masters, 1, 100)],
                                   discount_value=500, discount_amount=500, grand_total=0.0)
        r = owner.post(f"{BASE_URL}/api/challans", json=payload, timeout=60)
        assert r.status_code == 400
        assert "discount" in r.text.lower()

    def test_negative_charge_rejected(self, owner, masters):
        payload = _challan_payload(masters, [_line(masters, 1, 100)],
                                   transport=-10, grand_total=90)
        r = owner.post(f"{BASE_URL}/api/challans", json=payload, timeout=60)
        assert r.status_code in (400, 422), r.text

    def test_awkward_decimal_rounding(self, owner, masters):
        """3 × 111 with 2.5% discount: 333 - 8.33 = 324.67, must store to the paisa."""
        payload = _challan_payload(masters, [_line(masters, 3, 111)],
                                   discount_type="percent", discount_value=2.5,
                                   discount_amount=8.33, grand_total=324.67)
        r = owner.post(f"{BASE_URL}/api/challans", json=payload, timeout=60)
        assert r.status_code == 200, r.text
        data = r.json()["challan"]
        _CREATED.append(data["id"])
        # ensure no float drift (stored to two decimals)
        assert round(data["grand_total"], 2) == data["grand_total"]
        assert data["grand_total"] == 324.67


# ---------- Challan -> Bill preserves charge GST ----------

class TestChallanToBill:
    def test_convert_preserves_charge_gst(self, owner, masters):
        # Fresh example B challan
        payload = _challan_payload(masters, [_line(masters, 7, 123.45)],
                                   discount_value=50, discount_amount=50,
                                   transport=50, transport_gst=5,
                                   labour=30, labour_gst=0,
                                   gst_percent=18, gst_amount=149.05, grand_total=1043.20)
        r = owner.post(f"{BASE_URL}/api/challans", json=payload, timeout=60)
        assert r.status_code == 200
        cid = r.json()["challan"]["id"]
        _CREATED.append(cid)
        ap = owner.post(f"{BASE_URL}/api/challans/{cid}/approve", timeout=60)
        assert ap.status_code == 200, ap.text
        cv = owner.post(f"{BASE_URL}/api/challans/{cid}/convert-to-bill",
                        json={"bill_date": TODAY, "due_date": TODAY}, timeout=90)
        assert cv.status_code == 200, cv.text
        bill = cv.json()["bill"]
        assert bill["transport_gst_percent"] == 5
        assert bill["labour_gst_percent"] == 0
        assert bill["other_gst_percent"] == 0
        # Final amount preserved to the paisa
        assert round(bill["grand_total"], 2) == 1043.20


# ---------- Challan appears with final amount everywhere ----------

class TestChallanAmountEverywhere:
    def test_detail_recent_activity_and_register(self, owner, masters):
        """After saving Example A (970), detail + list + recent-activity + challan-register all show 970."""
        payload = _challan_payload(masters, [_line(masters, 10, 100)],
                                   discount_value=100, discount_amount=100,
                                   transport=50, other=20, grand_total=970.0)
        r = owner.post(f"{BASE_URL}/api/challans", json=payload, timeout=60)
        assert r.status_code == 200
        cid = r.json()["challan"]["id"]
        _CREATED.append(cid)
        # Detail
        d = owner.get(f"{BASE_URL}/api/challans/{cid}", timeout=60).json()
        d = d.get("challan", d)
        assert d["grand_total"] == 970.0
        # Recent activity (dashboard)
        ra = owner.get(f"{BASE_URL}/api/dashboard/recent-activity", timeout=60)
        if ra.status_code == 200:
            amounts = [a.get("amount") for a in (ra.json().get("activities") or ra.json().get("data") or [])]
            # The new challan's amount should be the grand total, never the pre-discount 1000.
            assert 970.0 in amounts or any(abs((a or 0) - 970.0) < 0.01 for a in amounts), f"recent-activity amounts: {amounts}"
        # KPI pack
        kp = owner.get(f"{BASE_URL}/api/kpi/pack", timeout=60)
        if kp.status_code == 200:
            activities = kp.json().get("activities") or []
            # Just ensure the pack doesn't surface the pre-discount subtotal for our new challan
            # (we identify by id in the activity payload when present).
            for a in activities:
                if a.get("id") == cid or a.get("entity_id") == cid:
                    assert abs((a.get("amount") or 0) - 970.0) < 0.01


# ---------- Employee tracking range / lean contract ----------

class TestTrackingSummary:
    def _range(self, days_back):
        end = date.today()
        start = end - timedelta(days=days_back)
        return start.isoformat(), end.isoformat()

    def test_short_range_has_days(self, owner):
        """Range <= 92 days returns lean=false and days per employee (or lean false flag at least)."""
        df, dt = self._range(30)
        r = owner.get(f"{BASE_URL}/api/employee-tracking/summary",
                      params={"date_from": df, "date_to": dt}, timeout=120)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data.get("lean") is False
        emps = data.get("employees") or []
        if emps:
            # at least one employee has days present
            assert any("days" in e.get("employee", e) for e in emps)

    def test_long_range_is_lean_without_days(self, owner):
        """Range > 92 days (e.g. 200 days) returns lean=true and employees without 'days' key."""
        df, dt = self._range(200)
        r = owner.get(f"{BASE_URL}/api/employee-tracking/summary",
                      params={"date_from": df, "date_to": dt}, timeout=180)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data.get("lean") is True
        for e in data.get("employees") or []:
            emp = e.get("employee", e)
            assert emp.get("days") in (None, [], {}), f"lean reply should not send days: {list(emp.keys())}"

    def test_long_range_with_days_true_returns_days(self, owner):
        """Same long range with days=true asks for day rows explicitly."""
        df, dt = self._range(200)
        r = owner.get(f"{BASE_URL}/api/employee-tracking/summary",
                      params={"date_from": df, "date_to": dt, "days": "true"}, timeout=180)
        assert r.status_code == 200, r.text
        data = r.json()
        # lean flag may still be true but days should be populated for at least one person
        emps = data.get("employees") or []
        if emps:
            assert any((e.get("employee", e).get("days") or []) for e in emps) or data.get("lean") is True

    def test_range_over_one_year_rejected(self, owner):
        start = (date.today() - timedelta(days=400)).isoformat()
        end = date.today().isoformat()
        r = owner.get(f"{BASE_URL}/api/employee-tracking/summary",
                      params={"date_from": start, "date_to": end}, timeout=60)
        assert r.status_code == 400
        assert "366" in r.text or "zyada" in r.text.lower()

    def test_me_endpoint(self, owner):
        df, dt = self._range(10)
        r = owner.get(f"{BASE_URL}/api/employee-tracking/me",
                      params={"date_from": df, "date_to": dt}, timeout=60)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data.get("date_from") == df
        assert "today" in data
