"""Regression tests for capacity_load_driver measurement v2 behavior."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values

import capacity_load_driver as cld


@dataclass
class _Case:
    # workload path behavior
    op: str = "bills_list"
    workload_status: int | None = 200
    workload_body: str = ""
    workload_headers: dict[str, str] = field(default_factory=dict)
    workload_exception: Exception | None = None

    # post-check behavior
    dashboard_body: dict | None = None
    bank_book_body: dict | None = None

    # health endpoint sequence (falls back to 200)
    health_statuses: list[int] = field(default_factory=lambda: [200, 200, 200])

    # DB / integrity behavior
    label: str = "unit"
    write_journal_mismatch: bool = False
    story_changed: bool = False

    health_calls: int = 0
    stage_regex_calls: int = 0
    fp_calls: int = 0


class _FakeCursor:
    def __init__(self, rows):
        self._rows = list(rows)

    def sort(self, *_args, **_kwargs):
        return self

    def batch_size(self, *_args, **_kwargs):
        return self

    def limit(self, n: int):
        return _FakeCursor(self._rows[:n])

    def __iter__(self):
        return iter(self._rows)


class _FakeExpensesCollection:
    def __init__(self, case: _Case, run_id: str):
        self.case = case
        self.run_id = run_id

    def find(self, query, _projection=None):
        regex = ((query or {}).get("remarks") or {}).get("$regex", "")
        # prior writes query
        if regex == f"^CAP98\\|{self.run_id}\\|":
            return _FakeCursor([])

        # stage label prefix query is called twice:
        # first: precheck for existing writes (must be empty)
        # second: post-run persisted write verification
        if regex.startswith("^") and f"CAP98\\|{self.run_id}\\|" in regex:
            self.case.stage_regex_calls += 1
            if self.case.stage_regex_calls == 1:
                return _FakeCursor([])
            if self.case.op != "expense_write_cash_1":
                return _FakeCursor([])
            if self.case.write_journal_mismatch:
                return _FakeCursor([
                    {
                        "id": "W_MISMATCH",
                        "amount": 1,
                        "is_cash": True,
                        "bank_account_id": None,
                        "remarks": f"CAP98|{self.run_id}|{self.case.label}|u1|1",
                    }
                ])
            return _FakeCursor([
                {
                    "id": "W1",
                    "amount": 1,
                    "is_cash": True,
                    "bank_account_id": None,
                    "remarks": f"CAP98|{self.run_id}|{self.case.label}|u1|1",
                }
            ])

        return _FakeCursor([])


class _FakeDb:
    def __init__(self, case: _Case, run_id: str):
        self.expenses = _FakeExpensesCollection(case, run_id)


class _FakeMongoClient:
    def __init__(self, db):
        self._db = db

    def __getitem__(self, _db_name):
        return self._db


class _Resp:
    def __init__(self, status: int, body: str, headers: dict[str, str] | None = None):
        self.status = status
        self._body = body
        self.headers = headers or {}

    async def text(self):
        return self._body


class _ReqCtx:
    def __init__(self, resp: _Resp | None = None, exc: Exception | None = None):
        self._resp = resp
        self._exc = exc

    async def __aenter__(self):
        if self._exc:
            raise self._exc
        return self._resp

    async def __aexit__(self, exc_type, exc, tb):
        return False


def _fake_session_factory(case: _Case):
    class _FakeClientSession:
        def __init__(self, *args, **kwargs):
            _ = args, kwargs

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        def get(self, url, headers=None, timeout=None):
            _ = headers, timeout
            if "/api/health" in url:
                idx = case.health_calls
                case.health_calls += 1
                status = case.health_statuses[idx] if idx < len(case.health_statuses) else 200
                return _ReqCtx(_Resp(status, json.dumps({"status": "ok"})))

            if "/api/bills" in url:
                if case.workload_exception:
                    return _ReqCtx(exc=case.workload_exception)
                return _ReqCtx(_Resp(case.workload_status or 200, case.workload_body, case.workload_headers))

            if "/api/reports/bank-book" in url:
                body = case.bank_book_body or {"banks": [{"bank_id": "b1", "closing_balance": 6_000_000}]}
                return _ReqCtx(_Resp(200, json.dumps(body), {"content-type": "application/json"}))

            if "/api/dashboard/stats" in url:
                body = case.dashboard_body or {
                    "bills": {"total": 600_000},
                    "payments": {"total": 400_000},
                    "expenses": {"total": 200_000 + int(case.op == "expense_write_cash_1")},
                    "receipts": {"total_amount": 36_000_000},
                    "_source": "live",
                }
                return _ReqCtx(_Resp(200, json.dumps(body), {"content-type": "application/json"}))

            return _ReqCtx(_Resp(200, "{}", {"content-type": "application/json"}))

        def post(self, url, headers=None, json=None):
            _ = headers, json
            if "/api/expenses" in url:
                if case.workload_exception:
                    return _ReqCtx(exc=case.workload_exception)
                body = {
                    "expense": {
                        "id": "W1",
                        "company_id": "c1",
                        "amount": 1,
                        "is_cash": True,
                        "bank_account_id": None,
                        "remarks": f"CAP98|RUNX|{case.label}|u1|1",
                    }
                }
                return _ReqCtx(_Resp(case.workload_status or 201, json_module.dumps(body), {"content-type": "application/json"}))
            return _ReqCtx(_Resp(200, "{}", {"content-type": "application/json"}))

    # avoid shadowing stdlib json in post signature
    import json as json_module

    return _FakeClientSession


async def _run_case(monkeypatch, tmp_path: Path, case: _Case, duration_s: int = 1):
    run_id = "RUNX"
    stage_file = tmp_path / f"stage_{case.label}.json"
    index_file = tmp_path / "stage_global_index.jsonl"

    fake_db = _FakeDb(case, run_id)

    monkeypatch.setattr(cld, "helper_env", lambda: ("https://example.test", "mongodb://localhost:27017", "db"))
    monkeypatch.setattr(cld, "run_ctx", lambda: (run_id, tmp_path))
    monkeypatch.setattr(cld, "load_manifests", lambda _rd: (
        {"company_id": "c1", "bank_id": "b1"},
        {"exact_2m_reached": True, "counts": {"total_core": 2_000_000}, "selected_bank_id": "b1"},
    ))
    monkeypatch.setattr(cld, "build_context", lambda _db, _rid, _setup, _verify: {
        "company_id": "c1",
        "company_code": "LO2600",
        "company_name": "Load Lab",
        "bank_id": "b1",
        "site_ids": ["s1"],
        "party_id": "p1",
        "tokens": [("u1", "tok1")],
        "bill_ids": ["bill-1"],
    })
    monkeypatch.setattr(cld, "stage_paths", lambda _run_dir, _label, _vu: (stage_file, index_file))
    monkeypatch.setattr(cld, "resource_snapshot", lambda: {
        "ts": "2026-01-01T00:00:00+00:00",
        "memory_current": 1,
        "memory_max": 100,
        "memory_pct": 1.0,
        "disk_free": 10 * (1 << 30),
        "disk_total": 20 * (1 << 30),
        "cpu_cgroup": {},
    })
    monkeypatch.setattr(cld.random, "uniform", lambda _a, _b: 1.1)
    monkeypatch.setattr(cld, "choose_op", lambda: case.op)

    def _story_fp(_db):
        if case.story_changed:
            case.fp_calls += 1
            return {"fp": case.fp_calls}
        return {"fp": 1}

    monkeypatch.setattr(cld, "story_fingerprint", _story_fp)
    monkeypatch.setattr(cld.pymongo, "MongoClient", lambda _url: _FakeMongoClient(fake_db))
    monkeypatch.setattr(cld.aiohttp, "ClientSession", _fake_session_factory(case))

    return await cld.run_stage(vu=1, duration_s=duration_s, label=case.label)


# Measurement v2 transport counting: 429 HTML should count once and stop immediately.
@pytest.mark.asyncio
async def test_measurement_v2_stops_on_first_429_html_and_counts_one_failure(monkeypatch, tmp_path):
    case = _Case(
        label="v2-429",
        op="bills_list",
        workload_status=429,
        workload_body="<html><title>Just a moment...</title></html>",
        workload_headers={"content-type": "text/html", "cf-ray": "x", "cf-mitigated": "challenge"},
    )
    out = await _run_case(monkeypatch, tmp_path, case)
    result = out["result"]

    assert result["measurement_version"] == 2
    assert result["total_requests_observed"] == 1
    assert result["unexpected_failures"] == 1
    assert result["stop_reason"] == "gateway_blocked:429_html_challenge"
    assert len(result["validation_failures"]) == 1
    assert "unexpected status" in result["validation_failures"][0]["issue"]
    assert result["slo"]["pass"]["stage_completed"] is False


# Measurement v2 transport errors: one failure only; no secondary payload/non-json inflation.
@pytest.mark.asyncio
async def test_measurement_v2_transport_exception_not_double_counted(monkeypatch, tmp_path):
    case = _Case(
        label="v2-exc",
        op="bills_list",
        workload_exception=RuntimeError("socket dropped"),
    )
    out = await _run_case(monkeypatch, tmp_path, case)
    result = out["result"]

    assert result["total_requests_observed"] == 1
    assert result["unexpected_failures"] == 1
    assert len(result["validation_failures"]) == 1
    issue = result["validation_failures"][0]["issue"]
    assert "request exception" in issue
    assert all("non-json response" not in vf["issue"] for vf in result["validation_failures"])


# Measurement v2 metrics basis: successful latency + measured interval throughput denominator + SLO field agreement.
@pytest.mark.asyncio
async def test_measurement_v2_success_latency_and_throughput_basis(monkeypatch, tmp_path):
    good_rows = [{"company_id": "c1"} for _ in range(50)]
    case = _Case(
        label="v2-ok",
        op="bills_list",
        workload_status=200,
        workload_body=json.dumps({"bills": good_rows}),
        workload_headers={"content-type": "application/json"},
    )
    out = await _run_case(monkeypatch, tmp_path, case)
    result = out["result"]

    route = result["route_metrics"]["bills_list"]
    assert route["successful_count"] >= 1
    assert route["successful_p95_including_json_ms"] >= 0

    measured = result["measured_load_interval_s"]
    assert measured > 0
    expected_rps = round(result["total_requests_observed"] / measured, 3)
    assert result["throughput_rps"] == expected_rps
    assert result["elapsed_s"] >= measured
    assert result["slo"]["actual"]["zero_financial_mismatch"] == result["slo"]["pass"]["zero_financial_mismatch"]


# Measurement v2 integrity guards: write-journal mismatch must fail and surface source-ID reconciliation issue.
@pytest.mark.asyncio
async def test_measurement_v2_write_journal_mismatch_always_fails(monkeypatch, tmp_path):
    case = _Case(
        label="v2-write-mismatch",
        op="expense_write_cash_1",
        workload_status=201,
        write_journal_mismatch=True,
    )
    out = await _run_case(monkeypatch, tmp_path, case)
    result = out["result"]

    assert result["writes"]["source_journal_verified"] is False
    assert any("write journal mismatch" in vf["issue"].lower() for vf in result["validation_failures"])
    assert result["slo"]["actual"]["zero_financial_mismatch"] is False
    assert result["significant_errors"] is True


# RFC 9111 section 5.2.2.5: no-store prohibits storage by BOTH private and
# shared caches. The preview edge replaces our private,no-store with the
# equally safe no-store,no-cache,must-revalidate. Test semantics, not spelling.
def test_monetary_endpoints_disallow_cache_storage():
    frontend_env = dotenv_values("/app/frontend/.env")
    base_url = frontend_env["REACT_APP_BACKEND_URL"].rstrip("/")

    session = requests.Session()
    login = session.post(
        f"{base_url}/api/auth/login",
        json={"company_code": "LO2600", "phone": "9000999000"},
        timeout=120,
    )
    assert login.status_code == 200, f"Login unavailable for cache-control verification: {login.status_code}"
    token = login.json().get("token")
    session.headers.update({"Authorization": f"Bearer {token}"})

    banks = session.get(f"{base_url}/api/bank-accounts?page=1&limit=50", timeout=120)
    assert banks.status_code == 200, f"bank accounts failed: {banks.status_code} {banks.text[:200]}"
    rows = banks.json().get("accounts", [])
    assert rows, "No LO2600 bank account found for bank-book header check"
    bank_id = rows[0]["id"]

    dash = session.get(
        f"{base_url}/api/dashboard/stats",
        params={"from_date": "2026-01-01", "to_date": "2026-03-31"},
        timeout=120,
    )
    assert dash.status_code == 200, f"dashboard failed: {dash.status_code} {dash.text[:200]}"
    dash_cc = dash.headers.get("Cache-Control", "").lower()

    bank_book = session.get(
        f"{base_url}/api/reports/bank-book",
        params={"bank_account_id": bank_id, "from_date": "2026-01-01", "to_date": "2026-03-31"},
        timeout=120,
    )
    assert bank_book.status_code == 200, f"bank-book failed: {bank_book.status_code} {bank_book.text[:200]}"
    bank_cc = bank_book.headers.get("Cache-Control", "").lower()

    failures = []
    if "no-store" not in {part.strip() for part in dash_cc.split(",")} or "public" in dash_cc:
        failures.append(f"/api/dashboard/stats Cache-Control='{dash_cc}'")
    if "no-store" not in {part.strip() for part in bank_cc.split(",")} or "public" in bank_cc:
        failures.append(f"/api/reports/bank-book Cache-Control='{bank_cc}'")
    assert not failures, " ; ".join(failures)


@pytest.mark.asyncio
async def test_measurement_v2_acknowledged_write_must_match_persisted_source(monkeypatch, tmp_path):
    case = _Case(label="v2-write-ok", op="expense_write_cash_1", workload_status=201)
    result = (await _run_case(monkeypatch, tmp_path, case))["result"]
    assert result["writes"]["source_journal_verified"] is True
    assert result["writes"]["persisted_ids"] == result["writes"]["all_acknowledged_ids"] == ["W1"]
    assert result["unexpected_failures"] == 0
    assert result["slo"]["actual"]["zero_financial_mismatch"] is True
    assert not result["validation_failures"]
    # A write-only unit case does not establish read latency; retain that gate.
    assert result["slo"]["pass"]["read_p95_lt_2000ms"] is False


@pytest.mark.asyncio
@pytest.mark.parametrize("fault", ["bank", "dashboard", "story"])
async def test_measurement_v2_reconciliation_faults_fail_stage(monkeypatch, tmp_path, fault):
    case = _Case(label=f"v2-{fault}-fault", workload_body=json.dumps({"bills": [{"company_id": "c1"}] * 50}))
    if fault == "bank":
        case.bank_book_body = {"banks": [{"bank_id": "b1", "closing_balance": 5999999}]}
    elif fault == "dashboard":
        case.dashboard_body = {"bills": {"total": 599999}, "payments": {"total": 400000}, "expenses": {"total": 200000}, "receipts": {"total_amount": 36000000}}
    else:
        case.story_changed = True
    result = (await _run_case(monkeypatch, tmp_path, case))["result"]
    assert result["significant_errors"] is True
    assert result["slo"]["actual"]["zero_financial_mismatch"] is False
