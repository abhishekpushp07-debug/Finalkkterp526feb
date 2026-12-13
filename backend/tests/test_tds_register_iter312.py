"""Pocket 22 (2026-11-28): TDS Register. Every figure is checked against the raw entries; a new TEST individual with a PAN gets an
Only Individual TDS and shows up with it. In-process, ST7301 only (nothing deleted; the TEST payment is cancelled at the end)."""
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
from supplier_settlement import external_bill_query, money  # noqa: E402
from rejected_rule import counting  # noqa: E402

TAG = datetime.datetime.now().strftime("%H%M%S")
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site
Q = {"fy": "2026-27", "quarter": "Q3"}
START, END = "2026-10-01", "2026-12-31"
PAN = "ABCPT" + TAG[:4] + "Q"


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
    data["loop"] = LOOP
    bank = call("GET", "/bank-accounts", params={"limit": 200}).json()["accounts"][0]["id"]
    r = call("POST", "/parties", json={"name": f"TEST P22 Register {TAG}", "party_type": "labour_contractor", "pan": PAN, "opening_balance": 0, "opening_balance_type": "cr"})
    assert r.status_code == 200, r.text
    data["party"] = r.json()["party"]["id"]
    r = call("POST", "/payments", json={"payment_date": TODAY, "payment_type": "supplier", "site_id": SITE, "party_id": data["party"], "party_type": "labour_contractor",
                                        "bank_account_id": bank, "amount": 777, "payment_kind": "tds_only", "tds_amount": 777, "tds_challan_no": f"P22-CH {TAG}",
                                        "reference_no": f"P22-{TAG}", "remarks": f"TEST P22 {TAG}"})
    assert r.status_code == 200, r.text
    data["pay"] = r.json()["payment"]
    data["reg"] = call("GET", "/reports/tds-register", params=Q).json()
    yield data
    from tests.tds_test_cleanup import cancel_run
    cancel_run(LOOP, call, data["cid"], data["party"], TAG, TODAY)
    LOOP.run_until_complete(client.aclose())


def raw(st):
    async def read():
        cid, tds = st["cid"], {"$in": ["payment_tds", "tds_only"]}
        bills = await raw_db.bills.find({"company_id": cid, "is_deleted": {"$ne": True}, "withholding_amount": {"$gt": 0}, "bill_date": {"$lte": END}, **external_bill_query()},
                                        {"_id": 0, "id": 1, "bill_date": 1, "withholding_amount": 1}).to_list(None)
        # a final Rejected entry counts nowhere (Checking golden rule, Phase 2, 2026-12-04)
        remits = await raw_db.bill_withholding_remittances.find(counting({"company_id": cid, "is_deleted": {"$ne": True}, "remittance_date": {"$lte": END},
                                                                          "bill_id": {"$in": [b["id"] for b in bills]}}), {"_id": 0}).to_list(None)
        pays = await raw_db.payments.find(counting({"company_id": cid, "is_deleted": {"$ne": True}, "payment_kind": tds, "payment_date": {"$gte": START, "$lte": END}}),
                                          {"_id": 0, "tds_amount": 1}).to_list(None)
        return bills, remits, pays
    return st["loop"].run_until_complete(read())


def test_tiles_add_up_from_the_raw_entries(st):
    bills, remits, pays = raw(st)
    t = st["reg"]["tiles"]
    in_q = [b for b in bills if b["bill_date"] >= START]
    pay_tds = money(sum(p["tds_amount"] for p in pays))
    # 2026-12-10: the register also carries Salary TDS (its own three tiles; to deposit = before + cut - deposited)
    salary_before = money(t["salary_to_deposit"] - t["salary_tds"] + t["salary_deposited"])
    assert t["bill_tds"] == money(sum(b["withholding_amount"] for b in in_q)) and t["payment_tds"] == pay_tds
    assert t["tds"] == money(t["bill_tds"] + pay_tds + t["salary_tds"])
    assert t["deposited"] == money(sum(r["amount"] for r in remits if r["remittance_date"] >= START) + pay_tds + t["salary_deposited"])
    assert t["to_deposit"] == money(sum(b["withholding_amount"] for b in bills) - sum(r["amount"] for r in remits) + t["salary_to_deposit"])
    assert t["opening"] == money(sum(b["withholding_amount"] for b in bills if b["bill_date"] < START) - sum(r["amount"] for r in remits if r["remittance_date"] < START)
                                 + salary_before)
    reg = st["reg"]
    assert money(sum(r["tds"] for r in reg["individuals"])) == t["tds"] and money(sum(r["tds"] for r in reg["from_bills"])) == t["bill_tds"]
    assert money(sum(r["tds"] for r in reg["from_salary"])) == t["salary_tds"]
    assert money(sum(r["tds"] for r in reg["from_payments"])) == t["payment_tds"] and money(sum(r["amount"] for r in reg["deposits"])) == money(t["deposited"] - pay_tds - t["salary_deposited"])


