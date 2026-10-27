"""Iteration166 targeted readonly checks for nonzero source math and original-link source contracts."""

from __future__ import annotations

import csv
import io
import json
import zipfile
from pathlib import Path

import pytest
from dotenv import dotenv_values
from pypdf import PdfReader

from auth_session_helper import login_session


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
PHAUD155 = Path("/app/test_reports/phaud155_manifest.json")
PHAUD130 = Path("/app/test_reports/phaud130_ui_manifest.json")


def _money(value) -> float:
    return round(float(value or 0), 2)


def _req(session, method: str, path: str, expected=200, **kwargs):
    response = session.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert response.status_code in allowed, (
        f"{method} {path} -> {response.status_code}, expected={allowed}, body={response.text[:900]}"
    )
    return response


def _tax_alias(gst: float, tax: float):
    from liability_reports import document_tax_amount
    return document_tax_amount(gst, tax)


def _bg_charge_summary(rows):
    from instrument_reports import charge_summary
    result = charge_summary([{"type": r["type"], "charge_amount": r["amount"], "gst_amount": r.get("gst", 0),
        "total_amount": r.get("total", r["amount"] + r.get("gst", 0))} for r in rows])
    return tuple(result[k] for k in ("period_commission", "period_other_charges", "period_gst", "period_total_charges"))


@pytest.fixture(scope="module")
def owner_xx():
    # Module: XX0000 owner for readonly financial/source validation.
    return login_session("XX0000", "1")


@pytest.fixture(scope="module")
def owner_jo():
    # Module: JO2026 owner for foreign-scope denial checks.
    return login_session("JO2026", "9000000201")


@pytest.fixture(scope="module")
def no_grant_xx():
    # Module: XX0000 no-grant actor for strict report deny checks.
    return login_session("XX0000", "9000000126")


@pytest.fixture(scope="module")
def manifests():
    assert PHAUD155.exists(), f"Missing {PHAUD155}"
    assert PHAUD130.exists(), f"Missing {PHAUD130}"
    return {
        "phaud155": json.loads(PHAUD155.read_text(encoding="utf-8")),
        "phaud130": json.loads(PHAUD130.read_text(encoding="utf-8")),
    }


def test_01_receipt_lifecycle_nonzero_intermediate_and_reversal(owner_xx, manifests):
    # Module: source lifecycle as_of states for original receipt with settlement + reversal events.
    rid = manifests["phaud130"]["receipt_loop"]["original_receipt_id"]

    p1 = _req(owner_xx, "GET", f"/api/govt-receipts/{rid}/position", 200, params={"as_of": "2029-06-01"}).json()
    assert p1["status"] == "open"
    assert _money(p1["balances"]["retention"]) == 10.0
    assert _money(p1["cash_received"]) == 0.0

    p2 = _req(owner_xx, "GET", f"/api/govt-receipts/{rid}/position", 200, params={"as_of": "2029-06-02"}).json()
    assert p2["status"] == "settled"
    assert _money(p2["balances"]["retention"]) == 0.0
    assert _money(p2["cash_received"]) == 10.0
    assert _money(p2["revenue_recognized"]) == 10.0

    p3 = _req(owner_xx, "GET", f"/api/govt-receipts/{rid}/position", 200, params={"as_of": "2029-06-03"}).json()
    assert p3["status"] == "open"
    assert _money(p3["balances"]["retention"]) == 10.0
    assert _money(p3["cash_received"]) == 0.0

    p4 = _req(owner_xx, "GET", f"/api/govt-receipts/{rid}/position", 200, params={"as_of": "2029-06-04"}).json()
    assert p4["status"] == "reversed"
    assert all(_money(v) == 0.0 for v in p4["balances"].values())
    assert _money(p4["cash_received"]) == 0.0


def test_02_f04_receipts_analysis_nonzero_no_mirror_doublecount(owner_xx, manifests):
    # Module: F04 should show one original row with nonzero period cash and no duplicated mirror gross.
    rid = manifests["phaud130"]["receipt_loop"]["original_receipt_id"]
    site_id = manifests["phaud130"]["source_ids_from_phaud124_manifest"]["site_id"]
    payload = _req(
        owner_xx,
        "GET",
        "/api/reports/financial/receipts-analysis",
        200,
        params={"from_date": "2029-06-01", "to_date": "2029-06-02", "site_id": site_id},
    ).json()

    rows = payload["sections"]["positions"]
    row = next((r for r in rows if r.get("source_id") == rid), None)
    assert row is not None
    assert _money(row.get("period_gross_net")) == 10.0
    assert _money(row.get("period_cash_received")) == 10.0
    assert _money(row.get("period_revenue_recognized")) == 10.0
    originals = [m for m in payload["sections"]["period_movements"] if m.get("source_id") == rid and m.get("type") == "original_receipt"]
    assert len(originals) == 1


