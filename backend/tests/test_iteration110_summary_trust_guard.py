"""Iteration110 regression: summary trust gate fail-closed + canonical dashboard fallback/cache."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path

import pytest
import pymongo
import requests
from dotenv import dotenv_values
from auth_session_helper import login_session

import materialization


# Dashboard/materialization verification using preview API + isolated function-level stubs.
FRONTEND_ENV = dotenv_values("/app/frontend/.env")
BACKEND_ENV = dotenv_values("/app/backend/.env")
BASE_URL = FRONTEND_ENV["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = BACKEND_ENV["MONGO_URL"]
DB_NAME = BACKEND_ENV["DB_NAME"]
MANIFEST_PATH = Path("/app/test_reports/clean_story/manifest.json")


def _login(company_code: str, phone: str) -> requests.Session:
    return login_session(company_code, phone)


def _source_bill_sum(company_id: str, from_date: str, to_date: str, site_ids: list[str] | None = None) -> float:
    db = pymongo.MongoClient(MONGO_URL)[DB_NAME]
    q = {"company_id": company_id, "bill_date": {"$gte": from_date, "$lte": to_date},
         "bill_type": {"$ne": "site_transfer_bill"}, "document_type": {"$ne": "site_to_site"},
         "status": {"$ne": "cancelled"}}
    if site_ids:
        q["site_id"] = {"$in": site_ids}
    rows = list(db.bills.aggregate([
        {"$match": q},
        {"$group": {"_id": None, "total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}},
    ]))
    return float(rows[0]["total"]) if rows else 0.0


def _jo_company_id() -> str:
    db = pymongo.MongoClient(MONGO_URL)[DB_NAME]
    row = db.companies.find_one({"code": "JO2026"}, {"_id": 0, "id": 1})
    assert row and row.get("id"), "JO2026 company missing"
    return row["id"]


def _site_a_from_manifest() -> str:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    site_id = manifest["masters"]["site_a"]["id"]
    assert site_id, "site_a id missing in clean-story manifest"
    return site_id


@dataclass
class _FakeCursor:
    rows: list[dict]

    async def to_list(self, _: int):
        return self.rows


class _FakeDailySummary:
    def __init__(self, rows: list[dict]):
        self.rows = rows

    def aggregate(self, *_args, **_kwargs):
        return _FakeCursor(self.rows)


class _FakeDb:
    def __init__(self, rows: list[dict]):
        self.daily_summary = _FakeDailySummary(rows)


@pytest.mark.asyncio
async def test_summary_range_is_verified_rejects_missing_partial_duplicate_and_legacy(monkeypatch):
    # missing coverage (expected=2, observed=1)
    monkeypatch.setattr(materialization, "db", _FakeDb([{"count": 1, "verified": 1}]))
    assert await materialization.summary_range_is_verified("co", "2026-01-01", "2026-01-02", None) is False

    # duplicate/partial verification (observed count matches expected but verified doesn't)
    monkeypatch.setattr(materialization, "db", _FakeDb([{"count": 2, "verified": 1}]))
    assert await materialization.summary_range_is_verified("co", "2026-01-01", "2026-01-02", None) is False

    # legacy/unverified (coverage present, none certified)
    monkeypatch.setattr(materialization, "db", _FakeDb([{"count": 2, "verified": 0}]))
    assert await materialization.summary_range_is_verified("co", "2026-01-01", "2026-01-02", None) is False


def test_dashboard_stats_falls_back_to_canonical_and_cache_is_not_materialized_for_jo2026():
    sess = _login("JO2026", "9000000201")
    company_id = _jo_company_id()

    params = {"from_date": "2026-01-01", "to_date": "2026-01-31"}
    first = sess.get(f"{BASE_URL}/api/dashboard/stats", params=params, timeout=120)
    assert first.status_code == 200, f"first stats failed: {first.status_code} {first.text[:240]}"
    first_body = first.json()

    second = sess.get(f"{BASE_URL}/api/dashboard/stats", params=params, timeout=120)
    assert second.status_code == 200, f"second stats failed: {second.status_code} {second.text[:240]}"
    second_body = second.json()

    canonical_sum = round(_source_bill_sum(company_id, "2026-01-01", "2026-01-31"), 2)
    assert first_body.get("_source") == "canonical"
    assert second_body.get("_source") == "canonical"
    assert round(float(first_body["bills"]["total_amount"]), 2) == canonical_sum == 222380.00
    assert round(float(second_body["bills"]["total_amount"]), 2) == canonical_sum


def test_dashboard_stats_site_scope_stays_canonical_for_jo2026_site_a():
    sess = _login("JO2026", "9000000201")
    company_id = _jo_company_id()
    site_a_id = _site_a_from_manifest()

    params = {"from_date": "2026-10-01", "to_date": "2026-10-31", "site_ids": site_a_id}
    resp = sess.get(f"{BASE_URL}/api/dashboard/stats", params=params, timeout=120)
    assert resp.status_code == 200, f"stats site scope failed: {resp.status_code} {resp.text[:240]}"
    body = resp.json()

    canonical_sum = round(_source_bill_sum(company_id, "2026-10-01", "2026-10-31", [site_a_id]), 2)
    assert body.get("_source") == "canonical"
    assert round(float(body["bills"]["total_amount"]), 2) == canonical_sum == 0.0
