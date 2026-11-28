"""Pocket 11: the three written-down tests of the inactive-site proof ("Pehle = Baad"), run through the real route
POST /api/site-inactive/{site}/deactivate of the real app (in-process), on the throwaway company ST7301, site "Lock Test Site".

1. a number moves in the middle of the proof      -> the proof fails and the site is put back to active by itself
2. one report cannot be read                      -> the status is not changed at all
3. everything equal                               -> the site becomes inactive (and active again), with the proof kept
Plus: only one door changes a site's status.
Nothing is written by the tests except the site's own status, which ends as it began: active. About 3 minutes."""
import copy
import os
import re
import sys

import httpx
import pytest

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import server  # noqa: E402
import site_inactive_proof as proof  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402
from tests.inprocess_loop import LOOP  # noqa: E402

SITE = "d4ba400d-26f2-4eac-9137-0e13b9629c50"     # ST7301 · Lock Test Site
OFFICE = "e8ec7440-5346-496d-a6f7-c0041f8aebd3"   # ST7301 · OFFICE
NAME = "Lock Test Site"
REAL_READ, REAL_LEDGER = proof._read, proof.site_ledger


def run(coro):
    return LOOP.run_until_complete(coro)


@pytest.fixture(scope="module")
def app():
    async def heads(phone):
        cid = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
        u = await raw_db.users.find_one({"company_id": cid, "phone": phone}, {"_id": 0})
        return {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}
    owner, checker = run(heads("9111107301")), run(heads("9111107303"))
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=900)
    yield lambda method, path, who="owner", **kw: run(client.request(method, path, headers=owner if who == "owner" else checker, **kw))
    proof._read, proof.site_ledger = REAL_READ, REAL_LEDGER
    run(client.aclose())


@pytest.fixture(autouse=True)
def real_reads():
    yield
    proof._read, proof.site_ledger = REAL_READ, REAL_LEDGER


def state():
    """Everything a status change could leave behind."""
    async def read():
        site = await raw_db.sites.find_one({"id": SITE}, {"_id": 0})
        return {"site": site, "events": await raw_db.site_status_events.count_documents({"site_id": SITE}),
                "claimed": await raw_db.site_status_claims.count_documents({"_id": SITE})}
    return run(read())


def same_site(before, after):
    keys = set(before["site"]) | set(after["site"])
    return all(before["site"].get(k) == after["site"].get(k) for k in keys)


def last_event():
    return run(raw_db.site_status_events.find_one({"site_id": SITE}, {"_id": 0, "statement": 0}, sort=[("at", -1)]))


def deactivate(app, site=SITE, name=NAME, who="owner", reason="TEST pocket 11 proof"):
    return app("POST", f"/api/site-inactive/{site}/deactivate", who=who, json={"reason": reason, "confirm_name": name})


def while_inactive(change):
    """Reads stay real; `change(label, row)` edits what one report answers only while the site is inactive (= the status change moved it)."""
    async def read(client, gate, label, path, params):
        label, row = await REAL_READ(client, gate, label, path, params)
        if (await raw_db.sites.find_one({"id": SITE}, {"_id": 0, "status": 1}))["status"] == "inactive":
            row = change(label, copy.deepcopy(row)) or row
        return label, row
    proof._read = read


