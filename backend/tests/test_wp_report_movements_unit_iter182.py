"""Unit coverage for WP movement math and stock/planned report invariants (in-memory only)."""

from __future__ import annotations

import asyncio
import sys

import pytest
from fastapi import HTTPException

if "/app/backend" not in sys.path:
    sys.path.append("/app/backend")

import wp_report_movements as movements
from routers import work_programme_reports as wp_reports


def _run(coro):
    return asyncio.run(coro)


def test_monthly_consumption_rollover_gt_12_months(monkeypatch):
    # Module: month bucket rollover with year offset
    async def fake_complete(*_args, **_kwargs):
        return [
            {
                "id": "txn-15",
                "txn_type": "issue",
                "txn_date": "2027-03-05",
                "items": [{"quantity": 2, "rate": 10, "amount": 20}],
            }
        ]

    monkeypatch.setattr(movements, "complete", fake_complete)
    out = _run(movements.monthly_consumption("cid", "sid", {"start_date": "2026-01-01"}))
    assert 15 in out
    assert out[15]["amount"] == 20.0
    assert out[15]["quantity"] == 2


def test_monthly_consumption_excludes_receipts_and_transfers(monkeypatch):
    # Module: movement reports must not count receipts/transfers as consumption
    async def fake_complete(*_args, **_kwargs):
        return [
            {
                "id": "issue-ok",
                "txn_type": "issue",
                "txn_date": "2026-03-01",
                "items": [{"quantity": 3, "rate": 10, "amount": 30}],
            },
            {
                "id": "receipt-should-ignore",
                "txn_type": "receipt_in",
                "txn_date": "2026-03-01",
                "items": [{"quantity": 99, "rate": 100, "amount": 9900}],
            },
            {
                "id": "transfer-should-ignore",
                "txn_type": "transfer_in",
                "txn_date": "2026-03-01",
                "items": [{"quantity": 77, "rate": 7, "amount": 539}],
            },
        ]

    monkeypatch.setattr(movements, "complete", fake_complete)
    out = _run(movements.monthly_consumption("cid", "sid", {"start_date": "2026-01-01"}))
    assert out[3]["amount"] == 30.0
    assert out[3]["quantity"] == 3


def test_monthly_consumption_return_can_make_net_negative(monkeypatch):
    # Module: linked returns subtract from issued consumption amount/qty
    async def fake_complete(*_args, **_kwargs):
        return [
            {
                "id": "issue-1",
                "txn_type": "issue",
                "txn_date": "2026-04-10",
                "items": [{"quantity": 10, "rate": 10, "amount": 100}],
            },
            {
                "id": "ret-1",
                "txn_type": "return_in",
                "source_consumption_id": "issue-1",
                "txn_date": "2026-04-12",
                "items": [{"quantity": 12, "rate": 10, "amount": 120}],
            },
        ]

    monkeypatch.setattr(movements, "complete", fake_complete)
    out = _run(movements.monthly_consumption("cid", "sid", {"start_date": "2026-01-01"}))
    assert out[4]["amount"] == -20.0
    assert out[4]["quantity"] == -2


def test_monthly_consumption_no_data_returns_empty(monkeypatch):
    # Module: no source rows should return clean empty result
    async def fake_complete(*_args, **_kwargs):
        return []

    monkeypatch.setattr(movements, "complete", fake_complete)
    out = _run(movements.monthly_consumption("cid", "sid", {}))
    assert out == {}


def test_monthly_consumption_no_start_date_raises_409(monkeypatch):
    # Module: rows present but missing start date must fail explicitly
    async def fake_complete(*_args, **_kwargs):
        return [{"id": "i1", "txn_type": "issue", "txn_date": "2026-03-01", "items": [{"quantity": 1, "rate": 10}]}]

    monkeypatch.setattr(movements, "complete", fake_complete)
    with pytest.raises(HTTPException) as exc:
        _run(movements.monthly_consumption("cid", "sid", {}))
    assert exc.value.status_code == 409


def test_s1_overexecution_does_not_create_phantom_extra_need(monkeypatch):
    # Module: stock/planned report should clamp remaining need at zero
    async def fake_get_wp_data(_cid, _sid):
        return {
            "stocks": [{"item_name": "Cement", "quantity": 10}],
            "materials": [{"item_name": "Cement", "uom": "bag", "planned_qty": 30, "target_qty": 50}],
            "executed": [{"item_name": "Cement", "executed_qty": 80}],
            "stages": [],
            "plans": [],
            "achieved": [],
        }

    monkeypatch.setattr(wp_reports, "_get_wp_data", fake_get_wp_data)
    out = _run(wp_reports.s1_stock_vs_planned("sid", {"company_id": "cid"}))
    row = out["data"][0]
    assert row["remaining_need"] == 0
    assert row["short_excess"] == 10
    assert row["days_cover"] is None


def test_s1_multiple_stock_lots_sum_correctly(monkeypatch):
    # Module: repeated inventory lots should aggregate correctly by item
    async def fake_get_wp_data(_cid, _sid):
        return {
            "stocks": [
                {"item_name": "Cement", "quantity": 30},
                {"item_name": "Cement", "quantity": 27},
            ],
            "materials": [{"item_name": "Cement", "uom": "bag", "planned_qty": 50, "target_qty": 75}],
            "executed": [{"item_name": "Cement", "executed_qty": 28}],
            "stages": [],
            "plans": [],
            "achieved": [],
        }

    monkeypatch.setattr(wp_reports, "_get_wp_data", fake_get_wp_data)
    out = _run(wp_reports.s1_stock_vs_planned("sid", {"company_id": "cid"}))
    row = out["data"][0]
    assert row["current_stock"] == 57
    assert row["remaining_need"] == 47
    assert row["short_excess"] == 10
