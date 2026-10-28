"""FU1750 full175 report contracts: strict source-derived assertions + campaign175 evidence."""

from __future__ import annotations

import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest
import requests
from dotenv import dotenv_values


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
ROOT = Path("/app")
FULL175_DIR = ROOT / "test_reports" / "full175"
CAMPAIGN175_PATH = FULL175_DIR / "campaign175.json"
MANIFEST_PATH = FULL175_DIR / "manifest.json"
COVERAGE_PATH = ROOT / "test_reports" / "report_175_coverage.json"
PROC_PATH = FULL175_DIR / "procurement_stock.json"
PAYROLL_PATH = FULL175_DIR / "payroll_cash_roles.json"
FIN_PATH = FULL175_DIR / "finance_receipts.json"
WORK_PATH = FULL175_DIR / "work_operations.json"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def _save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _safe_json(resp: requests.Response) -> Any:
    try:
        return resp.json()
    except Exception:
        return {"raw": resp.text[:3000]}


def _new_session(token: str | None = None) -> requests.Session:
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    if token:
        s.headers.update({"Authorization": f"Bearer {token}"})
    return s


def _login(company_code: str, phone: str) -> requests.Session:
    from auth_session_helper import login_session
    return login_session(company_code, phone)


def _money(v: Any) -> float:
    return round(float(v or 0), 2)


def _get_dict(payload: dict[str, Any], *path: str) -> dict[str, Any]:
    cur: Any = payload
    for p in path:
        if not isinstance(cur, dict):
            return {}
        cur = cur.get(p)
    return cur if isinstance(cur, dict) else {}


def _get_list(payload: dict[str, Any], *path: str) -> list[Any]:
    cur: Any = payload
    for p in path:
        if not isinstance(cur, dict):
            return []
        cur = cur.get(p)
    return cur if isinstance(cur, list) else []


def _as_empty_for_cross_company(payload: Any) -> bool:
    if isinstance(payload, dict):
        for key in ("data", "rows", "table", "positions", "staff", "payments", "bills", "banks"):
            val = payload.get(key)
            if isinstance(val, list) and len(val) == 0:
                return True
        sections = payload.get("sections")
        if isinstance(sections, dict):
            for v in sections.values():
                if isinstance(v, list) and len(v) == 0:
                    return True
    return False


def _export_checks(owner: requests.Session, report_name: str, payload: Any) -> dict[str, Any]:
    out: dict[str, Any] = {
        "excel": {"status": "not_executed", "bytes": 0},
        "pdf": {"status": "not_executed", "bytes": 0},
    }
    if not isinstance(payload, dict):
        return out

    for fmt in ("excel", "pdf"):
        r = owner.post(
            f"{BASE_URL}/api/export/report",
            json={"report_name": report_name[:120], "data": payload, "format": fmt},
            timeout=180,
        )
        if r.status_code != 200:
            out[fmt] = {"status": "failed", "status_code": r.status_code, "bytes": len(r.content)}
            continue

        if fmt == "excel":
            ok = False
            try:
                with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
                    ok = any(name.endswith(".xml") for name in zf.namelist())
            except Exception:
                ok = False
            out[fmt] = {"status": "pass" if ok else "failed", "bytes": len(r.content)}
        else:
            pdf_ok = r.content.startswith(b"%PDF") and len(r.content) > 100
            out[fmt] = {"status": "pass" if pdf_ok else "failed", "bytes": len(r.content)}
    return out


