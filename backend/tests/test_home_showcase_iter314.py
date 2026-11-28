"""Pocket C2a (2026-11-29): Home showcase figures (GET /api/home/showcase). For every user of three companies the figure equals the
number the card's own page shows in its default view, and is left out exactly when that page says 403. Read-only, in-process."""
import os
import sys
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import httpx
import pytest

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402

from tests.inprocess_loop import LOOP  # noqa: E402  (one loop shared by every in-process test file)
CODES = ("ST7301", "JO2026", "FU1750")


@pytest.fixture(scope="module")
def people():
    async def load():
        out = []
        for code in CODES:
            c = await raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1})
            users = await raw_db.users.find({"company_id": c["id"], "is_active": {"$ne": False}}, {"_id": 0}).sort("phone", 1).to_list(12)
            out += [(code, u) for u in users]
        return out
    return LOOP.run_until_complete(load())


@pytest.fixture(scope="module")
def call():
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=180)

    def get(user, path, **params):
        h = {"Authorization": "Bearer " + create_access_token({"user_id": user["id"], "company_id": user["company_id"], "pv": user.get("pin_version", 0)})}
        return LOOP.run_until_complete(client.get("/api" + path, headers=h, params=params))
    return get


def kpi(rows, kind):
    return next(r["value"] for r in rows if r.get("drilldown_type") == kind)


def test_every_figure_is_its_page_number_or_left_out(people, call):
    today = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d")
    seen = {"shown": 0, "left_out": 0}
    for code, user in people:
        r = call(user, "/home/showcase")
        if user.get("is_ceo"):
            continue
        assert r.status_code == 200, (code, user.get("phone"), r.text)
        f = r.json()
        insights = call(user, "/simple-reports/company/detailed-analysis")
        if insights.status_code == 200:
            k = insights.json()["kpis"]
            assert f["expense"]["value"] == kpi(k, "cost_total_expense"), (code, user["phone"])
            boss = user.get("is_owner") or user.get("is_super_admin")
            assert (f["receipts"] or {}).get("value") == (kpi(k, "revenue_gross") if boss else None)
            if boss:
                assert f["receipts"]["net"] == kpi(k, "revenue_net")
        else:
            assert f["expense"] is None and f["receipts"] is None, (code, user["phone"], insights.status_code)
        dues = call(user, "/dues-advance-book", show="all", sort="amount")
        assert (f["dues"] or {}).get("value") == (dues.json()["summary"]["dues"] if dues.status_code == 200 else None), (code, user["phone"])
        cash = call(user, "/reports/cash-day-book", date_from=today, date_to=today)
        assert (f["cash"] or {}).get("value") == (cash.json()["summary"]["cash_out"] if cash.status_code == 200 else None), (code, user["phone"])
        for name in ("expense", "dues", "cash"):
            seen["shown" if f[name] is not None else "left_out"] += 1
    assert seen["shown"] and seen["left_out"], seen   # both cases really happened


def test_owner_gets_all_four_small_and_fast(people, call):
    code, owner = next((c, u) for c, u in people if c == "ST7301" and u.get("is_owner"))
    call(owner, "/home/showcase")
    start = time.perf_counter()
    r = call(owner, "/home/showcase")
    took = time.perf_counter() - start
    assert r.status_code == 200 and all(r.json()[k] is not None for k in ("receipts", "expense", "dues", "cash"))
    assert len(r.content) < 600 and took < 2.0, (len(r.content), took)


def test_route_has_a_reviewed_policy():
    from access_control.catalog import POLICIES
    policy = POLICIES[("GET", "/api/home/showcase")]
    assert policy["kind"] == "self" and "No new right" in policy["note"]
