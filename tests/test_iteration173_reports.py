"""Iteration 173 backend baseline: N01-N10, T01-T10, Z01-Z05 read-only regression probes."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values
from pymongo import MongoClient
from auth_session_helper import login_session


# Module: environment and shared clients
ENV_FRONTEND = dotenv_values("/app/frontend/.env")
ENV_BACKEND = dotenv_values("/app/backend/.env")
BASE_URL = ENV_FRONTEND["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = ENV_BACKEND["MONGO_URL"].strip('"')
DB_NAME = ENV_BACKEND["DB_NAME"].strip('"')

REPORT_PATH = Path("/app/test_reports/report173_baseline.json")
PHASE1_MANIFEST = Path("/app/test_reports/phase1_connected/phase1v112_manifest.json")
OPENING167_MANIFEST = Path("/app/test_reports/opening167_manifest.json")
COVERAGE175_PATH = Path("/app/test_reports/report_175_coverage.json")

IN_TYPES = {"grn_receive", "transfer_in", "adjustment_plus", "opening_stock", "return_in", "bill_receive"}
OUT_TYPES = {"consumption", "transfer_out", "adjustment_minus", "return_out", "issue"}


def _login(company_code: str, phone: str) -> requests.Session:
    return login_session(company_code, phone)


def actual_missing_history(payload):
    # A schema field missing_history=[] or missing_history_count=0 is NOT a warning.
    if isinstance(payload, dict):
        return any(("missing_history" in key and bool(value)) or actual_missing_history(value)
                   for key, value in payload.items())
    return isinstance(payload, list) and any(actual_missing_history(value) for value in payload)


def clean_params(entry):
    # Never reuse a different company's source/staff/site IDs to test clean totals.
    return {k: v for k, v in ((entry.get("smoke") or {}).get("params") or {}).items()
            if k in ("date_from", "date_to", "from_date", "to_date", "period", "month")}


def nonzero_financial_values(payload, path=""):
    found = []
    if isinstance(payload, dict):
        for key, value in payload.items():
            current = path + "/" + key
            financial = re.search(r"balance|expense|revenue|income|profit|cost|amount|paid|payable|receivable|salary|advance|principal|liability|asset|valuation|credit|debit|quantity|qty|total_value", key)
            excluded = re.search(r"count|rate|ratio|percent|pct|threshold|days|limit", key)
            if isinstance(value, (int, float)) and not isinstance(value, bool) and value != 0 and not excluded and (financial or key in ("opening", "closing", "opening_introduced", "increases", "decreases", "calculated_closing", "difference")):
                found.append({"path": current, "value": value})
            found.extend(nonzero_financial_values(value, current))
    elif isinstance(payload, list):
        for index, value in enumerate(payload):
            found.extend(nonzero_financial_values(value, path + f"/{index}"))
    return found


def _req(session: requests.Session, path: str, *, params: dict | None = None, timeout: int = 120):
    resp = session.get(f"{BASE_URL}{path}", params=params, timeout=timeout)
    assert resp.status_code == 200, f"GET {path} -> {resp.status_code} {resp.text[:700]}"
    return resp


def _pct(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    arr = sorted(values)
    if len(arr) == 1:
        return round(arr[0], 2)
    idx = (len(arr) - 1) * pct
    lo = int(idx)
    hi = min(lo + 1, len(arr) - 1)
    frac = idx - lo
    return round(arr[lo] + (arr[hi] - arr[lo]) * frac, 2)


@pytest.fixture(scope="module")
def ctx():
    phase1 = json.loads(PHASE1_MANIFEST.read_text(encoding="utf-8"))
    opening167 = json.loads(OPENING167_MANIFEST.read_text(encoding="utf-8"))
    coverage175 = json.loads(COVERAGE175_PATH.read_text(encoding="utf-8"))

    mongo = MongoClient(MONGO_URL)
    db = mongo[DB_NAME]

    owner_xx = _login("XX0000", "1")
    owner_it = _login("IT5105", "9348751676")

    xx_me = _req(owner_xx, "/api/auth/me").json()
    it_me = _req(owner_it, "/api/auth/me").json()

    return {
        "db": db,
        "owner_xx": owner_xx,
        "owner_it": owner_it,
        "phase1": phase1,
        "opening167": opening167,
        "coverage175": coverage175,
        "xx_company_id": xx_me["company"]["id"],
        "it_company_id": it_me["company"]["id"],
    }


def test_00_generate_report173_baseline_and_route_timings(ctx):
    # Module: bounded repeated GET timings + schema/warning baseline (read-only)
    s = ctx["owner_xx"]

    phase1 = ctx["phase1"]
    opening167 = ctx["opening167"]

    routes = {
        "N01": ("/api/inventory-reports/valuation", {"sites": phase1["site_a"]["id"], "items": phase1["item_transfer"]["id"]}),
        "N02": ("/api/inventory-reports/movement", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "N03": ("/api/inventory-reports/low-stock", {"sites": phase1["site_a"]["id"]}),
        "N04": ("/api/inventory-reports/by-item", {"sites": phase1["site_a"]["id"]}),
        "N05": ("/api/inventory-reports/by-site", {"items": phase1["item_transfer"]["id"]}),
        "N06": ("/api/inventory-reports/rate-history", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "N07": ("/api/inventory-reports/supplier-purchase", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "N08": ("/api/inventory-reports/consumption", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "N09": ("/api/inventory-reports/dead-stock", {"days": 90}),
        "N10": ("/api/inventory-reports/transfers", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "T01": ("/api/site-transfer-reports/summary", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "T02": ("/api/site-transfer-reports/in-transit", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "T03": ("/api/site-transfer-reports/by-source", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "T04": ("/api/site-transfer-reports/by-destination", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "T05": ("/api/site-transfer-reports/by-item", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "T06": ("/api/site-transfer-reports/register", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "T07": ("/api/site-transfer-reports/value-impact", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "T08": ("/api/site-transfer-reports/warehouse-movement", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "T09": ("/api/site-transfer-reports/delayed-receipts", {"days_threshold": 3}),
        "T10": ("/api/site-transfer-reports/exceptions", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "Z01": ("/api/roznamcha-reports/wallet-balances", {"date_to": "2030-12-31"}),
        "Z02": ("/api/roznamcha-reports/transfers-summary", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "Z03": ("/api/roznamcha-reports/site-expenses", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "Z04": ("/api/roznamcha-reports/staff-expenses", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
        "Z05": ("/api/roznamcha-reports/pending-expenses", {"date_from": "2026-01-01", "date_to": "2034-12-31"}),
    }

    timings = {}
    for rid, (path, params) in routes.items():
        samples = []
        last_json = None
        for _ in range(5):
            t0 = time.perf_counter()
            resp = _req(s, path, params=params, timeout=120)
            samples.append((time.perf_counter() - t0) * 1000)
            last_json = resp.json()
        body = last_json if isinstance(last_json, dict) else {}
        warning_fields = {
            k: v
            for k, v in body.items()
            if ("warn" in k.lower() or "error" in k.lower()) and v not in (None, "", [], {}, False)
        }
        timings[rid] = {
            "path": path,
            "params": params,
            "p50_ms": _pct(samples, 0.50),
            "p95_ms": _pct(samples, 0.95),
            "status_code": 200,
            "top_level_keys": sorted(list(body.keys())) if isinstance(body, dict) else [],
            "warning_or_error_fields": warning_fields,
        }

    # Clean-company read-only zero baseline over all mapped routes from coverage file
    clean = ctx["owner_it"]
    company_id = ctx["it_company_id"]
    db = ctx["db"]
    collections = [
        "bills", "challans", "payments", "govt_receipts", "site_transfers_v2", "stock_transactions",
        "inventory_stock", "roznamcha_entries", "roznamcha_expenses", "salary_slips", "opening_balances",
        "other_income", "expenses", "salary_payments", "loans_v2", "loan_drawdowns", "loan_payments_v2",
        "fd_master", "bg_master", "fd_cash_movements", "bg_charges",
    ]
    clean_counts = {name: db[name].count_documents({"company_id": company_id}) for name in collections}

    zero_route_results = []
    for entry in ctx["coverage175"].get("entries", []):
        path = entry.get("mapped_route")
        if not path:
            continue
        params = clean_params(entry)
        t0 = time.perf_counter()
        resp = clean.get(f"{BASE_URL}{path}", params=params, timeout=60)
        elapsed = round((time.perf_counter() - t0) * 1000, 2)

        warning = ""
        if resp.headers.get("content-type", "").startswith("application/json"):
            try:
                payload = resp.json()
            except Exception:
                payload = None
            text = json.dumps(payload).lower() if payload is not None else ""
            if actual_missing_history(payload):
                warning = "missing_history_present"
        zero_route_results.append({
            "id": entry.get("id"),
            "path": path,
            "status_code": resp.status_code,
            "ms": elapsed,
            "warning": warning,
        })

    REPORT_PATH.write_text(
        json.dumps(
            {
                "generated_for": "iteration173_baseline",
                "base_url": BASE_URL,
                "tenant": {"existing_data": "XX0000", "clean_company": "IT5105"},
                "timings": timings,
                "clean_company_zero_counts": clean_counts,
                "clean_company_175_route_probe": {
                    "total_routes": len(zero_route_results),
                    "status_5xx": sum(1 for r in zero_route_results if r["status_code"] >= 500),
                    "missing_history_warnings": [r for r in zero_route_results if r["warning"]],
                },
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    assert REPORT_PATH.exists(), "report173_baseline.json was not written"


def test_n01_valuation_should_be_asof_not_latest_cache(ctx):
    # Module: N01 as-of valuation proof vs source stock_transactions at cutoff date
    db = ctx["db"]
    s = ctx["owner_xx"]
    company_id = ctx["xx_company_id"]
    site_id = ctx["phase1"]["site_a"]["id"]
    item_id = ctx["phase1"]["item_transfer"]["id"]
    cutoff = "2026-02-24"

    qty = 0.0
    cur = db.stock_transactions.find(
        {"company_id": company_id, "site_id": site_id, "txn_date": {"$lte": cutoff}},
        {"_id": 0, "txn_type": 1, "items": 1},
    )
    for txn in cur:
        for line in txn.get("items", []):
            if line.get("item_id") != item_id:
                continue
            q = abs(float(line.get("quantity") or 0))
            if txn.get("txn_type") in IN_TYPES:
                qty += q
            elif txn.get("txn_type") in OUT_TYPES:
                qty -= q

    report = _req(
        s,
        "/api/inventory-reports/valuation",
        params={"sites": site_id, "items": item_id, "date_to": cutoff},
    ).json()

    row = report["data"][0]
    assert round(float(row.get("quantity", 0)), 4) == round(qty, 4)


def test_n02_movement_must_not_silently_truncate_100_rows(ctx):
    # Module: N02 full movement export expectation vs row truncation
    s = ctx["owner_xx"]
    report = _req(
        s,
        "/api/inventory-reports/movement",
        params={"date_from": "2026-01-01", "date_to": "2034-12-31"},
    ).json()
    total_txns = int(report.get("summary", {}).get("total_txns", 0) or 0)
    assert total_txns > 100, "fixture expectation invalid: total movements not above truncation threshold"
    assert len(report.get("data", [])) == total_txns


def test_t02_in_transit_must_include_partially_received(ctx):
    # Module: T02 in-transit should include dispatched + partially_received with pending cargo
    db = ctx["db"]
    s = ctx["owner_xx"]
    company_id = ctx["xx_company_id"]
    date_from = "2026-01-01"
    date_to = "2034-12-31"

    expected = []
    cur = db.site_transfers_v2.find(
        {
            "company_id": company_id,
            "status": {"$in": ["dispatched", "partially_received"]},
            "transfer_date": {"$gte": date_from, "$lte": date_to},
        },
        {"_id": 0, "transfer_no": 1, "line_items": 1},
    )
    for tr in cur:
        pending = 0.0
        for line in tr.get("line_items", []):
            pending += float(line.get("quantity", 0) or 0) - float(line.get("received_quantity", 0) or 0) - float(line.get("returned_quantity", 0) or 0)
        if round(pending, 4) > 0:
            expected.append(tr.get("transfer_no"))

    report = _req(
        s,
        "/api/site-transfer-reports/in-transit",
        params={"date_from": date_from, "date_to": date_to},
    ).json()
    actual = [r.get("transfer_no") for r in report.get("data", [])]

    assert sorted(actual) == sorted(expected)


def test_z01_wallet_balances_should_use_dated_ledger_not_current_cache(ctx):
    # Module: Z01 dated opening/future-opening check via wallet ledger comparison
    s = ctx["owner_xx"]
    db = ctx["db"]
    company_id = ctx["xx_company_id"]
    wallet_id = ctx["opening167"]["wallet_id"]
    as_of = "2030-12-31"

    wallet = db.roznamcha_wallets.find_one({"company_id": company_id, "id": wallet_id}, {"_id": 0, "name": 1})
    assert wallet, "wallet from opening167 manifest not found"

    ledger = _req(s, f"/api/roznamcha/ledger/{wallet_id}", params={"date_to": as_of}).json()
    expected = round(float(ledger.get("summary", {}).get("current_balance", 0) or 0), 2)

    report = _req(s, "/api/roznamcha-reports/wallet-balances", params={"date_to": as_of}).json()
    row = next((r for r in report.get("data", []) if r.get("wallet_name") == wallet["name"]), None)
    assert row is not None, "wallet row missing in Z01"
    assert round(float(row.get("current_balance", 0) or 0), 2) == expected


def test_clean_company_it5105_true_zero_and_no_false_missing_history(ctx):
    # Module: clean-company check on mapped 175 routes and false missing-history detection
    s = ctx["owner_it"]
    db = ctx["db"]
    company_id = ctx["it_company_id"]
    entries = ctx["coverage175"].get("entries", [])

    # genuine zero/empty source verification first
    financial_cols = [
        "bills", "challans", "payments", "govt_receipts", "site_transfers_v2", "stock_transactions",
        "inventory_stock", "roznamcha_entries", "roznamcha_expenses", "salary_slips", "opening_balances",
        "other_income", "expenses", "salary_payments", "loans_v2", "loan_drawdowns", "loan_payments_v2",
        "fd_master", "bg_master", "fd_cash_movements", "bg_charges",
    ]
    counts = {c: db[c].count_documents({"company_id": company_id}) for c in financial_cols}
    assert sum(counts.values()) == 0, f"IT5105 is not empty: {counts}"

    probed = 0
    warnings = []
    failures = []
    for entry in entries:
        path = entry.get("mapped_route")
        if not path:
            continue
        params = clean_params(entry)
        resp = s.get(f"{BASE_URL}{path}", params=params, timeout=60)
        probed += 1
        if resp.status_code >= 500:
            failures.append({"id": entry.get("id"), "path": path, "status": resp.status_code})
            continue
        if resp.headers.get("content-type", "").startswith("application/json"):
            try:
                payload = resp.json()
            except Exception:
                payload = None
            text = json.dumps(payload).lower() if payload is not None else ""
            if actual_missing_history(payload):
                warnings.append({"id": entry.get("id"), "path": path})
            if resp.status_code == 200:
                unexpected_money = nonzero_financial_values(payload)
                assert not unexpected_money, (entry.get("id"), unexpected_money[:20])

    assert probed >= 175
    assert not failures, f"clean-company mapped routes 5xx failures: {failures[:8]}"
    assert not warnings, f"false missing-history warnings for clean zero company: {warnings[:8]}"
