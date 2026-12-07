"""Pocket 0 (guideline 2026-11-26): the Naya niyam Pehle / Baad sheet. Read-only; since iter271 the live card equals its "new" column."""
import asyncio
import io
import sys
import uuid
from pathlib import Path

import pymongo
import pytest
from dotenv import dotenv_values

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import rule_v26  # noqa: E402
from auth_session_helper import BASE_URL, login_session  # noqa: E402

API = f"{BASE_URL}/api/simple-reports/company"
from shared_loop import LOOP  # noqa: E402


def run(coro):
    return LOOP.run_until_complete(coro)


# ── pure rules ────────────────────────────────────────────────────────────────
def test_transfer_pairs_owner_example():
    """Site B: A sent 1 Cr / got 50 L back, C sent 50 L / got 70 L, D sent 18 L → kharcha 68 L, income 20 L."""
    moves = []
    for src, dst, value in (("A", "B", 1e7), ("B", "A", 5e6), ("C", "B", 5e6), ("B", "C", 7e6), ("D", "B", 1.8e6)):
        moves.append({"site_id": "B", "side": "received" if dst == "B" else "sent", "from_site_id": src, "to_site_id": dst,
                      "amount": -value if dst == "B" else value})
    pairs = rule_v26.transfer_pairs(moves, {"A": "Site A", "C": "Site C", "D": "Site D"})["B"]
    got = {p["site"]: (p["received"], p["sent"], p["net"], p["counted_as"]) for p in pairs}
    assert got == {"Site A": (1e7, 5e6, 5e6, "kharcha"), "Site C": (5e6, 7e6, 2e6, "income"), "Site D": (1.8e6, 0.0, 1.8e6, "kharcha")}


def card(sid, **kw):
    base = {"site_id": sid, "site_name": sid, "total_bill_value": 0.0, "advance_to_supplier": 0.0, "non_supplier_cost": 0.0,
            "other_cost": 0.0, "pc_cost": 0.0, "total_cost": 0.0, "total_expense": 0.0, "transfer_net_effect": 0.0,
            "status_value": 0.0, "effective_revenue": 0.0, "income_from_source": 0.0, "advance_not_adjusted": 0.0}
    return {**base, **kw}


def test_guideline_example_card():
    """Supplier bill 1,00,000 paid 5,20,000; contractor bill 80,000 paid 50,000; mistri 5,000; diesel 2,000; PC 10,000."""
    old = card("S", total_bill_value=180000.0, non_supplier_cost=5000.0, other_cost=2000.0, pc_cost=10000.0, total_cost=17000.0,
               total_expense=197000.0, status_value=-197000.0)
    pay = {"S": {"same": 5000.0, "ex_bill_type": 50000.0, "wallet_staff": 0.0}}
    block = rule_v26.site_block(old, {"S": 100000.0}, {"S": 80000.0}, {"S": 420000.0}, pay, [])
    new = block["new"]
    assert (new["bill_value"], new["advance_to_supplier"], new["non_supplier_cost"], new["total_cost"], new["total_expense"]) == \
           (100000.0, 420000.0, 55000.0, 67000.0, 167000.0)   # advance shown, not counted (owner 2026-12-07)
    assert round(new["total_expense"] - old["total_expense"], 2) == round(sum(block["reasons"].values()), 2)
    assert block["unexplained_payments"] == 0


def test_company_cancels_inside_transfer_and_keeps_status():
    a = rule_v26.site_block(card("A", transfer_net_effect=500.0, status_value=500.0), {}, {}, {}, {},
                            [{"net": 500.0, "counted_as": "income"}])
    b = rule_v26.site_block(card("B", transfer_net_effect=-500.0, status_value=-500.0), {}, {}, {}, {},
                            [{"net": 500.0, "counted_as": "kharcha"}])
    assert (a["new"]["status_value"], b["new"]["status_value"]) == (500.0, -500.0)
    assert b["new"]["total_expense"] == 500.0
    company = rule_v26.company_block([a, b])
    assert company["new"]["transfer_kharcha"] == company["new"]["transfer_income"] == 0.0
    assert company["new"]["total_expense"] == 0.0 and company["new"]["status_value"] == 0.0


def test_bill_shares_follow_partial_invoicing():
    challan = {"grand_total": 1180.0, "line_items": [{"quantity": 10, "amount": 600}, {"quantity": 4, "amount": 400}]}
    bills = [{"id": "b1", "created_at": "1", "source_challan_lines": [{"line_index": 0, "quantity": 5}]},
             {"id": "b2", "created_at": "2", "source_challan_lines": [{"line_index": 0, "quantity": 5}, {"line_index": 1, "quantity": 4}]}]
    shares = rule_v26.bill_shares(challan, bills)
    assert shares == {"b1": 354.0, "b2": 826.0}
    assert rule_v26.bill_shares(challan, [{"id": "legacy"}]) == {"legacy": 1180.0}


