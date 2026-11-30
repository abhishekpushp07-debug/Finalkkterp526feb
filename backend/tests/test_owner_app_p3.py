"""Owner app "धर्म", Phase 3: linking a phone, the phone's own PIN rules, Unlink, and the Emergency Lock / Open.
Preview test companies only. WA2606 is locked for a few seconds and is ALWAYS opened again (safety net included).
Run alone (not with other suites): sign-ins are paced, and a lock stops every WA2606 session made before it."""
import re
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import auth_session_helper as helper
import pytest
import requests
from auth_session_helper import BASE_URL, login_session, preview_pin
from dotenv import dotenv_values
from pymongo import MongoClient

API = BASE_URL + "/api"
DOOR = API + "/owner-app/v1"
WA_OWNER, WA_CHECKER, JO_OWNER, TE_OWNER = ("WA2606", "9111102606"), ("WA2606", "9111102607"), ("JO2026", "9000000201"), ("TE2571", "9111102571")
ENV = dotenv_values("/app/backend/.env")
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
BLANK = 451
CALLS = {}


def kept_code(name):
    found = re.search(rf"{name}\s*[:=]\s*`?(\d+)`?", Path("/app/memory/test_credentials.md").read_text())
    assert found, f"{name} is not in /app/memory/test_credentials.md"
    return found.group(1)


LOCK, OPEN = kept_code("TEST_LOCK_CODE_WA2606"), kept_code("TEST_OPEN_CODE_WA2606")
WRONG_PIN = "0000" if preview_pin() != "0000" else "1111"


def paced(name, most):
    """Stay under the server's own per-minute pace for the app doors (never relax the real limit)."""
    seen = [t for t in CALLS.get(name, []) if time.monotonic() - t < 62]
    if len(seen) >= most:
        time.sleep(62 - (time.monotonic() - seen[0]))
        seen = []
    CALLS[name] = [*seen, time.monotonic()]


def sign_in_door(path, body):
    """A raw call to a sign-in door, paced exactly like the helper's own sign-ins (they share one limit)."""
    with helper._LOCK:
        time.sleep(max(0, helper._NEXT_LOGIN_AT - time.monotonic()))
        helper._NEXT_LOGIN_AT = time.monotonic() + helper.LOGIN_INTERVAL_SECONDS
        return requests.post(API + path, json=body, timeout=120)


def forget(*who):
    for key in who:
        helper._CACHE.pop(key, None)


def app_link(code):
    paced("link", 8)
    return requests.post(DOOR + "/phone/link", json={"code": code}, timeout=60)


def app_open(device_key, pin):
    paced("open", 15)
    return requests.post(DOOR + "/phone/open", json={"device_key": device_key, "pin": pin}, timeout=60)


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def guard_rows(prefix):
    return {row["_id"]: row for row in DB.security_code_guard.find({"_id": {"$regex": "^" + re.escape(prefix)}})}


def put_back(before, prefix, fresh=False):
    """Wrong-code counters this run moved (this machine's own row, a test company's clash row) go back to what they were
    (fresh: to nothing counted), so the test machine is never left 'waiting'. Only the rows that moved; nothing is ever deleted."""
    for key, row in guard_rows(prefix).items():
        old = before.get(key) or {}
        if (row.get("failures"), row.get("locked_until")) != (old.get("failures"), old.get("locked_until")):
            back = {"failures": 0, "locked_until": None} if fresh else {"failures": old.get("failures", 0), "locked_until": old.get("locked_until")}
            DB.security_code_guard.update_one({"_id": key}, {"$set": back})


@contextmanager
def counters_put_back(prefix):
    before = guard_rows(prefix)
    try:
        yield
    finally:
        put_back(before, prefix)


START = {}


def settle():
    """Wrong codes typed earlier in this run are not held against this machine."""
    put_back(START, "code:", fresh=True)


def company_id(session):
    return session.get(API + "/auth/me", timeout=60).json()["company"]["id"]


