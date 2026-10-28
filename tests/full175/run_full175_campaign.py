from __future__ import annotations

import json
import random
import time
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from dotenv import dotenv_values


ROOT = Path("/app")
REPORT_DIR = ROOT / "test_reports" / "full175"
MANIFEST_PATH = REPORT_DIR / "manifest.json"
CAMPAIGN_PATH = REPORT_DIR / "campaign.json"
COVERAGE_PATH = ROOT / "test_reports" / "report_175_coverage.json"

BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_json(resp: requests.Response) -> Any:
    try:
        return resp.json()
    except Exception:
        return {"raw": resp.text[:2000]}


def _redact_tokens(data: Any) -> Any:
    if isinstance(data, dict):
        redacted = {}
        for k, v in data.items():
            if k.lower() in {"token", "access_token", "refresh_token"}:
                redacted[k] = "REDACTED"
            else:
                redacted[k] = _redact_tokens(v)
        return redacted
    if isinstance(data, list):
        return [_redact_tokens(v) for v in data]
    return data


def _ensure_report_dir() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)


def _load_manifest() -> dict[str, Any]:
    _ensure_report_dir()
    if MANIFEST_PATH.exists():
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return {
        "meta": {"created_at": _now(), "story": "full175_new_company_journey"},
        "company": {},
        "actors": {},
        "masters": {},
        "sources": {},
        "operations": {},
        "blockers": [],
    }


def _save_manifest(manifest: dict[str, Any]) -> None:
    manifest.setdefault("meta", {})["updated_at"] = _now()
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def _new_session(token: str | None = None) -> requests.Session:
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    if token:
        s.headers.update({"Authorization": f"Bearer {token}"})
    return s


def _record_blocker(manifest: dict[str, Any], operation_key: str, issue: str) -> None:
    manifest.setdefault("blockers", []).append(
        {"operation_key": operation_key, "issue": issue, "timestamp": _now()}
    )
    _save_manifest(manifest)


def _op_request(
    manifest: dict[str, Any],
    session: requests.Session,
    operation_key: str,
    method: str,
    path: str,
    payload: dict[str, Any] | None = None,
    params: dict[str, Any] | None = None,
    expected_codes: tuple[int, ...] = (200, 201),
) -> dict[str, Any]:
    ops = manifest.setdefault("operations", {})
    if operation_key in ops and ops[operation_key].get("status") == "success":
        return ops[operation_key]
    prior = ops.get(operation_key)
    if prior and (prior.get("method") != method or prior.get("path") != path or prior.get("request", {}) != (payload or {})):
        raise ValueError(f"Changed request for {operation_key}; use a new explicit operation revision")
    idempotency_key = hashlib.sha256((str(manifest.get("company", {}).get("owner_phone")) + ":" + operation_key).encode()).hexdigest()

    # Write key BEFORE proceeding (idempotent checkpoint)
    ops[operation_key] = {
        "status": "pending",
        "method": method,
        "path": path,
        "request": payload or {},
        "params": params or {},
        "started_at": _now(),
        "idempotency_key": idempotency_key,
        "attempts": (prior.get("attempts", []) + [{k: prior.get(k) for k in ("status", "status_code", "finished_at")}]) if prior else [],
    }
    _save_manifest(manifest)

    resp = session.request(
        method=method,
        url=f"{BASE_URL}{path}",
        json=payload,
        params=params,
        headers={"Idempotency-Key": idempotency_key} if method.upper() not in ("GET", "HEAD") else {},
        timeout=120,
    )
    data = _redact_tokens(_safe_json(resp))
    negative_case = all(code >= 400 for code in expected_codes)
    ok = resp.status_code in expected_codes and (resp.status_code < 300 or negative_case)
    ops[operation_key].update(
        {
            "status": "expected_rejection" if ok and negative_case else "success" if ok else "failed",
            "status_code": resp.status_code,
            "response": data,
            "finished_at": _now(),
        }
    )
    _save_manifest(manifest)
    if not ok:
        _record_blocker(
            manifest,
            operation_key,
            f"{method} {path} failed with {resp.status_code}: {str(data)[:300]}",
        )
    return ops[operation_key]


