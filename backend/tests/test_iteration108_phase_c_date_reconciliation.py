import json
import os
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values
from auth_session_helper import login_session


# Iteration 109 verifier: Phase-C date reconciliation, diagnostics integrity, export reconciliation.
BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST_PATH = Path("/app/test_reports/clean_story/manifest.json")
ART_DIR = Path("/app/test_reports/phase_c_dates")
DIAG_MANIFEST_PATH = ART_DIR / "diagnostic_manifest.json"
APPLY_CORRECTIONS = os.environ.get("PHASE_C_APPLY", "0") == "1"


def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


def _login(company_code: str, phone: str) -> requests.Session:
    return login_session(company_code, phone)


def _req(session: requests.Session, method: str, path: str, expected, **kwargs) -> requests.Response:
    resp = session.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    exp = expected if isinstance(expected, tuple) else (expected,)
    assert resp.status_code in exp, f"{method} {path} => {resp.status_code}, expected={exp}, body={resp.text[:700]}"
    return resp


def _load_manifest() -> dict:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def _load_preserved_state(name: str) -> dict:
    original = ART_DIR / f"{name}.original.iter108.json"
    live = ART_DIR / f"{name}.json"
    src = original if original.exists() else live
    assert src.exists(), f"missing preserved artifact: {src}"
    return json.loads(src.read_text(encoding="utf-8"))


def _fetch_bill(session: requests.Session, bill_id: str) -> dict:
    return _req(session, "GET", f"/api/bills/{bill_id}", 200).json()["bill"]


def _fetch_bills_in_range(session: requests.Session, from_date: str, to_date: str) -> list[dict]:
    data = _req(session, "GET", "/api/bills", 200, params={"from_date": from_date, "to_date": to_date, "limit": 500}).json()
    return data.get("bills", [])


def _sum_grand_total(rows: list[dict], site_id: str | None = None) -> float:
    out = 0.0
    for row in rows:
        if site_id and row.get("site_id") != site_id:
            continue
        out += float(row.get("grand_total", row.get("total_amount", 0)) or 0)
    return round(out, 2)


def _ledger(session: requests.Session, party_id: str, from_date: str, to_date: str) -> dict:
    return _req(session, "GET", f"/api/ledgers/{party_id}", 200, params={"from_date": from_date, "to_date": to_date}).json()


def _bank_period(session: requests.Session, bank_id: str, from_date: str, to_date: str) -> dict:
    data = _req(
        session,
        "GET",
        "/api/reports/bank-book",
        200,
        params={"bank_account_id": bank_id, "from_date": from_date, "to_date": to_date},
    ).json()
    rows = data.get("banks", [])
    assert rows, f"bank-book empty for {from_date}..{to_date}"
    return rows[0]


def _stock_rollup(session: requests.Session, manifest: dict) -> dict:
    stocks = _req(session, "GET", "/api/inventory/stock", 200).json().get("stocks", [])
    item_cement = manifest["masters"]["item_cement50"]["id"]
    item_steel = manifest["masters"]["item_steeltmt"]["id"]
    item_sand = manifest["masters"]["item_sand"]["id"]
    site_a = manifest["masters"]["site_a"]["id"]
    site_b = manifest["masters"]["site_b"]["id"]
    c_rows = [s for s in stocks if s.get("item_id") == item_cement]
    st_rows = [s for s in stocks if s.get("item_id") == item_steel]
    sa_rows = [s for s in stocks if s.get("item_id") == item_sand]
    return {
        "cement_a_qty": round(sum(float(s.get("quantity", 0)) for s in c_rows if s.get("site_id") == site_a), 2),
        "cement_b_qty": round(sum(float(s.get("quantity", 0)) for s in c_rows if s.get("site_id") == site_b), 2),
        "cement_total_qty": round(sum(float(s.get("quantity", 0)) for s in c_rows), 2),
        "cement_value": round(sum(float(s.get("value", 0)) for s in c_rows), 2),
        "steel_qty": round(sum(float(s.get("quantity", 0)) for s in st_rows), 2),
        "steel_value": round(sum(float(s.get("value", 0)) for s in st_rows), 2),
        "sand_qty": round(sum(float(s.get("quantity", 0)) for s in sa_rows), 2),
        "sand_value": round(sum(float(s.get("value", 0)) for s in sa_rows), 2),
    }


