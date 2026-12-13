"""Pocket 23 (2026-11-28): TDS Register milaan + Excel. Register = CA Master Book "TDS with Govt" (In Audit part) = Audit (CA) = Tax report;
Excel = screen; a Payment + Individual TDS and its cancel move the register both ways. In-process; ST7301 TEST entries only (nothing deleted)."""
import datetime
import io
import os
import sys

import httpx
import openpyxl
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from ca_book import tax  # noqa: E402
from deps import raw_db  # noqa: E402
from supplier_settlement import external_bill_query, money  # noqa: E402

TAG = datetime.datetime.now().strftime("%H%M%S")
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site
Q, START, END = {"fy": "2026-27", "quarter": "Q3"}, "2026-10-01", "2026-12-31"
DAYS = {"date_from": START, "date_to": END}


@pytest.fixture(scope="module")
def st():
    from tests.inprocess_loop import LOOP

    async def heads():
        cid = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
        owner = await raw_db.users.find_one({"company_id": cid, "phone": "9111107301"}, {"_id": 0})
        return {"cid": cid, "h": {"Authorization": "Bearer " + create_access_token({"user_id": owner["id"], "company_id": cid, "pv": owner.get("pin_version", 0)})}}
    data = LOOP.run_until_complete(heads())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=180)
    data["call"] = lambda method, path, **kw: LOOP.run_until_complete(client.request(method, "/api" + path, headers=data["h"], **kw))
    data["loop"] = LOOP
    yield data
    LOOP.run_until_complete(client.aclose())


def reg(st):
    return st["call"]("GET", "/reports/tds-register", params=Q).json()


def ca_tiles(st):
    sec = next(s for s in st["call"]("GET", "/ca-book/reports", params=DAYS).json()["sections"] if s["key"] == "tds_balance")
    return {t["label"]: t["value"] for b in sec["blocks"] if b and b.get("type") == "tiles" for t in b["items"]}


def outside_audit(st):
    """Individual TDS of bills that are not In Audit (CA's TDS sheet leaves them out): cut in the period, deposited in it, and left at its end."""
    async def read():
        bills = await raw_db.bills.find({"company_id": st["cid"], "is_deleted": {"$ne": True}, "withholding_amount": {"$gt": 0}, "bill_date": {"$lte": END},
                                         **external_bill_query()}, {"_id": 0}).to_list(None)
        out = [b for b in bills if not (tax.totals(b)[1] > 0 or b.get("is_audit") is True)]
        paid = await raw_db.bill_withholding_remittances.find({"company_id": st["cid"], "is_deleted": {"$ne": True}, "remittance_date": {"$lte": END},
                                                              "bill_id": {"$in": [b["id"] for b in out]}}, {"_id": 0}).to_list(None) if out else []
        return (money(sum(b["withholding_amount"] for b in out if b["bill_date"] >= START)), money(sum(p["amount"] for p in paid if p["remittance_date"] >= START)),
                money(sum(b["withholding_amount"] for b in out) - sum(p["amount"] for p in paid)))
    return st["loop"].run_until_complete(read())


def opening_tds(st):
    """Opening TDS to deposit dated inside the period (Opening balances, kind supplier_tax), every one that is not final Rejected."""
    async def read():
        rows = await raw_db.opening_balances.find({"company_id": st["cid"], "kind": "supplier_tax", "checked_status": {"$ne": "rejected"},
                                                   "effective_date": {"$gte": START, "$lte": END}}, {"_id": 0, "amount": 1}).to_list(None)
        return money(sum(r["amount"] for r in rows))
    return st["loop"].run_until_complete(read())


def on_openings(st):
    """Individual TDS deposited in the period against an Opening balance (kind supplier_tax), not against a bill."""
    async def read():
        ids = [o["id"] for o in await raw_db.opening_balances.find({"company_id": st["cid"]}, {"_id": 0, "id": 1}).to_list(None)]
        rows = await raw_db.bill_withholding_remittances.find({"company_id": st["cid"], "is_deleted": {"$ne": True}, "bill_id": {"$in": ids},
                                                               "remittance_date": {"$gte": START, "$lte": END}}, {"_id": 0, "amount": 1}).to_list(None)
        return money(sum(r["amount"] for r in rows))
    return st["loop"].run_until_complete(read())


def test_register_matches_ca_master_book_audit_and_tax_report(st):
    r, ca = reg(st), ca_tiles(st)
    t = r["tiles"]
    cut_out, paid_out, left_out = outside_audit(st)
    # 2026-12-10: the register also carries Salary TDS; the CA Master Book shows it in its own three tiles
    assert (ca["Salary TDS we cut"], ca["Salary TDS deposited"], ca["Salary TDS still to deposit"]) == (t["salary_tds"], t["salary_deposited"], t["salary_to_deposit"])
    assert (money(ca["Individual TDS we cut"] + ca["Salary TDS we cut"]), money(ca["Individual TDS deposited"] + ca["Salary TDS deposited"]),
            money(ca["Individual TDS still to deposit"] + ca["Salary TDS still to deposit"]), ca["Govt TDS cut"]) == \
        (money(t["tds"] - cut_out), money(t["deposited"] - paid_out), money(t["to_deposit"] - left_out), t["govt_tds"]), (ca, t, cut_out, paid_out, left_out)
    other = {k["kind"]: k["total"] for k in st["call"]("GET", "/audit-book/sections/other_out", params=DAYS).json()["totals"]["by_kind"]}
    # every TDS deposit is bank money, In Audit or not; the register leaves out deposits against Opening TDS (owner list 2026-12-13)
    assert money(other.get("Individual TDS deposited", 0)) == money(t["deposited"] - t["salary_deposited"] + on_openings(st)), (other, t)
    assert money(other.get("Salary TDS deposited", 0) + other.get("Salary TDS deposit cancelled", 0)) == t["salary_deposited"], (other, t)
    assert st["call"]("GET", "/audit-book", params=DAYS).json()["summary"]["govt_tds"] == t["govt_tds"]
    taxed = st["call"]("GET", "/reports/financial/tax-summary", params={"period": "custom", "from_date": START, "to_date": END}).json()["sections"]["summary"]
    # The Tax report also counts Opening TDS (Opening balances, kind supplier_tax, not Rejected) and deposits against it; the register does not (owner list)
    cut, paid = opening_tds(st), on_openings(st)
    assert (taxed["period_withholding"], taxed["period_tax_remitted"]) == (money(t["bill_tds"] + cut), money(t["deposited"] - t["payment_tds"] - t["salary_deposited"] + paid)), (taxed, t)
    assert taxed["tax_due"] == money(t["to_deposit"] - t["salary_to_deposit"] + cut - paid) and t["opening"] == money(taxed["opening_tax_due"] + taxed["salary_tds_opening_due"])
    assert (taxed["salary_tds_period_cut"], taxed["salary_tds_period_deposited"], taxed["salary_tds_due"]) == (t["salary_tds"], t["salary_deposited"], t["salary_to_deposit"])


