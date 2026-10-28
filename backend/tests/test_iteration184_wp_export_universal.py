"""Focused FU1750 retest: universal export payload integrity + WP date/scope behavior."""

from __future__ import annotations

import csv
import io
import json
import sys
import zipfile
from datetime import date, timedelta
from pathlib import Path

import pytest
from dotenv import dotenv_values
from openpyxl import load_workbook
from pypdf import PdfReader

if "/app/backend/tests" not in sys.path:
    sys.path.append("/app/backend/tests")

from auth_session_helper import login_session


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST_PATH = Path("/app/test_reports/full175/manifest.json")


def _manifest() -> dict:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def _safe_json(resp):
    try:
        return resp.json()
    except Exception:
        return {"raw": resp.text[:1000]}


def _owner_and_sites():
    m = _manifest()
    code = m["company"]["company_code"]
    phone = m["company"]["owner_phone"]
    site_a = m["masters"]["F175A"]["id"]
    site_b = m["masters"]["F175B"]["id"]
    assert code == "FU1750"
    assert phone == "9017532522"
    return login_session(code, phone), site_a, site_b


def _pdf_text(content: bytes) -> str:
    reader = PdfReader(io.BytesIO(content))
    return "\n".join((p.extract_text() or "") for p in reader.pages)


def _xlsx_xml_text(content: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(content)) as zf:
        return "\n".join(
            zf.read(name).decode("utf-8", errors="ignore")
            for name in zf.namelist()
            if name.endswith(".xml")
        )


def _flatten_source_ids(rows: list[dict]) -> list[str]:
    out: list[str] = []
    for row in rows:
        srcs = row.get("source_ids")
        if isinstance(srcs, list):
            out.extend([str(s) for s in srcs if s])
    return sorted(set(out))


@pytest.mark.full175
def test_wp_actual_exports_keep_every_source_id_across_csv_xlsx_pdf():
    # Module: universal export should preserve all WP source_ids in CSV/XLSX/PDF
    owner, site_a, _ = _owner_and_sites()

    for report in ("S4-movement-variance", "M3-monthly-trend"):
        r = owner.get(f"{BASE_URL}/api/wp-reports/{report}", params={"site_id": site_a}, timeout=180)
        assert r.status_code == 200, r.text[:800]
        payload = _safe_json(r)
        rows = payload.get("data") or []
        assert isinstance(rows, list)
        source_ids = _flatten_source_ids(rows)
        assert source_ids, f"No source_ids found in {report} payload"

        csv_resp = owner.post(
            f"{BASE_URL}/api/export/report",
            json={"report_name": f"FU1750-{report}", "data": payload, "format": "csv"},
            timeout=180,
        )
        xlsx_resp = owner.post(
            f"{BASE_URL}/api/export/report",
            json={"report_name": f"FU1750-{report}", "data": payload, "format": "excel"},
            timeout=180,
        )
        pdf_resp = owner.post(
            f"{BASE_URL}/api/export/report",
            json={"report_name": f"FU1750-{report}", "data": payload, "format": "pdf"},
            timeout=180,
        )
        assert csv_resp.status_code == 200, csv_resp.text[:600]
        assert xlsx_resp.status_code == 200, xlsx_resp.text[:600]
        assert pdf_resp.status_code == 200, pdf_resp.text[:600]

        csv_text = csv_resp.content.decode("utf-8-sig", errors="ignore")
        xlsx_text = _xlsx_xml_text(xlsx_resp.content)
        pdf_text = _pdf_text(pdf_resp.content)
        pdf_compact = pdf_text.replace("\n", "").replace(" ", "")

        for sid in source_ids:
            assert sid in csv_text, f"{sid} missing from CSV export for {report}"
            assert sid in xlsx_text, f"{sid} missing from XLSX export for {report}"
            assert sid in pdf_compact, f"{sid} missing from PDF export for {report}"


