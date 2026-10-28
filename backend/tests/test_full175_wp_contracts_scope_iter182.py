"""Targeted FU1750 WP/Q22 contract checks: strict keys, export parsing, and scope guards."""

from __future__ import annotations

import io
import json
import re
import sys
import zipfile
from pathlib import Path

import pytest

if "/app/backend/tests" not in sys.path:
    sys.path.append("/app/backend/tests")

from auth_session_helper import login_session

from dotenv import dotenv_values


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST_PATH = Path("/app/test_reports/full175/manifest.json")


def _manifest() -> dict:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def _safe_json(resp):
    try:
        return resp.json()
    except Exception:
        return {"raw": resp.text[:1000]}


def _must_row_by_month(payload: dict, month: int) -> dict:
    rows = payload.get("data")
    assert isinstance(rows, list) and rows, f"Missing data rows for month={month}: {str(payload)[:400]}"
    row = next((r for r in rows if isinstance(r, dict) and int(r.get("month", -1)) == month), None)
    assert row is not None, f"Missing month row {month}"
    return row


def _xlsx_text(content: bytes) -> str:
    out: list[str] = []
    with zipfile.ZipFile(io.BytesIO(content)) as zf:
        for name in zf.namelist():
            if name.endswith(".xml"):
                out.append(zf.read(name).decode("utf-8", errors="ignore"))
    return "\n".join(out)


def _pdf_text(content: bytes) -> str:
    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(io.BytesIO(content))
        return "\n".join((p.extract_text() or "") for p in reader.pages)
    except Exception:
        return content.decode("latin1", errors="ignore")


def _owner_and_sites():
    m = _manifest()
    code = m["company"]["company_code"]
    phone = m["company"]["owner_phone"]
    assert code == "FU1750"
    assert phone == "9017532522"
    site_a = m["masters"]["F175A"]["id"]
    site_b = m["masters"]["F175B"]["id"]
    return login_session(code, phone), site_a, site_b


@pytest.mark.full175
def test_q22_wps_s3_s4_m3_strict_contracts():
    # Module: strict equation checks with required key/row assertions (no false-pass defaults)
    owner, site_a, _site_b = _owner_and_sites()

    q22 = owner.get(f"{BASE_URL}/api/simple-reports/payments/summary", params={"date_from": "2026-01-01", "date_to": "2026-12-31"}, timeout=180)
    assert q22.status_code == 200, q22.text[:800]
    q22p = _safe_json(q22)
    tiles = q22p.get("tiles")
    assert isinstance(tiles, dict), f"Q22 tiles missing: {q22p}"
    for key in ("total_paid", "cash_paid", "bank_paid", "count"):
        assert key in tiles, f"Q22 key missing: {key}"
    assert round(float(tiles["total_paid"]), 2) == 2290.01
    assert round(float(tiles["cash_paid"]), 2) == 30.00
    assert round(float(tiles["bank_paid"]), 2) == 2260.01
    assert int(tiles["count"]) == 13

    s3 = owner.get(f"{BASE_URL}/api/wp-reports/S3-availability-risk", params={"site_id": site_a}, timeout=180)
    assert s3.status_code == 200, s3.text[:800]
    s3p = _safe_json(s3)
    s3rows = s3p.get("data")
    assert isinstance(s3rows, list) and s3rows
    main = next((r for r in s3rows if r.get("stage_name") == "F175 WP Stage Main"), None)
    assert main is not None, f"Main stage row missing: {s3p}"
    top_short = main.get("top_short")
    assert isinstance(top_short, list) and top_short, f"S3 top_short missing: {main}"
    cement = next((r for r in top_short if r.get("item") == "Full175 Cement"), None)
    assert cement is not None, f"Cement short row missing: {top_short}"
    for key in ("need", "stock", "gap"):
        assert key in cement, f"S3 nested key missing: {key}"
    assert round(float(cement["need"]), 2) == 72.00
    assert round(float(cement["stock"]), 2) == 57.00
    assert round(float(cement["gap"]), 2) == -15.00

    s4 = owner.get(f"{BASE_URL}/api/wp-reports/S4-movement-variance", params={"site_id": site_a}, timeout=180)
    assert s4.status_code == 200, s4.text[:800]
    s4p = _safe_json(s4)
    m2 = _must_row_by_month(s4p, 2)
    m3 = _must_row_by_month(s4p, 3)
    m5 = _must_row_by_month(s4p, 5)
    for row, mk in ((m2, 2), (m3, 3), (m5, 5)):
        assert "actual_consumption" in row, f"S4 month {mk} missing actual_consumption"
    assert round(float(m2["actual_consumption"]), 2) == 0.00
    assert round(float(m3["actual_consumption"]), 2) == 250.00
    assert round(float(m5["actual_consumption"]), 2) == 30.00

    m3r = owner.get(f"{BASE_URL}/api/wp-reports/M3-monthly-trend", params={"site_id": site_a}, timeout=180)
    assert m3r.status_code == 200, m3r.text[:800]
    m3p = _safe_json(m3r)
    m5e = _must_row_by_month(m3p, 5)
    m10e = _must_row_by_month(m3p, 10)
    for row, mk in ((m5e, 5), (m10e, 10)):
        assert "executed_consumption" in row, f"M3 month {mk} missing executed_consumption"
    assert round(float(m5e["executed_consumption"]), 2) == 30.00
    assert round(float(m10e["executed_consumption"]), 2) == 0.00


