"""Pocket 18 (2026-11-28): Payment + TDS / Only TDS in the CA's books — Audit (CA), CA Master Book 'TDS with Govt', CA Excel,
Tally. Same TDS and challan everywhere, bank money complete, Tally balanced. In-process; ST7301 TEST entries only (nothing deleted)."""
import datetime
import io
import os
import re
import sys
import zipfile

import httpx
import openpyxl
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402
from supplier_settlement import money  # noqa: E402
from tests.tds_test_cleanup import cancel_run  # noqa: E402

TAG = datetime.datetime.now().strftime("%H%M%S")
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site
PARTY_NAME = "TEST P15 TDS Supplier"
CHALLAN = f"P18-CH {TAG}"
DAY = {"date_from": TODAY, "date_to": TODAY}


def section(book, key):
    return next(s for s in book["sections"] if s["key"] == key)


def snap(call):
    audit = call("GET", "/audit-book", params=DAY).json()
    other = call("GET", "/audit-book/sections/other_out", params=DAY).json()
    blocks = [b for b in section(call("GET", "/ca-book/reports", params=DAY).json(), "tds_balance")["blocks"] if b]
    tiles = {t["label"]: t["value"] for b in blocks if b.get("type") == "tiles" for t in b["items"]}
    tally = call("GET", "/ca-book/tally", params=DAY).json()
    pay = next(x for x in tally["sections"] if x["key"] == "party_payments")
    return {"tally_on": tally["settings"]["sections"], "pay_by_hand": pay["by_hand"], "pay_by_hand_amount": pay["by_hand_amount"],
            "skipped_here": sorted(x["amount"] for x in tally["skipped"] if x["ref"] == CHALLAN and "band hai" in x["reason"]),"paid_bank": audit["summary"]["paid_bank"], "audit_net": audit["bank_check"]["audit_net"], "book_net": audit["bank_check"]["book_net"],
            "audit_tds": next((k["total"] for k in other["totals"]["by_kind"] if k["kind"] == "Individual TDS deposited"), 0),
            "ca_cut": tiles["Individual TDS we cut"], "ca_deposited": tiles["Individual TDS deposited"], "ca_to_deposit": tiles["Individual TDS still to deposit"],
            "tally_vouchers": tally["counts"]["vouchers"], "tally_debit": tally["debit"], "tally_skipped": tally["counts"]["skipped"],
            "matches": audit["bank_check"]["matches"], "balanced": tally["balanced"]}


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
    data["call"] = call = lambda method, path, **kw: LOOP.run_until_complete(client.request(method, "/api" + path, headers=data["h"], **kw))
    data["bank"] = call("GET", "/bank-accounts", params={"limit": 200}).json()["accounts"][0]["id"]
    data["before"] = snap(call)

    def save(amount, **extra):
        r = call("POST", "/payments", json={"payment_date": TODAY, "payment_type": "supplier", "site_id": SITE, "party_id": data["party"], "party_type": "supplier",
                                            "bank_account_id": data["bank"], "amount": amount, "reference_no": f"P18-NEFT-{TAG}", "remarks": f"TEST P18 {TAG}", **extra})
        assert r.status_code == 200, r.text
        return r.json()["payment"]
    data["with"] = save(100000, payment_kind="payment_tds", tds_amount=1000, tds_challan_no=CHALLAN)
    data["only"] = save(500, payment_kind="tds_only", tds_amount=500, tds_challan_no=CHALLAN)
    data["after"] = snap(call)
    yield data
    cancel_run(LOOP, data["call"], data["cid"], data["party"], TAG, TODAY)
    LOOP.run_until_complete(client.aclose())


def moved(st):
    return {k: money(st["after"][k] - st["before"][k]) for k in st["before"] if k not in ("matches", "balanced", "tally_on", "skipped_here")}