def force_open(cid):
    """Safety net for the preview test company only: the manual, outside-the-app way to open."""
    if DB.company_emergency.find_one({"_id": cid, "locked": True}):
        DB.company_emergency.update_one({"_id": cid}, {"$set": {"locked": False}})
        print("SAFETY NET: WA2606 was still locked and was opened directly in the preview database")


@pytest.fixture(scope="module", autouse=True)
def clean():
    START.update(guard_rows("code:"))
    cid = DB.companies.find_one({"code": WA_OWNER[0]}, {"_id": 0, "id": 1})["id"]
    count = (DB.company_emergency.find_one({"_id": cid}, {"_id": 0, "epoch": 1}) or {}).get("epoch", 0)
    yield
    put_back(START, "code:")
    # The test company's lock count goes back to where it started, so sign-ins that other suites make for WA2606
    # inside the server's own code (without the sign-in screen) keep working. A real company never does this.
    DB.company_emergency.update_one({"_id": cid}, {"$set": {"epoch": count}})
    forget(WA_OWNER, WA_CHECKER)


@pytest.fixture(autouse=True)
def fresh_counter():
    settle()


@pytest.fixture()
def owner():
    return login_session(*WA_OWNER)


@pytest.fixture()
def checker():
    return login_session(*WA_CHECKER)


def people(owner):
    return {p["name"]: p["id"] for p in owner.get(API + "/owner-app-links", timeout=60).json()["people"]}


def link_phone(owner, name):
    approved = owner.post(API + "/owner-app-links", json={"user_id": people(owner)[name]}, timeout=60)
    assert approved.status_code == 200, approved.text
    linked = app_link(approved.json()["code"])
    assert linked.status_code == 200, linked.text
    return approved.json()["link_id"], linked.json()["device_key"]


def unlink_all(owner):
    assert owner.post(API + "/owner-app-links/unlink-all", timeout=60).status_code == 200


# ── Settings pages: Owner only ──

def test_settings_are_owner_only(owner, checker):
    assert checker.get(API + "/owner-app-links", timeout=60).status_code == 403
    assert checker.post(API + "/owner-app-links", json={"user_id": "x"}, timeout=60).status_code == 403
    assert checker.post(API + "/owner-app-links/unlink-all", timeout=60).status_code == 403
    assert checker.get(API + "/security/emergency", timeout=60).status_code == 403
    body = {"pin": preview_pin(), "lock_code": "111222", "confirm_lock_code": "111222", "open_code": "1112223334", "confirm_open_code": "1112223334"}
    assert checker.post(API + "/security/emergency/codes", json=body, timeout=60).status_code == 403
    for path in ("/owner-app-links", "/security/emergency", "/auth/alive", "/owner-app/v1/alive"):
        assert requests.get(API + path, timeout=60).status_code == 401
    view = owner.get(API + "/security/emergency", timeout=60).json()
    assert view["codes_set"] is True and not any(k for k in view if "print" in k or "code" in k and k != "codes_set")


# ── link, open, read, unlink ──

