"""Pocket 5 (2026-11-28): Dues & Advance Book — type -> individual -> site, every figure from the party's own ledger.
Read-only tests on the fictional audit company FU1750 (nothing is written) and one site-limited person of ST7301."""
import os
import sys

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server  # noqa: E402
import dues_book  # noqa: E402
from auth import create_access_token  # noqa: E402
from control_sources import today_ist  # noqa: E402
from current_status_comparisons import period_of  # noqa: E402
from deps import raw_db  # noqa: E402
from supplier_settlement import money  # noqa: E402
from universal_book import positions  # noqa: E402

CODE, OWNER, VIEWER = "FU1750", "9017532522", "9017532602"
FROM = "2026-10-01"
SUMS = ("before", "billed", "paid", "balance")


def pos(bill=0.0, paid=0.0, before=0.0):
    balance = money(before + paid - bill)
    return {"bill_total": bill, "pay_total": paid, "before_balance": before, "balance": balance,
            "balance_remarks": "ADVANCE" if round(balance) > 0 else "DUE" if round(balance) < 0 else "SETTLED"}


def test_five_columns_of_one_position():
    assert dues_book.figures(pos(500000.0, 380000.0), True) == {"before": 0.0, "billed": 500000.0, "paid": 380000.0, "balance": -120000.0, "baaki": 120000.0, "status": "DUES", "challan": 0.0}
    assert dues_book.figures(pos(1000.0, 1500.0), True)["status"] == "ADVANCE"
    assert dues_book.figures(pos(1000.0, 1000.3), True)["status"] == "SETTLED"   # square to the rupee
    # From the beginning an undated opening is not "before": a due joins Bill bana, an advance joins Payment hua.
    assert dues_book.figures(pos(100.0, 0.0, before=-555.0), True) == {"before": 0.0, "billed": 655.0, "paid": 0.0, "balance": -655.0, "baaki": 655.0, "status": "DUES", "challan": 0.0}
    assert dues_book.figures(pos(100.0, 0.0, before=300.0), True) == {"before": 0.0, "billed": 100.0, "paid": 300.0, "balance": 200.0, "baaki": 200.0, "status": "ADVANCE", "challan": 0.0}
    # With a first date the earlier balance stays its own figure, so Baaki is still the whole truth.
    assert dues_book.figures(pos(100.0, 40.0, before=-555.0), False) == {"before": -555.0, "billed": 100.0, "paid": 40.0, "balance": -615.0, "baaki": 615.0, "status": "DUES", "challan": 0.0}


def test_jod_keeps_dues_and_advance_apart():
    lines = [{"before": 0.0, "billed": 500.0, "paid": 100.0, "baaki": 400.0, "status": "DUES"}, {"before": 0.0, "billed": 50.0, "paid": 250.0, "baaki": 200.0, "status": "ADVANCE"},
             {"before": 0.0, "billed": 70.0, "paid": 70.0, "baaki": 0.0, "status": "SETTLED"}]
    assert dues_book.jod(lines) == {"count": 3, "before": 0.0, "billed": 620.0, "paid": 420.0, "challan": 0.0, "dues": 400.0, "advance": 200.0,
                                    "dues_count": 1, "advance_count": 1, "settled_count": 1}


@pytest.fixture(scope="module")
def fu():
    from tests.inprocess_loop import LOOP

    async def heads():
        cid = (await raw_db.companies.find_one({"code": CODE}, {"_id": 0, "id": 1}))["id"]
        token = lambda u: {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}  # noqa: E731
        owner = await raw_db.users.find_one({"company_id": cid, "phone": OWNER}, {"_id": 0})
        viewer = await raw_db.users.find_one({"company_id": cid, "phone": VIEWER}, {"_id": 0})
        return {"cid": cid, "h": token(owner), "viewer": token(viewer), "owner": owner}
    data = LOOP.run_until_complete(heads())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=180)
    data["call"] = lambda method, path, headers=None, **kw: LOOP.run_until_complete(client.request(method, "/api" + path, headers=headers or data["h"], **kw))
    data["run"] = LOOP.run_until_complete
    yield data
    LOOP.run_until_complete(client.aclose())


def book(fu, **params):
    r = fu["call"]("GET", "/dues-advance-book", params=params)
    assert r.status_code == 200, r.text
    return r.json()


def everyone(data):
    return [p for t in data["types"] for p in t["parties"]]


