"""Full175 continuation: native work-programme stage/work-done/material-consumption lifecycle + W01-W10 journal."""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest
import requests
from dotenv import dotenv_values


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST_PATH = Path("/app/test_reports/full175/manifest.json")
REPORT_PATH = Path("/app/test_reports/full175/work_operations.json")
JOURNAL_PATH = Path("/app/test_reports/full175/work_operations_journal.json")

AUTH_HELPER_PATH = "/app/backend/tests"
if AUTH_HELPER_PATH not in sys.path:
    sys.path.append(AUTH_HELPER_PATH)
from auth_session_helper import login_session


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load_json(path: Path, default: dict) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def _save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _safe_json(resp: requests.Response) -> Any:
    try:
        return resp.json()
    except Exception:
        return {"raw": resp.text[:4000]}


def _hash_blob(payload: dict | None, params: dict | None) -> str:
    return hashlib.sha256(
        json.dumps({"payload": payload or {}, "params": params or {}}, sort_keys=True).encode()
    ).hexdigest()


def _op_request(
    state: dict,
    session: requests.Session,
    company_code: str,
    op_key: str,
    method: str,
    path: str,
    *,
    payload: dict | None = None,
    params: dict | None = None,
    expected_codes: tuple[int, ...] = (200, 201),
) -> dict:
    ops = state.setdefault("operations", {})
    payload_hash = _hash_blob(payload, params)
    row = ops.get(op_key)

    if row and row.get("payload_hash") != payload_hash:
        raise AssertionError(f"Payload changed for op {op_key}; create a new op key")
    if row and row.get("status") in {"success", "expected_rejection"}:
        return row

    idem = row.get("idempotency_key") if row else hashlib.sha256(f"{company_code}:{op_key}".encode()).hexdigest()
    if not row:
        row = {
            "op_key": op_key,
            "method": method.upper(),
            "path": path,
            "request": payload or {},
            "params": params or {},
            "payload_hash": payload_hash,
            "idempotency_key": idem,
            "status": "pending",
            "first_started_at": _now(),
            "attempts": [],
        }
        ops[op_key] = row

    row["attempts"].append({"started_at": _now()})
    _save_json(REPORT_PATH, state)

    headers = {"Idempotency-Key": idem} if method.upper() not in {"GET", "HEAD"} else {}
    resp = session.request(method.upper(), f"{BASE_URL}{path}", json=payload, params=params, headers=headers, timeout=180)
    body = _safe_json(resp)
    negative_case = expected_codes and all(c >= 400 for c in expected_codes)
    ok = resp.status_code in expected_codes and (resp.status_code < 300 or negative_case)
    row.update(
        {
            "status_code": resp.status_code,
            "response": body,
            "last_finished_at": _now(),
            "status": "expected_rejection" if ok and negative_case else "success" if ok else "failed",
        }
    )
    _save_json(REPORT_PATH, state)
    return row


def _api(session: requests.Session, method: str, path: str, expected=(200,), *, json_body=None, params=None):
    resp = session.request(method.upper(), f"{BASE_URL}{path}", json=json_body, params=params, timeout=180)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert resp.status_code in allowed, f"{method} {path} -> {resp.status_code} {resp.text[:1200]}"
    return resp


def _pick_nonzero(payload: dict) -> dict:
    picks: dict[str, float] = {}

    def walk(node: Any):
        if isinstance(node, dict):
            for k, v in node.items():
                if isinstance(v, (int, float)) and abs(float(v)) > 0 and len(picks) < 8:
                    picks[k] = float(v)
                elif len(picks) < 8:
                    walk(v)
        elif isinstance(node, list):
            for item in node[:10]:
                if len(picks) >= 8:
                    break
                walk(item)

    walk(payload)
    return picks


def _evaluate_report_nonzero(payload: dict) -> tuple[bool, dict]:
    data = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(data, list) or not data:
        return False, {}

    tracked_keys = {
        "planned_requirement", "target_requirement", "executed_so_far", "remaining_need", "short_excess",
        "need_next_window", "net_short", "critical_count", "planned_consumption", "actual_consumption", "variance",
        "current_stock", "future_need", "excess_qty", "blocked_value", "planned_till_pct", "achieved_till_pct",
        "gap_pct", "slip_pct", "next_month_target", "target_qty", "target_amt", "executed_qty", "executed_amt",
        "variance_qty", "variance_amt", "target_consumption", "executed_consumption", "total_qty", "total_amt",
        "total_materials",
    }

    picks: dict[str, float] = {}
    for row in data[:100]:
        if not isinstance(row, dict):
            continue
        for k, v in row.items():
            if k in tracked_keys and isinstance(v, (int, float)) and abs(float(v)) > 0 and len(picks) < 10:
                picks[k] = float(v)
    return (len(picks) > 0), picks