def test_phone_link_journey(owner, checker):
    unlink_all(owner)
    approved = owner.post(API + "/owner-app-links", json={"user_id": people(owner)["WK Checker"]}, timeout=60).json()
    assert re.fullmatch(r"\d{8}", approved["code"]) and approved["expires_in"] == 600
    waiting = [p for p in approved["phones"] if p["id"] == approved["link_id"]][0]   # noqa: RUF015
    assert waiting["status"] == "waiting" and "code" not in waiting and not any("print" in k for k in waiting)
    assert approved["code"] not in owner.get(API + "/owner-app-links", timeout=60).text   # shown once

    wrong = "".join(str((int(d) + 1) % 10) for d in approved["code"])
    assert app_link(wrong).status_code == 401
    linked = app_link(approved["code"])
    assert linked.status_code == 200 and len(linked.json()["device_key"]) >= 40
    key = linked.json()["device_key"]
    assert app_link(approved["code"]).status_code == 401   # one code, one phone

    assert app_open(key, WRONG_PIN).status_code == 401
    assert app_open(key, "12").status_code == 401
    opened = app_open(key, preview_pin())
    assert opened.status_code == 200 and opened.json()["person"] == {"name": "WK Checker", "owner": False}
    app = bearer(opened.json()["token"])

    # The phone sees exactly what that person sees on the website: same catalog, same report.
    mine = requests.get(DOOR + "/catalog", headers=app, timeout=120).json()["groups"]
    assert mine == checker.get(DOOR + "/catalog", timeout=120).json()["groups"]
    assert requests.get(DOOR + "/reports/checking", headers=app, timeout=120).json()["blocks"] == checker.get(DOOR + "/reports/checking", timeout=120).json()["blocks"]
    assert requests.get(DOOR + "/reports/current-status", headers=app, timeout=120).status_code == checker.get(DOOR + "/reports/current-status", timeout=120).status_code == 403
    assert requests.get(DOOR + "/alive", headers=app, timeout=60).json()["ok"] is True

    # The phone's session reads the pipeline only: no website address, no write, no longer session.
    for method, path in (("GET", "/auth/me"), ("GET", "/checking/pending?light=true"), ("POST", "/auth/refresh"), ("GET", "/auth/alive")):
        assert requests.request(method, API + path, headers=app, timeout=60).status_code == 403, path
    assert requests.get(API + "/checking/pending?light=true", headers={**app, "X-Owner-App-Inner": "guess"}, timeout=60).status_code == 403

    row = [p for p in owner.get(API + "/owner-app-links", timeout=60).json()["phones"] if p["id"] == approved["link_id"]][0]   # noqa: RUF015
    assert row["status"] == "linked" and row["linked_at"] and row["last_opened_at"] and row["name"] == "WK Checker"
    done = owner.post(API + f"/owner-app-links/{approved['link_id']}/unlink", timeout=60)
    assert done.status_code == 200 and not done.json()["phones"]
    assert requests.get(DOOR + "/reports/checking", headers=app, timeout=60).status_code == 401
    assert app_open(key, preview_pin()).status_code == 403
    assert owner.post(API + f"/owner-app-links/{approved['link_id']}/unlink", timeout=60).status_code == 404


def test_app_can_unlink_itself_and_link_again_needs_a_new_code(owner):
    unlink_all(owner)
    _, key = link_phone(owner, "WK Owner")
    token = app_open(key, preview_pin()).json()["token"]
    assert requests.post(DOOR + "/phone/unlink", json={"device_key": key}, timeout=60).json()["unlinked"] is True
    assert requests.get(DOOR + "/version", headers=bearer(token), timeout=60).status_code == 401
    assert app_open(key, preview_pin()).status_code == 403
    assert not owner.get(API + "/owner-app-links", timeout=60).json()["phones"]
    _, new_key = link_phone(owner, "WK Owner")
    assert new_key != key and app_open(new_key, preview_pin()).status_code == 200
    unlink_all(owner)


def test_five_phones_and_expired_code(owner):
    unlink_all(owner)
    me = people(owner)["WK Owner"]
    made = [owner.post(API + "/owner-app-links", json={"user_id": me}, timeout=60) for _ in range(5)]
    assert all(r.status_code == 200 for r in made) and len({r.json()["code"] for r in made}) == 5
    sixth = owner.post(API + "/owner-app-links", json={"user_id": me}, timeout=60)
    assert sixth.status_code == 409 and "5 phones" in sixth.json()["detail"]
    assert owner.post(API + "/owner-app-links", json={"user_id": "not-a-person"}, timeout=60).status_code in (404, 409)
    # A code older than 10 minutes does nothing (the clock is moved in the preview database for this one row).
    old = made[0].json()
    DB.owner_app_links.update_one({"id": old["link_id"]}, {"$set": {"code_expires_at": datetime.now(UTC) - timedelta(seconds=5)}})
    assert app_link(old["code"]).status_code == 401
    assert len(owner.get(API + "/owner-app-links", timeout=60).json()["phones"]) == 4
    unlink_all(owner)
    assert app_link(made[1].json()["code"]).status_code == 401   # unlinked before it was used


