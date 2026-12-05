"""Pocket 4 (2026-11-28): the "FD / BG (sirf jaankari)" block of the Current Status company card and site cards.
Company block = the sum of the site blocks; the block reads FD / BG and moves no card number."""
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
from fd_bg_haal import card_block, fd_money, haal  # noqa: E402
from supplier_settlement import money  # noqa: E402

CODE, OWNER, NO_FD_RIGHT, TAG = "ST7301", "9111107301", "9111107302", f"TEST291-{time.time_ns() % 10**8}"
DAY = "2026-11-28"
STATUS = "/dashboard/company-report/current_status_v1"
COUNTS = ("to_be_broken", "soon", "overdue")


def on(days):
    return (date.fromisoformat(DAY) + timedelta(days=days)).isoformat()


def fd_row(end, liens=(), hidden=False, **more):
    fd = {"status": "ACTIVE", "funding_basis": "funded", "principal_amount": 100000.0, "principal_remaining": 100000.0, "maturity_date": on(end), **more}
    return {**fd, "haal": {**haal(fd, "maturity_date", DAY), **fd_money(fd, list(liens), hidden)}}


def bg_row(end, amount=50000.0, **more):
    bg = {"status": "ACTIVE", "bg_amount": amount, "expiry_date": on(end), **more}
    return {**bg, "haal": haal(bg, "expiry_date", DAY)}


def test_block_counts_every_running_record_and_adds_only_funded_money():
    fds = [fd_row(200, liens=[30000.0]), fd_row(10, principal_remaining=60000.0, break_intent="to_be_broken"), fd_row(-4),
           fd_row(20, funding_basis="record_only", principal_amount=50000.0, principal_remaining=50000.0)]
    bgs = [bg_row(400), bg_row(30, amount=25000.5, break_intent="to_be_broken"), bg_row(-1, amount=10000.0)]
    assert card_block(fds, bgs) == {
        "fd": {"count": 4, "record_only": 1, "amount": 260000.0, "held": 30000.0, "free": 230000.0},
        "bg": {"count": 3, "amount": 85000.5},
        "to_be_broken": {"fd": 1, "bg": 1}, "soon": {"fd": 2, "bg": 1}, "overdue": {"fd": 1, "bg": 1}}
    assert card_block([], []) == {"fd": {"count": 0, "record_only": 0, "amount": 0.0, "held": 0.0, "free": 0.0}, "bg": {"count": 0, "amount": 0.0},
                                  "to_be_broken": {"fd": 0, "bg": 0}, "soon": {"fd": 0, "bg": 0}, "overdue": {"fd": 0, "bg": 0}}


def test_held_and_free_are_not_shown_when_a_link_is_not_disclosed():
    block = card_block([fd_row(90, liens=[10000.0]), fd_row(90, liens=[5000.0], hidden=True)], [])
    assert (block["fd"]["count"], block["fd"]["amount"], block["fd"]["held"], block["fd"]["free"]) == (2, 200000.0, None, None)


@pytest.fixture(scope="module")
def st():
    from tests.inprocess_loop import LOOP

    async def heads():
        cid = (await raw_db.companies.find_one({"code": CODE}, {"_id": 0, "id": 1}))["id"]
        token = lambda u: {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}  # noqa: E731
        owner = await raw_db.users.find_one({"company_id": cid, "phone": OWNER}, {"_id": 0})
        other = await raw_db.users.find_one({"company_id": cid, "phone": NO_FD_RIGHT}, {"_id": 0})
        bank = await raw_db.bank_accounts.find_one({"company_id": cid}, {"_id": 0, "id": 1})
        site = await raw_db.sites.find_one({"company_id": cid, "name": "S1 Site 230741"}, {"_id": 0, "id": 1})
        return {"cid": cid, "bank": bank["id"], "site": site["id"], "h": token(owner), "other": token(other)}
    data = LOOP.run_until_complete(heads())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120)
    data["call"] = lambda method, path, headers=None, **kw: LOOP.run_until_complete(client.request(method, "/api" + path, headers=headers or data["h"], **kw))
    data["run"] = LOOP.run_until_complete
    yield data
    LOOP.run_until_complete(client.aclose())


def blocks(st, **params):
    r = st["call"]("GET", "/fd-bg/card-blocks", params=params)
    assert r.status_code == 200, r.text
    return r.json()


