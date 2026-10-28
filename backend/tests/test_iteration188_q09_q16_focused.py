"""Focused FU1750 readonly verification for Q09/Q16 source-position contracts."""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import pytest

from auth_session_helper import BASE_URL, login_session


# Module: shared constants/helpers for Q09/Q16 focused report verification.
ROOT = Path("/app/test_reports/full175")
MANIFEST = ROOT / "manifest.json"
PROC = ROOT / "procurement_stock.json"


def m2(value) -> float:
    return round(float(value or 0.0) + 1e-9, 2)


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _safe_json(resp):
    try:
        return resp.json()
    except Exception:
        return {"raw": resp.text[:1200]}


def _xlsx_text(content: bytes) -> str:
    chunks: list[str] = []
    with zipfile.ZipFile(io.BytesIO(content)) as zf:
        for name in zf.namelist():
            if name.endswith(".xml"):
                chunks.append(zf.read(name).decode("utf-8", errors="ignore"))
    return "\n".join(chunks)


def _first_row_for_site(payload: dict, site_id: str) -> dict:
    return next((r for r in payload.get("table", []) if isinstance(r, dict) and r.get("site_id") == site_id), {})


@pytest.fixture(scope="module")
def fixture_data():
    manifest = _load(MANIFEST)
    proc = _load(PROC)
    return {
        "company_code": manifest["company"]["company_code"],
        "owner_phone": manifest["company"]["owner_phone"],
        "site_a": manifest["masters"]["F175A"]["id"],
        "site_b": manifest["masters"]["F175B"]["id"],
        "bill1": proc["source_ids"]["bill_1"],
        "bill2": proc["source_ids"]["bill_2"],
        "release_or_remit_ids": sorted(
            [
                value
                for value in (
                    {
                        op.get("response", {}).get("event", {}).get("id")
                        for op in proc.get("operations", {}).values()
                        if isinstance(op, dict)
                    }
                    | {
                        op.get("response", {}).get("remittance", {}).get("id")
                        for op in proc.get("operations", {}).values()
                        if isinstance(op, dict)
                    }
                )
                if isinstance(value, str) and value
            ]
        ),
    }


@pytest.fixture(scope="module")
def owner_session(fixture_data):
    assert fixture_data["company_code"] == "FU1750"
    assert fixture_data["owner_phone"] == "9017532522"
    return login_session(fixture_data["company_code"], fixture_data["owner_phone"])


# Module: Q09 period cutoffs and liability-shape (supplier-only, retention/tax split).
def test_q09_feb_march_april_cutoffs_and_shape(owner_session, fixture_data):
    expected = {
        "2026-02-28": {"suppliers_due": 140.0, "held_retention": 100.0, "payable_now": 40.0, "withholding_due": 0.0, "total_due": 140.0},
        "2026-03-31": {"suppliers_due": 160.0, "held_retention": 160.0, "payable_now": 0.0, "withholding_due": 20.0, "total_due": 180.0},
        "2026-04-30": {"suppliers_due": 120.0, "held_retention": 120.0, "payable_now": 0.0, "withholding_due": 0.0, "total_due": 120.0},
    }
    for cutoff, exp in expected.items():
        resp = owner_session.get(
            f"{BASE_URL}/api/simple-reports/sites/due-snapshot",
            params={"date_from": "2026-01-01", "date_to": cutoff, "site_ids": f"{fixture_data['site_a']},{fixture_data['site_b']}"},
            timeout=180,
        )
        assert resp.status_code == 200, f"{cutoff}: {resp.status_code} {resp.text[:500]}"
        payload = _safe_json(resp)
        row = _first_row_for_site(payload, fixture_data["site_a"])
        assert row, f"Missing Site A row at {cutoff}: {str(payload)[:500]}"
        for k, v in exp.items():
            assert m2(row.get(k)) == m2(v), f"{cutoff} {k}"
        assert m2(row.get("labour_due", 0)) == 0.0
        assert m2(row.get("subcontract_due", 0)) == 0.0
        assert m2(row.get("other_due", 0)) == 0.0


# Module: Q09 source retention — invoice/release/remittance source IDs stay present.
def test_q09_keeps_originals_and_settlement_source_ids(owner_session, fixture_data):
    resp = owner_session.get(
        f"{BASE_URL}/api/simple-reports/sites/due-snapshot",
        params={"date_from": "2026-01-01", "date_to": "2026-12-31", "site_ids": f"{fixture_data['site_a']},{fixture_data['site_b']}"},
        timeout=180,
    )
    assert resp.status_code == 200, resp.text[:500]
    payload = resp.json()
    inv_ids = {r.get("source_id") for r in payload.get("invoice_positions", []) if isinstance(r, dict)}
    settle_ids = {r.get("source_id") for r in payload.get("settlement_events", []) if isinstance(r, dict)}

    assert fixture_data["bill1"] in inv_ids
    assert fixture_data["bill2"] in inv_ids
    assert any(sid in settle_ids for sid in fixture_data["release_or_remit_ids"]), "No known settlement event IDs found"