def test_wrong_pin_rules_on_the_phone(owner):
    unlink_all(owner)
    link_id, key = link_phone(owner, "WK Owner")
    before = DB.user_pins.find_one({"user_id": people(owner)["WK Owner"]}, {"_id": 0, "failures": 1, "locked_until": 1})
    for _ in range(5):
        assert app_open(key, WRONG_PIN).status_code == 401
    row = DB.owner_app_links.find_one({"id": link_id})
    wait = (row["pin_locked_until"].replace(tzinfo=UTC) - datetime.now(UTC)).total_seconds()
    assert row["pin_failures"] == 5 and 13 * 60 < wait <= 15 * 60
    assert app_open(key, preview_pin()).status_code == 401   # the quiet wait: even the right PIN is not taken
    # The website PIN of that person is untouched by wrong PINs on the phone.
    assert DB.user_pins.find_one({"user_id": people(owner)["WK Owner"]}, {"_id": 0, "failures": 1, "locked_until": 1}) == before
    # After the wait (moved in the preview database) the right PIN opens and the count starts again.
    DB.owner_app_links.update_one({"id": link_id}, {"$set": {"pin_locked_until": datetime.now(UTC) - timedelta(seconds=1)}})
    assert app_open(key, preview_pin()).status_code == 200
    assert DB.owner_app_links.find_one({"id": link_id})["pin_failures"] == 0
    # The second lock is double the first: 30 minutes.
    DB.owner_app_links.update_one({"id": link_id}, {"$set": {"pin_failures": 9}})
    assert app_open(key, WRONG_PIN).status_code == 401
    row = DB.owner_app_links.find_one({"id": link_id})
    wait = (row["pin_locked_until"].replace(tzinfo=UTC) - datetime.now(UTC)).total_seconds()
    assert 28 * 60 < wait <= 30 * 60
    # 20 wrong PINs in one day: the phone unlinks itself.
    DB.owner_app_links.update_one({"id": link_id}, {"$set": {"pin_locked_until": None, "pin_day_failures": 19, "pin_failures": 1}})
    assert app_open(key, WRONG_PIN).status_code == 403
    assert DB.owner_app_links.find_one({"id": link_id})["status"] == "unlinked"
    assert not owner.get(API + "/owner-app-links", timeout=60).json()["phones"]
    assert app_open(key, preview_pin()).status_code == 403


def test_person_stopped_or_pin_changed_on_the_website_closes_the_app(owner):
    unlink_all(owner)
    link_id, key = link_phone(owner, "WK Checker")
    app = bearer(app_open(key, preview_pin()).json()["token"])
    assert requests.get(DOOR + "/alive", headers=app, timeout=60).status_code == 200
    who = {"company_id": company_id(owner), "id": people(owner)["WK Checker"]}
    version = DB.users.find_one(who, {"_id": 0, "pin_version": 1}).get("pin_version", 0)
    # The person is stopped on the website (preview test person only; put back below): the app closes at once.
    DB.users.update_one(who, {"$set": {"status": "suspended"}})
    try:
        assert requests.get(DOOR + "/alive", headers=app, timeout=60).status_code == 401
        assert requests.get(DOOR + "/reports/checking", headers=app, timeout=60).status_code == 401
        assert app_open(key, preview_pin()).status_code == 401
        row = next(p for p in owner.get(API + "/owner-app-links", timeout=60).json()["phones"] if p["id"] == link_id)
        assert row["status"] == "linked" and row["person_active"] is False
    finally:
        DB.users.update_one(who, {"$set": {"status": "approved"}})
    assert requests.get(DOOR + "/reports/checking", headers=app, timeout=60).status_code == 200   # active again: no new code needed
    # The PIN is changed on the website (a PIN change moves pin_version): the app's session ends; the phone stays linked.
    DB.users.update_one(who, {"$set": {"pin_version": version + 1}})
    try:
        ended = requests.get(DOOR + "/reports/checking", headers=app, timeout=60)
        assert ended.status_code == 401 and "PIN changed" in ended.json()["detail"]
    finally:
        DB.users.update_one(who, {"$set": {"pin_version": version}})
    assert app_open(key, preview_pin()).status_code == 200
    unlink_all(owner)


