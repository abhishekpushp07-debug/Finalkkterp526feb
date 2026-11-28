"""Pocket 15 (2026-11-28): saving the three payment kinds — Payment (as before), Payment + TDS, Only TDS.
In-process, throwaway company ST7301 only, every entry named TEST P15; nothing is deleted.
One real 30-second checking wait (Step Checker)."""
import datetime
import os
import sys
import time

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402
from payment_tds import FIELDS  # noqa: E402
from tests.tds_test_cleanup import cancel_run  # noqa: E402

TAG = datetime.datetime.now().strftime("%H%M%S")
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site
OWNER, CHECKER = "9111107301", "9111107303"
PARTY_NAME = "TEST P15 TDS Supplier"


@pytest.fixture(scope="module")
def st():
    from tests.inprocess_loop import LOOP

    async def heads():
        cid = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
        token = lambda u: {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}  # noqa: E731
        owner = await raw_db.users.find_one({"company_id": cid, "phone": OWNER}, {"_id": 0})
        checker = await raw_db.users.find_one({"company_id": cid, "phone": CHECKER}, {"_id": 0})
        return {"cid": cid, "h": token(owner), "checker": token(checker)}
    data = LOOP.run_until_complete(heads())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=180)
    data["call"] = lambda method, path, headers=None, **kw: LOOP.run_until_complete(client.request(method, "/api" + path, headers=headers or data["h"], **kw))
    data["run"] = LOOP.run_until_complete
    data["bank"] = data["call"]("GET", "/bank-accounts", params={"limit": 200}).json()["accounts"][0]["id"]
    found = [p for p in data["call"]("GET", "/parties", params={"search": PARTY_NAME, "limit": 20}).json()["data"] if p["name"] == PARTY_NAME]
    if found:
        data["party"] = found[0]["id"]
    else:
        cats = data["call"]("GET", "/masters/item-categories").json()
        cat = next(c for c in (cats.get("categories") or cats.get("data") or []) if c["name"] == "TEST P10 Material")
        r = data["call"]("POST", "/parties", json={"name": PARTY_NAME, "party_type": "supplier", "item_category_ids": [cat["id"]], "opening_balance": 0, "opening_balance_type": "cr"})
        assert r.status_code == 200, r.text
        data["party"] = r.json()["party"]["id"]
    yield data
    cancel_run(LOOP, data["call"], data["cid"], data["party"], TAG, TODAY)
    LOOP.run_until_complete(client.aclose())


def body(st, amount, **extra):
    return {"payment_date": TODAY, "payment_type": "supplier", "site_id": SITE, "party_id": st["party"], "party_type": "supplier",
            "bank_account_id": st["bank"], "amount": amount, "reference_no": f"P15-NEFT-{TAG}", "remarks": f"TEST P15 {TAG}", **extra}


def save(st, **kw):
    r = st["call"]("POST", "/payments", json=body(st, **kw))
    assert r.status_code == 200, r.text
    return r.json()["payment"]


def stored(st, payment_id):
    return st["run"](raw_db.payments.find_one({"id": payment_id}, {"_id": 0}))


def count(st):
    return st["run"](raw_db.payments.count_documents({"company_id": st["cid"]}))


def test_plain_payment_saves_exactly_as_before(st):
    old = stored(st, save(st, amount=111)["id"])
    sent = stored(st, save(st, amount=112, payment_kind="payment")["id"])
    assert set(old) == set(sent), set(old) ^ set(sent)
    assert not set(FIELDS) & set(old)
    assert (old["amount"], sent["amount"]) == (111, 112)


def test_payment_plus_tds_keeps_the_whole_credit_as_amount(st):
    p = save(st, amount=100000, payment_kind="payment_tds", tds_amount=1000, tds_challan_no=f"  P15-CH  {TAG} ")
    doc = stored(st, p["id"])
    assert (doc["amount"], doc["tds_amount"], doc["party_amount"], doc["payment_kind"], doc["tds_challan_no"]) == (100000, 1000, 99000, "payment_tds", f"P15-CH {TAG}")
    shown = st["call"]("GET", f"/payments/{p['id']}").json()["payment"]
    assert (shown["amount"], shown["tds_amount"], shown["party_amount"]) == (100000, 1000, 99000)


def test_only_tds_is_a_payment_of_the_tds(st):
    doc = stored(st, save(st, amount=1000, payment_kind="tds_only", tds_amount=1000, tds_challan_no=f"P15-CH {TAG}")["id"])
    assert (doc["amount"], doc["tds_amount"], doc["party_amount"], doc["payment_kind"]) == (1000, 1000, 0, "tds_only")


