"""Sign-in PIN (owner rule 2026-11-24): 4 digits, made by the person at sign-up or at the next sign-in, never self-changed.
Owner resets an employee's PIN with the owner's own PIN; an owner's PIN is reset only from the CEO panel.

In-process against the preview database, company WA2606. At most 9 rate-limited auth calls (limit is 10 a minute):
run it once, then wait a minute. Both people end with the test PIN set."""
import os
import sys

import httpx
import pytest

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import server  # noqa: E402
import user_pin  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402
from tests.auth_session_helper import preview_pin  # noqa: E402

CODE, OWNER, CHECKER = "WA2606", "9111102606", "9111102607"
PIN = preview_pin()
WRONG = "0000" if PIN != "0000" else "1111"


@pytest.fixture(scope="module")
def loop():
    from tests.inprocess_loop import LOOP
    return LOOP


@pytest.fixture(scope="module")
def world(loop):
    async def person(phone):
        company = await raw_db.companies.find_one({"code": CODE}, {"_id": 0, "id": 1})
        return await raw_db.users.find_one({"company_id": company["id"], "phone": phone}, {"_id": 0})

    def token(phone):
        who = loop.run_until_complete(person(phone))
        return {"Authorization": "Bearer " + create_access_token({"user_id": who["id"], "company_id": who["company_id"], "pv": who.get("pin_version", 0)})}

    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=60)
    data = {"person": lambda phone: loop.run_until_complete(person(phone)), "token": token, "run": loop.run_until_complete,
            "call": lambda method, path, headers=None, **kw: loop.run_until_complete(client.request(method, "/api" + path, headers=headers, **kw))}
    # Known start: the checker has no PIN (cleared the way the owner clears it), the owner has the test PIN.
    loop.run_until_complete(user_pin.reset(data["person"](CHECKER), "test", "test"))
    if not loop.run_until_complete(user_pin.has_pin(data["person"](OWNER))):
        loop.run_until_complete(user_pin.create(data["person"](OWNER), PIN, PIN))
    yield data

    async def finish():
        for phone in (OWNER, CHECKER):
            who = await person(phone)
            await raw_db.user_pins.update_one(user_pin.key(who), {"$set": {"failures": 0, "locked_until": None}})
            if not await user_pin.has_pin(who):
                await user_pin.create(who, PIN, PIN)
        await client.aclose()
    loop.run_until_complete(finish())


def sign_in(world, phone, pin=None):
    body = {"company_code": CODE, "phone": phone}
    return world["call"]("POST", "/auth/login", json={**body, "pin": pin} if pin else body)


def test_person_without_pin_must_make_one_before_any_session(world):
    old_session = world["token"](CHECKER)
    first = sign_in(world, CHECKER)                                                    # limited call 1
    assert first.status_code == 200 and first.json() == {"pin_step": "create", "name": world["person"](CHECKER)["name"], "is_owner": False}
    body = {"company_code": CODE, "phone": CHECKER, "pin": PIN, "confirm_pin": WRONG}
    differ = world["call"]("POST", "/auth/pin/create", json=body)                      # 2
    assert differ.status_code == 400 and "do not match" in differ.json()["detail"]
    made = world["call"]("POST", "/auth/pin/create", json={**body, "confirm_pin": PIN})  # 3
    assert made.status_code == 200 and made.json()["token"] and made.json()["user"]["phone"] == CHECKER
    assert "pin_hash" not in str(made.json())
    new_session = {"Authorization": "Bearer " + made.json()["token"]}
    assert world["call"]("GET", "/auth/me", new_session).status_code == 200
    stale = world["call"]("GET", "/auth/me", old_session)
    assert stale.status_code == 401 and "PIN" in stale.json()["detail"]                # the session from before the PIN is dead


def test_sign_in_needs_the_right_pin(world):
    assert sign_in(world, CHECKER).json() == {"pin_step": "enter"}                     # 4
    wrong = sign_in(world, CHECKER, WRONG)                                             # 5
    assert wrong.status_code == 401 and wrong.json()["detail"] == "Wrong PIN. 4 tries left."
    right = sign_in(world, CHECKER, PIN)                                               # 6
    assert right.status_code == 200 and right.json()["token"] and right.json()["company"]["code"] == CODE
    again = world["call"]("POST", "/auth/pin/create", json={"company_code": CODE, "phone": CHECKER, "pin": WRONG, "confirm_pin": WRONG})  # 7
    assert again.status_code == 409                                                    # a PIN cannot be changed by making it again
    assert sign_in(world, CHECKER, PIN).status_code == 200                             # 8: and the old PIN still works


def test_sign_up_needs_a_pin_typed_twice(world):
    body = {"company_code": CODE, "phone": "9111102699", "name": "PIN Test Nobody"}
    assert world["call"]("POST", "/auth/signup/employee", json=body).status_code == 422          # refused before the limiter
    differ = world["call"]("POST", "/auth/signup/employee", json={**body, "pin": PIN, "confirm_pin": WRONG})   # 9
    assert differ.status_code == 400 and world["person"]("9111102699") is None
    short = world["call"]("POST", "/auth/signup/company", json={"company_name": "PIN Nobody Co", "phone": "9111102698", "owner_name": "Nobody",
                                                                 "owner_digits_4": "9698"})
    assert short.status_code == 422


def lock_strip(world, phone=OWNER):
    return world["call"]("GET", "/owner-alerts/summary", world["token"](phone))


