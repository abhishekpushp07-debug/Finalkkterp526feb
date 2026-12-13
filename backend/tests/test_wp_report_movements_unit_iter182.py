"""Unit coverage for WP movement math and stock/planned report invariants (in-memory only)."""

from __future__ import annotations

import asyncio
import sys


if "/app/backend" not in sys.path:
    sys.path.append("/app/backend")

from routers import work_programme_reports as wp_reports


def _run(coro):
    return asyncio.run(coro)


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
    out = _run(wp_reports.s1_stock_vs_planned(site_id="sid", user={"company_id": "cid"}))   # as_of came second (by-day pocket)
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
    out = _run(wp_reports.s1_stock_vs_planned(site_id="sid", user={"company_id": "cid"}))   # as_of came second (by-day pocket)
    row = out["data"][0]
    assert row["current_stock"] == 57
    assert row["remaining_need"] == 47
    assert row["short_excess"] == 10
