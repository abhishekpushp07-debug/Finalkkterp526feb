"""Audit A13: the inactive-site lock reads the site's status fresh at every write, so a status change made through
another server copy holds at once (no 5-second memory). Direct guard test on a temporary fictional site."""
import os
import sys
import uuid

import pytest
from fastapi import HTTPException

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import server  # noqa: E402,F401  (same start-up as the app, like the other in-process tests)
import site_lock  # noqa: E402
from deps import raw_db  # noqa: E402

SITE = f"TEST279-A13-{uuid.uuid4().hex[:6]}"


@pytest.fixture(scope="module")
def run():
    from tests.inprocess_loop import LOOP
    return lambda make: LOOP.run_until_complete(make())


@pytest.fixture(scope="module")
def cid(run):
    async def setup():
        company = (await raw_db.companies.find_one({"code": "WA2606"}, {"_id": 0, "id": 1}))["id"]
        await raw_db.sites.insert_one({"id": SITE, "company_id": company, "name": SITE, "status": "active"})
        return company
    company = run(setup)
    yield company
    run(lambda: raw_db.sites.delete_one({"id": SITE}))


def status(value):
    return lambda: raw_db.sites.update_one({"id": SITE}, {"$set": {"status": value}})


def test_status_change_holds_at_once(run, cid):
    ctx = {"actor": {"company_id": cid}, "method": "POST", "path": "/api/expenses"}
    write = lambda: site_lock.assert_open(raw_db.expenses, ctx, [{"site_id": SITE, "amount": 1}])  # noqa: E731
    run(write)                                            # active: passes (and would have warmed the old cache)
    run(status("inactive"))                               # "another server copy" changes it
    with pytest.raises(HTTPException) as hit:
        run(write)
    assert hit.value.status_code == 409 and SITE in hit.value.detail
    run(status("active"))
    run(write)                                            # reactivated: open again at once


def test_marks_and_reads_stay_open(run, cid):
    run(status("inactive"))
    ctx = {"actor": {"company_id": cid}, "method": "POST", "path": "/api/checking/expenses/x/open"}
    run(lambda: site_lock.assert_open(raw_db.expenses, ctx, [{"site_id": SITE}], {"$set": {"opened_by": "u", "open_count": 1}}))
    run(lambda: site_lock.assert_open(raw_db.expenses, {**ctx, "method": "GET"}, [{"site_id": SITE}]))
