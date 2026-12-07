"""Pocket 1 (owner approved 2026-11-26): the live card follows the new kharcha rule, incl. site-transfer kharcha / income
per counterpart site. Synthetic tenant only (removed at the end)."""
import asyncio
import sys
import uuid
from pathlib import Path

import pymongo
import pytest
from dotenv import dotenv_values

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from routers.dashboard_widgets import compute_partb_site_table  # noqa: E402
from status_drilldown import source_cost_detail  # noqa: E402
from routers.reports_simple import company_detailed_analysis  # noqa: E402

from shared_loop import LOOP  # noqa: E402
DF, DT = "2026-04-01", "2026-11-30"


def run(coro):
    return LOOP.run_until_complete(coro)


@pytest.fixture(scope="module")
def t():
    cfg = dotenv_values("/app/backend/.env")
    mdb = pymongo.MongoClient(cfg["MONGO_URL"])[cfg["DB_NAME"]]
    cid = f"pytest-kharcha26-{uuid.uuid4()}"
    X, Y, Z = (f"{cid}-{k}" for k in "XYZ")
    sup, sub, staff = (f"{cid}-{k}" for k in ("sup", "sub", "staff"))
    mdb.sites.insert_many([{"company_id": cid, "id": i, "name": n, "status": "active", "project_id": "p"} for i, n in ((X, "Site X"), (Y, "Site Y"), (Z, "Site Z"))])
    mdb.parties.insert_many([{"company_id": cid, "id": sup, "party_type": "supplier", "name": "Sup"},
                             {"company_id": cid, "id": sub, "party_type": "subcontractor", "name": "Sub"},
                             {"company_id": cid, "id": staff, "party_type": "staff", "name": "Staff"}])
    mdb.challans.insert_many([
        {"company_id": cid, "id": f"{cid}-c1", "challan_no": "CH1", "site_id": X, "challan_date": "2026-10-28", "grand_total": 100000.0,
         "status": "converted", "party_id": sup, "party_type": "supplier", "line_items": [{"quantity": 10, "amount": 100000.0}]},
        {"company_id": cid, "id": f"{cid}-c2", "challan_no": "CH2", "site_id": X, "challan_date": "2026-11-02", "grand_total": 30000.0,
         "status": "submitted", "party_id": sup, "party_type": "supplier", "line_items": [{"quantity": 3, "amount": 30000.0}]}])
    mdb.bills.insert_many([
        {"company_id": cid, "id": f"{cid}-b1", "bill_no": "B1", "site_id": X, "bill_date": "2026-11-05", "grand_total": 102000.0, "party_id": sup,
         "party_type": "supplier", "bill_type": "supplier_bill", "source_challan_id": f"{cid}-c1", "created_at": "1"},
        {"company_id": cid, "id": f"{cid}-b2", "bill_no": "B2", "site_id": X, "bill_date": "2026-11-06", "grand_total": 80000.0, "party_id": sub,
         "party_type": "subcontractor", "bill_type": "subcontractor_bill"}])
    mdb.payments.insert_many([
        {"company_id": cid, "id": f"{cid}-p1", "site_id": X, "payment_date": "2026-11-10", "amount": 200000.0, "party_id": sup, "party_type": "supplier"},
        {"company_id": cid, "id": f"{cid}-p2", "site_id": X, "payment_date": "2026-11-10", "amount": 50000.0, "party_id": sub, "party_type": "subcontractor"},
        {"company_id": cid, "id": f"{cid}-p3", "site_id": X, "payment_date": "2026-11-11", "amount": 3000.0, "party_id": staff, "party_type": "staff",
         "source_module": "wallet_spend"}])
    moves = ((Y, X, 10000.0), (X, Y, 4000.0), (Z, X, 2000.0), (X, Z, 5000.0))
    for n, (src, dst, value) in enumerate(moves):
        tid = f"{cid}-t{n}"
        mdb.site_transfers_v2.insert_one({"company_id": cid, "id": tid, "transfer_no": f"TR{n}", "source_site_id": src, "destination_site_id": dst})
        mdb.stock_transactions.insert_one({"company_id": cid, "id": f"{tid}-in", "txn_type": "transfer_in", "txn_date": "2026-11-15",
                                           "transfer_id": tid, "site_id": dst, "items": [{"amount": value}]})
    yield {"cid": cid, "X": X, "Y": Y, "Z": Z, "owner": {"company_id": cid, "is_owner": True, "id": "o", "name": "Owner"}}
    assert cid.startswith("pytest-kharcha26-")  # cleanup touches only this run's synthetic tenant
    for name in ("sites", "parties", "challans", "bills", "payments", "site_transfers_v2", "stock_transactions"):
        mdb[name].delete_many({"company_id": cid})


def card(t, site_ids=None, rule="v26"):
    sites, totals, _ = run(compute_partb_site_table(t["cid"], DF, DT, site_ids, user=t["owner"], rule=rule))
    return {s["site_id"]: s for s in sites}, totals