# ── 1. a number moves in the middle ──────────────────────────────────────────────────────────────────────────────
def test_1_a_moved_number_fails_the_proof_and_the_site_goes_back_to_active(app):
    before = state()
    assert before["site"]["status"] == "active" and not before["claimed"]

    def one_rupee_more(label, row):
        if label == "Current Status":
            row["body"]["company_totals"]["total_expense"] += 1
            return row
    while_inactive(one_rupee_more)
    r = deactivate(app)
    assert r.status_code == 409, r.text[:300]
    detail = r.json()["detail"]
    assert detail["code"] == "PROOF_FAILED" and detail["message"] == f"A number moved, so {NAME} was kept active. Nothing was changed."
    moved = [d for d in detail["proof"]["differences"] if d["where"] == "Current Status" and d["label"] == "company_totals.total_expense"]
    assert detail["proof"]["equal"] is False and len(moved) == 1 and round(moved[0]["after"] - moved[0]["before"], 2) == 1, detail["proof"]["differences"][:5]
    after = state()
    assert same_site(before, after), (before["site"], after["site"])            # status, reason, dates, who: all as before
    assert after["site"]["status"] == "active" and not after["claimed"]
    event = last_event()
    assert after["events"] == before["events"] + 1 and event["kind"] == "inactivate_stopped" and event["difference_count"] >= 1
    assert event["id"] == detail["event_id"]
    assert app("GET", f"/api/site-inactive/{SITE}/precheck").json()["direction"] == "inactivate"
    shown = app("GET", f"/api/site-inactive/events/{event['id']}").json()["event"]
    assert shown["proof"]["equal"] is False and shown["kind"] == "inactivate_stopped"


def test_1b_a_changed_entry_of_the_site_fails_the_proof(app):
    before = state()

    async def ledger(company_id, site_id, fingerprint=False):
        rows = await REAL_LEDGER(company_id, site_id, fingerprint)
        if fingerprint and (await raw_db.sites.find_one({"id": SITE}, {"_id": 0, "status": 1}))["status"] == "inactive":
            rows = [dict(rows[0], fingerprint="one entry was changed"), *rows[1:]]
        return rows
    proof.site_ledger = ledger
    r = deactivate(app)
    assert r.status_code == 409 and r.json()["detail"]["code"] == "PROOF_FAILED", r.text[:300]
    wheres = [d["where"] for d in r.json()["detail"]["proof"]["differences"]]
    assert wheres and all(w.startswith("Entries · ") for w in wheres), wheres
    after = state()
    assert same_site(before, after) and after["site"]["status"] == "active" and not after["claimed"]
    assert after["events"] == before["events"] + 1 and last_event()["kind"] == "inactivate_stopped"


# ── 2. one report cannot be read ─────────────────────────────────────────────────────────────────────────────────
def test_2_an_unreadable_report_means_the_status_is_not_changed_at_all(app):
    before = state()

    async def read(client, gate, label, path, params):
        if label == "Bank Book":
            return label, {"status": 500, "body": None}
        return await REAL_READ(client, gate, label, path, params)
    proof._read = read
    r = deactivate(app)
    assert r.status_code == 503, r.text[:300]
    detail = r.json()["detail"]
    assert detail["code"] == "PROOF_UNAVAILABLE" and detail["reports"] == ["Bank Book"]
    assert detail["message"] == f"1 report(s) could not be read, so {NAME} was kept active. Nothing was changed. Please try again."
    after = state()
    assert after == before, (before, after)     # the site row was never written: not even its updated_at; no record in History, no claim left


def test_2b_a_report_that_stops_answering_after_the_change_puts_the_site_back(app):
    before = state()

    def gone(label, row):
        if label == "Net Profit":
            return {"status": 500, "body": None}
    while_inactive(gone)
    r = deactivate(app)
    assert r.status_code == 409 and r.json()["detail"]["code"] == "PROOF_FAILED", r.text[:300]
    diff = r.json()["detail"]["proof"]["differences"]
    assert diff == [{"where": "Net Profit", "label": "report answered", "before": 200, "after": 500}], diff
    after = state()
    assert same_site(before, after) and after["site"]["status"] == "active" and not after["claimed"]
    assert last_event()["kind"] == "inactivate_stopped"