# ── database readers on a throwaway tenant (removed at the end) ───────────────
@pytest.fixture(scope="module")
def tenant():
    cfg = dotenv_values("/app/backend/.env")
    mdb = pymongo.MongoClient(cfg["MONGO_URL"])[cfg["DB_NAME"]]
    cid = f"pytest-rulev26-{uuid.uuid4()}"
    sup, sub, staff, lender = (f"{cid}-{k}" for k in ("sup", "sub", "staff", "lender"))
    mdb.parties.insert_many([{"company_id": cid, "id": sup, "party_type": "supplier", "name": "S"},
                             {"company_id": cid, "id": sub, "party_type": "subcontractor", "name": "C"},
                             {"company_id": cid, "id": staff, "party_type": "staff", "name": "St"},
                             {"company_id": cid, "id": lender, "party_type": "lender", "name": "L"}])
    mdb.challans.insert_many([
        {"company_id": cid, "id": "c1", "site_id": "X", "challan_date": "2026-10-28", "grand_total": 100000.0, "status": "converted",
         "party_id": sup, "party_type": "supplier", "line_items": [{"quantity": 10, "amount": 100000.0}]},
        {"company_id": cid, "id": "c2", "site_id": "X", "challan_date": "2026-11-02", "grand_total": 30000.0, "status": "submitted",
         "party_id": sup, "party_type": "supplier", "line_items": [{"quantity": 3, "amount": 30000.0}]},
        {"company_id": cid, "id": "c3", "site_id": "X", "challan_date": "2026-11-03", "grand_total": 9999.0, "status": "submitted",
         "checked_status": "rejected", "party_id": sup, "party_type": "supplier", "line_items": []}])
    mdb.bills.insert_many([
        {"company_id": cid, "id": "b1", "site_id": "X", "bill_date": "2026-11-05", "grand_total": 102000.0, "party_id": sup,
         "party_type": "supplier", "bill_type": "supplier_bill", "source_challan_id": "c1", "created_at": "1"},
        {"company_id": cid, "id": "b2", "site_id": "X", "bill_date": "2026-11-06", "grand_total": 80000.0, "party_id": sub,
         "party_type": "subcontractor", "bill_type": "subcontract"}])
    mdb.payments.insert_many([
        {"company_id": cid, "id": "p1", "site_id": "X", "payment_date": "2026-11-10", "amount": 200000.0, "party_id": sup, "party_type": "supplier"},
        {"company_id": cid, "id": "p2", "site_id": "X", "payment_date": "2026-11-10", "amount": 50000.0, "party_id": sub, "party_type": "subcontractor"},
        {"company_id": cid, "id": "p3", "site_id": "X", "payment_date": "2026-11-11", "amount": 3000.0, "party_id": staff, "party_type": "staff",
         "source_module": "wallet_spend"},
        {"company_id": cid, "id": "p4", "site_id": "X", "payment_date": "2026-11-11", "amount": 7000.0, "party_id": lender, "party_type": "lender",
         "source_module": "wallet_spend"},
        {"company_id": cid, "id": "p5", "site_id": "X", "payment_date": "2026-11-12", "amount": 4000.0, "party_id": staff, "party_type": "staff",
         "source_module": "salary"}])
    yield cid, sup
    assert cid.startswith("pytest-rulev26-")  # cleanup touches only this run's synthetic tenant
    for name in ("parties", "challans", "bills", "payments"):
        mdb[name].delete_many({"company_id": cid})


def test_supplier_challan_first_then_bill_difference(tenant):
    cid, sup = tenant
    types = {f"{cid}-sup": "supplier", f"{cid}-sub": "subcontractor"}
    events = run(rule_v26.supplier_events(cid, types))
    by_month = {}
    for _, when, value, _ in events:
        by_month[when[:7]] = by_month.get(when[:7], 0) + value
    assert by_month == {"2026-10": 100000.0, "2026-11": 32000.0}  # Nov = 2,000 bill difference + 30,000 unbilled challan


def test_supplier_advance_beyond_bill_and_unbilled_challan(tenant):
    cid, sup = tenant
    events = run(rule_v26.supplier_events(cid, {sup: "supplier"}))
    rows = run(rule_v26.supplier_advance_rows(cid, events, "2026-04-01", "2026-11-30", ["X"]))
    assert sum(r["amount"] for r in rows) == 200000.0 - 132000.0


def test_payment_buckets(tenant):
    cid, _ = tenant
    out = run(rule_v26.payment_buckets(cid, "2026-04-01", "2026-11-30", ["X"], ["supplier", "subcontractor", "labour_contractor"]))
    assert dict(out["X"]) == {"same": 0.0, "ex_bill_type": 50000.0, "wallet_staff": 3000.0}  # lender wallet and salary payout never


# ── API: sheet beside the untouched live card ─────────────────────────────────
@pytest.fixture(scope="module")
def owner():
    return login_session("FU1750", "9017532522")


def test_api_sheet_matches_live_card_and_reasons(owner):
    live = owner.get(f"{BASE_URL}/api/dashboard/company-report/summary_v1").json()
    sheet = owner.get(f"{API}/rule-v26").json()
    assert sheet["sites"], sheet
    by_site = {s["site_id"]: s for s in live["sites"]} if "sites" in live else {s["site_id"]: s for s in live["site_table"]}
    for block in [sheet["company"], *sheet["sites"]]:
        te = {t["key"]: t for t in block["tabs"]}
        assert round(te["total_expense"]["difference"], 2) == round(sum(block["reasons"].values()), 2)
        assert block["unexplained_payments"] == 0
        if block["site_id"]:  # since iter271 the live card IS the new rule
            assert te["total_expense"]["new"] == round(by_site[block["site_id"]]["total_expense"], 2)
            assert te["status_value"]["new"] == round(by_site[block["site_id"]]["status_value"], 2)
    after = owner.get(f"{BASE_URL}/api/dashboard/company-report/summary_v1").json()
    assert after.get("company_totals", after.get("totals")) == live.get("company_totals", live.get("totals"))


def test_api_excel(owner):
    r = owner.get(f"{API}/rule-v26/excel")
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/vnd.openxmlformats")
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(r.content))
    assert wb.sheetnames == ["Saar", "Pehle Baad"]


def test_api_site_viewer_sees_only_own_sites(owner):
    viewer = login_session("FU1750", "9017532602")
    mine = viewer.get(f"{API}/rule-v26").json()
    everyone = owner.get(f"{API}/rule-v26").json()
    assert 0 < len(mine["sites"]) < len(everyone["sites"])
