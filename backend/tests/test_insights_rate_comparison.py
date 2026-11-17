# Insight feature: V46 Supplier Rate Comparison materials-only split + inventory endpoints used by Insight pages (read-only)
import pytest
from auth_session_helper import BASE_URL, login_session

FEES = {"Inspection fee demand", "BG commission Q3", "Labour cess demand", "Mining royalty demand",
        "Loan processing charges", "B6 cement loading labour (service)", "B1TradeJourney native service"}
MATERIALS = {"B9 Cement", "B9 TMT Steel", "Full175 Aggregate", "Full175 Cement"}


@pytest.fixture(scope="module")
def owner():
    return login_session("FU1750", "9017532522")


@pytest.fixture(scope="module")
def rc(owner):
    r = owner.get(f"{BASE_URL}/api/reports/parties/rate-comparison",
                  params={"from_date": "2000-01-01", "to_date": "2026-11-17"})
    assert r.status_code == 200, r.text[:300]
    return r.json()


def test_comparisons_materials_only(rc):
    names = {c["item"] for c in rc["sections"]["comparisons"]}
    assert names == MATERIALS, names
    assert not names & FEES


def test_supplier_rates_materials_only(rc):
    rows = rc["sections"]["supplier_rates"]
    assert len(rows) == 6
    assert {r["item"] for r in rows} <= MATERIALS


def test_fees_group(rc):
    fees = rc["sections"]["fees_and_charges"]
    assert len(fees) == 10
    assert not {f["item"] for f in fees} & MATERIALS
    print(sorted({f["item"] for f in fees}))


def test_summary(rc):
    s = rc["sections"]["summary"]
    assert s["paid_above_best_rate"] == 605.0
    assert s["fee_and_charge_lines"] == 10
    assert s["items_compared"] == 4
    assert s["items_with_multiple_suppliers"] == 2


def test_tmt_ranks(rc):
    rows = sorted([r for r in rc["sections"]["supplier_rates"] if r["item"] == "B9 TMT Steel"], key=lambda r: r["rank"])
    assert rows[0]["supplier"] == "B9 Cement Traders" and rows[0]["weighted_rate"] == 61.75
    assert rows[1]["supplier"] == "B9 Steel House" and rows[1]["weighted_rate"] == 62.5
    assert rows[1]["paid_above_best"] == 375.0


def test_low_stock(owner):
    r = owner.get(f"{BASE_URL}/api/inventory-reports/low-stock", params={"date_to": "2026-11-17"})
    assert r.status_code == 200
    items = {(b["item"], b["site"]) for b in r.json()["sections"]["breakdown"]}
    assert items == {("B9 Cement", "Full175 Site A"), ("B9 TMT Steel", "Full175 Site B")}, items


def test_valuation(owner):
    r = owner.get(f"{BASE_URL}/api/inventory-reports/valuation", params={"date_to": "2026-11-17"})
    assert r.status_code == 200
    b = r.json()["sections"]["breakdown"]
    assert len(b) == 11
    assert round(sum(x.get("known_value") or 0 for x in b), 2) == 163980.18


def test_cross_company_jo2026():
    s = login_session("JO2026", "9000000201")
    r = s.get(f"{BASE_URL}/api/reports/parties/rate-comparison", params={"from_date": "2000-01-01", "to_date": "2026-11-17"})
    assert r.status_code == 200
    names = {c["item"] for c in r.json()["sections"]["comparisons"]} | {f["item"] for f in r.json()["sections"]["fees_and_charges"]}
    assert not names & (MATERIALS | FEES), names