def card(st):
    """Current Status as the card shows it: (company totals, site rows without the "BG Amount" reference, which a new BG rightly moves)."""
    body = st["call"]("GET", STATUS, params={"site_id": "all"}).json()
    return body["company_totals"], [plain(site) for site in body["site_table"]]


def plain(totals):
    return {k: v for k, v in totals.items() if not k.startswith("bg_amount")}


def test_company_block_is_the_sum_of_the_site_blocks_and_matches_the_records(st):
    data = blocks(st)
    company, sites = data["company"], list(data["sites"].values())
    assert sites and data["as_of"] == today_ist() and data["soon_days"] == 30
    for kind, fields in (("fd", ("count", "record_only", "amount", "held", "free")), ("bg", ("count", "amount"))):
        for field in fields:
            assert money(sum(s[kind][field] for s in sites)) == company[kind][field], (kind, field)
    for key in COUNTS:
        for kind in ("fd", "bg"):
            assert sum(s[key][kind] for s in sites) == company[key][kind], (key, kind)

    async def running():
        from rejected_rule import counting
        fds = await raw_db.fd_master.find(counting({"company_id": st["cid"], "status": "ACTIVE"}), {"_id": 0}).to_list(None)
        bgs = await raw_db.bg_master.find(counting({"company_id": st["cid"], "status": "ACTIVE"}), {"_id": 0}).to_list(None)
        return fds, bgs
    fds, bgs = st["run"](running())
    funded = [f for f in fds if f.get("funding_basis") != "record_only"]
    # a record-only FD holds no funded money, so a BG standing on it adds nothing to "held"
    held = money(sum(b["lien_amount"] for b in bgs if b.get("linked_fd_id") in {f["id"] for f in funded}))
    assert company["fd"] == {"count": len(fds), "record_only": len(fds) - len(funded), "amount": money(sum(f["principal_remaining"] for f in funded)),
                             "held": held, "free": money(sum(f["principal_remaining"] for f in funded) - held)}
    assert company["bg"] == {"count": len(bgs), "amount": money(sum(b["bg_amount"] for b in bgs))}
    # The list behind the block is the very records the block counted, each on its own site's card.
    assert sorted(f["id"] for f in data["fds"]) == sorted(f["id"] for f in fds) and sorted(b["id"] for b in data["bgs"]) == sorted(b["id"] for b in bgs)
    for sid, block in data["sites"].items():
        assert block == card_block([f for f in data["fds"] if f["site_id"] == sid], [b for b in data["bgs"] if b["site_id"] == sid])
        assert block["fd"]["count"] + block["bg"]["count"] > 0   # a site without any FD / BG gets no block
    days = [f["haal"]["days"] for f in data["fds"]]
    assert days == sorted(days)   # nearest date first


def test_block_agrees_with_the_four_buttons_the_30_day_strip_and_the_card_tile(st):
    data, s = blocks(st), st["call"]("GET", "/fd-bg/intent-summary").json()
    company = data["company"]
    assert (company["fd"]["count"], company["bg"]["count"]) == (s["running_fd"]["count"], s["running_bg"]["count"])
    assert (company["to_be_broken"]["fd"], company["to_be_broken"]["bg"]) == (s["fd_to_be_broken"]["count"], s["bg_to_be_broken"]["count"])
    assert (company["soon"]["fd"], company["soon"]["bg"], company["overdue"]["fd"], company["overdue"]["bg"]) == (
        s["watch"]["fd_soon"], s["watch"]["bg_soon"], s["watch"]["fd_overdue"], s["watch"]["bg_overdue"])
    record_only = len([f for f in data["fds"] if f.get("funding_basis") == "record_only"])
    assert company["fd"]["amount"] == s["running_fd"]["amount"]   # a record-only FD is counted, its money is not added (both places, 2026-11-30)
    assert company["fd"]["record_only"] == s["running_fd"]["record_only"] == record_only == s["ongoing_fd"]["record_only"] + s["fd_to_be_broken"]["record_only"]
    assert company["bg"]["amount"] == s["running_bg"]["amount"]
    assert company["bg"]["amount"] == card(st)[0]["bg_amount"]   # the card's own "BG Amount" tile, read till today