def _collect_snapshot(dev: requests.Session, manifest: dict) -> dict:
    jan = _fetch_bills_in_range(dev, "2026-01-01", "2026-01-31")
    octo = _fetch_bills_in_range(dev, "2026-10-01", "2026-10-31")
    alltime = _fetch_bills_in_range(dev, "2020-01-01", "2099-12-31")
    suresh = manifest["masters"]["party_suresh26"]["id"]
    farida = manifest["masters"]["party_farida26"]["id"]
    bank_id = manifest["masters"]["bank"]["id"]
    return {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "bills": {
            "jan_ids": [b.get("id") for b in jan],
            "oct_ids": [b.get("id") for b in octo],
            "jan_sum_company": _sum_grand_total(jan),
            "oct_sum_company": _sum_grand_total(octo),
            "alltime_sum_company": _sum_grand_total(alltime),
            "jan_sum_site_a": _sum_grand_total(jan, manifest["masters"]["site_a"]["id"]),
            "oct_sum_site_a": _sum_grand_total(octo, manifest["masters"]["site_a"]["id"]),
            "alltime_sum_site_a": _sum_grand_total(alltime, manifest["masters"]["site_a"]["id"]),
        },
        "ledgers": {
            "suresh_jan": _ledger(dev, suresh, "2026-01-01", "2026-01-31"),
            "suresh_feb": _ledger(dev, suresh, "2026-02-01", "2026-02-28"),
            "farida_jan": _ledger(dev, farida, "2026-01-01", "2026-01-31"),
            "farida_feb": _ledger(dev, farida, "2026-02-01", "2026-02-28"),
        },
        "bank": {
            "jan": _bank_period(dev, bank_id, "2026-01-01", "2026-01-31"),
            "feb": _bank_period(dev, bank_id, "2026-02-01", "2026-02-28"),
            "mar": _bank_period(dev, bank_id, "2026-03-01", "2026-03-31"),
        },
        "stock": _stock_rollup(dev, manifest),
    }


def _find_diag_challans(xx_owner: requests.Session) -> dict:
    tags = ["ITER108-INVALID", "ITER108-LEAP", "ITER108-LEGACY"]
    found = {k: [] for k in tags}
    page = 1
    while page <= 12 and any(len(v) == 0 for v in found.values()):
        rows = _req(
            xx_owner,
            "GET",
            "/api/challans",
            200,
            params={"from_date": "2024-01-01", "to_date": "2026-12-31", "limit": 200, "page": page},
        ).json().get("challans", [])
        if not rows:
            break
        for row in rows:
            rem = (row.get("remarks") or "").strip()
            if rem in found:
                found[rem].append(row)
        page += 1

    assert all(len(rows) <= 1 for rows in found.values()), 'Ambiguous diagnostic fixtures'
    invalid_row = found["ITER108-INVALID"][0] if len(found["ITER108-INVALID"]) == 1 else None
    leap_row = found["ITER108-LEAP"][0] if len(found["ITER108-LEAP"]) == 1 else None
    legacy_row = found["ITER108-LEGACY"][0] if len(found["ITER108-LEGACY"]) == 1 else None

    return {
        "invalid": invalid_row,
        "leap": leap_row,
        "legacy": legacy_row,
    }