REFUSALS = [
    ("unknown kind", dict(amount=100, payment_kind="cheque"), 400, "Choose Payment"),
    ("TDS zero", dict(amount=100, payment_kind="payment_tds", tds_amount=0, tds_challan_no="C1"), 400, "TDS to Govt must be greater than 0"),
    ("no challan", dict(amount=100, payment_kind="payment_tds", tds_amount=10), 400, "challan no. is required"),
    ("blank challan", dict(amount=100, payment_kind="tds_only", tds_amount=100, tds_challan_no="   "), 400, "challan no. is required"),
    ("party part zero", dict(amount=100, payment_kind="payment_tds", tds_amount=100, tds_challan_no="C1"), 400, "Paid to party must be greater than 0"),
    ("TDS above total", dict(amount=100, payment_kind="payment_tds", tds_amount=150, tds_challan_no="C1"), 400, "Paid to party must be greater than 0"),
    ("Only TDS amount differs", dict(amount=120, payment_kind="tds_only", tds_amount=100, tds_challan_no="C1"), 400, "must be the Individual TDS"),
    ("Only TDS on a bill", dict(amount=100, payment_kind="tds_only", tds_amount=100, tds_challan_no="C1", bill_references=["x"]), 409, "cannot be linked"),
    ("TDS on the Payment kind", dict(amount=100, payment_kind="payment", tds_amount=10), 400, "only with Payment + Individual TDS"),
    ("TDS without a kind", dict(amount=100, tds_amount=10), 400, "only with Payment + Individual TDS"),
    ("loan repayment with TDS", dict(amount=100, payment_type="loan_repayment", payment_kind="payment_tds", tds_amount=10, tds_challan_no="C1"), 409, "only be the Payment kind"),
    ("staff advance with TDS", dict(amount=100, payment_type="staff_advance", party_type="staff", payment_kind="tds_only", tds_amount=100, tds_challan_no="C1"), 409, "only be the Payment kind"),
    ("cash TDS", dict(amount=100, is_cash=True, bank_account_id=None, payment_kind="tds_only", tds_amount=100, tds_challan_no="C1"), 409, "Cash"),
    ("no bank", dict(amount=100, bank_account_id=None, payment_kind="tds_only", tds_amount=100, tds_challan_no="C1"), 400, "Bank account is required"),
    ("amount zero", dict(amount=0, payment_kind="tds_only", tds_amount=0, tds_challan_no="C1"), 422, "greater than 0"),
    ("TDS below zero", dict(amount=100, payment_kind="payment_tds", tds_amount=-5, tds_challan_no="C1"), 422, "greater than or equal to 0"),
]


@pytest.mark.parametrize("case,extra,code,words", REFUSALS, ids=[r[0] for r in REFUSALS])
def test_every_wrong_save_says_why_and_writes_nothing(st, case, extra, code, words):
    before = count(st)
    r = st["call"]("POST", "/payments", json=body(st, **extra))
    said = r.json().get("detail")
    said = said if isinstance(said, str) else "; ".join(d.get("msg", "") for d in said or [])
    assert r.status_code == code and words.lower() in said.lower(), (case, r.status_code, said)
    assert count(st) == before, case


def edit(st, payment_id, **kw):
    return st["call"]("PUT", f"/payments/{payment_id}", json=body(st, **kw))


def test_edit_can_change_the_kind_and_an_edit_without_kind_keeps_it(st):
    p = save(st, amount=1000, payment_kind="payment_tds", tds_amount=10, tds_challan_no=f"P15-E {TAG}")
    assert edit(st, p["id"], amount=1000, payment_kind="payment").status_code == 200
    plain = stored(st, p["id"])
    assert not set(FIELDS) & set(plain) and plain["amount"] == 1000
    assert edit(st, p["id"], amount=70, payment_kind="tds_only", tds_amount=70, tds_challan_no=f"P15-E2 {TAG}").status_code == 200
    assert edit(st, p["id"], amount=70, remarks=f"TEST P15 {TAG} kind not sent").status_code == 200
    kept = stored(st, p["id"])
    assert (kept["payment_kind"], kept["tds_amount"], kept["party_amount"], kept["tds_challan_no"]) == ("tds_only", 70, 0, f"P15-E2 {TAG}")
    wrong = edit(st, p["id"], amount=80)   # kept kind Only TDS: 80 is not its TDS
    assert wrong.status_code == 400 and stored(st, p["id"])["amount"] == 70
    assert edit(st, p["id"], amount=500, payment_kind="payment_tds", tds_amount=25, tds_challan_no=f"P15-E3 {TAG}").status_code == 200
    doc = stored(st, p["id"])
    assert (doc["amount"], doc["tds_amount"], doc["party_amount"], doc["checked_status"]) == (500, 25, 475, "unchecked")