def _contract_q01(owner: requests.Session, route: str, base_params: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    checks: list[dict[str, Any]] = []

    feb = dict(base_params)
    feb["to_date"] = "2026-02-28"
    feb["date_to"] = "2026-02-28"
    rf = owner.get(f"{BASE_URL}{route}", params=feb, timeout=120)
    pf = _safe_json(rf) if rf.status_code == 200 else {}
    tf = _get_dict(pf, "tiles")
    checks.append({"name": "Q01_feb_supplier_liability", "expected": 140.0, "observed": _money(tf.get("supplier_liability")), "pass": _money(tf.get("supplier_liability")) == 140.0})
    checks.append({"name": "Q01_feb_held_retention", "expected": 100.0, "observed": _money(tf.get("held_retention")), "pass": _money(tf.get("held_retention")) == 100.0})

    apr = dict(base_params)
    apr["to_date"] = "2026-04-30"
    apr["date_to"] = "2026-04-30"
    ra = owner.get(f"{BASE_URL}{route}", params=apr, timeout=120)
    pa = _safe_json(ra) if ra.status_code == 200 else {}
    ta = _get_dict(pa, "tiles")
    checks.append({"name": "Q01_apr_payable_now", "expected": 0.0, "observed": _money(ta.get("payable_now")), "pass": _money(ta.get("payable_now")) == 0.0})
    checks.append({"name": "Q01_apr_supplier_liability", "expected": 120.0, "observed": _money(ta.get("supplier_liability")), "pass": _money(ta.get("supplier_liability")) == 120.0})

    return checks, {"feb": rf.status_code, "apr": ra.status_code}


def _contract_q22(payload: dict[str, Any]) -> list[dict[str, Any]]:
    t = _get_dict(payload, "tiles")
    return [
        {"name": "Q22_total_paid", "expected": 2290.01, "observed": _money(t.get("total_paid")), "pass": _money(t.get("total_paid")) == 2290.01},
        {"name": "Q22_cash_paid", "expected": 30.0, "observed": _money(t.get("cash_paid")), "pass": _money(t.get("cash_paid")) == 30.0},
        {"name": "Q22_bank_paid", "expected": 2260.01, "observed": _money(t.get("bank_paid")), "pass": _money(t.get("bank_paid")) == 2260.01},
        {"name": "Q22_count", "expected": 13, "observed": int(t.get("count", 0) or 0), "pass": int(t.get("count", 0) or 0) == 13},
    ]


def _contract_f04(payload: dict[str, Any]) -> list[dict[str, Any]]:
    s = _get_dict(payload, "sections", "summary")
    return [
        {"name": "F04_period_gross", "expected": 1000.0, "observed": _money(s.get("verified_period_gross_net")), "pass": _money(s.get("verified_period_gross_net")) == 1000.0},
        {"name": "F04_cash_received", "expected": 970.0, "observed": _money(s.get("verified_period_cash_received")), "pass": _money(s.get("verified_period_cash_received")) == 970.0},
        {"name": "F04_deduction_expense", "expected": 10.0, "observed": _money(s.get("verified_period_deduction_expense")), "pass": _money(s.get("verified_period_deduction_expense")) == 10.0},
        {"name": "F04_recoverable_gst", "expected": 20.0, "observed": _money(s.get("verified_recoverable_gst")), "pass": _money(s.get("verified_recoverable_gst")) == 20.0},
    ]


def _contract_r01(payload: dict[str, Any], loan_id: str) -> list[dict[str, Any]]:
    row = next((r for r in _get_list(payload, "rows") if r.get("id") == loan_id), {})
    return [
        {"name": "R01_closing_principal", "expected": 800.0, "observed": _money(row.get("closing_principal")), "pass": _money(row.get("closing_principal")) == 800.0},
        {"name": "R01_interest_cash", "expected": 80.0, "observed": _money(row.get("period_interest_cash")), "pass": _money(row.get("period_interest_cash")) == 80.0},
    ]


def _contract_r02(payload: dict[str, Any], treasury_bank: str) -> list[dict[str, Any]]:
    row = next((r for r in _get_list(payload, "banks") if r.get("bank_id") == treasury_bank), {})
    return [
        {"name": "R02_opening_introduced", "expected": 50000.0, "observed": _money(row.get("opening_introduced")), "pass": _money(row.get("opening_introduced")) == 50000.0},
        {"name": "R02_total_debit", "expected": 1571.01, "observed": _money(row.get("total_debit")), "pass": _money(row.get("total_debit")) == 1571.01},
        {"name": "R02_total_credit", "expected": 7312.0, "observed": _money(row.get("total_credit")), "pass": _money(row.get("total_credit")) == 7312.0},
        {"name": "R02_closing_balance", "expected": 55740.99, "observed": _money(row.get("closing_balance")), "pass": _money(row.get("closing_balance")) == 55740.99},
    ]


def _contract_s03(payload: dict[str, Any]) -> list[dict[str, Any]]:
    s = _get_dict(payload, "sections", "summary")
    return [
        {"name": "S03_total_salary_due", "expected": 144.21, "observed": _money(s.get("total_salary_due")), "pass": _money(s.get("total_salary_due")) == 144.21},
        {"name": "S03_period_salary_cost", "expected": 150.0, "observed": _money(s.get("period_salary_cost")), "pass": _money(s.get("period_salary_cost")) == 150.0},
        {"name": "S03_total_advance", "expected": 30.0, "observed": _money(s.get("total_advance")), "pass": _money(s.get("total_advance")) == 30.0},
    ]


def _row_by_item(payload: dict[str, Any], item_name: str) -> dict[str, Any]:
    return next((r for r in _get_list(payload, "data") if isinstance(r, dict) and r.get("item_name") == item_name), {})


def _row_by_stage(payload: dict[str, Any], stage_name: str, item_name: str) -> dict[str, Any]:
    for stage in _get_list(payload, "data"):
        if stage.get("stage_name") == stage_name and "top_short" in stage:
            item = next((row for row in stage["top_short"] if row.get("item") == item_name), None)
            if item:
                return {**item, "required_qty": item["need"], "available_qty": item["stock"], "gap_qty": item["gap"]}
    return next(
        (
            r
            for r in _get_list(payload, "data")
            if isinstance(r, dict) and r.get("stage_name") == stage_name and r.get("item_name") == item_name
        ),
        {},
    )


def _row_by_month(payload: dict[str, Any], month: int) -> dict[str, Any]:
    return next((r for r in _get_list(payload, "data") if isinstance(r, dict) and int(r.get("month", -1)) == month), {})


def _wp_contracts(row_id: str, payload: dict[str, Any]) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []
    if row_id == "WPS1":
        r = _row_by_item(payload, "Full175 Cement")
        checks += [
            {"name": "WPS1_planned_requirement", "expected": 50.0, "observed": _money(r.get("planned_requirement")), "pass": _money(r.get("planned_requirement")) == 50.0},
            {"name": "WPS1_target_requirement", "expected": 75.0, "observed": _money(r.get("target_requirement")), "pass": _money(r.get("target_requirement")) == 75.0},
            {"name": "WPS1_executed_total_distinct", "expected": 28.0, "observed": _money(r.get("executed_so_far")), "pass": _money(r.get("executed_so_far")) == 28.0},
            {"name": "WPS1_stock_remaining_distinct", "expected": 57.0, "observed": _money(r.get("current_stock")), "pass": _money(r.get("current_stock")) == 57.0},
        ]
    elif row_id == "WPS2":
        r = _row_by_item(payload, "Full175 Cement")
        checks += [
            {"name": "WPS2_need_next_window", "expected": 30.0, "observed": _money(r.get("need_next_window")), "pass": _money(r.get("need_next_window")) == 30.0},
            {"name": "WPS2_net_short_nonfictitious", "expected": 0.0, "observed": _money(r.get("net_short")), "pass": _money(r.get("net_short")) == 0.0},
        ]
    elif row_id == "WPS3":
        r = _row_by_stage(payload, "F175 WP Stage Main", "Full175 Cement")
        checks += [
            {"name": "WPS3_stage_required", "expected": 72.0, "observed": _money(r.get("required_qty")), "pass": _money(r.get("required_qty")) == 72.0},
            {"name": "WPS3_stage_available", "expected": 57.0, "observed": _money(r.get("available_qty")), "pass": _money(r.get("available_qty")) == 57.0},
            {"name": "WPS3_stage_gap", "expected": -15.0, "observed": _money(r.get("gap_qty")), "pass": _money(r.get("gap_qty")) == -15.0},
        ]
    elif row_id == "WPS4":
        m2 = _row_by_month(payload, 2)
        m3 = _row_by_month(payload, 3)
        m5 = _row_by_month(payload, 5)
        checks += [
            {"name": "WPS4_month2_actual_consumption", "expected": 0.0, "observed": _money(m2.get("actual_consumption")), "pass": _money(m2.get("actual_consumption")) == 0.0},
            {"name": "WPS4_month3_actual_consumption", "expected": 250.0, "equation": "(30 issued - 5 returned) units * 10 rupees/unit", "observed": _money(m3.get("actual_consumption")), "pass": _money(m3.get("actual_consumption")) == 250.0},
            {"name": "WPS4_month5_actual_consumption", "expected": 30.0, "equation": "3 units * 10 rupees/unit", "observed": _money(m5.get("actual_consumption")), "pass": _money(m5.get("actual_consumption")) == 30.0},
        ]
    elif row_id == "WPS5":
        r = _row_by_item(payload, "Full175 Cement")
        checks += [
            {"name": "WPS5_future_need", "expected": 47.0, "observed": _money(r.get("future_need")), "pass": _money(r.get("future_need")) == 47.0},
            {"name": "WPS5_excess_qty", "expected": 10.0, "observed": _money(r.get("excess_qty")), "pass": _money(r.get("excess_qty")) == 10.0},
        ]
    elif row_id == "WPT1":
        r = next((x for x in _get_list(payload, "data") if x.get("stage_name") == "F175 WP Stage Main"), {})
        checks += [
            {"name": "WPT1_planned_pct", "expected": 100.0, "observed": _money(r.get("planned_till_pct")), "pass": _money(r.get("planned_till_pct")) == 100.0},
            {"name": "WPT1_achieved_pct", "expected": 45.0, "observed": _money(r.get("achieved_till_pct")), "pass": _money(r.get("achieved_till_pct")) == 45.0},
            {"name": "WPT1_gap_pct", "expected": -55.0, "observed": _money(r.get("gap_pct")), "pass": _money(r.get("gap_pct")) == -55.0},
        ]
    elif row_id == "WPT2":
        r = next((x for x in _get_list(payload, "data") if x.get("stage_name") == "F175 WP Stage Main"), {})
        checks += [
            {"name": "WPT2_slip_pct", "expected": -15.0, "observed": _money(r.get("slip_pct")), "pass": _money(r.get("slip_pct")) == -15.0},
            {"name": "WPT2_next_month_target", "expected": 40.0, "observed": _money(r.get("next_month_target")), "pass": _money(r.get("next_month_target")) == 40.0},
        ]
    elif row_id == "WPM1":
        u = _row_by_stage(payload, "Unstaged", "Full175 Cement")
        m = _row_by_stage(payload, "F175 WP Stage Main", "Full175 Cement")
        checks += [
            {"name": "WPM1_unstaged_executed_qty", "expected": 25.0, "observed": _money(u.get("executed_qty")), "pass": _money(u.get("executed_qty")) == 25.0},
            {"name": "WPM1_mainstage_target_qty", "expected": 75.0, "observed": _money(m.get("target_qty")), "pass": _money(m.get("target_qty")) == 75.0},
            {"name": "WPM1_mainstage_executed_qty", "expected": 3.0, "observed": _money(m.get("executed_qty")), "pass": _money(m.get("executed_qty")) == 3.0},
        ]
    elif row_id == "WPM2":
        r = _row_by_item(payload, "Full175 Cement")
        stages = r.get("stages") or {}
        checks += [
            {"name": "WPM2_unstaged_qty", "expected": 25.0, "observed": _money(stages.get("Unstaged")), "pass": _money(stages.get("Unstaged")) == 25.0},
            {"name": "WPM2_mainstage_qty", "expected": 3.0, "observed": _money(stages.get("F175 WP Stage Main")), "pass": _money(stages.get("F175 WP Stage Main")) == 3.0},
            {"name": "WPM2_total_qty", "expected": 28.0, "observed": _money(r.get("total_qty")), "pass": _money(r.get("total_qty")) == 28.0},
        ]
    elif row_id == "WPM3":
        m5 = _row_by_month(payload, 5)
        m10 = _row_by_month(payload, 10)
        checks += [
            {"name": "WPM3_month5_executed", "expected": 30.0, "observed": _money(m5.get("executed_consumption")), "pass": _money(m5.get("executed_consumption")) == 30.0},
            {"name": "WPM3_month10_executed", "expected": 0.0, "observed": _money(m10.get("executed_consumption")), "pass": _money(m10.get("executed_consumption")) == 0.0},
        ]
    return checks


@pytest.mark.full175
def test_full175_report_contracts_and_campaign175_evidence():
    manifest = _load_json(MANIFEST_PATH, {})
    coverage = _load_json(COVERAGE_PATH, {})
    _ = _load_json(PROC_PATH, {})
    _ = _load_json(PAYROLL_PATH, {})
    _ = _load_json(FIN_PATH, {})
    _ = _load_json(WORK_PATH, {})

    assert coverage.get("entries"), "report_175_coverage.json entries missing"

    company_code = manifest.get("company", {}).get("company_code")
    owner_phone = manifest.get("company", {}).get("owner_phone")
    assert company_code == "FU1750", "Must run against FU1750 cached auth campaign"
    assert owner_phone == "9017532522", "Owner phone drifted"

    owner = _login(company_code, owner_phone)
    cross_company = _login("XX0000", "1")

    masters = manifest.get("masters", {})
    site_a = masters.get("F175A", {}).get("id")
    site_b = masters.get("F175B", {}).get("id")
    supplier_id = masters.get("supplier", {}).get("id")
    treasury_bank = masters.get("treasury_bank", {}).get("id") or masters.get("bank", {}).get("id")
    finance_src = manifest.get("sources", {}).get("finance_receipts", {})
    payroll_staff = _load_json(PAYROLL_PATH, {}).get("ids", {}).get("payroll_staff_id")
    loan_id = finance_src.get("loan_id")

    assert all([site_a, site_b, supplier_id, treasury_bank]), "Manifest missing site/supplier/bank IDs"

    base_params = {
        "from_date": "2026-01-01",
        "to_date": "2026-12-31",
        "date_from": "2026-01-01",
        "date_to": "2026-12-31",
        "site_ids": f"{site_a},{site_b}",
        "site_id": site_a,
        "sites": f"{site_a},{site_b}",
        "party_id": supplier_id,
        "party_ids": supplier_id,
        "bank_account_id": treasury_bank,
    }
    if payroll_staff:
        base_params["staff_id"] = payroll_staff
    if loan_id:
        base_params["loan_id"] = loan_id

    contract_ids = {
        "Q01",
        "Q22",
        "F04",
        "R01",
        "R02",
        "S03",
        "WPS1",
        "WPS2",
        "WPS3",
        "WPS4",
        "WPS5",
        "WPT1",
        "WPT2",
        "WPM1",
        "WPM2",
        "WPM3",
    }

    rows: list[dict[str, Any]] = []
    for entry in coverage.get("entries", []):
        rid = entry.get("id")
        route = entry.get("mapped_route")
        if not rid or not route:
            continue

        params = dict(base_params)
        if rid == "Q22":
            # This oracle is company-wide. A supplier-only query must NOT be
            # compared with totals that include payroll, advances and loans.
            params = {"date_from": "2026-01-01", "date_to": "2026-12-31"}
        if "{party_id}" in route and supplier_id:
            route = route.replace("{party_id}", supplier_id)

        response = owner.get(f"{BASE_URL}{route}", params=params, timeout=180)
        payload = _safe_json(response)

        exact_assertions: list[dict[str, Any]] = []
        blockers: list[str] = []
        status = "NOT_RUN"
        expected_note = "No source-journal contract implemented for this report ID"
        export_checks = {"excel": "not_executed", "pdf": "not_executed"}

        if response.status_code >= 500:
            status = "FAILED"
            blockers.append(f"HTTP {response.status_code}")
        elif response.status_code in (401, 403):
            status = "BLOCKED"
            blockers.append(f"Access denied HTTP {response.status_code}")
        elif rid not in contract_ids:
            status = "BLOCKED"
            blockers.append("No independent source-derived equation available in current FU1750 journals for this specific report")
        else:
            expected_note = "Source-derived contract assertions executed"
            if rid == "Q01":
                exact_assertions, date_probe = _contract_q01(owner, route, params)
                exact_assertions.append({"name": "Q01_date_probe_status", "expected": {"feb": 200, "apr": 200}, "observed": date_probe, "pass": date_probe == {"feb": 200, "apr": 200}})
            elif rid == "Q22":
                exact_assertions = _contract_q22(payload)
            elif rid == "F04":
                exact_assertions = _contract_f04(payload)
            elif rid == "R01":
                exact_assertions = _contract_r01(payload, loan_id or "")
            elif rid == "R02":
                exact_assertions = _contract_r02(payload, treasury_bank)
            elif rid == "S03":
                exact_assertions = _contract_s03(payload)
            elif rid.startswith("WP"):
                exact_assertions = _wp_contracts(rid, payload)

            export_detail = _export_checks(owner, f"FU1750 {rid}", payload)
            export_checks = {
                "excel": export_detail["excel"]["status"],
                "pdf": export_detail["pdf"]["status"],
            }
            export_ok = export_checks["excel"] == "pass" and export_checks["pdf"] == "pass"

            all_pass = bool(exact_assertions) and all(bool(c.get("pass")) for c in exact_assertions)
            if all_pass and export_ok:
                status = "PASSED"
            else:
                status = "FAILED"
                if not all_pass:
                    failed = [c.get("name") for c in exact_assertions if not c.get("pass")]
                    blockers.append(f"Assertion mismatch: {failed}")
                if not export_ok:
                    blockers.append(f"Export parse failed: {export_checks}")

        # Scope checks (positive A/B + cross-company) for contracted rows only.
        scope_checks: dict[str, Any] = {
            "site_a_only": "not_executed",
            "site_b_only": "not_executed",
            "wrong_company": "not_executed",
        }
        if rid in contract_ids:
            p_a = dict(params)
            p_a["site_ids"] = site_a
            p_a["site_id"] = site_a
            p_a["sites"] = site_a
            a = owner.get(f"{BASE_URL}{route}", params=p_a, timeout=120)
            scope_checks["site_a_only"] = a.status_code == 200

            p_b = dict(params)
            p_b["site_ids"] = site_b
            p_b["site_id"] = site_b
            p_b["sites"] = site_b
            b = owner.get(f"{BASE_URL}{route}", params=p_b, timeout=120)
            scope_checks["site_b_only"] = b.status_code == 200

            x = cross_company.get(f"{BASE_URL}{route}", params=params, timeout=120)
            xp = _safe_json(x)
            scope_checks["wrong_company"] = x.status_code in (401, 403, 404) or _as_empty_for_cross_company(xp)

        rows.append(
            {
                "id": rid,
                "route": route,
                "journey_source_ids": [
                    manifest.get("sources", {}).get("bill", {}).get("id"),
                    finance_src.get("loan_id"),
                    finance_src.get("govt_receipt_id"),
                ],
                "expected": {"note": expected_note},
                "observed": {
                    "status_code": response.status_code,
                    "top_level_keys": list(payload.keys())[:20] if isinstance(payload, dict) else ["non_json"],
                    "preview": str(payload)[:500],
                },
                "exact_assertions": exact_assertions,
                "required_lifecycle_stages": ["before", "partial", "settled", "reversed"],
                "verified_lifecycle_stages": [],
                "date_boundaries": {"from": "2026-01-01", "to": "2026-12-31"},
                "scope_checks": scope_checks,
                "export_checks": export_checks,
                "ui_checks": {"implemented_route_ui": "not_executed_this_iteration"},
                "response_timings": {"ms": None},
                "status": status,
                "backend_equations_passed": bool(exact_assertions) and all(check["pass"] for check in exact_assertions),
                "full_journey_verified": False,
                "blockers": blockers,
            }
        )

    out = {"generated_at": _now(), "total": len(rows), "rows": rows,
           "full175_certified": False,
           "backend_amount_report_count": sum(row["backend_equations_passed"] for row in rows),
           "full_journey_verified_count": 0}
    _save_json(CAMPAIGN175_PATH, out)

    assert len(rows) == 175, f"Campaign must attempt all 175 reports, got {len(rows)}"
    assert not [row["id"] for row in rows if row["status"] == "FAILED"], "Implemented report assertions failed; inspect campaign175.json"