# ── 3. everything equal ──────────────────────────────────────────────────────────────────────────────────────────
def test_3_all_equal_passes_and_the_proof_is_kept(app):
    before = state()
    r = deactivate(app)
    assert r.status_code == 200, r.text[:300]
    event = r.json()["event"]
    p = event["proof"]
    assert event["kind"] == "inactivated" and p["equal"] is True and p["difference_count"] == 0 and p["numbers_checked"] > 1000 and p["attempts"] == 1
    assert len(p["reports"]) == len(proof.REPORTS) and all(x["equal"] and x["available"] for x in p["reports"])
    assert p["entries"] and all(x["equal"] for x in p["entries"])
    now = state()
    assert now["site"]["status"] == "inactive" and now["site"]["status_reason"] == "TEST pocket 11 proof" and not now["claimed"]
    assert now["events"] == before["events"] + 1
    sheet = app("GET", f"/api/site-inactive/events/{event['id']}/statement")
    assert sheet.status_code == 200 and sheet.content[:2] == b"PK"
    again = deactivate(app)
    assert again.status_code == 409 and again.json()["detail"] == f"{NAME} is already inactive."
    back = app("POST", f"/api/site-inactive/{SITE}/reactivate", json={"reason": "TEST pocket 11 proof: back to active"})
    assert back.status_code == 200, back.text[:300]
    assert back.json()["event"]["kind"] == "reactivated" and back.json()["event"]["proof"]["equal"] is True
    end = state()
    assert end["site"]["status"] == "active" and end["site"].get("inactivated_at") is None and not end["claimed"]


# ── only one door ────────────────────────────────────────────────────────────────────────────────────────────────
def test_only_one_door_changes_a_site_status(app):
    before = state()
    doors = sorted((m, r.path) for r in server.app.routes for m in (getattr(r, "methods", None) or ()) if m not in ("GET", "HEAD", "OPTIONS")
                   and ("/sites" in r.path or "site-inactive" in r.path) and "work-programme" not in r.path)
    assert doors == [("PATCH", "/api/sites/{site_id}/status"), ("POST", "/api/site-inactive/{site_id}/deactivate"), ("POST", "/api/site-inactive/{site_id}/reactivate"),
                     ("POST", "/api/sites"), ("PUT", "/api/sites/{site_id}"), ("PUT", "/api/sites/{site_id}/lifecycle")], doors
    for method, path in (("PATCH", f"/api/sites/{SITE}/status"), ("PUT", f"/api/sites/{SITE}/lifecycle")):   # the two old doors are shut
        r = app(method, path, json={"status": "inactive", "reason": "TEST pocket 11"})
        assert r.status_code == 410 and "only by the owner, from the Inactive Sites screen" in r.json()["detail"], (path, r.status_code, r.text[:200])
    site = before["site"]
    r = app("PUT", f"/api/sites/{SITE}", json={"project_id": site["project_id"], "name": site["name"], "code": site["code"], "address": site.get("address"),
                                              "is_office": False, "status": "inactive", "inactivated_at": "2026-01-01"})
    assert r.status_code == 200, r.text[:200]                                          # the Sites master edit saves, but cannot carry a status
    assert state()["site"]["status"] == "active" and state()["site"].get("inactivated_at") is None
    for path in ("deactivate", "reactivate"):                                          # not the owner: no
        r = app("POST", f"/api/site-inactive/{SITE}/{path}", who="checker", json={"reason": "TEST pocket 11", "confirm_name": NAME})
        assert r.status_code == 403, (path, r.status_code)
    assert app("GET", "/api/site-inactive/overview", who="checker").status_code == 403
    assert deactivate(app, name="Lock Test").status_code == 400                        # the site name must be typed exactly
    assert deactivate(app, site=OFFICE, name="OFFICE").status_code == 400              # the Office site never
    r = app("POST", f"/api/site-inactive/{SITE}/reactivate", json={"reason": "TEST pocket 11"})
    assert r.status_code == 409 and r.json()["detail"] == f"{NAME} is already active."
    after = state()
    assert after["site"]["status"] == "active" and after["events"] == before["events"] and not after["claimed"]


