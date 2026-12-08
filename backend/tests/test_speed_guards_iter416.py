"""Speed plan Phase 1 guards (2026-12-06): the speed-ups stay, and they never change an answer.
- Same answer: every traced line of Site trace equals the drill-down read on its own; every lender's balance on Site parties
  is still its own ledger closing (each ledger read in its own request, so nothing is shared with the report).
- Database trips: the heavy reports keep the trip counts they were brought down to (MongoDB profiler on for the test only).
- The login screen's own code stays small (the app frame comes in its own file)."""
import gzip
import os
import pathlib
import re
import sys
import time
from datetime import UTC, datetime, timedelta

import pytest
from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import login_session

load_dotenv("/app/backend/.env")
API = "http://localhost:8001/api"
PERIOD = {"date_from": "2026-04-01", "date_to": "2026-12-05"}
TRIP_BUDGET = {  # route: (most trips, before the speed plan); re-based 2026-12-08 for the Kharcha pockets' extra reads (same count at pre-refactor code)
    "/simple-reports/company/site-trace": (320, 862),
    "/home/showcase": (330, 438),
    "/dues-advance-book": (315, 428),
    "/simple-reports/company/total-party-dues": (316, 539),
    "/simple-reports/company/concurrent-parties": (290, 427),
    "/auth/me": (7, 6),
    "/sites": (11, 9),
}


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


def test_site_trace_lines_equal_their_own_drilldowns(owner):
    t = time.time()
    trace = owner.get(f"{API}/simple-reports/company/site-trace", params=PERIOD, timeout=120).json()
    took = time.time() - t
    assert trace["lines"], trace
    for line in trace["lines"]:
        own = owner.get(f"{API}/simple-reports/company/partb-drilldown", params={**PERIOD, "field": line["field"]}, timeout=120).json()
        assert own.get("meta", {}).get("total") == line["entries_total"], line["field"]
        assert own.get("count", 0) == line["entries"], line["field"]
    assert took < 3.0, f"Site trace took {took:.2f}s"


def test_every_lender_balance_is_its_own_ledger_closing(owner):
    d = owner.get(f"{API}/simple-reports/company/concurrent-parties", params={**PERIOD, "site_ids": "all"}, timeout=120).json()
    lenders = [p for p in d["parties"] if p["party_type"] == "lender"]
    assert len(lenders) >= 5
    for p in lenders:
        led = owner.get(f"{API}/ledgers/{p['party_id']}", params={"to_date": PERIOD["date_to"], "page_size": 10000}, timeout=60).json()
        assert abs(p["balance"] + led["summary"]["closing_balance"]) < 1, p["party_name"]


def test_heavy_reports_keep_their_trip_budget(owner):
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    token = owner.headers["Authorization"]
    import httpx
    found = {}
    with httpx.Client(timeout=180, headers={"Authorization": token}) as client:
        for route in TRIP_BUDGET:
            client.get(API + route, params=PERIOD)   # warm, like a second open
        db.command("profile", 0)
        db.system.profile.drop()
        db.create_collection("system.profile", capped=True, size=64 * 1024 * 1024)
        db.command("profile", 2, slowms=0)
        try:
            for route in TRIP_BUDGET:
                start = datetime.now(UTC) - timedelta(milliseconds=5)
                assert client.get(API + route, params=PERIOD).status_code == 200, route
                time.sleep(0.1)
                found[route] = sum(1 for r in db.system.profile.find({"ts": {"$gte": start}}, {"ns": 1})
                                   if not r["ns"].split(".", 1)[1].startswith("system."))
        finally:
            db.command("profile", 0)
            db.system.profile.drop()
    assert db.command("profile", -1)["was"] == 0
    over = {r: (n, TRIP_BUDGET[r][0]) for r, n in found.items() if n > TRIP_BUDGET[r][0]}
    assert not over, f"trips above budget (found, budget): {over}"


def test_login_screen_code_stays_small():
    build = pathlib.Path("/app/frontend/build/static/js")
    main = next(build.glob("main.*.js"))
    size = len(gzip.compress(main.read_bytes(), 6)) / 1024
    assert size < 170, f"main.js is {size:.0f} KB gzip (was 212 KB before the app frame moved out)"
    app = pathlib.Path("/app/frontend/src/App.js").read_text()
    assert re.search(r"const Layout = lazyRetry\(\(\) => import\('./components/Layout'\)\)", app)