def test_03_d03_receipts_detail_nonzero_summary(owner_xx, manifests):
    # Module: D03 detailed receipts should expose nonzero movement in settlement phase window.
    rid = manifests["phaud130"]["receipt_loop"]["original_receipt_id"]
    payload = _req(
        owner_xx,
        "GET",
        "/api/detailed-reports/receipts",
        200,
        params={"date_from": "2029-06-01", "date_to": "2029-06-02", "page": 1, "limit": 50},
    ).json()
    assert _money(payload["summary"].get("verified_period_cash_received")) > 0
    card = next((c for c in payload["cards"] if c.get("source_id") == rid), None)
    assert card is not None
    assert _money(card.get("period_cash_received")) == 10.0


def test_04_f12_receivable_and_deferred_retention_date_phases(owner_xx):
    # Module: F12 receivable report should show deferred retention before original reversal and zero after.
    before = _req(
        owner_xx,
        "GET",
        "/api/reports/financial/outstanding-receivables",
        200,
        params={"from_date": "2029-06-01", "to_date": "2029-06-01"},
    ).json()
    after = _req(
        owner_xx,
        "GET",
        "/api/reports/financial/outstanding-receivables",
        200,
        params={"from_date": "2029-06-04", "to_date": "2029-06-04"},
    ).json()
    assert _money(before["sections"]["summary"].get("verified_deferred_claims")) > 0
    assert _money(after["sections"]["summary"].get("verified_deferred_claims")) == 0.0


def test_05_f09_tax_alias_real_or_synthetic(owner_xx):
    # Module: F09 GST/tax alias should count once for equal aliases and mark conflicts unknown.
    payload = _req(
        owner_xx,
        "GET",
        "/api/reports/financial/tax-summary",
        200,
        params={"from_date": "2026-01-01", "to_date": "2029-12-31"},
    ).json()
    docs = payload["sections"].get("purchase_documents", [])

    one_side = next((d for d in docs if _money(d.get("recorded_header_gst")) > 0 and _money(d.get("recorded_tax_alias")) == 0), None)
    equal_alias = next((d for d in docs if _money(d.get("recorded_header_gst")) > 0 and _money(d.get("recorded_tax_alias")) == _money(d.get("recorded_header_gst"))), None)
    conflict = next((d for d in docs if _money(d.get("recorded_header_gst")) > 0 and _money(d.get("recorded_tax_alias")) > 0 and _money(d.get("recorded_tax_alias")) != _money(d.get("recorded_header_gst"))), None)

    if one_side:
        assert _money(one_side.get("document_tax")) == _money(one_side.get("recorded_header_gst"))
    else:
        assert _tax_alias(18, 0) == 18

    if equal_alias:
        assert _money(equal_alias.get("document_tax")) == _money(equal_alias.get("recorded_header_gst"))
    else:
        assert _tax_alias(18, 18) == 18

    if conflict:
        assert conflict.get("document_tax") is None
        conflict_ids = {m.get("source_id") for m in payload["sections"].get("missing_history", [])}
        assert conflict.get("source_id") in conflict_ids
    else:
        assert _tax_alias(18, 20) is None


def test_06_bg_charge_classification_real_or_synthetic(owner_xx, manifests):
    # Module: BG charge commission/other/GST totals should respect uppercase COMMISSION and no double subtraction.
    site_id = manifests["phaud155"]["ids"]["site_id"]
    payload = _req(
        owner_xx,
        "GET",
        "/api/fd-bg-reports/bg-charges",
        200,
        params={"date_from": "2026-01-01", "date_to": "2026-12-31", "site_ids": site_id},
    ).json()
    charges = payload["sections"].get("period_charges", [])
    if charges:
        commission_sum = _money(sum(c.get("charge_amount", 0) for c in charges if str(c.get("type", "")).casefold() == "commission"))
        other_sum = _money(sum(c.get("charge_amount", 0) for c in charges if str(c.get("type", "")).casefold() != "commission"))
        assert _money(payload["sections"]["summary"].get("period_commission")) == commission_sum
        assert _money(payload["sections"]["summary"].get("period_other_charges")) == other_sum
    else:
        synthetic = [
            {"type": "COMMISSION", "amount": 3, "gst": 0.90, "total": 3.90},
            {"type": "other", "amount": 2, "gst": 0, "total": 2.00},
        ]
        commission, other, gst, total = _bg_charge_summary(synthetic)
        assert commission == 3.0
        assert other == 2.0
        assert gst == 0.9
        assert total == 5.9