def _diag_stock_point(xx_owner: requests.Session, challan: dict) -> dict:
    line = (challan.get("line_items") or [{}])[0]
    stocks = _req(xx_owner, "GET", "/api/inventory/stock", 200).json().get("stocks", [])
    row = next(
        (
            s
            for s in stocks
            if s.get("site_id") == challan.get("site_id")
            and s.get("item_id") == line.get("item_id")
        ),
        None,
    )
    return {
        "site_id": challan.get("site_id"),
        "item_id": line.get("item_id"),
        "expected_line_qty": float(line.get("quantity", 0) or 0),
        "expected_line_amount": float(challan.get("grand_total", challan.get("total_amount", 0)) or 0),
        "stock_qty_before_ui": float((row or {}).get("quantity", 0) or 0),
        "stock_value_before_ui": float((row or {}).get("value", 0) or 0),
    }


@pytest.fixture(scope="module")
def phase_c_context() -> dict:
    ART_DIR.mkdir(parents=True, exist_ok=True)
    manifest = _load_manifest()
    before_state = _load_preserved_state("before_state")
    after_state = _load_preserved_state("after_state")

    jo_code = manifest["company"]["identity"]["actual_code"]
    owner = _login(jo_code, "9000000201")
    meera = _login(jo_code, "9000000202")
    iqbal = _login(jo_code, "9000000203")
    ravi = _login(jo_code, "9000000204")
    dev = _login(jo_code, "9000000208")
    xx_owner = _login("XX0000", "1")

    ids = {
        "a04_bill_id": manifest["events"]["A04_cement_bill"]["bill"]["id"],
        "a10_bill_id": manifest["events"]["A10_steel_bill"]["bill"]["id"],
        "a02_challan_id": manifest["events"]["A02_cement_challan"]["id"],
        "a09_challan_id": manifest["events"]["A09_steel_challan"]["id"],
        "suresh_id": manifest["masters"]["party_suresh26"]["id"],
        "farida_id": manifest["masters"]["party_farida26"]["id"],
        "site_a_id": manifest["masters"]["site_a"]["id"],
        "bank_id": manifest["masters"]["bank"]["id"],
        "iqbal_user_id": manifest["actors"]["Iqbal"]["id"],
        "meera_user_id": manifest["actors"]["Meera"]["id"],
        "ravi_user_id": manifest["actors"]["Ravi"]["id"],
        "mohan_user_id": manifest["actors"]["Mohan"]["id"],
    }

    current_a04 = _fetch_bill(dev, ids["a04_bill_id"])
    current_a10 = _fetch_bill(dev, ids["a10_bill_id"])
    current_metrics = _collect_snapshot(dev, manifest)

    diags = _find_diag_challans(xx_owner)
    invalid_full = None
    if diags["invalid"]:
        invalid_full = _req(xx_owner, "GET", f"/api/challans/{diags['invalid']['id']}", 200).json()["challan"]
    leap_full = _req(xx_owner, "GET", f"/api/challans/{diags['leap']['id']}", 200).json()["challan"] if diags['leap'] else None
    legacy_full = _req(xx_owner, "GET", f"/api/challans/{diags['legacy']['id']}", 200).json()["challan"] if diags['legacy'] else None

    diag_manifest = {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "invalid": ({
            "id": invalid_full["id"],
            "status": invalid_full.get("status"),
            "remarks": invalid_full.get("remarks"),
            "before": _diag_stock_point(xx_owner, invalid_full),
        } if invalid_full else None),
        "leap": {"id": leap_full["id"], "status": leap_full.get("status"), "remarks": leap_full.get("remarks")} if leap_full else None,
        "legacy": {"id": legacy_full["id"], "status": legacy_full.get("status"), "remarks": legacy_full.get("remarks")} if legacy_full else None,
    }
    # Preserve historical diagnostic evidence; current missing trials must not
    # skip unrelated JO2026 date, bank, stock, RBAC and export verification.

    latest = {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "apply_mode": APPLY_CORRECTIONS,
        "a04_bill": current_a04,
        "a10_bill": current_a10,
        "metrics": current_metrics,
    }
    (ART_DIR / "latest_verify_state.iter109.json").write_text(json.dumps(latest, indent=2), encoding="utf-8")

    return {
        "manifest": manifest,
        "ids": ids,
        "sessions": {
            "owner": owner,
            "meera": meera,
            "iqbal": iqbal,
            "ravi": ravi,
            "dev": dev,
            "xx_owner": xx_owner,
        },
        "before": before_state,
        "after": after_state,
        "latest": latest,
        "diag": diag_manifest,
    }