# Module: Q16 company-wide balance basis and compatibility tiles.
def test_q16_company_wide_money_summary_values(owner_session):
    resp = owner_session.get(
        f"{BASE_URL}/api/simple-reports/company/money-summary",
        params={"date_from": "2026-01-01", "date_to": "2026-12-31"},
        timeout=180,
    )
    assert resp.status_code == 200, resp.text[:600]
    payload = resp.json()

    assert payload.get("report_contract") == "source-positions-v165"
    summary = payload.get("sections", {}).get("summary", {})
    tiles = payload.get("tiles", {})

    assert m2(summary.get("government_net_received")) == 970.0
    assert m2(summary.get("payment_register_paid")) == 2290.01
    assert m2(summary.get("trade_liability")) == 120.0
    assert m2(summary.get("company_bank_closing_balance")) == 55780.99
    assert m2(tiles.get("total_received")) == 970.0
    assert m2(tiles.get("total_paid")) == 2290.01
    assert m2(tiles.get("total_due")) == 120.0
    assert m2(tiles.get("bank_balance")) == 55780.99

    banks = payload.get("sections", {}).get("bank_positions", [])
    assert isinstance(banks, list) and len(banks) >= 2
    by_name = {b.get("bank_name"): b for b in banks if isinstance(b, dict)}
    assert m2(by_name["Full175 Bank"].get("closing_balance")) == 40.0
    assert m2(by_name["Full175 Treasury Bank"].get("closing_balance")) == 55740.99


# Module: Q16 selected-site behavior (movement scope, masked account_no, null bank tile).
def test_q16_site_selected_scope_behavior(owner_session, fixture_data):
    resp = owner_session.get(
        f"{BASE_URL}/api/simple-reports/company/money-summary",
        params={"date_from": "2026-01-01", "date_to": "2026-12-31", "site_ids": fixture_data["site_a"]},
        timeout=180,
    )
    assert resp.status_code == 200, resp.text[:600]
    payload = resp.json()
    summary = payload.get("sections", {}).get("summary", {})
    tiles = payload.get("tiles", {})

    assert payload.get("bank_scope") == "site_allocated_movements_not_bank_balance"
    assert "site_bank_movement_balance" in summary
    assert "company_bank_closing_balance" not in summary
    assert tiles.get("bank_balance") is None

    for row in payload.get("sections", {}).get("bank_positions", []):
        assert row.get("account_no", None) == ""


# Module: Q16 exports retain at least one source-reference family in output bytes.
def test_q16_export_contains_source_reference_fragments(owner_session):
    report = owner_session.get(
        f"{BASE_URL}/api/simple-reports/company/money-summary",
        params={"date_from": "2026-01-01", "date_to": "2026-12-31"},
        timeout=180,
    )
    assert report.status_code == 200
    payload = report.json()

    source_candidates = []
    for section_name in ("bank_positions", "trade_invoice_positions", "trade_settlement_events", "trade_payment_sources"):
        rows = payload.get("sections", {}).get(section_name, [])
        if isinstance(rows, list):
            source_candidates.extend([str(r.get("source_id"))[:8] for r in rows if isinstance(r, dict) and r.get("source_id")])
    source_candidates = sorted(set(source_candidates))

    xlsx = owner_session.post(
        f"{BASE_URL}/api/export/report",
        json={"report_name": "FU1750 Q16", "data": payload, "format": "excel"},
        timeout=180,
    )
    assert xlsx.status_code == 200, xlsx.text[:500]
    xlsx_text = _xlsx_text(xlsx.content)
    if source_candidates:
        assert any(frag in xlsx_text for frag in source_candidates), "No source-id fragment found in Q16 XLSX"


# Module: Read-only actor should have scoped read access (200), not hard deny.
def test_readonly_actor_can_read_scoped_q09_and_q16(fixture_data):
    readonly = login_session("FU1750", "9017532604")
    q09 = readonly.get(
        f"{BASE_URL}/api/simple-reports/sites/due-snapshot",
        params={"date_to": "2026-04-30", "site_ids": fixture_data["site_a"]},
        timeout=120,
    )
    assert q09.status_code == 200, q09.text[:400]

    q16 = readonly.get(
        f"{BASE_URL}/api/simple-reports/company/money-summary",
        params={"date_to": "2026-12-31", "site_ids": fixture_data["site_a"]},
        timeout=120,
    )
    assert q16.status_code == 200, q16.text[:400]


# Module: Cross-company actor must not see FU1750 scoped data.
def test_cross_company_cannot_read_fu1750_scope(fixture_data):
    other = login_session("XX0000", "1")
    probe = other.get(
        f"{BASE_URL}/api/simple-reports/sites/due-snapshot",
        params={"date_to": "2026-12-31", "site_ids": fixture_data["site_a"]},
        timeout=120,
    )
    payload = _safe_json(probe)
    empty_ok = isinstance(payload, dict) and isinstance(payload.get("table"), list) and len(payload["table"]) == 0
    assert probe.status_code in (401, 403, 404) or empty_ok, str(payload)[:700]