@pytest.mark.full175
def test_universal_export_synthetic_gt50rows_gt10cols_no_truncation_and_formula_safe():
    # Module: synthetic export stress (rows/columns/source_ids/formula safety) without real financial data
    owner, _, _ = _owner_and_sites()

    rows = []
    for i in range(1, 64):
        row = {
            "row_marker": f"SYNTH_ROW_{i:03d}",
            "site_name": "SYNTH_SITE",
            "month": i,
            "col_a": i,
            "col_b": i * 2,
            "col_c": i * 3,
            "col_d": i * 4,
            "col_e": i * 5,
            "col_f": i * 6,
            "col_g": i * 7,
            "col_h": i * 8,
            "col_i": i * 9,
            "col_j": i * 10,
            "col_k": i * 11,
            "formula_probe": "=2+3" if i == 1 else "+cmd|' /C calc'!A0" if i == 2 else "@SUM(A1:A2)" if i == 3 else "-11+2",
        }
        if i >= 60:
            row["source_ids"] = [f"SYNTH-SRC-{i:03d}", f"SYNTH-LATE-{i:03d}"]
        rows.append(row)

    payload = {
        "report_name": "SYNTHETIC_NON_FINANCIAL_PAYLOAD",
        "basis": "Synthetic QA payload only; not financial source",
        "data": rows,
    }

    csv_resp = owner.post(
        f"{BASE_URL}/api/export/report",
        json={"report_name": "iter184_synthetic", "data": payload, "format": "csv"},
        timeout=180,
    )
    xlsx_resp = owner.post(
        f"{BASE_URL}/api/export/report",
        json={"report_name": "iter184_synthetic", "data": payload, "format": "excel"},
        timeout=180,
    )
    pdf_resp = owner.post(
        f"{BASE_URL}/api/export/report",
        json={"report_name": "iter184_synthetic", "data": payload, "format": "pdf"},
        timeout=180,
    )
    assert csv_resp.status_code == 200, csv_resp.text[:600]
    assert xlsx_resp.status_code == 200, xlsx_resp.text[:600]
    assert pdf_resp.status_code == 200, pdf_resp.text[:600]

    csv_text = csv_resp.content.decode("utf-8-sig", errors="ignore")
    assert "SYNTH_ROW_063" in csv_text
    assert "col_k" in csv_text
    assert "SYNTH-SRC-063" in csv_text
    assert "'=2+3" in csv_text
    assert "'+cmd|' /C calc'!A0" in csv_text
    assert "'@SUM(A1:A2)" in csv_text
    assert "'-11+2" in csv_text

    wb = load_workbook(io.BytesIO(xlsx_resp.content), data_only=False)
    ws = wb["Report"]
    header_row_no = None
    header_values = None
    for ridx, row in enumerate(ws.iter_rows(min_row=1, max_row=200, values_only=True), start=1):
        if row and "formula_probe" in row:
            header_row_no = ridx
            header_values = list(row)
            break
    assert header_row_no is not None and header_values is not None

    formula_col = header_values.index("formula_probe") + 1
    marker_col = header_values.index("row_marker") + 1

    observed = {}
    for ridx in range(header_row_no + 1, min(header_row_no + 120, ws.max_row + 1)):
        marker = ws.cell(row=ridx, column=marker_col).value
        if isinstance(marker, str) and marker in {"SYNTH_ROW_001", "SYNTH_ROW_002", "SYNTH_ROW_003", "SYNTH_ROW_004"}:
            observed[marker] = ws.cell(row=ridx, column=formula_col)

    assert [observed[k].value for k in ["SYNTH_ROW_001", "SYNTH_ROW_002", "SYNTH_ROW_003", "SYNTH_ROW_004"]] == [
        "=2+3", "+cmd|' /C calc'!A0", "@SUM(A1:A2)", "-11+2"
    ]
    assert all(observed[k].data_type != "f" for k in observed), "Formula-like values must stay string text in XLSX"

    xlsx_xml = _xlsx_xml_text(xlsx_resp.content)
    assert "SYNTH_ROW_063" in xlsx_xml
    assert "SYNTH-SRC-063" in xlsx_xml
    assert "col_k" in xlsx_xml

    pdf_text = _pdf_text(pdf_resp.content)
    assert "SYNTH_ROW_063" in pdf_text
    assert "SYNTH-SRC-063" in pdf_text
    assert "col_k" in pdf_text