def _ensure_company_and_owner(manifest: dict[str, Any]) -> dict[str, Any]:
    company = manifest.setdefault("company", {})
    owner_phone = company.get("owner_phone")
    company_code = company.get("company_code")

    if not owner_phone:
        owner_phone = f"90175{random.randint(10000, 99999)}"
        company["owner_phone"] = owner_phone

    if not company.get("owner_name"):
        company["owner_name"] = "Full175 Owner"
    if not company.get("company_name"):
        company["company_name"] = "Full175 Fictional Company"

    anon = _new_session()
    if not company_code:
        signup = _op_request(
            manifest,
            anon,
            "signup_owner_company",
            "POST",
            "/api/auth/signup/company",
            payload={
                "company_name": company["company_name"],
                "phone": owner_phone,
                "owner_name": company["owner_name"],
                "owner_digits_4": "1750",
            },
            expected_codes=(200, 201, 400),
        )
        body = signup.get("response", {})
        if isinstance(body, dict) and body.get("company_code"):
            company_code = body["company_code"]
            company["company_code"] = company_code

    if not company_code:
        # Try login brute from already-known code in manifest; otherwise blocker.
        _record_blocker(manifest, "signup_owner_company", "Unable to determine new company_code from signup response")
        _save_manifest(manifest)
        return {"ok": False}

    # Runtime login must be fresh each run (manifest responses are token-redacted).
    lr = anon.post(
        f"{BASE_URL}/api/auth/login",
        json={"company_code": company_code, "phone": owner_phone},
        timeout=120,
    )
    ljson = _safe_json(lr)
    manifest.setdefault("operations", {})["login_owner_runtime"] = {
        "status": "success" if lr.status_code == 200 else "failed",
        "method": "POST",
        "path": "/api/auth/login",
        "request": {"company_code": company_code, "phone": owner_phone},
        "status_code": lr.status_code,
        "response": _redact_tokens(ljson),
        "finished_at": _now(),
    }
    _save_manifest(manifest)

    if lr.status_code != 200 or not isinstance(ljson, dict):
        _record_blocker(manifest, "login_owner_runtime", f"runtime login failed: {lr.status_code}")
        return {"ok": False}

    token = ljson["token"]
    company["company_id"] = ljson["company"]["id"]
    manifest.setdefault("actors", {})["owner"] = {
        "name": company["owner_name"],
        "phone": owner_phone,
        "company_code": company_code,
    }
    _save_manifest(manifest)
    return {"ok": True, "token": token, "company_code": company_code, "owner_phone": owner_phone}


def _ensure_masters(manifest: dict[str, Any], owner: requests.Session) -> None:
    masters = manifest.setdefault("masters", {})

    project = _op_request(
        manifest,
        owner,
        "create_project",
        "POST",
        "/api/projects",
        payload={
            "name": "Full175 Project",
            "code": "F175P1",
            "client_name": "Fictional Client",
            "start_date": "2026-01-01",
        },
        expected_codes=(200, 201, 400),
    )
    pbody = project.get("response", {})
    if isinstance(pbody, dict) and pbody.get("project"):
        masters["project"] = pbody["project"]

    if "project" not in masters:
        projects = _op_request(manifest, owner, "list_projects", "GET", "/api/projects", params={"page": 1, "limit": 200}, expected_codes=(200,))
        rows = projects.get("response", {}).get("projects", []) if isinstance(projects.get("response"), dict) else []
        for r in rows:
            if r.get("code") == "F175P1":
                masters["project"] = r
                break

    if "project" not in masters:
        _record_blocker(manifest, "create_project", "Project F175P1 unavailable for downstream site setup")
        _save_manifest(manifest)
        return

    for op_key, name, code in [
        ("create_site_a", "Full175 Site A", "F175A"),
        ("create_site_b", "Full175 Site B", "F175B"),
        ("create_site_office", "Full175 Office", "F175O"),
    ]:
        created = _op_request(
            manifest,
            owner,
            op_key,
            "POST",
            "/api/sites",
            payload={
                "project_id": masters["project"]["id"],
                "name": name,
                "code": code,
                "address": name,
            },
            expected_codes=(200, 201, 400),
        )
        cbody = created.get("response", {})
        if isinstance(cbody, dict) and cbody.get("site"):
            masters[code] = cbody["site"]

    sites = _op_request(manifest, owner, "list_sites", "GET", "/api/sites", params={"page": 1, "limit": 500}, expected_codes=(200,))
    srows = sites.get("response", {}).get("sites", []) if isinstance(sites.get("response"), dict) else []
    for row in srows:
        if row.get("code") in ("F175A", "F175B", "F175O"):
            masters[row["code"]] = row

    _op_request(
        manifest,
        owner,
        "ensure_party_types",
        "GET",
        "/api/party-types",
        expected_codes=(200,),
    )

    bank = _op_request(
        manifest,
        owner,
        "create_bank",
        "POST",
        "/api/bank-accounts",
        payload={
            "bank_name": "Full175 Bank",
            "account_name": "Full175 Main",
            "account_no": "175000001",
            "ifsc_code": "SBIN0001750",
            "opening_balance": 1000,
            "opening_balance_date": "2026-01-01",
        },
        expected_codes=(200, 201),
    )
    bbody = bank.get("response", {})
    if isinstance(bbody, dict) and bbody.get("account"):
        masters["bank"] = bbody["account"]
    if "bank" not in masters:
        banks = _op_request(manifest, owner, "list_banks", "GET", "/api/bank-accounts", params={"page": 1, "limit": 500}, expected_codes=(200,))
        brows = banks.get("response", {}).get("accounts", []) if isinstance(banks.get("response"), dict) else []
        for row in brows:
            if row.get("bank_name") == "Full175 Bank" and row.get("account_name") == "Full175 Main":
                masters["bank"] = row
                break

    _save_manifest(manifest)


