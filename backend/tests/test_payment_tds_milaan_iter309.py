"""Pocket 19 (2026-11-28): milaan. TDS of a payment counts as that individual's payment everywhere: ledger, Dues & Advance Book,
Total Party Dues card, Outstanding Payables, Current Status, Total Expense; bill / salary slip settle by the total.
Bechin (supplier): Payment 1,00,000 + Payment + TDS (99,000 + 1,000) + Only TDS 1,000 -> "Payment hua" 2,01,000.
In-process; ST7301 TEST entries only (nothing deleted; Bechin's entries are kept as an example to look at)."""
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
from supplier_settlement import money  # noqa: E402

TAG = datetime.datetime.now().strftime("%H%M%S")
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
FY = "2026-04-01"
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site
SPLIT = ("cash", "tds")   # Current Status shows the TDS part in its own "TDS you entered" column; the total is what must agree


def find_subtotal(body, party):
    for s in body.get("suppliers") or []:
        if s.get("supplier_id") == party:
            return s["subtotal"]
    for t in body.get("party_types") or []:
        for i in t.get("individuals") or []:
            if i.get("party_id") == party:
                return i["subtotal"]
    return {}


def snap(call, party):
    kpis = {k["label"]: k["value"] for k in call("GET", "/simple-reports/company/detailed-analysis", params={"date_from": FY, "date_to": TODAY}).json()["kpis"]
            if k.get("type") == "currency" and isinstance(k.get("value"), (int, float))}
    ledger = call("GET", f"/ledgers/{party}", params={"page_size": 10000}).json()["summary"]
    book = call("GET", "/dues-advance-book", params={"party_ids": party}).json()["summary"]
    status = find_subtotal(call("GET", "/simple-reports/company/supplier-aggregate", params={"date_from": FY, "date_to": TODAY}).json(), party) or \
        find_subtotal(call("GET", "/simple-reports/company/party-individual-aggregate", params={"date_from": FY, "date_to": TODAY}).json(), party)
    owed = call("GET", "/reports/financial/outstanding-payables", params={"from_date": FY, "to_date": TODAY}).json()["sections"]["payables"]
    party_side = {"ledger_closing": ledger["closing_balance"], "book_billed": book["billed"], "book_paid": book["paid"], "book_dues": book["dues"],
                  "book_advance": book["advance"], "status_paid": status.get("pay_total", 0), "status_bill": status.get("bill_total", 0),
                  "status_balance": status.get("balance", 0), "outstanding": money(sum(r["amount"] or 0 for r in owed if r.get("party_id") == party)),
                  **{f"status_{k}": (status.get("pay_parts") or {}).get(k, 0) for k in SPLIT}}
    return {**{f"kpi {k}": v for k, v in kpis.items()}, **party_side}


def delta(a, b):
    return {k: money(b.get(k, 0) - a.get(k, 0)) for k in set(a) | set(b)}