def test_phase_c_fixture_safety_and_immutability(phase_c_context):
    assert APPLY_CORRECTIONS is False, "verify-only run must not set PHASE_C_APPLY=1"

    before = phase_c_context["before"]
    after = phase_c_context["after"]
    assert before["a04_bill"]["bill_date"] == "2026-10-24"
    assert before["a10_bill"]["bill_date"] == "2026-10-24"
    assert after["a04_bill"]["bill_date"] == "2026-01-04"
    assert after["a10_bill"]["bill_date"] == "2026-01-08"


def test_phase_c_authorized_bills_dates_sources_and_amounts(phase_c_context):
    ids = phase_c_context["ids"]
    a04 = phase_c_context["latest"]["a04_bill"]
    a10 = phase_c_context["latest"]["a10_bill"]

    assert a04["id"] == ids["a04_bill_id"]
    assert a10["id"] == ids["a10_bill_id"]
    assert a04["bill_date"] == "2026-01-04"
    assert a10["bill_date"] == "2026-01-08"
    assert a04.get("source_challan_id") == ids["a02_challan_id"]
    assert a10.get("source_challan_id") == ids["a09_challan_id"]
    assert round(float(a04.get("grand_total", 0)), 2) == 48380.00
    assert round(float(a10.get("grand_total", 0)), 2) == 70000.00
    assert round(float(a04["line_items"][0]["quantity"]), 2) == 100.00
    assert round(float(a10["line_items"][0]["quantity"]), 2) == 1000.00


def test_phase_c_frozen_expected_jan_oct_and_dashboard_stats(phase_c_context):
    before = phase_c_context["before"]["metrics"]["bills"]
    after = phase_c_context["after"]["metrics"]["bills"]
    latest = phase_c_context["latest"]["metrics"]["bills"]
    ids = phase_c_context["ids"]
    dev = phase_c_context["sessions"]["dev"]

    # Frozen historical evidence from preserved iteration108 baseline pair.
    assert round(before["jan_sum_company"], 2) == 104000.00
    assert round(before["oct_sum_company"], 2) == 126380.00
    assert round(after["jan_sum_company"], 2) == 222380.00
    assert round(after["oct_sum_company"], 2) == 8000.00
    assert round(after["jan_sum_company"] - before["jan_sum_company"], 2) == 118380.00
    assert round(after["oct_sum_company"] - before["oct_sum_company"], 2) == -118380.00
    assert round(after["jan_sum_site_a"] - before["jan_sum_site_a"], 2) == 118380.00
    assert round(after["oct_sum_site_a"] - before["oct_sum_site_a"], 2) == -118380.00

    # Current external-purchase contract excludes the preserved legacy internal
    # voucher. See memory/PHASE1_INTERNAL_TRANSFER_SCOPE.md; original snapshots
    # above are intentionally unchanged and the excluded source is proven below.
    internal = _fetch_bill(dev, "7e9f45d6-bf1c-408e-b09e-d32d4d3480c0")
    assert internal["document_type"] == "site_to_site"
    assert internal["bill_type"] == "site_transfer_bill"
    assert internal["transfer_id"] == "12265e69-b04d-4817-92e9-944039af45c1"
    assert round(internal["grand_total"], 2) == 8000.00
    assert internal["bill_date"].startswith("2026-10-")
    assert internal["id"] not in latest["oct_ids"]
    assert round(latest["jan_sum_company"], 2) == 222380.00
    assert round(latest["oct_sum_company"], 2) == 0.00
    assert round(latest["alltime_sum_company"], 2) == 222380.00
    assert round(latest["jan_sum_site_a"], 2) == 174380.00
    assert round(latest["oct_sum_site_a"], 2) == 0.00
    assert round(latest["alltime_sum_site_a"], 2) == 174380.00

    jan_company_stats = _req(
        dev,
        "GET",
        "/api/dashboard/stats",
        200,
        params={"from_date": "2026-01-01", "to_date": "2026-01-31"},
    ).json()
    oct_company_stats = _req(
        dev,
        "GET",
        "/api/dashboard/stats",
        200,
        params={"from_date": "2026-10-01", "to_date": "2026-10-31"},
    ).json()
    jan_site_stats = _req(
        dev,
        "GET",
        "/api/dashboard/stats",
        200,
        params={
            "from_date": "2026-01-01",
            "to_date": "2026-01-31",
            "site_ids": ids["site_a_id"],
        },
    ).json()
    oct_site_stats = _req(
        dev,
        "GET",
        "/api/dashboard/stats",
        200,
        params={
            "from_date": "2026-10-01",
            "to_date": "2026-10-31",
            "site_ids": ids["site_a_id"],
        },
    ).json()

    assert round(float(jan_company_stats["bills"]["total_amount"]), 2) == 222380.00
    assert round(float(oct_company_stats["bills"]["total_amount"]), 2) == 0.00
    assert round(float(jan_site_stats["bills"]["total_amount"]), 2) == 174380.00
    assert round(float(oct_site_stats["bills"]["total_amount"]), 2) == 0.00

    # Keep the known transfer-generated October bill out-of-scope but visible.
    assert "7e9f45d6-bf1c-408e-b09e-d32d4d3480c0" in set(after["oct_ids"])
    for start, end, expected in [("2026-01-01", "2026-01-31", 222380.00),
                                 ("2026-10-01", "2026-10-31", 0.00)]:
        pack = _req(dev, "GET", "/api/kpi/pack", 200,
                    params={"from_date": start, "to_date": end}).json()
        assert round(float(pack["bills"]["total_amount"]), 2) == expected
        assert all(row["id"] != internal["id"] for row in pack["activities"])