def test_book_opens_whole_and_every_sum_holds(fu):
    data = book(fu)
    people = everyone(data)
    assert people and data["period"] == {"from": None, "to": today_ist(), "whole": True} and data["first_line"] == "All sites"
    for p in people:
        assert p["sites"], p["name"]
        for key in SUMS:   # individual = the sum of its sites
            assert money(sum(s[key] for s in p["sites"])) == p[key], (p["name"], key)
        for line in [p, *p["sites"]]:
            assert line["before"] == 0.0 and line["balance"] == money(line["paid"] - line["billed"]) and line["baaki"] == abs(line["balance"])
            assert line["status"] == ("ADVANCE" if round(line["balance"]) > 0 else "DUES" if round(line["balance"]) < 0 else "SETTLED")
    for t in data["types"]:   # type = the sum of its individuals
        assert t["total"] == dues_book.total_of(t["parties"]) and t["total"]["count"] == len(t["parties"])   # Phase 2.7c: jod + sirf jaankari (jama, lender split)
        assert {p["type"] for p in t["parties"]} == {t["type"]}
    assert data["summary"] == dues_book.total_of(people)
    for key in ("count", "before", "billed", "paid", "dues", "advance", "dues_count", "advance_count", "settled_count"):   # Saar = the sum of the types
        assert money(sum(t["total"][key] for t in data["types"])) == data["summary"][key], key
    assert set(data["basis"]) == {"billed", "paid", "info"}


def test_every_figure_is_the_party_ledger(fu):
    data = book(fu)
    for p in everyone(data):
        whole = fu["call"]("GET", f"/ledgers/{p['id']}", params={"to_date": data["as_of"], "page_size": 1}).json()["summary"]
        assert money(whole["closing_balance"]) == money(-p["balance"]), p["name"]   # ledger: plus = we owe; book: minus = DUES
        assert whole["settlement_status"] == {"DUES": "DUE"}.get(p["status"], p["status"]) or abs(p["balance"]) < 1, p["name"]
        for s in p["sites"]:
            if s["site_id"]:
                site = fu["call"]("GET", f"/ledgers/{p['id']}", params={"to_date": data["as_of"], "site_ids": s["site_id"], "page_size": 1}).json()["summary"]
                assert money(site["closing_balance"]) == money(-s["balance"]), (p["name"], s["site_name"])


def test_book_is_the_universal_book_dues_engine(fu):
    start, end = period_of(None, today_ist())
    engine = fu["run"](positions.collect(fu["owner"], start, end, None, None, None, False))
    mine = {p["id"]: p for p in everyone(book(fu))}
    assert set(mine) == {e["party"]["id"] for e in engine["parties"]}
    for e in engine["parties"]:
        assert mine[e["party"]["id"]]["balance"] == e["subtotal"]["balance"], e["party"]["name"]
    due = money(sum(-e["subtotal"]["balance"] for e in engine["parties"] if e["subtotal"]["balance_remarks"] == "DUE"))
    assert book(fu)["summary"]["dues"] == due


def test_first_date_brings_pehle_ka_baaki_and_baaki_stays_whole(fu):
    whole, ranged = {p["id"]: p for p in everyone(book(fu))}, book(fu, date_from=FROM)
    assert ranged["period"] == {"from": FROM, "to": today_ist(), "whole": False}
    people = everyone(ranged)
    assert {p["id"] for p in people} == set(whole) and any(p["before"] for p in people)
    for p in people:
        assert (p["balance"], p["status"]) == (whole[p["id"]]["balance"], whole[p["id"]]["status"]), p["name"]
        for line in [p, *p["sites"]]:
            assert line["balance"] == money(line["before"] + line["paid"] - line["billed"]), p["name"]
        ledger = fu["call"]("GET", f"/ledgers/{p['id']}", params={"from_date": FROM, "to_date": ranged["as_of"], "page_size": 1}).json()["summary"]
        assert money(ledger["opening_balance"]) == money(-p["before"]), p["name"]   # "Pehle ka baaki" = the ledger's opening on that date
    assert ranged["summary"]["dues"] == book(fu)["summary"]["dues"] and ranged["summary"]["advance"] == book(fu)["summary"]["advance"]