def test_07_phaud155_loan_nonzero_march_position_states(owner_xx, manifests):
    # Module: PHAUD155 loan principal should be 100 on draw, 60 after repay40, and 0 at final close.
    loan_id = manifests["phaud155"]["ids"]["loan_id"]
    p_draw = _req(owner_xx, "GET", f"/api/loans-v2/{loan_id}/position", 200, params={"as_of": "2026-03-05"}).json()["stats"]
    p_repay = _req(owner_xx, "GET", f"/api/loans-v2/{loan_id}/position", 200, params={"as_of": "2026-03-10"}).json()["stats"]
    p_final = _req(owner_xx, "GET", f"/api/loans-v2/{loan_id}/position", 200, params={"as_of": "2026-03-14"}).json()["stats"]
    assert _money(p_draw.get("principal_outstanding")) == 100.0
    assert _money(p_repay.get("principal_outstanding")) == 60.0
    assert _money(p_final.get("principal_outstanding")) == 0.0
    for cutoff, expected in (("2026-03-05", 100), ("2026-03-10", 60), ("2026-03-14", 0)):
        payload = _req(owner_xx, "GET", "/api/simple-reports/people/lender-interest", params={"date_to": cutoff,
            "site_ids": manifests["phaud155"]["ids"]["site_id"]}).json()
        row = next(r for r in payload["sections"]["positions"] if r["source_id"] == loan_id)
        assert row["principal_outstanding"] == expected


def test_08_phaud155_fd_nonzero_release_rows_and_final_zero(owner_xx, manifests):
    # Module: PHAUD155 funded FD should show release40+interest2+loss1 and never principal 59 in source math.
    ids = manifests["phaud155"]["ids"]
    site_id = ids["site_id"]
    fd_id = ids["fd_funded_id"]
    detail = _req(owner_xx, "GET", f"/api/fd-bg/fd/{fd_id}", 200).json()
    assert _money(detail["fd"].get("principal_remaining")) == 0.0
    movements = detail["cash_movements"]
    m1 = next((m for m in movements if m.get("movement_date") == "2026-01-12"), None)
    assert m1 is not None
    assert _money(m1.get("principal_returned")) == 40.0
    assert _money(m1.get("interest_received")) == 2.0
    assert _money(m1.get("principal_loss")) == 1.0
    assert _money(m1.get("amount")) == 41.0

    phase = _req(owner_xx, "GET", "/api/fd-bg-reports/fd-ledger", 200, params={
        "site_ids": site_id, "date_from": "2026-01-12", "date_to": "2026-01-12"
    }).json()
    assert _money(phase["tiles"].get("net_blocked")) == 60.0
    assert _money(phase["tiles"].get("net_blocked")) != 59.0


def test_09_phaud155_record_only_fd_excluded_from_funded_assets(owner_xx, manifests):
    # Module: record_only FD remains visible but excluded from funded principal asset totals.
    ids = manifests["phaud155"]["ids"]
    payload = _req(
        owner_xx,
        "GET",
        "/api/fd-bg-reports/fd-summary",
        200,
        params={"date_from": "2026-01-01", "date_to": "2026-12-31", "site_ids": ids["site_id"]},
    ).json()
    rows = payload["sections"]["positions"]
    ro = next((r for r in rows if r.get("source_id") == ids["fd_record_only_id"]), None)
    assert ro is not None
    assert ro.get("funding_basis") == "record_only"
    assert _money(ro.get("funded_principal_remaining")) == 0.0
    assert payload["sections"]["summary"].get("record_only_count", 0) >= 1


def test_10_phaud155_bg_lien_60_to_0_dated(owner_xx, manifests):
    # Module: linked BG held_lien must be 60 before lien-change and 0 after dated lien event.
    ids = manifests["phaud155"]["ids"]
    p_before = _req(
        owner_xx,
        "GET",
        "/api/fd-bg-reports/bg-summary",
        200,
        params={"date_from": "2026-01-01", "date_to": "2026-01-13", "site_ids": ids["site_id"]},
    ).json()
    p_after = _req(
        owner_xx,
        "GET",
        "/api/fd-bg-reports/bg-summary",
        200,
        params={"date_from": "2026-01-01", "date_to": "2026-01-14", "site_ids": ids["site_id"]},
    ).json()
    r_before = next((r for r in p_before["sections"]["positions"] if r.get("source_id") == ids["bg_id"]), None)
    r_after = next((r for r in p_after["sections"]["positions"] if r.get("source_id") == ids["bg_id"]), None)
    assert r_before is not None and r_after is not None
    assert _money(r_before.get("held_lien")) == 60.0
    assert _money(r_after.get("held_lien")) == 0.0