def test_in_the_code_only_the_one_door_writes_a_site_status():
    writers = {}
    for folder, _, files in os.walk("/app/backend"):
        if any(part in folder for part in ("/tests", "/scripts", "/tools", "/__pycache__", "/.venv", "/node_modules")):
            continue
        for name in files:
            if name.endswith(".py"):
                text = open(os.path.join(folder, name), encoding="utf-8", errors="ignore").read()
                hits = re.findall(r"\bsites\.(update_one|update_many|replace_one|find_one_and_update|bulk_write|delete_one|delete_many)\(", text)
                if hits:
                    writers[os.path.relpath(os.path.join(folder, name), "/app/backend")] = sorted(set(hits))
    assert writers == {"routers/site_inactive.py": ["update_one"], "routers/settings.py": ["update_one"]}, writers
    master_edit = open("/app/backend/routers/settings.py").read().split('@router.put("/sites/{site_id}")')[1].split("@router.")[0]
    assert '"status"' not in master_edit and "inactivated" not in master_edit


def test_every_report_of_the_proof_answers_also_with_a_govt_receipt_saved_without_expected_amount(app):
    """Found in pocket 11: such a receipt (every receipt saved from the screen) made Outstanding Receivables answer 500, so no site of that company could be made inactive."""
    cid = state()["site"]["company_id"]
    assert run(raw_db.govt_receipts.count_documents({"company_id": cid, "expected_amount": {"$type": 10}})) >= 1     # ST7301 holds such receipts
    for label, path, params in proof.REPORTS:
        r = app("GET", path, params=params)
        assert r.status_code == 200, (label, r.status_code, r.text[:200])
    rows = [x for x in app("GET", "/api/outstanding/receivables").json()["data"] if x["type"] == "Government"]
    assert rows and all(x["expected"] >= x["received"] and round(x["expected"] - x["received"], 2) == x["pending"] for x in rows), rows


def test_opening_the_other_income_page_makes_no_automatic_fd_interest_entry_on_an_inactive_site(app, monkeypatch):
    """Found in pocket 11: the Other Income list makes the month's "Auto: FD ... monthly interest" entries when it is opened (a GET, so the
    inactive-site lock did not see it). ST7301 has FDs with an interest rate on Lock Test Site and on S1 Site."""
    import datetime as real
    import routers.other_income as income

    class NextMonth(real.datetime):          # the app's clock one month ahead: every such FD has a new month due
        @classmethod
        def now(cls, tz=None):
            return real.datetime.now(tz) + real.timedelta(days=31)

    made = []

    class Income:                            # what the sync would save is caught here: nothing is written
        def __getattr__(self, name):
            return getattr(income_db.other_income, name)

        async def insert_one(self, doc):
            made.append(doc["site_id"])

    class Db:
        other_income = Income()

        def __getattr__(self, name):
            return getattr(income_db, name)

    async def number(*args, **kwargs):
        return "OI-NOT-SAVED"

    async def owner_row():
        cid = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
        return await raw_db.users.find_one({"company_id": cid, "phone": "9111107301"}, {"_id": 0})
    owner, income_db = run(owner_row()), income.db
    count = lambda: run(raw_db.other_income.count_documents({"company_id": owner["company_id"], "auto_source": "fd_interest"}))  # noqa: E731
    before = count()
    monkeypatch.setattr(income, "datetime", NextMonth)
    monkeypatch.setattr(income, "get_next_number", number)
    monkeypatch.setattr(income, "db", Db())
    run(income.sync_fd_interest(owner))
    assert SITE in made and len(set(made)) >= 2, made                    # site active: next month's entries are due on it (and on S1 Site)
    assert deactivate(app).status_code == 200
    try:
        made.clear()
        run(income.sync_fd_interest(owner))
        assert made and SITE not in made, made                           # site inactive: nothing is made on it; the other sites go on as before
    finally:
        back = app("POST", f"/api/site-inactive/{SITE}/reactivate", json={"reason": "TEST pocket 11: back to active"})
    made.clear()
    run(income.sync_fd_interest(owner))
    assert SITE in made                                                  # active again: its missed months are due again
    assert back.status_code == 200 and state()["site"]["status"] == "active" and count() == before