def test_site_card_follows_new_rule(t):
    sites, _ = card(t)
    x = sites[t["X"]]
    assert x["total_bill_value"] == 132000.0  # challan 1,00,000 (Oct) + bill difference 2,000 + unbilled challan 30,000
    assert x["advance_to_supplier"] == 68000.0  # paid 2,00,000 − (bill 1,02,000 + unbilled challan 30,000)
    assert x["non_supplier_cost"] == 53000.0  # subcontractor payment 50,000 + wallet to staff 3,000; the subcontractor bill is not kharcha
    assert (x["transfer_kharcha"], x["transfer_income"]) == (6000.0, 3000.0)
    pairs = {p["site"]: (p["received"], p["sent"], p["net"], p["counted_as"]) for p in x["transfer_pairs"]}
    assert pairs == {"Site Y": (10000.0, 4000.0, 6000.0, "kharcha"), "Site Z": (2000.0, 5000.0, 3000.0, "income")}
    assert x["total_expense"] == 132000.0 + 53000.0 + 6000.0   # advance 68,000 shown, not counted (owner 2026-12-07)
    assert x["status_value"] == 3000.0 - x["total_expense"]
    assert (sites[t["Y"]]["transfer_income"], sites[t["Z"]]["transfer_kharcha"]) == (6000.0, 3000.0)


def test_company_card_cancels_internal_transfers(t):
    sites, totals = card(t)
    assert totals["transfer_kharcha"] == totals["transfer_income"] == 0.0
    assert totals["total_expense"] == round(sum(s["total_expense"] for s in sites.values()) - 9000.0, 2)
    assert totals["status_value"] == round(sum(s["status_value"] for s in sites.values()), 2) == -totals["total_expense"]
    assert totals["calculation_basis"] == "kharcha_rule_v26"


def test_selected_sites_keep_only_outside_transfer(t):
    _, totals = card(t, [t["X"], t["Y"]])
    assert (totals["transfer_kharcha"], totals["transfer_income"]) == (0.0, 3000.0)  # only X↔Z crosses the chosen sites
    assert totals["status_value"] == round(3000.0 - totals["total_expense"], 2)


def test_one_site_chosen_keeps_both_sides_of_its_lines(t):
    sites, totals = card(t, [t["X"]])
    assert (totals["transfer_kharcha"], totals["transfer_income"]) == (6000.0, 3000.0)  # kharcha from Y and income to Z are not netted
    assert totals["total_expense"] == sites[t["X"]]["total_expense"] and totals["status_value"] == sites[t["X"]]["status_value"]


def test_old_card_still_available_for_the_sheet(t):
    sites, _ = card(t, rule="v25")
    x = sites[t["X"]]
    assert x["total_bill_value"] == 182000.0 and x["transfer_net_effect"] == -3000.0 and "transfer_pairs" in x and not x["transfer_pairs"]


@pytest.mark.parametrize("field,site", [("bill_value", "X"), ("advance_to_supplier", "X"), ("non_supplier_cost", "X"), ("total_expense", "X"),
                                        ("transfer_kharcha", "X"), ("transfer_income", "X"), ("total_expense", None), ("bill_value", None),
                                        ("advance_to_supplier", None)])
def test_drilldown_rows_add_up_to_the_card(t, field, site):
    out = run(source_cost_detail(t["owner"], field, DF, DT, t[site] if site else None))
    assert out["meta"]["reconciliation_difference"] == 0, (field, out["meta"])
    assert out["count"] > 0
    if field.startswith("transfer_"):
        assert all(r["open_url"].startswith("/reports/site-transfers?report=by-item") for r in out["rows"])


def insights(t, site_ids=None):
    return run(company_detailed_analysis(date_from=DF, date_to=DT, site_ids=site_ids, party_types=None, include_office="true", view=None, user=t["owner"]))


@pytest.mark.parametrize("chosen", [None, "XY", "X"])
def test_insights_shows_the_same_numbers_as_the_card(t, chosen):
    ids = [t[k] for k in chosen] if chosen else None
    sites, totals = card(t, ids)
    out = insights(t, ",".join(ids) if ids else None)
    rows = {r["site_id"]: r for r in out["site_table"]}
    keys = ("total_bill_value", "advance_to_supplier", "non_supplier_cost", "transfer_kharcha", "transfer_income", "total_expense", "status_value")
    for sid, s in sites.items():
        assert {k: rows[sid][k] for k in keys} == {k: s[k] for k in keys}, sid
    g = out["grand_totals"]
    assert (g["transfer_kharcha"], g["transfer_income"]) == (totals["transfer_kharcha"], totals["transfer_income"])
    assert g["total_expense"] == totals["total_expense"]  # synthetic tenant has no company-level interest / unallocated salary
    assert g["net_profit"] == round(sum(r["status_value"] for r in rows.values()), 2)
    agg = next(k for k in out["kpis"] if k["label"] == "Aggregate All Expense Report")
    assert agg["value"] == g["total_expense_kpi"]


@pytest.mark.parametrize("chosen", [None, "X"])
def test_source_profit_reports_follow_the_same_rule(t, chosen):
    from company_analysis_report import analysis_report
    from company_profit_report import net_profit
    ids = ",".join(t[k] for k in chosen) if chosen else None
    out = run(analysis_report(t["owner"], DF, DT, ids))["sections"]["summary"]
    assert out["difference"] == 0 and out["differing_lines"] == 0, out
    net = run(net_profit(t["owner"], DF, DT, ids))["sections"]
    sites, totals = card(t, [t["X"]] if chosen else None)
    assert net["summary"]["net_profit"] == totals["status_value"]
    families = {f["family"]: f["amount"] for f in net["cost_families"]}
    assert families["Supplier challans / bills"] == round(sum(s["total_bill_value"] for s in sites.values()), 2)
    assert families.get("Advance to supplier", 0.0) == 0.0   # owner 2026-12-07: supplier advance only shown
    assert families.get("Site transfer kharcha", 0.0) == totals["transfer_kharcha"]
    assert net["summary"]["site_transfer_income"] == totals["transfer_income"]