def test_cancel_turns_both_parts_round(st):
    p = save(st, amount=1000, payment_kind="payment_tds", tds_amount=10, tds_challan_no=f"P15-R {TAG}")
    r = st["call"]("POST", f"/payments/{p['id']}/reverse", json={"reversal_date": TODAY, "reason": f"TEST P15 cancel {TAG}"})
    assert r.status_code == 200, r.text
    rev = stored(st, r.json()["reversal"]["id"])
    assert (rev["amount"], rev["tds_amount"], rev["party_amount"], rev["payment_kind"], rev["tds_challan_no"]) == (-1000, -10, -990, "payment_tds", f"P15-R {TAG}")
    assert stored(st, p["id"])["status"] == "reversed"


def test_checked_once_and_an_edit_sends_it_back(st):
    p = save(st, amount=2000, payment_kind="payment_tds", tds_amount=20, tds_challan_no=f"P15-C {TAG}")
    # ST7301 now has more than 500 payments waiting: the Checking search (2026-11-29) finds the new one past the oldest 500
    waiting = [e for e in st["call"]("GET", "/checking/pending", headers=st["checker"], params={"module": "payments", "search": p["payment_no"]}).json()["entries"] if e["id"] == p["id"]]
    assert len(waiting) == 1 and (waiting[0]["amount"], waiting[0]["tds_amount"], waiting[0]["payment_kind"]) == (2000, 20, "payment_tds")
    opened = st["call"]("POST", f"/checking/payments/{p['id']}/open", headers=st["checker"], json={"page_session_id": f"p15 {TAG}"}).json()
    time.sleep((opened.get("remaining_seconds") or 0) + 1)
    r = st["call"]("POST", f"/checking/payments/{p['id']}/verify", headers=st["checker"],
                   json={"checked_status": "checked", "checkbox_confirmed": True, "comment": "TEST P15 pass", "request_id": f"p15 {TAG}"})
    assert r.status_code == 200, r.text
    assert stored(st, p["id"])["checked_status"] == "checked"
    assert edit(st, p["id"], amount=2000, payment_kind="payment_tds", tds_amount=30, tds_challan_no=f"P15-C {TAG}").status_code == 400   # checked: reason needed
    r = edit(st, p["id"], amount=2000, payment_kind="payment_tds", tds_amount=30, tds_challan_no=f"P15-C {TAG}", correction_reason="TEST P15 TDS was 30")
    assert r.status_code == 200, r.text
    doc = stored(st, p["id"])
    assert (doc["checked_status"], doc["tds_amount"], doc["party_amount"], doc["correction_reason"]) == ("unchecked", 30, 1970, "TEST P15 TDS was 30")


def test_payment_plus_tds_settles_a_bill_by_its_total_and_only_tds_cannot(st):
    cats = st["call"]("GET", "/masters/item-categories").json()
    items = st["call"]("GET", "/items", params={"search": "TEST P10 Cement", "limit": 20}).json()
    item = next(i for i in (items if isinstance(items, list) else items.get("items") or items.get("data") or []) if i["name"] == "TEST P10 Cement")
    assert cats
    ch = st["call"]("POST", "/challans", json={"challan_date": TODAY, "site_id": SITE, "party_id": st["party"], "party_type": "supplier", "company_challan_no": f"P15-{TAG}",
                    "vehicle_no": "UP32 TS 1515", "remarks": f"TEST P15 bill {TAG}", "grand_total": 1000,
                    "line_items": [{"item_id": item["id"], "item_name": item["name"], "unit": "bag", "quantity": 10, "rate": 100, "amount": 1000}]})
    assert ch.status_code == 200, ch.text
    challan = ch.json()["challan"]
    assert st["call"]("POST", f"/challans/{challan['id']}/approve").status_code == 200
    r = st["call"]("POST", "/bills/invoice-group/create", json={"party_id": st["party"], "challan_ids": [challan["id"]], "bill_date": TODAY,
                   "supplier_invoice_no": f"P15INV-{TAG}", "remarks": f"TEST P15 bill {TAG}"})
    assert r.status_code == 200, r.text
    bill = r.json()["bills"][0]
    p = save(st, amount=1000, payment_kind="payment_tds", tds_amount=10, tds_challan_no=f"P15-B {TAG}", bill_references=[bill["id"]])
    assert [(a["bill_id"], a["amount"]) for a in stored(st, p["id"])["allocations"]] == [(bill["id"], 1000)]
    pos = st["call"]("GET", f"/supplier-settlements/bills/{bill['id']}/position").json()["position"]
    assert pos["payable_now"] == 0, pos
    only = save(st, amount=5, payment_kind="tds_only", tds_amount=5, tds_challan_no=f"P15-B {TAG}")
    r = st["call"]("PUT", f"/supplier-settlements/payments/{only['id']}/allocations", json={"allocations": [{"bill_id": bill["id"], "amount": 5}], "reason": "TEST P15 try"})
    assert r.status_code == 409 and "cannot be linked" in r.text
    print(f"left for the checker: challans:{challan['id']} bills:{bill['id']}")
