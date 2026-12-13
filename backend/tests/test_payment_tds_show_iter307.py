"""Pocket 17 (2026-11-28): where a Payment + TDS / Only TDS shows — ledger (two lines, one entry number), Bank Book
(two debit lines, same bank money), staff / lender ledger lines. In-process; ST7301 TEST entries only (nothing deleted)."""
import datetime
import os
import sys

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402
from staff_ledger import payment_rows  # noqa: E402
from supplier_settlement import money  # noqa: E402
from tests.tds_test_cleanup import cancel_run  # noqa: E402

TAG = datetime.datetime.now().strftime("%H%M%S")
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site
PARTY_NAME = "TEST P15 TDS Supplier"
PLAIN_KEYS = {"row_id", "entity_id", "entity_type", "type", "date", "ref_no", "site_id", "description", "debit", "credit",
              "reversal_of", "remarks", "recorded_at", "balance", "site_name", "checked_status"}   # + checked_status: red Unchecked mark (Pocket 2)


@pytest.fixture(scope="module")
def st():
    from tests.inprocess_loop import LOOP

    async def heads():
        cid = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
        owner = await raw_db.users.find_one({"company_id": cid, "phone": "9111107301"}, {"_id": 0})
        party = await raw_db.parties.find_one({"company_id": cid, "name": PARTY_NAME}, {"_id": 0, "id": 1})
        return {"cid": cid, "party": party["id"], "h": {"Authorization": "Bearer " + create_access_token({"user_id": owner["id"], "company_id": cid, "pv": owner.get("pin_version", 0)})}}
    data = LOOP.run_until_complete(heads())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=180)
    data["call"] = lambda method, path, **kw: LOOP.run_until_complete(client.request(method, "/api" + path, headers=data["h"], **kw))
    data["bank"] = data["call"]("GET", "/bank-accounts", params={"limit": 200}).json()["accounts"][0]["id"]

    def save(amount, **extra):
        r = data["call"]("POST", "/payments", json={"payment_date": TODAY, "payment_type": "supplier", "site_id": SITE, "party_id": data["party"], "party_type": "supplier",
                                                   "bank_account_id": data["bank"], "amount": amount, "reference_no": f"P17-NEFT-{TAG}", "remarks": f"TEST P17 {TAG}", **extra})
        assert r.status_code == 200, r.text
        return r.json()["payment"]
    data["plain"] = save(300)
    data["with"] = save(100000, payment_kind="payment_tds", tds_amount=1000, tds_challan_no=f"P17-CH {TAG}")
    data["only"] = save(1000, payment_kind="tds_only", tds_amount=1000, tds_challan_no=f"P17-CH {TAG}")
    r = data["call"]("POST", f"/payments/{data['with']['id']}/reverse", json={"reversal_date": TODAY, "reason": f"TEST P17 cancel {TAG}"})
    assert r.status_code == 200, r.text
    data["rev"] = r.json()["reversal"]
    yield data
    cancel_run(LOOP, data["call"], data["cid"], data["party"], TAG, TODAY)
    LOOP.run_until_complete(client.aclose())


def ledger_rows(st, payment_id):
    entries = st["call"]("GET", f"/ledgers/{st['party']}", params={"from_date": TODAY, "page_size": 10000}).json()["entries"]
    return [e for e in entries if e["entity_id"] == payment_id]


def test_ledger_plain_payment_line_is_as_before(st):
    [row] = ledger_rows(st, st["plain"]["id"])
    assert set(row) == PLAIN_KEYS, set(row) ^ PLAIN_KEYS
    assert (row["type"], row["credit"], row["description"]) == ("payment", 300, "Party bank payment")   # a bank payment: words only (2026-11-28)


def test_ledger_payment_plus_tds_is_two_lines_one_entry_number(st):
    rows = ledger_rows(st, st["with"]["id"])
    assert [(r["type"], r["credit"], r["ref_no"]) for r in rows] == [("payment", 99000, st["with"]["payment_no"]), ("payment_tds", 1000, st["with"]["payment_no"])]
    assert rows[1]["description"] == f"Individual TDS deposited with Govt · challan P17-CH {TAG}"
    assert {r["payment_kind"] for r in rows} == {"payment_tds"} and {r["tds_challan_no"] for r in rows} == {f"P17-CH {TAG}"}
    assert money(rows[0]["balance"] - rows[1]["balance"]) == 1000   # running balance moves by each part


