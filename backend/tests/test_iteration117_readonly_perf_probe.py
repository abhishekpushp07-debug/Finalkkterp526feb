"""Iteration117: bounded readonly probe (20 calls, max concurrency=2) + index evidence."""

from __future__ import annotations

import asyncio
import json
import statistics
import time
from pathlib import Path

import httpx
import pytest
from dotenv import dotenv_values

from auth_session_helper import login_session
from deps import raw_db


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
REPORT_PATH = Path("/app/test_reports/iteration117_readonly_probe.json")


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _rowcount(payload: dict) -> int:
    if not isinstance(payload, dict):
        return 0
    for key in ("advances", "slips", "payments", "entries", "sites", "parties", "banks", "fds", "bgs"):
        if isinstance(payload.get(key), list):
            return len(payload[key])
    if isinstance(payload.get("summary"), dict):
        return len(payload["summary"])
    return len(payload)


@pytest.mark.asyncio(loop_scope="session")
async def test_iteration117_bounded_readonly_probe_and_index_evidence():
    sess = login_session("XX0000", "1")
    auth = sess.headers.get("Authorization")
    assert auth, "Missing Authorization header from auth_session_helper"

    m116 = _load_json(Path("/app/test_reports/phaud116_manifest.json"))
    m117 = _load_json(Path("/app/test_reports/phaud117_manifest.json"))
    assert m116.get("staff_party_id") and m116.get("staff_id")
    assert m117.get("ids", {}).get("staff_party_id") and m117.get("ids", {}).get("staff_id")

    endpoints = [
        f"/api/staff-advances?limit=25&search=PHAUD117",
        f"/api/salary-v2/slips?month=2027-03&staff_id={m117['ids']['staff_id']}&limit=20",
        f"/api/salary-v2/ledger/{m117['ids']['staff_id']}",
        f"/api/ledgers/{m117['ids']['staff_party_id']}?from_date=2027-03-01&to_date=2027-04-30",
        f"/api/reports/bank-book?bank_account_id={m117['ids']['bank_id']}&from_date=2027-03-01&to_date=2027-04-30",
        f"/api/staff-advances/{m116['advance_id']}",
        f"/api/salary-v2/ledger/{m116['staff_id']}",
        f"/api/ledgers/{m116['staff_party_id']}?from_date=2027-01-01&to_date=2027-02-28",
        "/api/fd-bg/fd?limit=20",
        "/api/fd-bg/bg?limit=20",
    ]
    calls = endpoints * 2  # exactly 20 calls

    sem = asyncio.Semaphore(2)
    rows = []

    async def hit(client: httpx.AsyncClient, path: str):
        async with sem:
            t0 = time.perf_counter()
            r = await client.get(path)
            dt = (time.perf_counter() - t0) * 1000
            payload = {}
            try:
                payload = r.json()
            except Exception:
                payload = {}
            rows.append({
                "path": path,
                "status": r.status_code,
                "latency_ms": round(dt, 2),
                "payload_bytes": len(r.content or b""),
                "rowcount": _rowcount(payload),
            })

    async with httpx.AsyncClient(base_url=BASE_URL, headers={"Authorization": auth}, timeout=60.0) as client:
        await asyncio.gather(*(hit(client, p) for p in calls))

    bad = [r for r in rows if r["status"] != 200]
    assert not bad, f"Readonly probe non-200 responses: {bad[:3]}"

    lats = sorted(r["latency_ms"] for r in rows)
    p50 = statistics.median(lats)
    p95 = lats[min(len(lats) - 1, int(len(lats) * 0.95) - 1)]

    idx_staff_adv = await raw_db.staff_advances.index_information()
    idx_settle = await raw_db.staff_advance_settlements.index_information()
    idx_fd = await raw_db.fd_master.index_information()
    idx_fd_cash = await raw_db.fd_cash_movements.index_information()

    REPORT_PATH.write_text(json.dumps({
        "scope": "bounded_readonly_probe_not_capacity_test",
        "total_calls": len(rows),
        "max_concurrency": 2,
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "rows": rows,
        "index_evidence": {
            "staff_advances_indexes": sorted(idx_staff_adv.keys()),
            "staff_advance_settlements_indexes": sorted(idx_settle.keys()),
            "fd_master_indexes": sorted(idx_fd.keys()),
            "fd_cash_movement_indexes": sorted(idx_fd_cash.keys()),
        },
    }, indent=2), encoding="utf-8")

    assert len(rows) == 20