@pytest.mark.full175
def test_wp_s4_export_contains_expected_values_and_sources():
    # Module: parse actual XLSX/PDF bytes for WP S4 constants and source references
    owner, site_a, _site_b = _owner_and_sites()
    s4 = owner.get(f"{BASE_URL}/api/wp-reports/S4-movement-variance", params={"site_id": site_a}, timeout=180)
    assert s4.status_code == 200, s4.text[:800]
    payload = _safe_json(s4)

    month3 = _must_row_by_month(payload, 3)
    month5 = _must_row_by_month(payload, 5)
    expected_source_fragments = []
    for row in (month3, month5):
        srcs = row.get("source_ids")
        if isinstance(srcs, list):
            expected_source_fragments.extend([str(s)[:8] for s in srcs if s])

    xlsx = owner.post(
        f"{BASE_URL}/api/export/report",
        json={"report_name": "FU1750 WPS4", "data": payload, "format": "excel"},
        timeout=180,
    )
    assert xlsx.status_code == 200, xlsx.text[:800]
    xlsx_text = _xlsx_text(xlsx.content)
    assert re.search(r"\b250(?:\.0+)?\b", xlsx_text), "Expected 250 missing in XLSX"
    assert re.search(r"\b30(?:\.0+)?\b", xlsx_text), "Expected 30 missing in XLSX"

    pdf = owner.post(
        f"{BASE_URL}/api/export/report",
        json={"report_name": "FU1750 WPS4", "data": payload, "format": "pdf"},
        timeout=180,
    )
    assert pdf.status_code == 200, pdf.text[:800]
    assert pdf.content.startswith(b"%PDF") and len(pdf.content) > 100
    pdf_text = _pdf_text(pdf.content)

    if expected_source_fragments:
        assert any((frag in xlsx_text) or (frag in pdf_text) for frag in expected_source_fragments), (
            f"Expected at least one source fragment in export content: {expected_source_fragments}"
        )


@pytest.mark.full175
def test_wp_scope_actors_and_tenant_rejection_readonly_write_deny():
    # Module: real API scope checks (own site allow, other site deny, tenant B reject, readonly deny write)
    owner, site_a, site_b = _owner_and_sites()

    try:
        site_a_viewer = login_session("FU1750", "9017532602")
        site_b_viewer = login_session("FU1750", "9017532603")
        read_only = login_session("FU1750", "9017532604")
    except AssertionError as exc:
        pytest.skip(f"Restricted FU1750 actors unavailable: {exc}")

    pos_a = site_a_viewer.get(f"{BASE_URL}/api/wp-reports/S1-stock-vs-planned", params={"site_id": site_a}, timeout=120)
    assert pos_a.status_code == 200, pos_a.text[:600]
    neg_a = site_a_viewer.get(f"{BASE_URL}/api/wp-reports/S1-stock-vs-planned", params={"site_id": site_b}, timeout=120)
    assert neg_a.status_code in (403, 404), neg_a.text[:600]

    pos_b = site_b_viewer.get(f"{BASE_URL}/api/wp-reports/S1-stock-vs-planned", params={"site_id": site_b}, timeout=120)
    assert pos_b.status_code == 200, pos_b.text[:600]
    neg_b = site_b_viewer.get(f"{BASE_URL}/api/wp-reports/S1-stock-vs-planned", params={"site_id": site_a}, timeout=120)
    assert neg_b.status_code in (403, 404), neg_b.text[:600]

    ro_write = read_only.post(
        f"{BASE_URL}/api/work-programme/stages",
        params={"site_id": site_a},
        json={"stage_name": "ITER182_READONLY_DENY", "seq_no": 8182, "color": "#000000"},
        timeout=120,
    )
    assert ro_write.status_code == 403, ro_write.text[:600]

    tenant_b = login_session("XX0000", "1")
    tenant_probe = tenant_b.get(f"{BASE_URL}/api/wp-reports/S1-stock-vs-planned", params={"site_id": site_a}, timeout=120)
    tenant_payload = _safe_json(tenant_probe)
    tenant_empty_ok = isinstance(tenant_payload, dict) and isinstance(tenant_payload.get("data"), list) and len(tenant_payload["data"]) == 0
    assert tenant_probe.status_code in (401, 403, 404) or tenant_empty_ok, str(tenant_payload)[:600]
