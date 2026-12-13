"""Pocket 3 (2026-11-28): "Abhi ka haal" of every FD / BG — days left, to be broken, past its date, closed — and the 30-day strip.
It only reads: no balance, status or money moves."""
import os
import sys
import time
from datetime import date, timedelta

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from control_sources import today_ist  # noqa: E402
from deps import raw_db  # noqa: E402
from fd_bg_haal import closed_day, fd_money, haal, watch  # noqa: E402
from supplier_settlement import money  # noqa: E402

CODE, OWNER, TAG = "ST7301", "9111107301", f"TEST290-{time.time_ns() % 10**8}"
DAY = "2026-11-28"


def on(days):
    return (date.fromisoformat(DAY) + timedelta(days=days)).isoformat()


@pytest.mark.parametrize("record, state, days, soon", [
    ({"status": "ACTIVE", "maturity_date": on(42)}, "ongoing", 42, False),
    ({"status": "ACTIVE", "maturity_date": on(30)}, "ongoing", 30, True),
    ({"status": "ACTIVE", "maturity_date": on(31)}, "ongoing", 31, False),
    ({"status": "ACTIVE", "maturity_date": on(0)}, "ongoing", 0, True),
    ({"status": "ACTIVE", "maturity_date": on(-9)}, "overdue", -9, False),
    ({"status": "ACTIVE", "maturity_date": on(14), "break_intent": "to_be_broken", "break_date": on(5)}, "to_be_broken", 14, True),
    ({"status": "ACTIVE", "maturity_date": on(-1), "break_intent": "to_be_broken"}, "overdue", -1, False),   # a passed date comes before the plan mark
    ({"status": "ACTIVE", "maturity_date": on(90), "break_intent": "ongoing"}, "ongoing", 90, False),
    ({"status": "ACTIVE"}, "ongoing", None, False),
])
def test_running_states(record, state, days, soon):
    got = haal(record, "maturity_date", DAY)
    assert (got["state"], got["days"], got["soon"]) == (state, days, soon)
    assert got["marked"] == (record.get("break_intent") == "to_be_broken")
    assert got["date"] == (record.get("break_date") if state == "to_be_broken" else record.get("maturity_date"))


def test_closed_states_carry_the_word_and_the_day():
    assert haal({"status": "MATURED", "close_date": "2026-11-20", "maturity_date": on(-8)}, "maturity_date", DAY) == {
        "state": "closed", "word": "Matured", "date": "2026-11-20", "days": None, "soon": False, "marked": False}
    assert haal({"status": "BROKEN", "close_date": "2026-10-01", "break_intent": "to_be_broken"}, "maturity_date", DAY)["word"] == "Broken"
    closed_bg = haal({"status": "CLOSED", "closed_at": "2026-11-22T14:32:39.313427+00:00", "expiry_date": on(100)}, "expiry_date", DAY)
    assert (closed_bg["state"], closed_bg["word"], closed_bg["date"]) == ("closed", "Closed", "2026-11-22")
    assert haal({"status": "CLOSED", "closed_at": "2026-11-27T22:10:00+00:00"}, "expiry_date", DAY)["date"] == "2026-11-28"   # 03:40 next morning in India


def test_fd_money_held_and_free():
    fd = {"status": "ACTIVE", "funding_basis": "funded", "principal_amount": 100000.0, "principal_remaining": 80000.0}
    assert fd_money(fd, [50000.0, 20000.0]) == {"held": 70000.0, "free": 10000.0}
    assert fd_money(fd, []) == {"held": 0.0, "free": 80000.0}
    assert fd_money(fd, [None]) == {"held": 100000.0, "free": -20000.0}   # an old BG without a lien figure holds the whole FD (same as lien_total)
    for quiet in ({**fd, "funding_basis": "record_only"}, {**fd, "status": "MATURED"}):
        assert fd_money(quiet, [50000.0]) == {"held": None, "free": None}
    assert fd_money(fd, [50000.0], hidden=True) == {"held": None, "free": None}


def test_watch_counts_only_running_records():
    fds = [{"status": "ACTIVE", "maturity_date": on(3)}, {"status": "ACTIVE", "maturity_date": on(-2)}, {"status": "MATURED", "maturity_date": on(-2)},
           {"status": "ACTIVE", "maturity_date": on(200)}]
    bgs = [{"status": "ACTIVE", "expiry_date": on(30)}, {"status": "CLOSED", "expiry_date": on(1)}, {"status": "ACTIVE", "expiry_date": on(-40)}]
    assert watch(fds, bgs, DAY) == {"days": 30, "fd_soon": 1, "bg_soon": 1, "fd_overdue": 1, "bg_overdue": 1}