def test_phase_c_ledger_bank_stock_invariants(phase_c_context):
    after = phase_c_context["latest"]["metrics"]
    s_jan = after["ledgers"]["suresh_jan"]
    s_feb = after["ledgers"]["suresh_feb"]
    f_jan = after["ledgers"]["farida_jan"]
    f_feb = after["ledgers"]["farida_feb"]

    jan_entries = s_jan["entries"]
    assert jan_entries[0]["date"] == "2026-01-02"
    assert round(float(jan_entries[0]["balance"]), 2) == -10000.00
    assert round(float(s_jan["summary"]["closing_balance"]), 2) == 18380.00
    assert round(float(s_feb["summary"]["opening_balance"]), 2) == 18380.00

    assert round(float(f_jan["summary"]["closing_balance"]), 2) == 76000.00
    assert round(float(f_feb["summary"]["opening_balance"]), 2) == 76000.00

    jan = after["bank"]["jan"]
    feb = after["bank"]["feb"]
    mar = after["bank"]["mar"]
    assert round(float(jan["closing_balance"]), 2) == 565600.00
    assert round(float(feb["closing_balance"]), 2) == 528100.00
    assert round(float(mar["closing_balance"]), 2) == 528100.00

    stock = after["stock"]
    assert stock["cement_a_qty"] == 50.00
    assert stock["cement_b_qty"] == 15.00
    assert stock["cement_value"] == 26000.00
    assert stock["steel_qty"] == 1450.00
    assert stock["steel_value"] == 106000.00
    assert stock["sand_qty"] == 200.00
    assert stock["sand_value"] == 20000.00