def test_excel_has_the_same_figures_as_the_screen(st):
    r = reg(st)
    got = st["call"]("GET", "/reports/tds-register/excel", params=Q)
    assert got.status_code == 200 and got.headers["content-type"].startswith("application/vnd.openxmlformats")
    assert 'filename="TDS_Register_FY2026-27_Q3.xlsx"' in got.headers["content-disposition"]
    book = openpyxl.load_workbook(io.BytesIO(got.content), data_only=True)
    assert book.sheetnames == ["Summary", "All individuals", "From bills", "Deposits", "From payments", "Salary TDS", "Salary TDS deposits", "Govt TDS"]
    summary = {row[0]: row[1] for row in book["Summary"].iter_rows(values_only=True) if row and row[0]}
    assert (summary["Individual TDS cut"], summary["Individual TDS deposited"], summary["Individual TDS to deposit (end of period)"], summary["Govt TDS (cut from our receipts)"]) == \
        (r["tiles"]["tds"], r["tiles"]["deposited"], r["tiles"]["to_deposit"], r["tiles"]["govt_tds"])
    for sheet, key, col in (("All individuals", "individuals", "Individual TDS cut"), ("From bills", "from_bills", "Individual TDS"),
                            ("Deposits", "deposits", "Amount"), ("From payments", "from_payments", "Individual TDS"), ("Govt TDS", "govt", "Govt TDS")):
        rows = list(book[sheet].iter_rows(values_only=True))
        at = rows[0].index(col)
        body = rows[1:-1] if r[key] else rows[1:]
        assert len(body) == len(r[key]), sheet
        if r[key]:
            assert rows[-1][0] == f"Total · {len(r[key])}" and money(rows[-1][at]) == money(sum(x["tds" if key != "deposits" else "amount"] for x in r[key])), sheet


def test_a_payment_with_individual_tds_and_its_cancel_move_the_register_both_ways(st):
    call = st["call"]
    before = reg(st)["tiles"]
    bank = call("GET", "/bank-accounts", params={"limit": 200}).json()["accounts"][0]["id"]
    party = call("POST", "/parties", json={"name": f"TEST P23 Milaan {TAG}", "party_type": "labour_contractor", "opening_balance": 0, "opening_balance_type": "cr"}).json()["party"]["id"]
    made = call("POST", "/payments", json={"payment_date": TODAY, "payment_type": "supplier", "site_id": SITE, "party_id": party, "party_type": "labour_contractor",
                                           "bank_account_id": bank, "amount": 5000, "payment_kind": "payment_tds", "tds_amount": 50, "tds_challan_no": f"P23-CH {TAG}",
                                           "reference_no": f"P23-{TAG}", "remarks": f"TEST P23 {TAG}"})
    assert made.status_code == 200, made.text
    pay = made.json()["payment"]
    mid = reg(st)
    me = next(x for x in mid["individuals"] if x["party_id"] == party)
    assert (money(mid["tiles"]["tds"] - before["tds"]), money(mid["tiles"]["deposited"] - before["deposited"]), money(mid["tiles"]["to_deposit"] - before["to_deposit"])) == (50, 50, 0)
    assert (me["tds"], me["credited"], me["pan_status"]) == (50, 5000, "missing")
    gone = call("POST", f"/payments/{pay['id']}/reverse", json={"reversal_date": TODAY, "reason": "TEST P23 cancel"})
    assert gone.status_code == 200, gone.text
    after = reg(st)
    me = next(x for x in after["individuals"] if x["party_id"] == party)
    rows = sorted((x["tds"], x["cancel"]) for x in after["from_payments"] if x["party_id"] == party)
    assert rows == [(-50, "Cancel entry"), (50, "Cancelled")] and (me["tds"], me["deposited"], me["to_deposit"]) == (0, 0, 0)
    assert (after["tiles"]["tds"], after["tiles"]["deposited"], after["tiles"]["to_deposit"]) == (before["tds"], before["deposited"], before["to_deposit"])


def test_excel_needs_the_existing_export_right():
    from access_control.rules import route_policy
    routes = {f"{m} {r.path}": (r, m) for r in server.app.routes for m in getattr(r, "methods", []) or []}
    policy = route_policy(*routes["GET /api/reports/tds-register/excel"])
    assert policy["permission"] == "reports.export.export" and not policy.get("review_required")