def test_one_site_gives_only_that_sites_block(st):
    everything = blocks(st)
    sid, block = next(iter(everything["sites"].items()))
    one = blocks(st, site_id=sid)
    assert one["sites"] == {sid: block} and one["company"] == block
    assert {f["site_id"] for f in one["fds"]} | {b["site_id"] for b in one["bgs"]} == {sid}
    empty = blocks(st, site_id=st["site"])
    assert empty["sites"] == {} and empty["fds"] == [] and empty["bgs"] == [] and empty["company"]["fd"]["count"] == 0


def test_block_needs_the_fd_bg_view_right(st):
    assert st["call"]("GET", "/fd-bg/card-blocks", headers=st["other"]).status_code == 403


def test_new_records_show_in_the_block_and_no_card_number_moves(st):
    today = date.fromisoformat(today_ist())
    before, (totals_before, sites_before) = blocks(st), card(st)
    assert st["site"] not in before["sites"]
    made_fd, made_bg = [], []
    try:
        for tag, end in (("FD-LATE", -9), ("FD-SOON", 10)):
            r = st["call"]("POST", "/fd-bg/fd", json={"site_id": st["site"], "bank_account_id": st["bank"], "fd_number": f"{TAG}-{tag}", "principal_amount": 1000,
                                                      "start_date": (today - timedelta(days=60)).isoformat(), "maturity_date": (today + timedelta(days=end)).isoformat(),
                                                      "funding_basis": "record_only", "notes": "TEST291 card block"})
            assert r.status_code == 200, r.text
            made_fd.append(r.json()["fd"]["id"])
        # Owner rule 2026-12-01: a new BG stands on a free FD of its own site and has a BG Purpose.
        tender = st["call"]("GET", "/fd-bg/purposes").json()["purposes"][0]["id"]
        r = st["call"]("POST", "/fd-bg/bg", json={"site_id": st["site"], "bank_account_id": st["bank"], "bg_number": f"{TAG}-BG-SOON", "bg_amount": 500,
                                                  "issue_date": (today - timedelta(days=60)).isoformat(), "expiry_date": (today + timedelta(days=5)).isoformat(),
                                                  "linked_fd_id": made_fd[0], "purpose_id": tender, "notes": "TEST291 card block"})
        assert r.status_code == 200, r.text
        made_bg.append(r.json()["bg"]["id"])
        assert st["call"]("POST", f"/fd-bg/fd/{made_fd[1]}/intent", json={"intent": "to_be_broken", "note": "TEST291"}).status_code == 200

        now = blocks(st)
        assert now["sites"][st["site"]] == {"fd": {"count": 2, "record_only": 2, "amount": 0.0, "held": 0.0, "free": 0.0}, "bg": {"count": 1, "amount": 500.0},
                                            "to_be_broken": {"fd": 1, "bg": 0}, "soon": {"fd": 1, "bg": 1}, "overdue": {"fd": 1, "bg": 0}}
        assert now["company"]["fd"] == {**before["company"]["fd"], "count": before["company"]["fd"]["count"] + 2, "record_only": before["company"]["fd"]["record_only"] + 2}
        assert now["company"]["bg"] == {"count": before["company"]["bg"]["count"] + 1, "amount": money(before["company"]["bg"]["amount"] + 500)}
        assert {sid: block for sid, block in now["sites"].items() if sid != st["site"]} == before["sites"]
        # The block is information only: with the new FD / BG in place no total, Status or expense of any card has moved.
        totals_now, sites_now = card(st)
        assert plain(totals_now) == plain(totals_before) and sites_now == sites_before
        assert totals_now["bg_amount"] == now["company"]["bg"]["amount"]
    finally:
        for key in made_bg:
            assert st["call"]("POST", f"/fd-bg/bg/{key}/close").status_code == 200
        for key in made_fd:
            assert st["call"]("POST", f"/fd-bg/fd/{key}/close", json={"amount_received": 0, "interest_earned": 0, "close_date": today.isoformat(), "reason": "TEST291 cleanup"}).status_code == 200
    after, (totals_after, sites_after) = blocks(st), card(st)
    assert (after["company"], after["sites"]) == (before["company"], before["sites"])
    assert plain(totals_after) == plain(totals_before) and sites_after == sites_before