def _ensure_minimum_sources(manifest: dict[str, Any], owner: requests.Session) -> None:
    masters = manifest.setdefault("masters", {})
    sources = manifest.setdefault("sources", {})
    site_a = masters.get("F175A", {}).get("id")
    bank_id = masters.get("bank", {}).get("id")
    if not site_a or not bank_id:
        _record_blocker(manifest, "minimum_sources", "Site A or bank missing; cannot create source journey")
        return

    supplier = _op_request(
        manifest,
        owner,
        "create_supplier",
        "POST",
        "/api/parties",
        payload={
            "party_type": "supplier",
            "name": "Full175 Supplier",
            "code": "F175SUP",
            "opening_balance": 0,
            "opening_balance_type": "cr",
            "assigned_site_id": site_a,
        },
        expected_codes=(200, 201, 400),
    )
    pbody = supplier.get("response", {})
    if isinstance(pbody, dict) and pbody.get("party"):
        masters["supplier"] = pbody["party"]
    if "supplier" not in masters:
        plist = _op_request(manifest, owner, "list_parties", "GET", "/api/parties", params={"limit": 500}, expected_codes=(200,))
        rows = []
        pjson = plist.get("response", {})
        if isinstance(pjson, dict):
            rows = pjson.get("data") or pjson.get("parties") or []
        for row in rows:
            if row.get("code") == "F175SUP":
                masters["supplier"] = row
                break

    item = _op_request(
        manifest,
        owner,
        "create_item",
        "POST",
        "/api/items",
        payload={"name": "Full175 Cement", "code": "F175CEM", "unit": "bag"},
        expected_codes=(200, 201, 400),
    )
    ibody = item.get("response", {})
    if isinstance(ibody, dict) and ibody.get("item"):
        masters["item"] = ibody["item"]
    if "item" not in masters:
        ilist = _op_request(manifest, owner, "list_items", "GET", "/api/items", params={"limit": 500}, expected_codes=(200,))
        rows = []
        ijson = ilist.get("response", {})
        if isinstance(ijson, dict):
            rows = ijson.get("data") or ijson.get("items") or []
        for row in rows:
            if row.get("code") == "F175CEM":
                masters["item"] = row
                break

    if "supplier" not in masters or "item" not in masters:
        # Ensure at least one compatible unit exists, then retry item creation once.
        units_get = _op_request(
            manifest,
            owner,
            "list_units",
            "GET",
            "/api/masters/units",
            expected_codes=(200, 403),
        )
        if units_get.get("status_code") == 200:
            units = units_get.get("response", {}).get("units", []) if isinstance(units_get.get("response"), dict) else []
            has_bag = any((u.get("symbol") == "bag" or u.get("name") == "Bag") for u in units if isinstance(u, dict))
            if not has_bag:
                _op_request(
                    manifest,
                    owner,
                    "create_unit_bag",
                    "POST",
                    "/api/masters/units",
                    payload={
                        "name": "Bag",
                        "symbol": "bag",
                        "unit_type": "pack",
                        "conversion_factor": 1.0,
                    },
                    expected_codes=(200, 201, 400),
                )
                retry_item = _op_request(
                    manifest,
                    owner,
                    "create_item_retry",
                    "POST",
                    "/api/items",
                    payload={"name": "Full175 Cement", "code": "F175CEM", "unit": "bag"},
                    expected_codes=(200, 201, 400),
                )
                rbody = retry_item.get("response", {})
                if isinstance(rbody, dict) and rbody.get("item"):
                    masters["item"] = rbody["item"]
                if "item" not in masters:
                    il2 = _op_request(manifest, owner, "list_items_retry", "GET", "/api/items", params={"limit": 500}, expected_codes=(200,))
                    rows2 = []
                    j2 = il2.get("response", {})
                    if isinstance(j2, dict):
                        rows2 = j2.get("data") or j2.get("items") or []
                    for row in rows2:
                        if row.get("code") == "F175CEM":
                            masters["item"] = row
                            break

    if "supplier" not in masters or "item" not in masters:
        _record_blocker(manifest, "minimum_sources", "Supplier or item not available")
        _save_manifest(manifest)
        return

    bill = _op_request(
        manifest,
        owner,
        "create_bill_1000",
        "POST",
        "/api/bills",
        payload={
            "bill_date": "2026-02-01",
            "bill_type": "supplier_bill",
            "site_id": site_a,
            "party_id": masters["supplier"]["id"],
            "party_type": "supplier",
            "source_challan_id": None,
            "line_items": [
                {
                    "item_id": masters["item"]["id"],
                    "item_name": "Full175 Cement",
                    "unit": "bag",
                    "quantity": 100,
                    "rate": 10,
                    "amount": 1000,
                    "tax_percent": 0,
                    "tax_amount": 0,
                    "total_amount": 1000,
                }
            ],
            "subtotal": 1000,
            "discount_type": "flat",
            "discount_value": 0,
            "discount_amount": 0,
            "transport_charge": 0,
            "labour_charge": 0,
            "other_charge": 0,
            "gst_percent": 2,
            "gst_amount": 20,
            "tax_amount": 20,
            "total_amount": 1020,
            "grand_total": 1020,
            "retention_amount": 100,
            "remarks": "FULL175-BILL-1000",
        },
        expected_codes=(200, 201, 400),
    )
    bdy = bill.get("response", {})
    if isinstance(bdy, dict) and bdy.get("bill"):
        sources["bill"] = bdy["bill"]

    if sources.get("bill"):
        bill_id = sources["bill"]["id"]
        _op_request(
            manifest,
            owner,
            "payment_advance_200",
            "POST",
            "/api/payments",
            payload={
                "payment_date": "2026-02-02",
                "payment_type": "supplier",
                "site_id": site_a,
                "party_id": masters["supplier"]["id"],
                "party_type": "supplier",
                "bank_account_id": bank_id,
                "is_cash": False,
                "amount": 200,
                "bill_references": [bill_id],
                "remarks": "FULL175-PAY-200",
            },
            expected_codes=(200, 201),
        )
        _op_request(
            manifest,
            owner,
            "payment_settlement_680",
            "POST",
            "/api/payments",
            payload={
                "payment_date": "2026-02-05",
                "payment_type": "supplier",
                "site_id": site_a,
                "party_id": masters["supplier"]["id"],
                "party_type": "supplier",
                "bank_account_id": bank_id,
                "is_cash": False,
                "amount": 680,
                "bill_references": [bill_id],
                "remarks": "FULL175-PAY-680",
            },
            expected_codes=(200, 201),
        )

    _save_manifest(manifest)