def test_phase_c_meera_audit_before_after_date_evidence(phase_c_context):
    owner = phase_c_context["sessions"]["owner"]
    ids = phase_c_context["ids"]

    expected = {
        ids["a04_bill_id"]: ("2026-10-24", "2026-01-04"),
        ids["a10_bill_id"]: ("2026-10-24", "2026-01-08"),
    }
    for bill_id, (old_date, new_date) in expected.items():
        logs = _req(
            owner,
            "GET",
            "/api/audit-logs",
            200,
            params={
                "entity_type": "bill",
                "entity_id": bill_id,
                "user_id": ids["meera_user_id"],
                "from_date": "2026-10-25",
                "limit": 200,
            },
        ).json().get("logs", [])
        matched = [
            log
            for log in logs
            if log.get("action") == "update"
            and (log.get("before_data") or {}).get("bill_date") == old_date
            and (log.get("after_data") or {}).get("bill_date") == new_date
        ]
        assert matched, f"missing Meera audit before/after bill_date evidence for {bill_id}"


def test_phase_c_checker_identity_and_actor_source_integrity(phase_c_context):
    ids = phase_c_context["ids"]
    latest = phase_c_context["latest"]
    dev = phase_c_context["sessions"]["dev"]

    for bill in [latest["a04_bill"], latest["a10_bill"]]:
        assert bill.get("checked_status") == "checked"
        assert bill.get("checked_by") == ids["iqbal_user_id"]
        assert bill.get("created_by") == ids["meera_user_id"]

    a02 = _req(dev, "GET", f"/api/challans/{ids['a02_challan_id']}", 200).json()["challan"]
    a09 = _req(dev, "GET", f"/api/challans/{ids['a09_challan_id']}", 200).json()["challan"]
    assert a02.get("created_by") == ids["ravi_user_id"]
    assert a09.get("created_by") == ids["ravi_user_id"]

    tr_id = phase_c_context["manifest"]["events"]["A05_transfer"]["id"]
    # This preserved auditor designation lacks site_transfer_view. Its real
    # denial must remain evidence, not be hidden with an owner-token alias.
    _req(dev, "GET", f"/api/site-transfers/{tr_id}", 403)
    transfer = _req(phase_c_context["sessions"]["owner"], "GET",
                    f"/api/site-transfers/{tr_id}", 200).json().get("transfer", {})
    assert transfer.get("created_by") == ids["mohan_user_id"]


def test_phase_c_conversion_contracts_with_existing_diagnostics_only(phase_c_context):
    xx = phase_c_context["sessions"]["xx_owner"]
    diag = phase_c_context["diag"]

    present = [d for d in [diag.get("invalid"), diag.get("leap"), diag.get("legacy")] if d]
    diag_ids = [d["id"] for d in present]
    assert len(set(diag_ids)) == len(diag_ids)

    if not diag.get("invalid"):
        cleanup = json.loads(Path('/app/test_reports/cleanup160_reviewed_plan.json').read_text())
        removed = [r for r in cleanup['rows'] if r['collection'] == 'challans' and r['disposition'] == 'DELETE']
        assert removed, 'Diagnostics missing without explicit cleanup evidence'
        pytest.skip("Only disposable ITER108 conversion diagnostic removed by approved cleanup160")

    invalid_id = diag["invalid"]["id"]
    before = _req(xx, "GET", f"/api/challans/{invalid_id}", 200).json()["challan"]

    bad_bodies = [
        {"bill_date": "2026-13-40"},
        {"bill_date": "", "due_date": None},
        {"bill_date": "2026-01-10", "due_date": "2026-01-09"},
        {"bill_date": 20260110},
        {"bill_date": "2026-01-10", "unexpected": "x"},
    ]
    for body in bad_bodies:
        _req(xx, "POST", f"/api/challans/{invalid_id}/convert-to-bill", 422, json=body)

    after = _req(xx, "GET", f"/api/challans/{invalid_id}", 200).json()["challan"]
    assert after.get("status") in {"submitted", "converted"}

    bills = _req(
        xx,
        "GET",
        "/api/bills",
        200,
        params={"from_date": "2024-01-01", "to_date": "2026-12-31", "limit": 500},
    ).json().get("bills", [])
    source_bills = [b for b in bills if b.get("source_challan_id") == invalid_id]
    if after.get("status") == "submitted":
        assert not source_bills
    else:
        assert len(source_bills) == 1