def test_audit_bank_money_is_complete_and_tds_has_its_challan(st):
    d = moved(st)
    assert (d["paid_bank"], d["audit_net"], d["book_net"], d["audit_tds"]) == (100500, -100500, -100500, 1500), d
    assert st["after"]["matches"] == st["before"]["matches"]
    sup = {r["id"]: r for r in st["call"]("GET", "/audit-book/sections/supplier", params=DAY).json()["rows"]}
    assert sup[st["with"]["id"]]["amount"] == 99000 and st["only"]["id"] not in sup   # the party part only; Only TDS has no party part
    tds = {r["id"]: r for r in st["call"]("GET", "/audit-book/sections/other_out", params=DAY).json()["rows"]}
    for key, amount in (("with", 1000), ("only", 500)):
        row = tds[f"{st[key]['id']}:tds"]
        assert (row["kind"], row["ref"], row["amount"], row["mode"], row["party"], row["link"]) == ("Individual TDS deposited", CHALLAN, amount, "Bank", PARTY_NAME, f"/payments/{st[key]['id']}")
        assert st[key]["payment_no"] in row["detail"] and "from_payment" not in row


def test_ca_master_book_tds_cut_equals_deposited(st):
    d = moved(st)
    assert (d["ca_cut"], d["ca_deposited"], d["ca_to_deposit"]) == (1500, 1500, 0), d
    blocks = [b for b in section(st["call"]("GET", "/ca-book/reports", params=DAY).json(), "tds_balance")["blocks"] if b]
    tables = {b["title"]: b for b in blocks if b.get("type") == "table"}
    paid = [x for x in tables["Individual TDS deposited in this period"]["rows"] if x["ref"] == CHALLAN]
    assert sorted((x["amount"], x["bill_no"], x["party"]) for x in paid) == sorted(
        [(1000, f"{st['with']['payment_no']} (payment)", PARTY_NAME), (500, f"{st['only']['payment_no']} (payment)", PARTY_NAME)])
    assert any(b.get("type") == "note" and "TDS cut on payments" in b["text"] for b in blocks)


def test_tally_vouchers_balance_and_debit_the_party(st):
    d, on = moved(st), st["after"]["tally_on"]
    assert st["after"]["balanced"], d
    # Tally section switches (2026-12-10): a section that is off never goes in the file; party payments are 'by hand', TDS legs skipped with the reason
    if not (on["party_payments"] and on["tax_paid"]):
        assert (d["tally_vouchers"], d["tally_debit"]) == (0, 0) and not on["party_payments"] and not on["tax_paid"], (d, on)
        assert (d["tally_skipped"], st["after"]["skipped_here"]) == (2, [500, 1000]), (d, st["after"]["skipped_here"])
        assert (d["pay_by_hand"], d["pay_by_hand_amount"]) == (1, 99000), d   # the party part by bank; its TDS leg is skipped above
        return
    assert (d["tally_vouchers"], d["tally_debit"], d["tally_skipped"]) == (3, 100500, 0), d
    r = st["call"]("GET", "/ca-book/tally/file", params=DAY)
    assert r.status_code == 200
    xml = zipfile.ZipFile(io.BytesIO(r.content)).read("2_Tally_Vouchers.xml").decode()
    legs = {}
    for key, part in (("with", ""), ("with", ":tds"), ("only", ":tds")):
        m = re.search(r'<VOUCHER REMOTEID="sitepe-[^"]*-(supplier|other_out)-' + re.escape(st[key]["id"] + part) + r'".*?</VOUCHER>', xml, re.S)
        assert m, (key, part)
        legs[key + part] = sorted((n, float(a)) for n, a in re.findall(r"<LEDGERNAME>(.*?)</LEDGERNAME>.*?<AMOUNT>(-?[\d.]+)</AMOUNT>", m.group(0), re.S))
        assert sum(a for _, a in legs[key + part]) == 0
        assert CHALLAN in m.group(0) or not part
    party = lambda k: next(a for n, a in legs[k] if n == PARTY_NAME)  # noqa: E731
    assert (party("with"), party("with:tds"), party("only:tds")) in ((-99000, -1000, -500), (99000, 1000, 500))   # the party gets the whole 1,00,000 and 500


def test_ca_excel_has_the_challan_and_amounts(st):
    r = st["call"]("GET", "/ca-book/files/excel", params=DAY)
    assert r.status_code == 200
    hits = []
    for sheet in openpyxl.load_workbook(io.BytesIO(r.content), data_only=True).worksheets:
        for row in sheet.iter_rows(values_only=True):
            cells = [c for c in row if c is not None]
            if CHALLAN in cells:
                hits.append((sheet.title, 1000 in cells, 500 in cells))
    assert all(a or b for _, a, b in hits) and any(a for _, a, _ in hits) and any(b for _, _, b in hits), hits