def test_filters(fu):
    data = book(fu)
    people = everyone(data)
    kind = data["types"][0]["type"]
    only = book(fu, party_types=kind)
    assert [t["type"] for t in only["types"]] == [kind] and only["types"][0] == data["types"][0]
    one = people[-1]
    picked = book(fu, party_ids=one["id"])
    assert everyone(picked) == [one] and picked["summary"] == dues_book.total_of([one])
    # one site: the first line is "Chuni hui sites" and holds only that site
    sid = next(s["site_id"] for p in people for s in p["sites"] if s["site_id"])
    sited = book(fu, site_ids=sid)
    assert sited["first_line"] == "Chuni hui sites" and everyone(sited)
    for p in everyone(sited):
        was = next(s for s in next(x for x in people if x["id"] == p["id"])["sites"] if s["site_id"] == sid)
        assert [s["site_id"] for s in p["sites"]] == [sid] and {k: p[k] for k in SUMS} == {k: was[k] for k in SUMS}, p["name"]
    assert {p["status"] for p in everyone(book(fu, show="dues"))} <= {"DUES"}
    assert {p["status"] for p in everyone(book(fu, show="advance"))} <= {"ADVANCE"}
    assert "SETTLED" not in {p["status"] for p in everyone(book(fu, hide_settled="true"))}
    for t in book(fu, sort="name")["types"]:
        assert [p["name"].lower() for p in t["parties"]] == sorted(p["name"].lower() for p in t["parties"])
    for t in data["types"]:   # usual order: the biggest dues on top
        dues = [p["baaki"] for p in t["parties"] if p["status"] == "DUES"]
        assert dues == sorted(dues, reverse=True) and [p["status"] for p in t["parties"]] == sorted((p["status"] for p in t["parties"]), key=dues_book.ORDER.get)
    assert fu["call"]("GET", "/dues-advance-book", params={"show": "everything"}).status_code == 400
    assert fu["call"]("GET", "/dues-advance-book", params={"date_from": "2026-12-01", "date_to": "2026-11-01"}).status_code == 400


def test_options_and_the_new_right(fu):
    opts = fu["call"]("GET", "/dues-advance-book/options")
    assert opts.status_code == 200, opts.text
    body = opts.json()
    assert body["parties"] and body["sites"] and body["site_limited"] is False
    assert sum(t["count"] for t in body["party_types"]) == len(body["parties"])
    # no old role inherits the book: a site viewer of the same company is refused on both routes
    assert fu["call"]("GET", "/dues-advance-book", headers=fu["viewer"]).status_code == 403
    assert fu["call"]("GET", "/dues-advance-book/options", headers=fu["viewer"]).status_code == 403
    from access_control.catalog import CATALOG
    from access_control.sections import layout
    row = CATALOG["reports.dues_advance_book.view"]
    assert row["owner_grant_only"] and row["legacy_codes"] == []
    section = next(s for s in layout() if s["section"] == "Dues & Advance Book")
    assert section["columns"]["view"] == ["reports.dues_advance_book.view"]


def test_site_limited_person_sees_only_his_sites(fu):
    """The engine with a one-site person (the guard is not in play here): only that site's lines, and their sum."""
    async def read():
        cid = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
        owner = await raw_db.users.find_one({"company_id": cid, "is_owner": True}, {"_id": 0})
        limited = await raw_db.users.find_one({"company_id": cid, "phone": "9111107302"}, {"_id": 0})
        return await dues_book.book(owner), await dues_book.book(limited), await dues_book.options(limited), limited
    whole, mine, opts, limited = fu["run"](read())
    allowed = set(limited["assigned_site_ids"])
    assert allowed and mine["first_line"] == "Aapki sites" and opts["site_limited"] and {s["id"] for s in opts["sites"]} == allowed
    people, everybody = everyone(mine), {p["id"]: p for p in everyone(whole)}
    assert people
    for p in people:
        assert {s["site_id"] for s in p["sites"]} <= allowed
        theirs = [s for s in everybody[p["id"]]["sites"] if s["site_id"] in allowed]
        assert p["sites"] == theirs and p["balance"] == money(sum(s["balance"] for s in theirs)), p["name"]
    assert mine["summary"] == dues_book.total_of(people) and mine["summary"]["billed"] <= whole["summary"]["billed"]


def test_unread_ledger_is_named_never_shown_as_settled(fu, monkeypatch):
    async def broken(user, start, end, *rest):
        real = await positions_collect(user, start, end, *rest)
        first = real["parties"][0]
        real["parties"][0] = {**first, "rows": [], "subtotal": {**first["subtotal"], "bill_total": 0.0, "pay_total": 0.0, "before_balance": 0.0, "balance": 0.0, "balance_remarks": "SETTLED"},
                              "ledger_error": "could not be read"}
        real["incomplete"] = [{"party_name": first["party"]["name"], "reason": "could not be read"}]
        return real
    positions_collect = positions.collect
    monkeypatch.setattr(dues_book.positions, "collect", broken)
    data = fu["run"](dues_book.book(fu["owner"]))
    lost = data["unread"][0]["party_name"]
    assert lost and lost not in {p["name"] for p in everyone(data)} and data["summary"]["settled_count"] == 0
    assert data["summary"] == dues_book.total_of(everyone(data))
