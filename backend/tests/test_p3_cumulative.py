"""Phase 3 (owner 2026-12-07, Kharcha ka Ek Niyam §9): Cumulative real kharcha = aaj ka kharcha + har non-supplier individual ka due.
Each individual apart (only where 'dena hai' > payment), then type-wise; staff = salary baaki, lender = only byaaj baaki (mool is
information), supplier never. Sirf dikhane ke liye: no kharcha / profit / ledger total moves. Read-only, ST7301."""
import os
import sys

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server  # noqa: E402
import baaki_lines  # noqa: E402
import party_dues_card  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402
from supplier_settlement import money  # noqa: E402
from control_sources import today_ist  # noqa: E402

EARLIER = "2026-09-30"


@pytest.fixture(scope="module")
def st():
    from tests.inprocess_loop import LOOP

    async def heads():
        cid = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
        owner = await raw_db.users.find_one({"company_id": cid, "is_owner": True}, {"_id": 0})
        token = {"Authorization": "Bearer " + create_access_token({"user_id": owner["id"], "company_id": cid, "pv": owner.get("pin_version", 0)})}
        return {"owner": owner, "h": token, "cards": await baaki_lines.view(owner), "tpd": await party_dues_card.view(owner)}
    data = LOOP.run_until_complete(heads())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=280)
    data["get"] = lambda path, **kw: LOOP.run_until_complete(client.get("/api/simple-reports/company" + path, headers=data["h"], **kw))
    data["run"] = LOOP.run_until_complete
    yield data
    LOOP.run_until_complete(client.aclose())


def test_company_due_is_each_non_supplier_individuals_dena(st):
    due, by = st["cards"]["company"]["due"], {t["party_type"]: t for t in st["tpd"]["types"]}
    assert "supplier" not in {t["party_type"] for t in due["types"]}
    lines = {t["party_type"]: t["due"] for t in due["types"]}
    assert lines.get("staff", 0) == by["staff"]["subtotal"]["dues"]
    assert lines.get("lender", 0) == by["lender"]["subtotal"]["interest_due"] and due["principal_info"] == by["lender"]["subtotal"]["principal_due"]
    for code, t in by.items():
        if code in baaki_lines.OWN:
            continue
        own = money(sum(-i["subtotal"]["status"] for i in t["individuals"] if i["subtotal"]["status"] < 0))
        assert lines.get(code, 0) == own, code   # only where 'dena' > payment; another individual's advance never lowers it
    assert due["total"] == money(sum(lines.values())) and all(v > 0 for v in lines.values())


def test_site_due_is_the_site_cards_own_lines(st):
    for sid, card in st["cards"]["sites"].items():
        lines = {t["party_type"]: t["due"] for t in card["due"]["types"]}
        assert "supplier" not in lines, sid
        assert lines.get("staff", 0) == card["salary"]["dues"] and lines.get("lender", 0) == card["lender"].get("interest_due", 0), sid
        assert card["due"]["total"] == money(card["salary"]["dues"] + card["lender"].get("interest_due", 0) + card["others"]["dues"]), sid


def test_as_of_is_the_cards_last_day(st):
    early = st["get"]("/baaki-lines", params={"as_of": EARLIER})
    assert early.status_code == 200 and early.json()["as_of"] == EARLIER
    tpd = st["run"](party_dues_card.view(st["owner"], end=EARLIER))
    assert early.json()["company"]["due"] == baaki_lines.card(tpd["types"])["due"]
    future = st["get"]("/baaki-lines", params={"as_of": "2099-01-01"})
    assert future.status_code == 200 and future.json()["as_of"] == today_ist()
    assert st["get"]("/baaki-lines", params={"as_of": "30-09-2026"}).status_code == 400


def test_insights_cumulative_tab(st):
    r = st["get"]("/detailed-analysis")
    assert r.status_code == 200
    kpis = r.json()["kpis"]
    by = {k["label"]: k for k in kpis}
    cum, due, expense = by["Cumulative real kharcha"], by["Non-supplier due (Cumulative ka hissa)"], by["Total Expense (Bills + Payments + Other Cost)"]
    assert cum["group"] == due["group"] == "Cumulative"
    assert due["value"] == st["cards"]["company"]["due"]["total"]
    assert cum["value"] == money(expense["value"] + due["value"])
    rows = cum["details"]["extra_sections"][0]["rows"]
    assert rows[0]["value"] == expense["value"] and rows[-1]["value"] == cum["value"]
    assert money(sum(x["value"] for x in rows[1:-1])) == due["value"]
    assert [k["no"] for k in kpis] == list(range(1, len(kpis) + 1)) and kpis[-1]["label"] == "Non-supplier due (Cumulative ka hissa)"


def test_site_filter_due_is_that_sites_own(st):
    sid = max(st["cards"]["sites"], key=lambda s: st["cards"]["sites"][s]["due"]["total"])
    one = st["get"]("/baaki-lines", params={"sites": sid})
    assert one.status_code == 200 and set(one.json()["sites"]) == {sid}
    assert one.json()["company"]["due"] == st["cards"]["sites"][sid]["due"]   # the Grand card under a one-site filter = that site's card
