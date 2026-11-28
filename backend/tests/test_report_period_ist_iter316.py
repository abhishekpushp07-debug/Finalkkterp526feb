"""Pocket D2 (2026-11-29): report period presets (Today / This month / This FY ...) follow India's day, not UTC's.
1) get_date_range at frozen moments between 00:00 and 05:30 IST, incl. 1 April and the 1st of a month.
2) Every period-preset report in /api/reports answers exactly like the same dates typed by hand (ST7301, read-only, in-process)."""
import os
import sys
from datetime import datetime as real_datetime, timezone
from zoneinfo import ZoneInfo

import httpx
import pytest

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402
from routers import reports_comprehensive as rc  # noqa: E402
from tests.inprocess_loop import LOOP  # noqa: E402
from tests.tools.d2_period_snap import PARTY, PATHS  # noqa: E402

IST = ZoneInfo("Asia/Kolkata")


def frozen(utc_text):
    class Clock(real_datetime):
        @classmethod
        def now(cls, tz=None):
            moment = real_datetime.fromisoformat(utc_text).replace(tzinfo=timezone.utc)
            return moment.astimezone(tz) if tz else moment.replace(tzinfo=None)
    return Clock


@pytest.mark.parametrize("utc, period, want", [
    ("2026-11-28T19:30:00", "today", ("2026-11-29", "2026-11-29")),   # 01:00 IST on 29 Nov
    ("2026-11-28T19:30:00", "fy", ("2026-04-01", "2026-11-29")),
    ("2027-03-31T19:00:00", "fy", ("2027-04-01", "2027-04-01")),      # 00:30 IST on 1 April: the new FY
    ("2026-11-30T20:00:00", "month", ("2026-12-01", "2026-12-01")),   # 01:30 IST on 1 December
    ("2026-12-31T20:00:00", "year", ("2027-01-01", "2027-01-01")),
    ("2026-11-29T06:00:00", "today", ("2026-11-29", "2026-11-29")),   # daytime: same as before
])
def test_presets_use_india_day(monkeypatch, utc, period, want):
    monkeypatch.setattr(rc, "datetime", frozen(utc))
    start, end = rc.get_date_range(period)
    assert (start.date().isoformat(), end.date().isoformat()) == want


def test_typed_dates_are_untouched():
    start, end = rc.get_date_range("fy", "2026-04-01", "2026-06-30")
    assert (start.date().isoformat(), end.date().isoformat()) == ("2026-04-01", "2026-06-30")


@pytest.fixture(scope="module")
def get():
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=300)

    async def owner():
        c = await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1})
        return await raw_db.users.find_one({"company_id": c["id"], "is_owner": True}, {"_id": 0})
    o = LOOP.run_until_complete(owner())
    h = {"Authorization": "Bearer " + create_access_token({"user_id": o["id"], "company_id": o["company_id"], "pv": o.get("pin_version", 0)})}
    return lambda path, **params: LOOP.run_until_complete(client.get("/api/reports" + path.replace("{party_id}", PARTY), headers=h, params={**params, "party_id": PARTY}))


DROP = {"generated_at", "computed_at", "as_of", "_perf", "_cached", "cached", "elapsed_ms", "took_ms", "duration_ms", "period_name", "preset"}


def same(value):
    if isinstance(value, dict):
        return {k: same(v) for k, v in value.items() if k not in DROP}
    if isinstance(value, list):
        rows = [same(v) for v in value]
        return sorted(rows, key=repr) if rows and all(isinstance(r, dict) for r in rows) else rows
    return value


@pytest.mark.parametrize("path", PATHS)
def test_preset_answers_like_typed_india_dates(get, path):
    today = real_datetime.now(IST).date()
    fy = f"{today.year if today.month >= 4 else today.year - 1}-04-01"
    for params, typed in (({"period": "fy"}, (fy, today.isoformat())), ({"period": "today"}, (today.isoformat(),) * 2),
                          ({"period": "month"}, (today.replace(day=1).isoformat(), today.isoformat()))):
        preset, hand = get(path, **params), get(path, from_date=typed[0], to_date=typed[1])
        assert preset.status_code == hand.status_code == 200, (path, params, preset.text[:200])
        assert same(preset.json()) == same(hand.json()), (path, params)