def test_global_history_opens_with_a_field_the_website_already_hid(owner):
    """The CA link made by the lock test leaves a history row whose token field the website hides as one word (found 2026-12-01)."""
    for params in ({}, {"module": "ca_shares"}):
        seen = owner.get(DOOR + "/reports/global-history", params=params, timeout=120)
        assert seen.status_code == 200, seen.text[:200]
    fields = [row for page in seen.json()["entities"] for block in page["blocks"] if block["type"] == "table" for row in block["rows"]]
    hidden = [row for row in fields if row["field"] in ("token_hash", "code_hash")]
    assert all(row["old"] == row["new"] == "[hidden]" for row in hidden)
    assert "$2b$" not in seen.text and requests.get(DOOR + "/check/global-history", headers=owner.headers, timeout=120).json()["ok"] is True


# ── Emergency Lock codes ──

def test_code_rules(owner):
    good = {"pin": preview_pin(), "lock_code": LOCK, "confirm_lock_code": LOCK, "open_code": OPEN, "confirm_open_code": OPEN, "current_open_code": OPEN}
    post = lambda body: owner.post(API + "/security/emergency/codes", json=body, timeout=60)
    assert post({**good, "confirm_lock_code": "000000"}).status_code == 400
    assert post({**good, "lock_code": "12345", "confirm_lock_code": "12345"}).status_code == 400
    assert post({**good, "open_code": "123456789", "confirm_open_code": "123456789"}).status_code == 400
    assert post({**good, "lock_code": "12345a", "confirm_lock_code": "12345a"}).status_code == 400
    assert post({k: v for k, v in good.items() if k != "current_open_code"}).status_code == 403
    assert post({**good, "current_open_code": "0000000000"}).status_code == 403
    assert post({**good, "pin": WRONG_PIN}).status_code == 403
    saved = post(good)   # the same codes again, with the right PIN and the Open code in use
    assert saved.status_code == 200 and saved.json()["codes_set"] is True
    assert LOCK not in saved.text and OPEN not in saved.text
    kept = DB.company_emergency.find_one({"_id": company_id(owner)})
    assert LOCK not in str(kept) and OPEN not in str(kept) and len(kept["lock_print"]) == 64 and len(kept["open_print"]) == 64


def test_a_code_in_use_elsewhere_is_refused_three_times_a_day():
    te = login_session(*TE_OWNER)
    body = {"pin": preview_pin(), "lock_code": LOCK, "confirm_lock_code": LOCK, "open_code": "5550001112", "confirm_open_code": "5550001112"}
    with counters_put_back(f"clash:{company_id(te)}:"):
        start = te.get(API + "/security/emergency", timeout=60).json()["tries_left_today"]
        for left in range(start - 1, -1, -1):
            answer = te.post(API + "/security/emergency/codes", json=body, timeout=60)
            assert answer.status_code == 409 and answer.json()["detail"] == "Choose a different code"
            assert te.get(API + "/security/emergency", timeout=60).json()["tries_left_today"] == left
        assert te.post(API + "/security/emergency/codes", json=body, timeout=60).status_code == 429
        assert te.get(API + "/security/emergency", timeout=60).json()["codes_set"] is False
    assert te.get(API + "/security/emergency", timeout=60).json()["tries_left_today"] == start


# ── Lock: everything blank. Open: everyone signs in again. ──

def numbers(session, day):
    """Read as of one fixed day, so a lock that runs across midnight (interest of one more day) is not mistaken for a change."""
    dues = session.get(API + "/dues-advance-book", params={"date_from": "2026-04-01", "date_to": day}, timeout=120)
    status = session.get(API + "/checking/pending", params={"light": "true"}, timeout=120)
    assert dues.status_code == 200 and status.status_code == 200
    return dues.json().get("summary"), status.json().get("total")