@pytest.fixture(scope="module")
def st():
    from tests.inprocess_loop import LOOP

    async def heads():
        cid = (await raw_db.companies.find_one({"code": CODE}, {"_id": 0, "id": 1}))["id"]
        u = await raw_db.users.find_one({"company_id": cid, "phone": OWNER}, {"_id": 0})
        bank = await raw_db.bank_accounts.find_one({"company_id": cid}, {"_id": 0, "id": 1})
        site = await raw_db.sites.find_one({"company_id": cid, "name": "S1 Site"}, {"_id": 0, "id": 1})
        return {"cid": cid, "bank": bank["id"], "site": site["id"],
                "h": {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}}
    data = LOOP.run_until_complete(heads())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120)
    data["call"] = lambda method, path, **kw: LOOP.run_until_complete(client.request(method, "/api" + path, headers=data["h"], **kw))
    data["run"] = LOOP.run_until_complete
    yield data
    LOOP.run_until_complete(client.aclose())


def lists(st):
    fds, bgs = st["call"]("GET", "/fd-bg/fd").json()["fds"], st["call"]("GET", "/fd-bg/bg").json()["bgs"]
    return fds, bgs, st["call"]("GET", "/fd-bg/intent-summary").json()


def money_facts(st):
    """Everything that would show if money or a balance had moved."""
    async def read():
        fds = await raw_db.fd_master.find({"company_id": st["cid"], "fd_number": {"$not": {"$regex": "^TEST290"}}},
                                          {"_id": 0, "id": 1, "status": 1, "principal_remaining": 1, "amount_received": 1, "interest_earned": 1}).sort("id", 1).to_list(None)
        bgs = await raw_db.bg_master.find({"company_id": st["cid"], "bg_number": {"$not": {"$regex": "^TEST290"}}},
                                          {"_id": 0, "id": 1, "status": 1, "total_charges": 1, "lien_amount": 1}).sort("id", 1).to_list(None)
        counts = [await raw_db[name].count_documents({"company_id": st["cid"]}) for name in ("fd_cash_movements", "bg_charges", "bg_expenses", "fd_income")]
        return fds, bgs, counts
    return st["run"](read())


def test_every_row_says_where_it_stands(st):
    fds, bgs, _ = lists(st)
    today = today_ist()
    assert fds and bgs
    liens = {}
    for b in st["run"](raw_db.bg_master.find({"company_id": st["cid"], "status": "ACTIVE", "checked_status": {"$ne": "rejected"}},   # a Rejected BG holds nothing
                                             {"_id": 0, "linked_fd_id": 1, "lien_amount": 1}).to_list(None)):
        liens.setdefault(b.get("linked_fd_id"), []).append(b["lien_amount"])
    for f in fds:
        h = f["haal"]
        if f["status"] == "ACTIVE":
            assert h["days"] == (date.fromisoformat(f["maturity_date"]) - date.fromisoformat(today)).days
            assert h["state"] == ("overdue" if h["days"] < 0 else "to_be_broken" if f.get("break_intent") == "to_be_broken" else "ongoing")
            if f.get("funding_basis") == "record_only" or f.get("checked_status") == "rejected":   # a final Rejected FD counts nowhere (Phase 2)
                assert h["held"] is None and h["free"] is None
            else:
                held = money(sum(liens.get(f["id"], [])))
                assert (h["held"], h["free"]) == (held, money(f["principal_remaining"] - held)), f["fd_number"]
        else:
            assert h["state"] == "closed" and h["date"] == f.get("close_date") and h["held"] is None
    for b in bgs:
        h = b["haal"]
        if b["status"] == "ACTIVE":
            assert h["days"] == (date.fromisoformat(b["expiry_date"]) - date.fromisoformat(today)).days and h["state"] != "closed"
        else:
            assert (h["state"], h["word"], h["date"]) == ("closed", "Closed", closed_day(b))


def test_four_buttons_add_up_to_everything_running(st):
    fds, bgs, s = lists(st)
    live = lambda x: x["status"] == "ACTIVE" and x.get("checked_status") != "rejected"   # noqa: E731  Rejected rule: listed, never counted
    running_fd, running_bg = [f for f in fds if live(f)], [b for b in bgs if live(b)]
    assert s["ongoing_fd"]["count"] + s["fd_to_be_broken"]["count"] == s["running_fd"]["count"] == len(running_fd)
    assert s["ongoing_bg"]["count"] + s["bg_to_be_broken"]["count"] == s["running_bg"]["count"] == len(running_bg)
    assert money(s["ongoing_fd"]["amount"] + s["fd_to_be_broken"]["amount"]) == s["running_fd"]["amount"]
    assert money(s["ongoing_bg"]["amount"] + s["bg_to_be_broken"]["amount"]) == s["running_bg"]["amount"] == money(sum(b["bg_amount"] for b in running_bg))
    assert s["watch"] == {"days": 30, "fd_soon": len([f for f in running_fd if f["haal"]["soon"]]), "bg_soon": len([b for b in running_bg if b["haal"]["soon"]]),
                          "fd_overdue": len([f for f in running_fd if f["haal"]["state"] == "overdue"]),
                          "bg_overdue": len([b for b in running_bg if b["haal"]["state"] == "overdue"])}


