"""Unit coverage for WP stock/planned report invariants (in-memory only, current S1 contract; S4 movement math in test_wp_s4_movement_unit)."""
import asyncio

import pytest

import wp_material_reports as wpm
import wp_sources
from routers import work_programme_reports as wp_reports

USER = {"company_id": "cid"}
CEMENT = {"site_id": "sid", "stage_id": "st1", "item_id": "cem", "item_name": "Cement", "uom": "bag"}


def _wire(monkeypatch: pytest.MonkeyPatch, material: dict, done: float = 0, plan: dict | None = None, lots: tuple = (), txns: tuple = ()) -> None:
    async def sites(_user: dict, _ids: object = None) -> tuple:
        return [{"id": "sid", "name": "Site"}], {"sid": {"start_date": "2026-01-01", "total_months": 12}}, []

    async def wp(_cid: str, _ids: list) -> dict:
        return {"default": {}, "plan": {"st1": plan or {}}, "stages": [{"id": "st1", "site_id": "sid", "stage_name": "Footing"}],
                "materials": [{**CEMENT, **material}], "exec": {("st1", "cem"): {"executed_qty": done}}}

    async def complete(coll: str, query: dict, *_a: object, **_k: object) -> list:
        if coll == "inventory_stock":
            return [{"site_id": "sid", "item_id": "cem", "item_name": "Cement", "quantity": q} for q in lots]
        rng = query.get("txn_date") or {}
        kept = [t for t in txns if any(all(k in t if v == {"$exists": True} else t.get(k) == v for k, v in c.items()) for c in query["$or"])]
        return [t for t in kept if rng.get("$gte", "") <= t["txn_date"] <= rng.get("$lte", "9999")]

    monkeypatch.setattr(wpm, "wp_sites", sites)
    monkeypatch.setattr(wpm, "load_wp", wp)
    monkeypatch.setattr(wp_sources, "complete", complete)


def _s1(monkeypatch: pytest.MonkeyPatch, lots: tuple, target: float, done: float, planned: float) -> dict:
    _wire(monkeypatch, {"planned_qty": planned, "target_qty": target}, done=done, lots=lots)
    return asyncio.run(wp_reports.s1_stock_vs_planned(site_id="sid", as_of="2026-12-01", user=USER))["data"][0]


def test_s1_overexecution_does_not_create_phantom_extra_need(monkeypatch: pytest.MonkeyPatch) -> None:
    row = _s1(monkeypatch, (10,), target=50, done=80, planned=30)
    assert row["remaining_qty"] == 0
    assert row["on_hand"] == 10
    assert row["gap_qty"] == 10
    assert row["status"] == "enough"


def test_s1_multiple_stock_lots_sum_correctly(monkeypatch: pytest.MonkeyPatch) -> None:
    row = _s1(monkeypatch, (30, 27), target=75, done=28, planned=50)
    assert row["on_hand"] == 57
    assert row["remaining_qty"] == 47
    assert row["gap_qty"] == 10
    assert row["baseline_gap_qty"] == -18