def mail_probe(cid):
    """Inside the server's own code: a mail for a closed company is not sent and leaves no trace."""
    code = ("import asyncio\n"
            "async def main():\n"
            "    import owner_mail\n"
            "    from deps import raw_db\n"
            f"    out = await owner_mail.deliver({cid!r}, 'lock_probe', 'k', 'nobody@example.invalid', 'x', '<p>x</p>')\n"
            f"    print('RESULT', out, await raw_db.owner_mail_log.count_documents({{'company_id': {cid!r}, 'kind': 'lock_probe'}}))\n"
            "asyncio.run(main())\n")
    return subprocess.run([sys.executable, "-c", code], check=False, cwd="/app/backend", capture_output=True, text=True, timeout=120).stdout


def test_lock_blanks_everything_and_open_brings_it_back(owner, checker):
    cid, other = company_id(owner), login_session(*JO_OWNER)
    unlink_all(owner)
    _, key = link_phone(owner, "WK Owner")
    app = bearer(app_open(key, preview_pin()).json()["token"])
    share = owner.post(API + "/ca-book/shares", json={"label": "TEST lock link", "date_from": "2026-04-01", "date_to": "2026-11-30", "site_ids": [], "download": False,
                                                     "expires_on": (date.today() + timedelta(days=20)).isoformat()}, timeout=60).json()
    ca = {"X-CA-Session": requests.post(API + "/ca-portal/open", json={"token": share["token"], "code": share["code"]}, timeout=60).json()["session"]}
    day = (date.today() - timedelta(days=2)).isoformat()
    before, events_before = numbers(owner, day), owner.get(API + "/security/emergency", timeout=60).json()["events"]
    settle()

    # A wrong code is answered exactly like a wrong sign-in today, and nothing happens.
    wrong = sign_in_door("/auth/login", {"company_code": "", "phone": "", "pin": "000001"})
    assert wrong.status_code == 401 and wrong.json()["detail"] == "Invalid credentials"
    assert owner.get(API + "/auth/me", timeout=60).status_code == 200

    try:
        locked = sign_in_door("/auth/login", {"pin": LOCK})   # no company code, no phone
        assert locked.status_code == BLANK and locked.json() == {"detail": ""}
        blank = {
            "owner screen": owner.get(API + "/auth/me", timeout=60),
            "checker screen": checker.get(API + "/dashboard/stats", timeout=60),
            "minute check": owner.get(API + "/auth/alive", timeout=60),
            "a save": owner.post(API + "/saved-filters", json={"name": "x", "page": "bills", "filters": {}}, timeout=60),
            "pipeline": owner.get(DOOR + "/version", timeout=60),
            "app report": requests.get(DOOR + "/reports/current-status", headers=app, timeout=60),
            "app minute check": requests.get(DOOR + "/alive", headers=app, timeout=60),
            "app PIN": app_open(key, preview_pin()),
            "CA book": requests.get(API + "/ca-portal/desk", headers=ca, timeout=60),
            "CA link": requests.post(API + "/ca-portal/open", json={"token": share["token"], "code": share["code"]}, timeout=60),
            "sign-in, right PIN": sign_in_door("/auth/login", {"company_code": "WA2606", "phone": WA_OWNER[1], "pin": preview_pin()}),
            "sign-in, wrong phone": sign_in_door("/auth/login", {"company_code": "WA2606", "phone": "9000000000", "pin": "1234"}),
            "first PIN door": sign_in_door("/auth/pin/create", {"company_code": "WA2606", "phone": WA_OWNER[1], "pin": "1234", "confirm_pin": "1234"}),
            "employee sign-up": sign_in_door("/auth/signup/employee", {"company_code": "WA2606", "phone": "9111102699", "name": "TEST", "pin": "1234", "confirm_pin": "1234"}),
        }
        for name, answer in blank.items():
            assert answer.status_code == BLANK and answer.json() == {"detail": ""}, f"{name}: {answer.status_code} {answer.text[:120]}"
        assert other.get(API + "/auth/me", timeout=60).status_code == 200   # another company is not touched
        probe = mail_probe(cid)
        assert "RESULT None 0" in probe, probe
        assert DB.users.count_documents({"company_id": cid, "phone": "9111102699"}) == 0   # no entry could be made
    finally:
        opened = sign_in_door("/auth/login", {"company_code": "WA2606", "phone": WA_OWNER[1], "pin": OPEN})
        if opened.status_code != 200:
            time.sleep(12)
            opened = sign_in_door("/auth/login", {"pin": OPEN})
        force_open(cid)
        forget(WA_OWNER, WA_CHECKER)
    fresh = login_session(*WA_OWNER)   # the company is open again here, whatever happened above
    try:
        assert opened.status_code == 200 and opened.json() == {"pin_step": "again"}

        # Everyone signs in again: sessions made before the lock are over; phones stay linked.
        assert owner.get(API + "/auth/me", timeout=60).status_code == 401
        assert checker.get(API + "/auth/me", timeout=60).status_code == 401
        assert owner.post(API + "/auth/refresh", timeout=60).status_code == 401
        assert requests.get(DOOR + "/version", headers=app, timeout=60).status_code == 401
        assert fresh.get(API + "/auth/me", timeout=60).status_code == 200
        again = app_open(key, preview_pin())
        assert again.status_code == 200
        assert requests.get(DOOR + "/reports/current-status", headers=bearer(again.json()["token"]), timeout=120).status_code == 200
        assert numbers(fresh, day) == before   # nothing was deleted or changed
        events = fresh.get(API + "/security/emergency", timeout=60).json()["events"]
        assert [e["kind"] for e in events[:2]] == ["open", "lock"] and len(events) == min(50, len(events_before) + 2)
        # The Open code typed when nothing is locked changes nothing.
        assert sign_in_door("/auth/login", {"pin": OPEN}).json() == {"pin_step": "again"}
        assert fresh.get(API + "/security/emergency", timeout=60).json()["events"] == events
        # Lock and Open are not in Record history: only in Security, only for the Owner.
        history = fresh.get(API + "/global-audit", params={"limit": 100}, timeout=120).text.lower()
        assert "emergency" not in history and LOCK not in history and OPEN not in history
    finally:   # the test phone and the test CA link never stay behind, even when a check above fails
        unlink_all(fresh)
        fresh.post(API + f"/ca-book/shares/{share['share']['id']}/switch", json={"active": False}, timeout=60)