def test_past_date_and_next_30_days_show_and_no_money_moves(st):
    today = date.fromisoformat(today_ist())
    before_watch, before_money = lists(st)[2]["watch"], money_facts(st)
    made_fd, made_bg = [], []

    def fd(tag, start, end):
        r = st["call"]("POST", "/fd-bg/fd", json={"site_id": st["site"], "bank_account_id": st["bank"], "fd_number": f"{TAG}-{tag}", "principal_amount": 1000,
                                                  "start_date": (today + timedelta(days=start)).isoformat(), "maturity_date": (today + timedelta(days=end)).isoformat(),
                                                  "funding_basis": "record_only", "notes": "TEST290 haal"})
        assert r.status_code == 200, r.text
        made_fd.append(r.json()["fd"]["id"])
        return r.json()["fd"]["id"]

    tender = st["call"]("GET", "/fd-bg/purposes").json()["purposes"][0]["id"]

    def bg(tag, start, end, fd_id):
        # Owner rule 2026-12-01: a new BG stands on a free FD of its own site and has a BG Purpose.
        r = st["call"]("POST", "/fd-bg/bg", json={"site_id": st["site"], "bank_account_id": st["bank"], "bg_number": f"{TAG}-{tag}", "bg_amount": 500,
                                                  "issue_date": (today + timedelta(days=start)).isoformat(), "expiry_date": (today + timedelta(days=end)).isoformat(),
                                                  "linked_fd_id": fd_id, "purpose_id": tender, "notes": "TEST290 haal"})
        assert r.status_code == 200, r.text
        made_bg.append(r.json()["bg"]["id"])
        return r.json()["bg"]["id"]
    try:
        late_fd, soon_fd = fd("FD-LATE", -60, -9), fd("FD-SOON", -60, 10)
        late_bg, soon_bg = bg("BG-LATE", -60, -3, late_fd), bg("BG-SOON", -60, 5, soon_fd)
        fds, bgs, s = lists(st)
        row = lambda rows, key: next(r for r in rows if r["id"] == key)["haal"]  # noqa: E731
        assert (row(fds, late_fd)["state"], row(fds, late_fd)["days"]) == ("overdue", -9)
        assert (row(fds, soon_fd)["state"], row(fds, soon_fd)["days"], row(fds, soon_fd)["soon"]) == ("ongoing", 10, True)
        assert (row(bgs, late_bg)["state"], row(bgs, late_bg)["days"]) == ("overdue", -3)
        assert (row(bgs, soon_bg)["state"], row(bgs, soon_bg)["days"], row(bgs, soon_bg)["soon"]) == ("ongoing", 5, True)
        assert s["watch"] == {"days": 30, **{key: before_watch[key] + 1 for key in ("fd_soon", "bg_soon", "fd_overdue", "bg_overdue")}}
        # "Tareekh nikal gayi" is only a mark: the record stays ACTIVE until someone closes it.
        assert next(f for f in fds if f["id"] == late_fd)["status"] == "ACTIVE" and next(b for b in bgs if b["id"] == late_bg)["status"] == "ACTIVE"
        marked = st["call"]("POST", f"/fd-bg/fd/{soon_fd}/intent", json={"intent": "to_be_broken", "break_date": (today + timedelta(days=4)).isoformat(), "note": "TEST290"})
        assert marked.status_code == 200, marked.text
        plan = row(lists(st)[0], soon_fd)
        assert (plan["state"], plan["date"], plan["days"], plan["marked"]) == ("to_be_broken", (today + timedelta(days=4)).isoformat(), 10, True)
    finally:
        for key in made_bg:
            assert st["call"]("POST", f"/fd-bg/bg/{key}/close").status_code == 200
        for key in made_fd:
            r = st["call"]("POST", f"/fd-bg/fd/{key}/close", json={"amount_received": 0, "interest_earned": 0, "close_date": today.isoformat(), "reason": "TEST290 cleanup"})
            assert r.status_code == 200, r.text
    fds, bgs, s = lists(st)
    for key in made_fd:
        h = next(f for f in fds if f["id"] == key)["haal"]
        assert (h["state"], h["word"], h["date"]) == ("closed", "Closed", today.isoformat())
    for key in made_bg:
        assert next(b for b in bgs if b["id"] == key)["haal"]["state"] == "closed"
    assert s["watch"] == before_watch and money_facts(st) == before_money
