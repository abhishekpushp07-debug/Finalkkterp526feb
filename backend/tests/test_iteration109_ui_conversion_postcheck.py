import json
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values


# Iteration 109: UI conversion post-checks for existing XX0000 diagnostic challan.
BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
DIAG_MANIFEST = Path("/app/test_reports/phase_c_dates/diagnostic_manifest.json")


def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


def _login() -> requests.Session:
    s = _session()
    resp = s.post(
        f"{BASE_URL}/api/auth/login",
        json={"company_code": "XX0000", "phone": "1"},
        timeout=60,
    )
    assert resp.status_code == 200, f"login failed: {resp.status_code}"
    s.headers.update({"Authorization": f"Bearer {resp.json()['token']}"})
    return s


def _req(session: requests.Session, method: str, path: str, expected, **kwargs) -> requests.Response:
    resp = session.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    exp = expected if isinstance(expected, tuple) else (expected,)
    assert resp.status_code in exp, f"{method} {path} => {resp.status_code}, expected={exp}, body={resp.text[:600]}"
    return resp


@pytest.fixture(scope="module")
def ctx() -> dict:
    assert DIAG_MANIFEST.exists(), "diagnostic_manifest.json missing"
    diag = json.loads(DIAG_MANIFEST.read_text(encoding="utf-8"))
    xx = _login()
    invalid_id = diag["invalid"]["id"]
    challan = _req(xx, "GET", f"/api/challans/{invalid_id}", 200).json()["challan"]
    bills = _req(
        xx,
        "GET",
        "/api/bills",
        200,
        params={"from_date": "2026-01-01", "to_date": "2026-01-31", "limit": 500},
    ).json().get("bills", [])
    source_bills = [b for b in bills if b.get("source_challan_id") == invalid_id]
    stocks = _req(xx, "GET", "/api/inventory/stock", 200).json().get("stocks", [])
    before = diag["invalid"]["before"]
    stock_row = next(
        (
            s
            for s in stocks
            if s.get("site_id") == before["site_id"] and s.get("item_id") == before["item_id"]
        ),
        None,
    )
    return {
        "diag": diag,
        "challan": challan,
        "source_bills": source_bills,
        "stock_after": stock_row,
    }


def test_ui_conversion_created_exactly_one_bill_with_expected_dates(ctx):
    source_bills = ctx["source_bills"]
    assert len(source_bills) == 1, f"expected exactly one converted bill, got {len(source_bills)}"
    bill = source_bills[0]
    assert bill.get("bill_date") == "2026-01-18"
    assert bill.get("due_date") == "2026-01-31"


def test_ui_conversion_did_not_increment_stock(ctx):
    before = ctx["diag"]["invalid"]["before"]
    stock_after = ctx["stock_after"] or {}
    assert round(float(stock_after.get("quantity", 0)), 2) == round(float(before["stock_qty_before_ui"]), 2)
    assert round(float(stock_after.get("value", 0)), 2) == round(float(before["stock_value_before_ui"]), 2)
    assert ctx["challan"].get("status") == "converted"
