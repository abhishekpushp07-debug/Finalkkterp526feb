"""S4 Monthly Movement vs Plan: use = issues − linked returns on their own dates; receipts are not use (in-memory only)."""
import asyncio

import pytest

from routers import work_programme_reports as wp_reports
from test_wp_report_movements_unit_iter182 import USER, _wire


def _txn(tid: str, kind: str, day: str, qty: float, amount: float, source: str | None = None) -> dict:
    line = {"item_id": "cem", "item_name": "Cement", "unit": "bag", "quantity": qty, "amount": amount, "wp_stage_id": "st1"}
    return {"id": tid, "site_id": "sid", "txn_type": kind, "txn_date": day, "items": [line], **({"source_consumption_id": source} if source else {})}


def _s4(date_from: str, date_to: str) -> dict:
    return asyncio.run(wp_reports.s4_movement_variance(site_id="sid", date_from=date_from, date_to=date_to, user=USER))


def test_s4_linked_return_reduces_use_on_its_own_date(monkeypatch: pytest.MonkeyPatch) -> None:
    txns = (_txn("c1", "consumption", "2026-03-05", 30, 300), _txn("r1", "return_in", "2026-03-20", 5, 50, "c1"),
            _txn("c2", "consumption", "2026-05-10", 3, 30), _txn("g1", "grn_receive", "2026-03-06", 99, 990))
    _wire(monkeypatch, {"target_qty": 50, "target_amt": 500}, plan={3: 50, 5: 50}, txns=txns)
    march, may, before_return = _s4("2026-03-01", "2026-03-31"), _s4("2026-05-01", "2026-05-31"), _s4("2026-03-05", "2026-03-19")
    assert [(r["month"], r["actual_qty"], r["actual_value"], r["target_value"]) for r in march["data"]] == [("2026-03", 25, 250.0, 250.0)]
    assert [(r["month"], r["actual_value"]) for r in may["data"]] == [("2026-05", 30.0)]
    assert [(r["month"], r["actual_value"]) for r in before_return["data"]] == [("2026-03", 300.0)]
    assert before_return["sections"]["months"][0]["coverage"] == "part month"
    assert march["sections"]["months"][0]["coverage"] == "full month"
