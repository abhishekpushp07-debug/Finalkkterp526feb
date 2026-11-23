from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import FastAPI

from routers import work_programme


PLAN_URL = "/api/work-programme/stages/stage-a/plan-monthly"


@pytest.fixture
async def plan_endpoint(monkeypatch):
    plan = SimpleNamespace(delete_many=AsyncMock(), insert_one=AsyncMock())
    db = SimpleNamespace(
        wp_stage=SimpleNamespace(find_one=AsyncMock(return_value={"site_id": "site-a"})),
        wp_stage_plan_monthly=plan,
    )
    monkeypatch.setattr(work_programme, "db", db)
    app = FastAPI()
    app.include_router(work_programme.router)

    async def current_user():
        return {"company_id": "company-a"}

    app.dependency_overrides[work_programme.get_current_user] = current_user
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://local") as client:
        yield client, plan


@pytest.mark.parametrize("slots", [
    [(1, 40), (2, -10), (3, 70)],
    [(1, 100.25)],
    [(0, 100)],
    [(1, 40), (1, 60)],
    [(1, "NaN")],
])
async def test_invalid_plan_does_not_replace_existing_cells(plan_endpoint, slots):
    client, plan = plan_endpoint
    response = await client.put(PLAN_URL, json={"cells": [
        {"month_no": month, "planned_pct": percent} for month, percent in slots
    ]})

    assert response.status_code == 400
    plan.delete_many.assert_not_awaited()
    plan.insert_one.assert_not_awaited()


async def test_valid_plan_still_replaces_existing_cells_and_omits_zero(plan_endpoint):
    client, plan = plan_endpoint
    response = await client.put(PLAN_URL, json={"cells": [
        {"month_no": 1, "planned_pct": 40.1},
        {"month_no": 2, "planned_pct": 0},
        {"month_no": 3, "planned_pct": 59.7},
    ]})

    assert response.status_code == 200
    assert response.json()["total"] == pytest.approx(99.8)
    plan.delete_many.assert_awaited_once_with({"company_id": "company-a", "stage_id": "stage-a"})
    inserted = [call.args[0] for call in plan.insert_one.await_args_list]
    assert [(cell["month_no"], cell["planned_pct"]) for cell in inserted] == [(1, 40.1), (3, 59.7)]
    assert all(cell["site_id"] == "site-a" for cell in inserted)
