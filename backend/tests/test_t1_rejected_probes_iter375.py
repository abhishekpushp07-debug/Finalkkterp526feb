"""T1 iter375: independent probes for Checking golden rule Phase 2 (stock / govt / other income / owner banner / TDS deposit) in ST7301.
Writes only TEST data (one TEST challan; one TEST Individual TDS deposit on BILL00137 made via UI)."""
import asyncio
import os
import time
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

from auth_session_helper import BASE_URL, login_session

API = f"{BASE_URL}/api"
load_dotenv("/app/backend/.env")
SITE, PARTY = "4784f552-7518-428b-9b16-f7ef423f3cf7", "101cb9b7-5fcb-400c-b10c-8235692b0de5"
ITEM = {"item_id": "7d4d4673-4456-48fe-b346-6f8f71e133a4", "item_name": "S1 Cement 53 230741", "unit": "bag230741"}
BILL137 = "4e17b173-3723-4010-9ff8-40a34c2f7e84"
TODAY = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()


def _db(call):
    async def run():
        return await call(AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]])
    return asyncio.run(run())


@pytest.fixture(scope="module")
def s():
    return {k: login_session("ST7301", p) for k, p in (("owner", "9111107301"), ("a", "9111107303"), ("b", "9111107304"))}


# Owner red banner API
def test_owner_alert_summary_second_opinion(s):
    r = s["owner"].get(f"{API}/owner-alerts/summary")
    assert r.status_code == 200, r.text
    so = r.json().get("second_opinion")
    print("second_opinion", so)
    assert so and so["count"] >= 1 and so.get("oldest")
    assert s["a"].get(f"{API}/owner-alerts/summary").status_code == 403


# TDS deposit in Checking + edit over remaining -> 409 + bill stays Checked
def test_tds_deposit_checking_and_edit_guard(s):
    pos = s["owner"].get(f"{API}/supplier-settlements/bills/{BILL137}/position")
    assert pos.status_code == 200, pos.text
    rems = pos.json().get("remittances") or []
    mine = [x for x in rems if x.get("reference") == "TEST T1 TDS FUT 375"]
    assert mine, rems
    rem = mine[0]
    assert rem["remittance_date"] > TODAY   # future date kept
    pend = s["a"].get(f"{API}/checking/pending", params={"module": "bill_withholding_remittances"})
    assert pend.status_code == 200, pend.text
    body = pend.json()
    rows = body.get("entries") or body.get("items") or []
    hit = [e for e in rows if e.get("id") == rem["id"]]
    assert hit, f"deposit not in Checking: {str(body)[:400]}"
    print("checking row", {k: hit[0].get(k) for k in ("_module", "_label", "label", "amount", "checked_status")})
    url = f"{API}/supplier-settlements/bills/{BILL137}/withholding-remittances/{rem['id']}"
    edit = {"effective_date": rem["remittance_date"], "amount": 500, "bank_account_id": rem["bank_account_id"], "reference": rem["reference"], "reason": "TEST T1 over amount probe"}
    ahead = s["owner"].put(url, json=edit)   # plan 12 Dec Phase 2: a TDS deposit is never dated after today
    assert ahead.status_code == 400 and "aaj ke baad" in ahead.text, ahead.text
    over = s["owner"].put(url, json={**edit, "effective_date": TODAY})
    assert over.status_code == 409, over.text
    bill = s["owner"].get(f"{API}/bills/{BILL137}").json()
    bill = bill.get("bill", bill)
    assert bill["checked_status"] == "checked"


# Stock: a bill/challan receipt row cannot be final rejected on its own (module stock_transactions)
def test_source_receipt_row_final_reject_409(s):
    owner, a, b = s["owner"], s["a"], s["b"]
    r = owner.post(f"{API}/challans", json={"challan_date": TODAY, "site_id": SITE, "party_id": PARTY, "party_type": "supplier",
                                             "company_challan_no": f"TEST T1 SRC ROW {uuid.uuid4().hex[:6]}",
                                             "line_items": [{**ITEM, "quantity": 1, "rate": 1, "amount": 1}], "grand_total": 1})
    assert r.status_code == 200, r.text
    cid = (r.json().get("challan") or r.json())["id"]
    row = _db(lambda db: db.stock_transactions.find_one({"source_challan_id": cid}, {"_id": 0}))
    assert row, "no receipt row"
    first = []
    for person in (a, b):
        sid = str(uuid.uuid4())
        o = person.post(f"{API}/checking/stock_transactions/{row['id']}/open", json={"page_session_id": sid})
        print("open", o.status_code, o.text[:150])
        time.sleep(31)
        v = person.post(f"{API}/checking/stock_transactions/{row['id']}/verify",
                        json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": "TEST T1 source row probe"})
        print("verify", v.status_code, v.text[:250])
        first.append(v)
        if v.status_code in (404, 409):
            break
    last = first[-1]
    # Checking does not list this row: open / verify answer 404 (or the source-row 409)
    assert last.status_code == 404 or (last.status_code == 409 and "bill ya challan" in last.json()["detail"]), last.text
    after = _db(lambda db: db.stock_transactions.find_one({"id": row["id"]}, {"_id": 0}))
    assert after["checked_status"] in ("flagged", "unchecked") and not after.get("source_rejected")
    print("source row status after", after["checked_status"])


# Stock: rejected receipts listed but out of the ledger
def test_rejected_receipts_listed_not_in_ledger(s):
    listed = s["owner"].get(f"{API}/inventory/transactions", params={"site_id": SITE, "checked_status": "rejected", "limit": 100})
    assert listed.status_code == 200, listed.text
    data = listed.json()
    rows = data.get("transactions") if isinstance(data, dict) else data
    rej_nos = {t.get("txn_no") for t in rows if t.get("checked_status") == "rejected"}
    assert rej_nos, str(data)[:300]
    ledger = s["owner"].get(f"{API}/inventory/stock-ledger/{ITEM['item_id']}", params={"site_id": SITE})
    assert ledger.status_code == 200
    rejected_ids = {t["id"] for t in rows}
    text = str(ledger.json())
    leaked = [i for i in rejected_ids if i in text]
    assert not leaked, leaked


# Govt receipts: rejected listed but out of summary; reversed receipt REC00001 live again
def test_govt_rejected_listing_and_summary(s):
    owner = s["owner"]
    rej = owner.get(f"{API}/govt-receipts", params={"checked_status": "rejected"})
    assert rej.status_code == 200, rej.text
    body = rej.json()
    rows = body.get("receipts") or body.get("items") or body.get("rows") or []
    nos = {r.get("receipt_no") for r in rows}
    assert {"REC00026/2026-27", "REC00008/2026-27"} <= nos, nos
    assert all(r["checked_status"] == "rejected" for r in rows)
    pos = owner.get(f"{API}/govt-receipts/f064d2e3-69fb-4738-843b-f4f8ed05f9ee/position").json()
    assert pos["status"] != "reversed", pos


# Other income: rejected listed in entries, out of ledger
def test_other_income_rejected_out_of_ledger(s):
    owner = s["owner"]
    entries = owner.get(f"{API}/other-income/entries").json().get("entries", [])
    rej = [e for e in entries if e.get("checked_status") == "rejected"]
    print("other income entries", len(entries), "rejected", len(rej))
    if not rej:
        pytest.skip("no rejected other income")
    led = owner.get(f"{API}/other-income/reports/ledger")
    assert led.status_code == 200
    text = str(led.json())
    assert not [e["id"] for e in rej if e["id"] in text]