def test_each_bill_shows_its_challans_and_what_is_left(st):
    for r in st["reg"]["from_bills"]:
        assert money(sum(c["amount"] for c in r["challans"])) == r["deposited"] and r["due"] == money(r["tds"] - r["deposited"])
        assert r["status"] == ("Deposited" if r["due"] == 0 else "Not deposited" if r["deposited"] == 0 else "Part deposited") and r["link"] == f"/bills/{r['id']}"
        assert START <= r["date"] <= END


def test_new_individual_with_pan_shows_with_its_only_individual_tds(st):
    me = [r for r in st["reg"]["individuals"] if r["party_id"] == st["party"]]
    assert len(me) == 1 and (me[0]["pan"], me[0]["pan_status"], me[0]["tds"], me[0]["deposited"], me[0]["to_deposit"], me[0]["entries"]) == (PAN, "valid", 777, 777, 0, 1)
    row = next(r for r in st["reg"]["from_payments"] if r["id"] == st["pay"]["id"])
    assert (row["kind"], row["party_part"], row["tds"], row["total"], row["challan"], row["cancel"]) == ("Only Individual TDS", 0, 777, 777, f"P22-CH {TAG}", "")
    assert all(r["pan_status"] in ("valid", "invalid", "missing", "not needed") for r in st["reg"]["individuals"])


def test_govt_tds_tab_is_the_audit_govt_tds(st):
    audit = st["call"]("GET", "/audit-book", params={"date_from": START, "date_to": END}).json()["summary"]
    assert st["reg"]["tiles"]["govt_tds"] == audit["govt_tds"] and all(r["tds"] for r in st["reg"]["govt"])


def test_quarters_whole_year_site_filter_and_wrong_input(st):
    call = st["call"]
    q4 = call("GET", "/reports/tds-register", params={"fy": "2026-27", "quarter": "Q4"}).json()["period"]
    fy = call("GET", "/reports/tds-register", params={"fy": "2026-27", "quarter": "FY"}).json()
    assert (q4["from"], q4["to"]) == ("2027-01-01", "2027-03-31") and (fy["period"]["from"], fy["period"]["to"]) == ("2026-04-01", "2027-03-31")
    assert fy["tiles"]["tds"] >= st["reg"]["tiles"]["tds"]
    site = call("GET", "/reports/tds-register", params={**Q, "site_ids": SITE}).json()
    assert all(r["site"] == "S1 Site" for r in site["from_payments"] + site["from_bills"]) and site["tiles"]["payment_tds"] <= st["reg"]["tiles"]["payment_tds"]
    for bad, words in (({"fy": "2026", "quarter": "Q1"}, "fy must"), ({"fy": "2026-28", "quarter": "Q1"}, "fy must"), ({"fy": "2026-27", "quarter": "Q5"}, "quarter must")):
        r = call("GET", "/reports/tds-register", params=bad)
        assert r.status_code == 400 and words in r.text


def test_same_right_as_the_tax_report():
    from access_control.rules import route_policy
    routes = {f"{m} {r.path}": (r, m) for r in server.app.routes for m in getattr(r, "methods", []) or []}
    mine, tax = route_policy(*routes["GET /api/reports/tds-register"]), route_policy(*routes["GET /api/reports/financial/tax-summary"])
    assert mine["permission"] == tax["permission"] == "reports.financial.view" and not mine.get("review_required")
