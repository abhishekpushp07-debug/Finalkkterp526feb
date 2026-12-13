"""Money guard: stock never goes below zero, a refused issue changes nothing, and stock value moves at the paisa (stock_service.update_stock).
Writes only to the throwaway MongoDB of scripts/scratch_mongo.sh (127.0.0.1:27018), never the preview or live database."""
import os
import sys
import uuid

import pytest
from fastapi import HTTPException
from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, "/app/backend")
SCRATCH, NAME = os.environ.get("SCRATCH_MONGO_URL", "mongodb://127.0.0.1:27018"), "scratch_money_guard"


@pytest.fixture
async def book(monkeypatch):
    """A fresh company in the throwaway database; the website's own update_stock writes there."""
    assert SCRATCH.endswith(":27018") and ":27017" not in SCRATCH, "stock guard runs only on the throwaway database"
    import deps
    import stock_units
    from business_commands.journal import JournalDatabase
    client = AsyncIOMotorClient(SCRATCH, serverSelectionTimeoutMS=3000)
    await client.admin.command("ping")
    raw = client[NAME]
    for module in (deps, stock_units):   # every database handle update_stock reaches, pointed at the throwaway one
        monkeypatch.setattr(module, "db", JournalDatabase(raw))
    company = f"TEST-guard-{uuid.uuid4().hex[:8]}"
    stock = planted_stock()

    async def move(qty: float, rate: float = 0, **extra) -> None:
        await stock.update_stock(company, "site-1", "cement", "Cement", "bag", qty, rate, **extra)

    async def now() -> tuple[float, float]:
        row = await raw.inventory_stock.find_one({"company_id": company, "item_id": "cement"}) or {}
        return row.get("quantity", 0), row.get("value", 0)
    yield move, now
    client.close()   # each run has its own company id in the throwaway database: nothing to clean up


def planted_stock():
    """stock_service itself; only the planted-mistake proof names a changed copy (env STOCK_SERVICE_PY)."""
    import importlib
    import importlib.util
    path = os.environ.get("STOCK_SERVICE_PY")
    if not path:
        return importlib.import_module("stock_service")
    spec = importlib.util.spec_from_file_location("stock_service_planted", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


async def test_receipt_issue_and_value(book):
    move, now = book
    await move(10, 400)
    assert await now() == (10, 4000)
    await move(-4)
    assert await now() == (6, 2400)   # issued at the average rate: 4 x 400


async def test_issue_beyond_stock_is_refused_and_changes_nothing(book):
    move, now = book
    await move(10, 400)
    await move(-4)
    with pytest.raises(HTTPException) as no:
        await move(-7)
    assert no.value.status_code == 409 and "Insufficient stock" in no.value.detail
    assert await now() == (6, 2400)


async def test_issue_with_no_stock_at_all_is_refused(book):
    move, now = book
    with pytest.raises(HTTPException) as no:
        await move(-1)
    assert no.value.status_code == 409
    assert await now() == (0, 0)


async def test_last_bag_out_leaves_zero_quantity_and_zero_value(book):
    move, now = book
    await move(3, 333.33)
    await move(-3)
    assert await now() == (0, 0)


async def test_value_to_the_paisa_half_up(book):
    move, now = book
    await move(3, 100.005)   # 300.015 -> 300.02
    assert await now() == (3, 300.02)
    await move(2, 49.995)    # 99.99 -> 99.99; total 400.01
    assert await now() == (5, 400.01)
    await move(1, 2.345)     # 2.345 -> 2.35 (half-even would say 2.34); total 402.36
    assert await now() == (6, 402.36)


async def test_value_cannot_go_below_zero(book):
    move, now = book
    await move(2, 100)
    with pytest.raises(HTTPException):
        await move(-1, value_delta=-250)
    assert await now() == (2, 200)