def test_11_source_endpoint_scope_and_permission_guards(owner_xx, owner_jo, no_grant_xx, manifests):
    # Module: source detail APIs allow owner in-tenant and deny foreign/no-grant actors.
    ids = manifests["phaud155"]["ids"]
    _req(owner_xx, "GET", f"/api/loans-v2/{ids['loan_id']}", 200)
    _req(owner_xx, "GET", f"/api/fd-bg/fd/{ids['fd_funded_id']}", 200)
    _req(owner_xx, "GET", f"/api/fd-bg/bg/{ids['bg_id']}", 200)

    _req(owner_jo, "GET", f"/api/loans-v2/{ids['loan_id']}", expected=(403, 404))
    _req(owner_jo, "GET", f"/api/fd-bg/fd/{ids['fd_funded_id']}", expected=(403, 404))
    _req(owner_jo, "GET", f"/api/fd-bg/bg/{ids['bg_id']}", expected=(403, 404))
    _req(no_grant_xx, "GET", "/api/reports/financial/receipts-analysis", expected=403,
         params={"from_date": "2029-06-01", "to_date": "2029-06-04"})


def test_12_q15_export_contracts_csv_xlsx_pdf_with_nonzero_rows(owner_xx, manifests):
    # Module: Q15 source report exports should include loan source row with nonzero March values.
    ids = manifests["phaud155"]["ids"]
    report_payload = _req(
        owner_xx,
        "GET",
        "/api/simple-reports/people/lender-interest",
        200,
        params={"date_from": "2026-03-01", "date_to": "2026-03-10", "site_ids": ids["site_id"]},
    ).json()

    row = next((r for r in report_payload["sections"]["positions"] if r.get("source_id") == ids["loan_id"]), None)
    assert row is not None
    assert _money(row.get("period_draws")) == 100.0
    assert _money(row.get("period_principal_paid")) == 40.0

    csv_resp = _req(owner_xx, "POST", "/api/export/report", 200, json={
        "data": report_payload, "report_name": report_payload["report_name"], "format": "csv"
    })
    csv_text = csv_resp.content.decode("utf-8-sig", errors="ignore")
    assert ids["loan_id"] in csv_text

    xlsx_resp = _req(owner_xx, "POST", "/api/export/report", 200, json={
        "data": report_payload, "report_name": report_payload["report_name"], "format": "excel"
    })
    pdf_resp = _req(owner_xx, "POST", "/api/export/report", 200, json={
        "data": report_payload, "report_name": report_payload["report_name"], "format": "pdf"
    })
    assert len(xlsx_resp.content) > 1200
    assert len(pdf_resp.content) > 1200

    with zipfile.ZipFile(io.BytesIO(xlsx_resp.content)) as book:
        strings = book.read("xl/sharedStrings.xml").decode(errors="ignore")
        assert ids["loan_id"] in strings

    text = "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf_resp.content)).pages)
    assert (row.get("loan_no") or "") in text
    assert "Period Draws" in text


@pytest.mark.asyncio
async def test_13_undated_closed_loan_never_infers_later_accrual(monkeypatch):
    import loan_reports
    loan = {"id": "isolated-loan", "company_id": "isolated", "site_id": "site-a", "principal_amount": 100,
        "start_date": "2026-01-01", "interest_contract_version": 2, "status": "CLOSED"}
    async def records(*args, **kwargs):
        return [loan]
    async def sources(*args, **kwargs):
        return {loan["id"]: {"payments": [], "draws": [], "overrides": [], "rate_events": []}}
    monkeypatch.setattr(loan_reports, "complete", records)
    monkeypatch.setattr(loan_reports, "sources_for_loans", sources)
    payload = await loan_reports.loan_report({"company_id": "isolated", "is_owner": True}, end="2026-02-01", statuses="CLOSED")
    row = payload["sections"]["positions"][0]
    assert row["interest_accrued_total"] is None
    assert "closure history missing" in row["history_status"]
    assert payload["sections"]["summary"]["missing_history_count"] == 1


@pytest.mark.asyncio
async def test_14_undated_closed_fd_keeps_supported_principal_and_marks_gap(monkeypatch):
    import instrument_reports
    fd = {"id": "isolated-fd", "company_id": "isolated", "site_id": "site-a", "principal_amount": 100,
        "start_date": "2026-01-01", "maturity_date": "2026-12-31", "funding_basis": "funded", "status": "CLOSED"}
    async def records(name, *args, **kwargs):
        return [fd] if name == "fd_master" else []
    monkeypatch.setattr(instrument_reports, "complete", records)
    payload = await instrument_reports.instrument_report({"company_id": "isolated", "is_owner": True}, end="2026-02-01")
    row = payload["sections"]["positions"][0]
    assert row["status_as_of"] == "MISSING_CLOSE_DATE"
    assert row["funded_principal_remaining"] == 100
    assert payload["sections"]["summary"]["missing_history_count"] == 1