def test_five_wrong_pins_lock_the_pin(world):
    checker = world["person"](CHECKER)
    for left in (4, 3, 2, 1):
        with pytest.raises(Exception) as stop:
            world["run"](user_pin.check(checker, WRONG))
        assert stop.value.status_code == 401 and f"{left} tr" in stop.value.detail
    assert lock_strip(world).json()["pin_locks"] == []                                 # 4 wrong tries are not an alert yet
    with pytest.raises(Exception) as stop:
        world["run"](user_pin.check(checker, WRONG))
    assert stop.value.status_code == 429 and "locked for 15 minutes" in stop.value.detail
    with pytest.raises(Exception) as stop:
        world["run"](user_pin.check(checker, PIN))                                     # even the right PIN waits now
    assert stop.value.status_code == 429 and "Try again in" in stop.value.detail
    board = {p["user_id"]: p for p in world["call"]("GET", "/auth/pins", world["token"](OWNER)).json()["people"]}
    assert board[checker["id"]] == {**board[checker["id"]], "has_pin": True, "locked": True}
    assert "pin_hash" not in str(board)
    # The owner's red strip: who, how many tries, how long. Staff never get it. "Seen" clears it; the lock itself stays.
    strip = lock_strip(world).json()
    assert [(a["user_id"], a["name"], a["tries"], a["wait"]) for a in strip["pin_locks"]] == [(checker["id"], checker["name"], 5, "15 minutes")]
    assert "pin_hash" not in str(strip) and set(strip["pin_locks"][0]) == {"user_id", "name", "at", "wait", "tries"}
    assert lock_strip(world, CHECKER).status_code == 403
    assert world["call"]("POST", "/owner-alerts/pin-locks-seen", world["token"](CHECKER)).status_code == 403
    assert world["call"]("POST", "/owner-alerts/pin-locks-seen", world["token"](OWNER)).json() == {"count": 1}
    assert lock_strip(world).json()["pin_locks"] == []
    with pytest.raises(Exception) as stop:
        world["run"](user_pin.check(checker, PIN))
    assert stop.value.status_code == 429                                               # seen is not unlocked
    world["run"](raw_db.user_pins.update_one(user_pin.key(checker), {"$set": {"lock_alert": {"at": "2026-11-24T00:00:00+00:00", "wait": "15 minutes", "tries": 5}}}))


def test_only_the_owner_resets_a_pin_with_the_owners_own_pin(world):
    owner, checker = world["person"](OWNER), world["person"](CHECKER)
    owner_session, checker_session = world["token"](OWNER), world["token"](CHECKER)
    assert world["call"]("GET", "/auth/pins", checker_session).status_code == 403
    by_staff = world["call"]("POST", "/auth/pin/reset", checker_session, json={"user_id": owner["id"], "owner_pin": PIN})
    assert by_staff.status_code == 403
    own = world["call"]("POST", "/auth/pin/reset", owner_session, json={"user_id": owner["id"], "owner_pin": PIN})
    assert own.status_code == 409 and "CEO" in own.json()["detail"]
    wrong = world["call"]("POST", "/auth/pin/reset", owner_session, json={"user_id": checker["id"], "owner_pin": WRONG})
    assert wrong.status_code == 403 and "Wrong PIN" in wrong.json()["detail"]
    assert world["run"](user_pin.has_pin(checker)) is True
    done = world["call"]("POST", "/auth/pin/reset", owner_session, json={"user_id": checker["id"], "owner_pin": PIN})
    assert done.status_code == 200 and checker["name"] in done.json()["message"]
    assert world["run"](user_pin.has_pin(checker)) is False                            # next sign-in: make a new PIN
    assert world["call"]("GET", "/auth/me", checker_session).status_code == 401        # signed out everywhere
    row = world["run"](raw_db.user_pins.find_one(user_pin.key(checker), {"_id": 0}))
    assert row["pin_hash"] is None and row["failures"] == 0 and row["locked_until"] is None and row["reset_via"] == "owner"
    assert row["lock_alert"] is None and lock_strip(world).json()["pin_locks"] == []   # a reset answers the alert
    assert world["call"]("GET", "/auth/me", world["token"](OWNER)).status_code == 200  # the owner's own session is untouched


def test_owner_pin_is_reset_only_from_the_ceo_panel(world):
    owner = world["person"](OWNER)
    owner_session = world["token"](OWNER)
    path = f"/ceo/company/{owner['company_id']}/reset-owner-pin"
    assert world["call"]("POST", path, owner_session, json={"reason": "lost"}).status_code == 403
    ceo = {"Authorization": "Bearer " + create_access_token({"user_id": "ceo-sitepe-system", "company_id": "sitepe-platform",
                                                             "name": "SitePe CEO", "role": "ceo", "is_ceo": True})}
    assert world["call"]("POST", path, ceo, json={}).status_code == 400                # a reason is required
    done = world["call"]("POST", path, ceo, json={"reason": "Owner lost the PIN (test)"})
    assert done.status_code == 200 and owner["name"] in done.json()["owners"]
    assert world["run"](user_pin.has_pin(owner)) is False
    assert world["call"]("GET", "/auth/me", owner_session).status_code == 401


def test_a_session_without_a_pin_is_not_extended(world):
    owner = world["person"](OWNER)                                                     # PIN just cleared by the CEO panel
    session = world["token"](OWNER)
    assert world["call"]("GET", "/auth/me", session).status_code == 200
    refused = world["call"]("POST", "/auth/refresh", session)
    assert refused.status_code == 409 and "PIN" in refused.json()["detail"]
    world["run"](user_pin.create(owner, PIN, PIN))
    renewed = world["call"]("POST", "/auth/refresh", world["token"](OWNER))
    assert renewed.status_code == 200
    assert world["call"]("GET", "/auth/me", {"Authorization": "Bearer " + renewed.json()["token"]}).status_code == 200