@pytest.fixture(scope="module")
def st():
    from tests.inprocess_loop import LOOP

    async def heads():
        cid = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
        owner = await raw_db.users.find_one({"company_id": cid, "phone": "9111107301"}, {"_id": 0})
        return {"cid": cid, "h": {"Authorization": "Bearer " + create_access_token({"user_id": owner["id"], "company_id": cid, "pv": owner.get("pin_version", 0)})}}
    data = LOOP.run_until_complete(heads())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=180)
    call = data["call"] = lambda method, path, **kw: LOOP.run_until_complete(client.request(method, "/api" + path, headers=data["h"], **kw))
    bank = call("GET", "/bank-accounts", params={"limit": 200}).json()["accounts"][0]["id"]

    def ok(r):
        assert r.status_code == 200, r.text[:400]
        return r.json()

    def pay(party, ptype, amount, payment_type="supplier", **extra):
        return ok(call("POST", "/payments", json={"payment_date": TODAY, "payment_type": payment_type, "site_id": SITE, "party_id": party, "party_type": ptype,
                                                  "bank_account_id": bank, "amount": amount, "reference_no": f"P19-NEFT-{TAG}", "remarks": f"TEST P19 {TAG}", **extra}))["payment"]

    # A. Bechin, supplier, with a bill of 3,00,000 (so the supplier dues stay above zero)
    cats = call("GET", "/masters/item-categories").json()
    cat = next(c for c in (cats.get("categories") or cats.get("data") or []) if c["name"] == "TEST P10 Material")
    items = call("GET", "/items", params={"search": "TEST P10 Cement", "limit": 20}).json()
    item = next(i for i in (items if isinstance(items, list) else items.get("items") or items.get("data") or []) if i["name"] == "TEST P10 Cement")
    bechin = ok(call("POST", "/parties", json={"name": f"TEST P19 Bechin {TAG}", "party_type": "supplier", "item_category_ids": [cat["id"]],
                                               "opening_balance": 0, "opening_balance_type": "cr"}))["party"]["id"]
    challan = ok(call("POST", "/challans", json={"challan_date": TODAY, "site_id": SITE, "party_id": bechin, "party_type": "supplier", "company_challan_no": f"P19-{TAG}",
                                                 "vehicle_no": "UP32 TS 1919", "remarks": f"TEST P19 bill {TAG}", "grand_total": 300000,
                                                 "line_items": [{"item_id": item["id"], "item_name": item["name"], "unit": "bag", "quantity": 1000, "rate": 300, "amount": 300000}]}))["challan"]
    ok(call("POST", f"/challans/{challan['id']}/approve"))
    data["bill"] = ok(call("POST", "/bills/invoice-group/create", json={"party_id": bechin, "challan_ids": [challan["id"]], "bill_date": TODAY,
                                                                        "supplier_invoice_no": f"P19INV-{TAG}", "remarks": f"TEST P19 bill {TAG}"}))["bills"][0]
    s0 = snap(call, bechin)
    data["b_plain"] = pay(bechin, "supplier", 100000)
    s1 = snap(call, bechin)
    data["b_with"] = pay(bechin, "supplier", 100000, payment_kind="payment_tds", tds_amount=1000, tds_challan_no=f"P19-CH {TAG}")
    data["b_only"] = pay(bechin, "supplier", 1000, payment_kind="tds_only", tds_amount=1000, tds_challan_no=f"P19-CH {TAG}")
    s2 = snap(call, bechin)
    data["bechin"] = {"party": bechin, "plain": delta(s0, s1), "tds": delta(s1, s2), "all": delta(s0, s2)}

    # B. staff with a salary slip of 50,000: Payment 10,000, then Payment + TDS 20,000 (19,800 + 200), both against the slip
    staff = ok(call("POST", "/salary-v2/staff", json={"name": f"TEST P19 Staff {TAG}", "designation": "Supervisor", "salary_type": "monthly", "base_salary": 50000,
                                                      "joining_date": "2026-01-01", "site_allocations": [{"site_id": SITE, "allocation_pct": 100, "effective_from": "2026-01-01"}]}))["staff"]
    slip = ok(call("POST", "/salary-v2/payroll/run", json={"month": "2026-10", "staff_ids": [staff["id"]]}))["slips"][0]
    person = staff["masters_party_id"]
    salary = {"payment_type": "staff_salary", "source_salary_slip_id": slip["id"]}
    s3 = snap(call, person)
    data["s_plain"] = pay(person, "staff", 10000, **salary)
    s4 = snap(call, person)
    data["s_with"] = pay(person, "staff", 20000, payment_kind="payment_tds", tds_amount=200, tds_challan_no=f"P19-CH {TAG}", **salary)
    s5 = snap(call, person)
    data["staff"] = {"party": person, "slip": slip, "plain": delta(s3, s4), "tds": delta(s4, s5)}

    # C. a labour contractor without bills: Payment 10,000, then Payment + TDS 20,000 (19,800 + 200)
    labour = ok(call("POST", "/parties", json={"name": f"TEST P19 Labour {TAG}", "party_type": "labour_contractor", "opening_balance": 0, "opening_balance_type": "cr"}))["party"]["id"]
    s6 = snap(call, labour)
    data["l_plain"] = pay(labour, "labour_contractor", 10000)
    s7 = snap(call, labour)
    data["l_with"] = pay(labour, "labour_contractor", 20000, payment_kind="payment_tds", tds_amount=200, tds_challan_no=f"P19-CH {TAG}")
    s8 = snap(call, labour)
    data["labour"] = {"party": labour, "plain": delta(s6, s7), "tds": delta(s7, s8)}
    yield data
    LOOP.run_until_complete(client.aclose())


def test_bechin_payment_hua_is_2_01_000_and_card_book_ledger_agree(st):
    d = st["bechin"]["all"]
    assert (d["book_paid"], d["book_dues"], d["status_paid"]) == (201000, -201000, 201000), d
    assert (d["status_cash"], d["status_tds"]) == (199000, 2000), d   # 1,00,000 + 99,000 paid to Bechin; 1,000 + 1,000 to Govt
    assert d["kpi Total Dues (All Party Types)"] == -201000, d      # the Total Party Dues card
    assert abs(d["ledger_closing"]) == 201000 and d["status_balance"] == 201000, d
    assert d["kpi Total Expense (Bills + Payments + Other Cost)"] == 0, d   # a bill party: the bill is the cost, no payment adds to it


@pytest.mark.parametrize("who, times", [("bechin", 1.01), ("staff", 2), ("labour", 2)])
def test_tds_entry_moves_every_number_like_the_same_rupees_paid_plainly(st, who, times):
    plain, tds = st[who]["plain"], st[who]["tds"]
    wrong = {k: (plain[k], tds[k]) for k in plain if k not in {f"status_{s}" for s in SPLIT} and money(tds[k] - plain[k] * times) != 0}
    assert not wrong, wrong
    assert money(tds["status_cash"] + tds["status_tds"]) == money((plain["status_cash"] + plain["status_tds"]) * times)


def test_salary_slip_and_bill_settle_by_the_total(st):
    slip = st["call"]("GET", f"/salary-v2/slips/{st['staff']['slip']['id']}").json()["slip"]
    assert money(st["staff"]["slip"]["balance"] - slip["balance"]) == 30000 and money(slip["paid_amount"] - st["staff"]["slip"].get("paid_amount", 0)) == 30000
    rows = [e for e in st["call"]("GET", f"/ledgers/{st['staff']['party']}", params={"page_size": 10000}).json()["entries"] if e.get("entity_id") == st["s_with"]["id"]]
    assert sorted((r["type"], r["credit"]) for r in rows) == [("salary_payment", 19800), ("salary_tds", 200)], rows
    got = st["call"]("GET", f"/payments/{st['s_with']['id']}").json()["payment"]
    assert (got["payment_kind"], got["amount"], got["tds_amount"], got["party_amount"]) == ("payment_tds", 20000, 200, 19800)