def _extract_xlsx_rows(xlsx_bytes: bytes) -> list[tuple]:
    from openpyxl import load_workbook

    wb = load_workbook(filename=BytesIO(xlsx_bytes), data_only=False)
    ws = wb.active
    out = []
    for row in ws.iter_rows(min_row=1, max_row=min(ws.max_row, 300)):
        out.append(tuple(cell.value for cell in row))
    return out


def _extract_pdf_text(pdf_bytes: bytes) -> str:
    pypdf = pytest.importorskip("pypdf")
    reader = pypdf.PdfReader(BytesIO(pdf_bytes))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def test_phase_c_exports_reconcile_dates_balances_and_farida_value(phase_c_context):
    dev = phase_c_context["sessions"]["dev"]
    ids = phase_c_context["ids"]

    # Suresh Jan exports
    su_jan_xlsx = _req(
        dev,
        "GET",
        f"/api/ledgers/{ids['suresh_id']}/export/excel",
        200,
        params={"from_date": "2026-01-01", "to_date": "2026-01-31"},
    )
    su_jan_pdf = _req(
        dev,
        "GET",
        f"/api/ledgers/{ids['suresh_id']}/export/pdf",
        200,
        params={"from_date": "2026-01-01", "to_date": "2026-01-31"},
    )

    jan_rows = _extract_xlsx_rows(su_jan_xlsx.content)
    jan_text = "\n".join(" | ".join(str(x) for x in row if x is not None) for row in jan_rows)
    assert "2026-01-02" in jan_text
    assert "2026-01-04" in jan_text
    assert "2026-01-07" in jan_text
    assert "-10000" in jan_text or "-10,000" in jan_text
    assert "18380" in jan_text or "18,380" in jan_text

    jan_pdf_text = _extract_pdf_text(su_jan_pdf.content)
    assert "2026-01-02" in jan_pdf_text
    assert "2026-01-04" in jan_pdf_text
    assert "2026-01-07" in jan_pdf_text
    assert "18,380.00" in jan_pdf_text or "18380.00" in jan_pdf_text

    # Suresh Feb exports (opening/closing must stay 18380)
    su_feb_xlsx = _req(
        dev,
        "GET",
        f"/api/ledgers/{ids['suresh_id']}/export/excel",
        200,
        params={"from_date": "2026-02-01", "to_date": "2026-02-28"},
    )
    feb_rows = _extract_xlsx_rows(su_feb_xlsx.content)
    feb_text = "\n".join(" | ".join(str(x) for x in row if x is not None) for row in feb_rows)
    assert "18380" in feb_text or "18,380" in feb_text

    # Farida Jan exports (must include 76000 closing)
    fa_jan_xlsx = _req(
        dev,
        "GET",
        f"/api/ledgers/{ids['farida_id']}/export/excel",
        200,
        params={"from_date": "2026-01-01", "to_date": "2026-01-31"},
    )
    fa_rows = _extract_xlsx_rows(fa_jan_xlsx.content)
    fa_text = "\n".join(" | ".join(str(x) for x in row if x is not None) for row in fa_rows)
    assert "2026-01-08" in fa_text
    assert "2026-01-10" in fa_text
    assert "76000" in fa_text or "76,000" in fa_text


def test_phase_c_formula_prevention_controlled_fixture():
    import xlsxwriter
    from openpyxl import load_workbook

    output = BytesIO()
    wb = xlsxwriter.Workbook(output, {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False})
    ws = wb.add_worksheet("Guard")
    payloads = ["=2+3", "+SUM(1,2)", "-10+5", "@cmd"]
    for i, val in enumerate(payloads):
        ws.write(i, 0, val)
    wb.close()
    output.seek(0)

    chk = load_workbook(filename=output, data_only=False).active
    for i, original in enumerate(payloads, start=1):
        c = chk.cell(row=i, column=1)
        assert c.value == original
        assert c.data_type != "f", f"formula interpreted unexpectedly for '{original}'"