def test_ledger_only_tds_is_one_line_and_cancel_turns_both(st):
    [row] = ledger_rows(st, st["only"]["id"])
    assert (row["type"], row["credit"], row["payment_kind"]) == ("payment_tds", 1000, "tds_only")
    rev = ledger_rows(st, st["rev"]["id"])
    assert [(r["type"], r["debit"]) for r in rev] == [("payment_reversal", 99000), ("payment_tds_reversal", 1000)]
    assert rev[1]["description"] == f"Individual TDS cancelled · challan P17-CH {TAG}"


def test_bank_book_shows_what_left_the_bank(st):
    book = st["call"]("GET", "/reports/bank-book", params={"from_date": TODAY, "to_date": TODAY}).json()["sections"]
    lines = lambda pid: [(e["source"], e["debit"], e["credit"], e["reference"]) for e in book["entries"] if e["event_id"] == pid]  # noqa: E731
    no = lambda key: st[key]["payment_no"]  # noqa: E731   the party line keeps the entry number as its reference, as before
    assert lines(st["plain"]["id"]) == [("Payment", 300, 0, no("plain"))]
    assert lines(st["with"]["id"]) == [("Payment", 99000, 0, no("with")), ("Individual TDS deposited", 1000, 0, f"P17-CH {TAG}")]
    assert lines(st["only"]["id"]) == [("Individual TDS deposited", 1000, 0, f"P17-CH {TAG}")]
    assert lines(st["rev"]["id"]) == [("Payment", 0, 99000, no("rev")), ("Individual TDS cancelled", 0, 1000, f"P17-CH {TAG}")]   # same word as the ledger's "Individual TDS cancelled" line
    for bank in book["by_bank"]:   # the lines still add up to the bank's own totals
        mine = [e for e in book["entries"] if e["bank_id"] == bank["bank_id"]]
        assert money(sum(e["debit"] for e in mine)) == bank["debit"] and money(sum(e["credit"] for e in mine)) == bank["credit"]
        assert money(bank["opening"] + bank["opening_introduced"] + bank["credit"] - bank["debit"]) == bank["closing"]
        assert not mine or mine[-1]["balance"] == bank["closing"]   # a bank with no line today shows only its opening = closing


def test_payment_page_and_list_carry_the_parts(st):
    got = st["call"]("GET", f"/payments/{st['with']['id']}").json()["payment"]
    assert (got["payment_kind"], got["amount"], got["party_amount"], got["tds_amount"], got["tds_challan_no"]) == ("payment_tds", 100000, 99000, 1000, f"P17-CH {TAG}")
    listed = {p["id"]: p for p in st["call"]("GET", "/payments", params={"party_id": st["party"], "from_date": TODAY, "limit": 200}).json()["payments"]}
    assert listed[st["only"]["id"]]["payment_kind"] == "tds_only" and "payment_kind" not in listed[st["plain"]["id"]]


def test_staff_ledger_lines_other_payment_and_salary_slip_share():
    plain = {"id": "p1", "amount": 500, "payment_date": TODAY, "payment_no": "PAY1", "site_id": "A", "payment_type": "supplier"}
    other = {**plain, "id": "p2", "payment_no": "PAY2", "amount": 1000, "payment_kind": "payment_tds", "tds_amount": 100, "party_amount": 900, "tds_challan_no": "C9"}
    slip = {"id": "s1", "site_costs": [{"site_id": "A", "allocation_pct": 60}, {"site_id": "B", "allocation_pct": 40}]}
    salary = {**other, "id": "p3", "payment_no": "PAY3", "payment_type": "staff_salary", "source_salary_slip_id": "s1", "amount": 1001, "tds_amount": 101, "party_amount": 900}
    rows = payment_rows([plain, other, salary], {}, {"s1": slip}, {}, [], [])
    by = [(r["entity_id"], r["type"], r.get("site_id"), r["credit"]) for r in rows]
    assert ("p1", "payment", "A", 500) in by and not {"payment_kind"} & set(next(r for r in rows if r["entity_id"] == "p1"))
    assert [b for b in by if b[0] == "p2"] == [("p2", "payment", "A", 900), ("p2", "payment_tds", "A", 100)]
    mine = [b for b in by if b[0] == "p3"]
    assert {b[1] for b in mine} == {"salary_payment", "salary_tds"}
    assert money(sum(b[3] for b in mine)) == 1001 and money(sum(b[3] for b in mine if b[1] == "salary_tds")) == 101
    assert len({r["row_id"] for r in rows}) == len(rows)
