"""Iter 365: Phase 2 pocket 2.1 Bills (Rejected out of totals) - independent read-only checks by testing agent.
Money reports: 200 + no rejected bill id. Control views: rejected bill ids still present. Payables vs a direct DB oracle."""
import asyncio
import pytest
from dotenv import dotenv_values
from motor.motor_asyncio import AsyncIOMotorClient

from auth_session_helper import BASE_URL, login_session

API = f"{BASE_URL}/api"
REJECTED = {"8ac6b25d-e941-4d82-9e16-fa8fac690f19": "46913034-8e9a-4483-8d58-4c8873aebd6a",
            "44c04ddc-c30b-4b43-913c-1dff1cf86dbf": "effa4e18-685c-44e6-97c0-aaf7b0ea38a3",
            "63baddb2-4db8-487a-b1d1-56b201099b95": "75781069-e88d-4795-a3ab-a9d3648a7933",
            "fe844379-8541-4810-9ace-2bed919002ae": "effa4e18-685c-44e6-97c0-aaf7b0ea38a3"}
ALL = {"from_date": "2000-01-01"}

MONEY = ["/reports/financial/summary", "/reports/financial/bills-analysis", "/reports/financial/profitability",
         "/reports/financial/tax-summary", "/reports/financial/outstanding-payables", "/reports/financial/cash-flow",
         "/reports/parties/supplier-analysis", "/reports/parties/subcontractor-analysis", "/reports/parties/labour-contractor-analysis",
         "/reports/parties/outstanding-summary", "/reports/projects/cost-analysis",
         "/reports/projects/site-performance", "/outstanding/payables", "/dashboard/company-report/summary_v1",
         "/dashboard/company-report/current_status_v2", "/dashboard/company-insights/insights_v1"]
CONTROL = ["/reports/operations/checking-status"]


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


def _oracle_billed():
    """Direct read-only DB sum of counting bills per party (not cancelled, not transfer, not rejected)."""
    env = dotenv_values("/app/backend/.env")
    async def run():
        db = AsyncIOMotorClient(env["MONGO_URL"])[env["DB_NAME"]]
        out = {}
        for pid in set(REJECTED.values()):
            bills = await db.bills.find({"party_id": pid}, {"_id": 0}).to_list(5000)
            out[pid] = round(sum(b.get("grand_total") or 0 for b in bills if b.get("status") != "cancelled"
                                 and b.get("checked_status") != "rejected" and b.get("bill_type") != "site_transfer_bill"
                                 and b.get("document_type") != "site_to_site"), 2)
        return out
    return asyncio.run(run())


# Money reports: load fine and never name a rejected bill
@pytest.mark.parametrize("path", MONEY)
def test_money_report_has_no_rejected_bill(owner, path):
    r = owner.get(f"{API}{path}", params=ALL, timeout=180)
    assert r.status_code == 200, (path, r.status_code, r.text[:300])
    assert not [b for b in REJECTED if b in r.text], path


# Control views: rejected stays visible
@pytest.mark.parametrize("path", CONTROL)
def test_control_report_keeps_rejected(owner, path):
    # The report lists the latest 500 checks; the window ends on the day they were rejected (4 Dec) so newer test checks cannot push them out.
    from pymongo import MongoClient
    env = dotenv_values("/app/backend/.env")
    dates = [b["bill_date"] for b in MongoClient(env["MONGO_URL"])[env["DB_NAME"]].bills.find({"id": {"$in": list(REJECTED)}}, {"_id": 0, "bill_date": 1})]
    r = owner.get(f"{API}{path}", params={"from_date": min(dates), "to_date": "2026-12-04"}, timeout=180)
    assert r.status_code == 200
    assert all(b in r.text for b in REJECTED), path


def test_checking_detail_and_list_show_rejected(owner):
    for bid in REJECTED:
        r = owner.get(f"{API}/checking/bills/{bid}/detail")
        assert r.status_code == 200 and r.json()["bill"]["checked_status"] == "rejected"
    # unfiltered bill list still lists them
    for bid, pid in REJECTED.items():
        ids = {b["id"] for b in owner.get(f"{API}/bills", params={"party_id": pid, "limit": 200}).json()["bills"]}
        assert bid in ids, bid


def test_party_transaction_summary_has_no_rejected_bill(owner):
    for pid in set(REJECTED.values()):
        r = owner.get(f"{API}/reports/parties/transaction-summary", params={**ALL, "party_id": pid}, timeout=180)
        assert r.status_code == 200, r.text[:300]
        assert not [b for b in REJECTED if b in r.text]


# Payables total_billed == DB oracle (counting bills only) == ledger total_debit
def test_payables_match_oracle_and_ledger(owner):
    oracle = _oracle_billed()
    rows = {d["party_id"]: d for d in owner.get(f"{API}/outstanding/payables", timeout=180).json()["data"]}
    for pid, billed in oracle.items():
        got = round(rows[pid]["total_billed"], 2) if pid in rows else 0.0   # a party whose every bill is final Rejected has no Payables row
        assert got == billed, (pid, got, billed)
    led = owner.get(f"{API}/ledgers/effa4e18-685c-44e6-97c0-aaf7b0ea38a3", params={"page_size": 10000}, timeout=200).json()
    yellow = round(sum(e["debit"] for e in led["entries"] if e["type"] == "challan_unbilled"), 2)   # Kharcha Pocket 2: un-billed challan is in his ledger baaki
    assert round(led["summary"]["total_debit"] - yellow, 2) == oracle["effa4e18-685c-44e6-97c0-aaf7b0ea38a3"]
    assert round(led["summary"]["closing_balance"] - yellow, 2) == round(rows["effa4e18-685c-44e6-97c0-aaf7b0ea38a3"]["pending"], 2)