@pytest.mark.full175
def test_wp_monthly_filters_values_pre_return_window_and_siteb_empty_window():
    # Module: monthly date filters must reflect source txn dates and preserve month basis behavior
    owner, site_a, site_b = _owner_and_sites()

    s4_march = owner.get(
        f"{BASE_URL}/api/wp-reports/S4-movement-variance",
        params={"site_id": site_a, "date_from": "2026-03-01", "date_to": "2026-03-31"},
        timeout=180,
    )
    s4_may = owner.get(
        f"{BASE_URL}/api/wp-reports/S4-movement-variance",
        params={"site_id": site_a, "date_from": "2026-05-01", "date_to": "2026-05-31"},
        timeout=180,
    )
    assert s4_march.status_code == 200, s4_march.text[:700]
    assert s4_may.status_code == 200, s4_may.text[:700]
    march_rows = (_safe_json(s4_march).get("data") or [])
    may_rows = (_safe_json(s4_may).get("data") or [])
    m3 = next((r for r in march_rows if int(r.get("month", -1)) == 3), None)
    m5 = next((r for r in may_rows if int(r.get("month", -1)) == 5), None)
    assert m3 is not None
    assert m5 is not None
    assert round(float(m3.get("actual_consumption", 0)), 2) == 250.0
    assert round(float(m5.get("actual_consumption", 0)), 2) == 30.0

    tx = owner.get(
        f"{BASE_URL}/api/detailed-reports/inventory-transactions",
        params={
            "sites": site_a,
            "txn_types": "consumption,issue,return_in",
            "date_from": "2026-03-01",
            "date_to": "2026-03-31",
            "page": 1,
            "limit": 200,
        },
        timeout=180,
    )
    assert tx.status_code == 200, tx.text[:700]
    cards = (_safe_json(tx).get("cards") or [])
    issue = next((c for c in cards if c.get("txn_type") in ("consumption", "issue") and round(float(c.get("total_amount", 0)), 2) == 300.0), None)
    ret = None
    if issue:
        ret = next((c for c in cards if c.get("txn_type") == "return_in" and c.get("source_consumption_id") == issue.get("id")), None)
    assert issue is not None, f"March issue txn worth 300 missing: {cards[:3]}"
    assert ret is not None, f"Linked return txn missing for issue={issue.get('id')}"

    ret_date = date.fromisoformat(ret["txn_date"])
    pre_return_to = (ret_date - timedelta(days=1)).isoformat()
    s4_pre = owner.get(
        f"{BASE_URL}/api/wp-reports/S4-movement-variance",
        params={"site_id": site_a, "date_from": issue["txn_date"], "date_to": pre_return_to},
        timeout=180,
    )
    assert s4_pre.status_code == 200, s4_pre.text[:700]
    pre_rows = (_safe_json(s4_pre).get("data") or [])
    pre_m3 = next((r for r in pre_rows if int(r.get("month", -1)) == 3), None)
    assert pre_m3 is not None
    assert round(float(pre_m3.get("actual_consumption", 0)), 2) == 300.0

    s4_siteb = owner.get(
        f"{BASE_URL}/api/wp-reports/S4-movement-variance",
        params={"site_id": site_b, "date_from": "2026-03-01", "date_to": "2026-03-31"},
        timeout=180,
    )
    assert s4_siteb.status_code == 200, s4_siteb.text[:700]
    siteb_payload = _safe_json(s4_siteb)
    assert isinstance(siteb_payload.get("data"), list)
    assert len(siteb_payload.get("data")) == 0


@pytest.mark.full175
def test_wp_scope_guards_remain_for_restricted_and_readonly_actors():
    # Module: site-scope and readonly mutation denial with real actors
    owner, site_a, site_b = _owner_and_sites()

    site_a_viewer = login_session("FU1750", "9017532602")
    site_b_viewer = login_session("FU1750", "9017532603")
    read_only = login_session("FU1750", "9017532604")
    tenant_b = login_session("XX0000", "1")

    pos_a = site_a_viewer.get(f"{BASE_URL}/api/wp-reports/S1-stock-vs-planned", params={"site_id": site_a}, timeout=120)
    neg_a = site_a_viewer.get(f"{BASE_URL}/api/wp-reports/S1-stock-vs-planned", params={"site_id": site_b}, timeout=120)
    pos_b = site_b_viewer.get(f"{BASE_URL}/api/wp-reports/S1-stock-vs-planned", params={"site_id": site_b}, timeout=120)
    neg_b = site_b_viewer.get(f"{BASE_URL}/api/wp-reports/S1-stock-vs-planned", params={"site_id": site_a}, timeout=120)

    assert pos_a.status_code == 200, pos_a.text[:600]
    assert pos_b.status_code == 200, pos_b.text[:600]
    assert neg_a.status_code in (403, 404), neg_a.text[:600]
    assert neg_b.status_code in (403, 404), neg_b.text[:600]

    ro_write = read_only.post(
        f"{BASE_URL}/api/work-programme/stages",
        params={"site_id": site_a},
        json={"stage_name": "ITER184_READONLY_DENY", "seq_no": 8184, "color": "#000000"},
        timeout=120,
    )
    assert ro_write.status_code == 403, ro_write.text[:600]

    tenant_probe = tenant_b.get(f"{BASE_URL}/api/wp-reports/S1-stock-vs-planned", params={"site_id": site_a}, timeout=120)
    tenant_payload = _safe_json(tenant_probe)
    tenant_empty_ok = isinstance(tenant_payload, dict) and isinstance(tenant_payload.get("data"), list) and len(tenant_payload["data"]) == 0
    assert tenant_probe.status_code in (401, 403, 404) or tenant_empty_ok, str(tenant_payload)[:600]