def _assertion_for_row(row_id: str, payload: Any) -> tuple[list[dict[str, Any]], str]:
    assertions: list[dict[str, Any]] = []
    status = "NOT_RUN"
    if not isinstance(payload, dict):
        return assertions, status

    # Visibility/nonzero checks are NOT exact arithmetic or end-to-end proofs.
    # Family-specific verifiers must supply independently expected values and
    # real stage/permission/export evidence before a report may pass.
    return assertions, status


def _build_campaign(manifest: dict[str, Any], owner: requests.Session) -> dict[str, Any]:
    coverage = json.loads(COVERAGE_PATH.read_text(encoding="utf-8"))
    entries = coverage.get("entries", [])
    masters = manifest.get("masters", {})
    site_ids = [masters.get("F175A", {}).get("id"), masters.get("F175B", {}).get("id")]
    site_ids = [s for s in site_ids if s]
    supplier_id = masters.get("supplier", {}).get("id")
    bank_account_id = masters.get("bank", {}).get("id")

    journey_ids = []
    for k in ("bill",):
        if manifest.get("sources", {}).get(k, {}).get("id"):
            journey_ids.append(manifest["sources"][k]["id"])

    rows: list[dict[str, Any]] = []
    for idx, entry in enumerate(entries, start=1):
        rid = entry.get("id", f"UNK{idx}")
        route = entry.get("mapped_route")
        if route and "{party_id}" in route and supplier_id:
            route = route.replace("{party_id}", supplier_id)
        params = {
            "date_from": "2026-01-01",
            "date_to": "2026-12-31",
            "from_date": "2026-01-01",
            "to_date": "2026-12-31",
        }
        if site_ids:
            params["site_ids"] = ",".join(site_ids)
            params["site_id"] = site_ids[0]
        if supplier_id:
            params["party_id"] = supplier_id
            params["party_ids"] = supplier_id
        if bank_account_id:
            params["bank_account_id"] = bank_account_id

        started = time.perf_counter()
        resp = owner.get(f"{BASE_URL}{route}", params=params, timeout=120)
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        body = _safe_json(resp)

        exact_assertions, status = _assertion_for_row(rid, body)
        blockers = []
        if resp.status_code >= 500:
            status = "FAILED"
            blockers.append(f"HTTP {resp.status_code}")
        elif resp.status_code in (401, 403):
            status = "BLOCKED"
            blockers.append(f"Access denied HTTP {resp.status_code}")
        elif status == "NOT_RUN":
            status = "BLOCKED"
            blockers.append("Independent oracle not yet implemented for this report contract")

        row = {
            "id": rid,
            "route": route,
            "journey_source_ids": journey_ids,
            "expected": {
                "note": "Independent report-specific arithmetic oracle required; only targeted assertions implemented in this iteration",
            },
            "observed": {
                "status_code": resp.status_code,
                "top_level_keys": list(body.keys())[:20] if isinstance(body, dict) else ["non_json"],
                "preview": str(body)[:400],
            },
            "exact_assertions": exact_assertions,
            "lifecycle_stages": [],
            "date_boundaries": {"from": "2026-01-01", "to": "2026-12-31"},
            "scope_checks": {
                "site_a_only": "NOT_RUN",
                "site_b_only": "NOT_RUN",
                "wrong_company": "not_executed_this_iteration",
            },
            "export_checks": {
                "excel": "not_executed_this_iteration",
                "pdf": "not_executed_this_iteration",
            },
            "ui_checks": {
                "implemented_route_ui": "not_executed_this_iteration",
            },
            "response_timings": {"ms": elapsed_ms},
            "status": status,
            "blockers": blockers,
        }
        rows.append(row)

    out = {"generated_at": _now(), "total": len(rows), "rows": rows}
    CAMPAIGN_PATH.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


def main() -> None:
    manifest = _load_manifest()
    owner_info = _ensure_company_and_owner(manifest)
    if not owner_info.get("ok"):
        print("Owner setup failed. See manifest blockers.")
        return

    owner = _new_session(owner_info["token"])
    _ensure_masters(manifest, owner)
    _ensure_minimum_sources(manifest, owner)
    campaign = _build_campaign(manifest, owner)
    print(f"Campaign rows generated: {campaign['total']} -> {CAMPAIGN_PATH}")


if __name__ == "__main__":
    main()