@pytest.mark.full175
def test_full175_work_programme_lifecycle_native():
    state = _load_json(
        REPORT_PATH,
        {
            "meta": {"created_at": _now(), "story": "full175_work_operations"},
            "operations": {},
            "ids": {},
            "expected": {},
            "observed": {},
            "w01_w10": {},
            "issues": [],
        },
    )
    manifest = _load_json(MANIFEST_PATH, {})

    company_code = manifest.get("company", {}).get("company_code")
    owner_phone = manifest.get("company", {}).get("owner_phone")
    assert company_code == "FU1750", "Must continue FU1750 campaign"
    assert owner_phone == "9017532522", "Must continue same owner"

    masters = manifest.get("masters", {})
    site_a = masters.get("F175A", {}).get("id")
    site_b = masters.get("F175B", {}).get("id")
    treasury_bank = masters.get("treasury_bank", {}).get("id")
    item_id = masters.get("item", {}).get("id")
    item_name = masters.get("item", {}).get("name", "Full175 Cement")
    unit = masters.get("item", {}).get("unit", "bag")
    assert site_a and site_b and treasury_bank and item_id, "Missing FU1750 site/bank/item references"

    owner = login_session(company_code, owner_phone)

    cfg = _op_request(
        state,
        owner,
        company_code,
        "wp_site_config_f175a",
        "PUT",
        "/api/work-programme/site-config",
        payload={"site_id": site_a, "total_months": 18, "start_date": "2026-01-01"},
        expected_codes=(200,),
    )
    assert cfg.get("status") == "success", cfg

    stage_name = "F175 WP Stage Main"
    existing = _api(owner, "GET", "/api/work-programme/stages", expected=(200,), params={"site_id": site_a}).json().get("stages", [])
    stage = next((s for s in existing if s.get("stage_name") == stage_name), None)
    if not stage:
        create_stage = _op_request(
            state,
            owner,
            company_code,
            "wp_stage_create_main",
            "POST",
            f"/api/work-programme/stages?site_id={site_a}",
            payload={"stage_name": stage_name, "seq_no": 1751, "color": "#7c3aed"},
            expected_codes=(200, 201, 400),
        )
        if create_stage.get("status_code") in (200, 201):
            stage = create_stage.get("response", {}).get("stage")
        if not stage:
            existing = _api(owner, "GET", "/api/work-programme/stages", expected=(200,), params={"site_id": site_a}).json().get("stages", [])
            stage = next((s for s in existing if s.get("stage_name") == stage_name), None)
    assert stage and stage.get("id"), "Unable to create/reuse FU1750 WP stage"
    stage_id = stage["id"]

    plan = _op_request(
        state,
        owner,
        company_code,
        "wp_stage_plan_monthly",
        "PUT",
        f"/api/work-programme/stages/{stage_id}/plan-monthly",
        payload={"cells": [{"month_no": 3, "planned_pct": 30}, {"month_no": 4, "planned_pct": 30}, {"month_no": 5, "planned_pct": 40}]},
        expected_codes=(200,),
    )
    assert plan.get("status") == "success", plan

    ach = _op_request(
        state,
        owner,
        company_code,
        "wp_stage_achieved_cells_3_4",
        "PUT",
        f"/api/work-programme/stages/{stage_id}/achieved-monthly",
        payload={"cells": [{"month_no": 3, "achieved_pct": 20}, {"month_no": 4, "achieved_pct": 25}]},
        expected_codes=(200,),
    )
    assert ach.get("status") == "success", ach

    material_check = _api(
        owner,
        "GET",
        f"/api/work-programme/check-stage-material/{site_a}/{stage_id}/{item_id}",
        expected=(200,),
    ).json()
    has_material = bool(material_check.get("exists") or material_check.get("material"))
    if not has_material:
        add_mat = _op_request(
            state,
            owner,
            company_code,
            "wp_stage_add_cement_material",
            "POST",
            f"/api/work-programme/stages/{stage_id}/materials",
            payload={
                "item_id": item_id,
                "item_name": item_name,
                "uom": unit,
                "planned_qty": 50,
                "planned_amt": 500,
                "target_qty": 75,
                "target_amt": 750,
            },
            expected_codes=(200, 201),
        )
        assert add_mat.get("status") == "success", add_mat

    consume = _op_request(
        state,
        owner,
        company_code,
        "wp_stage_consumption_3bags_from_unassigned",
        "POST",
        "/api/inventory/consumption",
        payload={
            "consumption_date": "2026-05-10",
            "site_id": site_a,
            "items": [
                {
                    "item_id": item_id,
                    "item_name": item_name,
                    "unit": unit,
                    "quantity": 3,
                    "source_wp_stage_id": None,
                    "wp_stage_id": stage_id,
                }
            ],
            "work_description": "full175 wp stage consumption",
            "remarks": "FULL175-WP-CONSUME-3",
        },
        expected_codes=(200, 201),
    )
    assert consume.get("status") == "success", consume

    recalc = _op_request(
        state,
        owner,
        company_code,
        "wp_recalc_executed_f175a",
        "POST",
        "/api/work-programme/materials/recalc-executed",
        payload={},
        params={"site_id": site_a},
        expected_codes=(200, 201),
    )
    assert recalc.get("status") == "success", recalc

    progress = _api(owner, "GET", f"/api/work-programme/sites/{site_a}/progress-snapshot", expected=(200,)).json()
    inv_match = _api(owner, "GET", f"/api/work-programme/sites/{site_a}/inventory-match", expected=(200,)).json()

    wp_reports = {
        "W01_WPS1": ("/api/wp-reports/S1-stock-vs-planned", {"site_id": site_a}),
        "W02_WPS2": ("/api/wp-reports/S2-upcoming-need", {"site_id": site_a, "window_months": 3}),
        "W03_WPS3": ("/api/wp-reports/S3-availability-risk", {"site_id": site_a}),
        "W04_WPS4": ("/api/wp-reports/S4-movement-variance", {"site_id": site_a}),
        "W05_WPS5": ("/api/wp-reports/S5-excess-stock", {"site_id": site_a}),
        "W06_WPT1": ("/api/wp-reports/T1-planned-vs-achieved", {"site_id": site_a, "as_of_month": 5}),
        "W07_WPT2": ("/api/wp-reports/T2-slippage", {"site_id": site_a}),
        "W08_WPM1": ("/api/wp-reports/M1-target-vs-executed", {"site_id": site_a}),
        "W09_WPM2": ("/api/wp-reports/M2-material-by-stage", {"site_id": site_a}),
        "W10_WPM3": ("/api/wp-reports/M3-monthly-trend", {"site_id": site_a}),
    }

    journal_rows: list[dict] = []
    nonzero_rows = 0
    for row_id, (path, params) in wp_reports.items():
        payload = _api(owner, "GET", path, expected=(200,), params=params).json()
        has_nonzero, picks = _evaluate_report_nonzero(payload)
        has_nonzero = len(picks) > 0
        if has_nonzero:
            nonzero_rows += 1
        journal_rows.append(
            {
                "row_id": row_id,
                "route": path,
                "expected": {
                    "basis": "FU1750 native WP lifecycle should surface non-zero planned/actual/cost/stock figures after stage planning + achieved updates + material execution",
                    "must_have_nonzero": True,
                },
                "observed": {
                    "top_level_keys": list(payload.keys())[:12] if isinstance(payload, dict) else ["non_json"],
                    "nonzero_picks": picks,
                    "preview": str(payload)[:600],
                },
                "status": "PASS" if has_nonzero else "FAIL",
            }
        )

    state["ids"].update(
        {
            "site_a": site_a,
            "site_b": site_b,
            "treasury_bank": treasury_bank,
            "wp_stage_id": stage_id,
            "wp_item_id": item_id,
        }
    )
    state["expected"] = {
        "work_programme": {
            "planned_pct_total": 100,
                "achieved_pct_updates": {"month_3": 20, "month_4": 25},
            "material": {"planned_qty": 50, "target_qty": 75},
                "executed": {"consumption_qty": 3, "via": "inventory consumption + recalc-executed"},
            "scope": "site A/B only under FU1750; no extra company and no payment replay",
        },
        "report_contract": "W01-W10 should show non-zero outputs and keep value vs cost vs cash distinctions by native report formulas",
    }
    state["observed"] = {
        "progress_snapshot_preview": str(progress)[:1200],
        "inventory_match_preview": str(inv_match)[:1200],
        "w01_w10_nonzero_rows": nonzero_rows,
        "w01_w10_total_rows": len(journal_rows),
    }
    state["w01_w10"] = {"rows": journal_rows}

    if nonzero_rows < len(journal_rows):
        state.setdefault("issues", []).append(
            {
                "issue": "Some W01-W10 rows remained zero/empty after native WP lifecycle operations",
                "details": [r["row_id"] for r in journal_rows if r["status"] == "FAIL"],
            }
        )

    state["meta"]["updated_at"] = _now()
    _save_json(REPORT_PATH, state)

    journal = {
        "generated_at": _now(),
        "company_code": company_code,
        "campaign": "full175",
        "module": "work_operations",
        "source_scope": {
            "site_a": site_a,
            "site_b": site_b,
            "treasury_bank": treasury_bank,
            "wp_stage_id": stage_id,
        },
        "rows": journal_rows,
        "summary": {
            "passed": len([r for r in journal_rows if r["status"] == "PASS"]),
            "failed": len([r for r in journal_rows if r["status"] == "FAIL"]),
        },
    }
    _save_json(JOURNAL_PATH, journal)

    assert nonzero_rows == len(journal_rows), (
        f"W01-W10 nonzero requirement failed: {nonzero_rows}/{len(journal_rows)} rows non-zero. "
        f"See {JOURNAL_PATH}"
    )