def test_five_wrong_codes_stop_codes_from_this_machine():
    """5 wrong codes: for 15 minutes no code is taken from this phone / computer, not even the right one. Ordinary sign-in is not touched."""
    owner = login_session(*WA_OWNER)
    cid = company_id(owner)
    settle()
    try:
        with counters_put_back("code:"):
            start = guard_rows("code:")
            assert sign_in_door("/auth/login", {"pin": "000002"}).status_code == 401
            mine = [key for key, row in guard_rows("code:").items() if row.get("failures", 0) > (start.get(key) or {}).get("failures", 0)]
            assert len(mine) == 1
            DB.security_code_guard.update_one({"_id": mine[0]}, {"$set": {"failures": 1, "locked_until": None}})   # this run counts from one
            for n in range(4):
                assert sign_in_door("/auth/login", {"pin": f"00000{n + 3}"}).status_code == 401
            row = DB.security_code_guard.find_one({"_id": mine[0]})
            wait = (row["locked_until"].replace(tzinfo=UTC) - datetime.now(UTC)).total_seconds()
            assert row["failures"] == 5 and 13 * 60 < wait <= 15 * 60
            ignored = sign_in_door("/auth/login", {"pin": LOCK})
            assert ignored.status_code == 401 and owner.get(API + "/auth/me", timeout=60).status_code == 200
            forget(WA_CHECKER)
            assert login_session(*WA_CHECKER).get(API + "/auth/me", timeout=60).status_code == 200   # a normal sign-in still works
    finally:
        force_open(cid)
