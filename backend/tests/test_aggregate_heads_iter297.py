"""Pocket 7 (2026-11-28): Aggregate All Expense popup. Its heads must add up to its total, and the total must be the Total Expense card.
Read-only. ST7301 carries one TEST supplier advance (Rs 500, tests/tools/p7_supplier_advance.py); FU1750 Site B carries a site transfer."""
import re
from pathlib import Path

import pytest

from auth_session_helper import BASE_URL, login_session

API = f"{BASE_URL}/api/simple-reports/company/detailed-analysis"
MODAL = Path(__file__).resolve().parents[2] / "frontend/src/components/insights/ExpenseAggregateModal.jsx"
SITE_B = "773bec4c-ef2f-417a-a70d-353efdfb07d7"
FY = {"date_from": "2026-04-01", "date_to": "2026-11-30"}


def popup_heads():
    block = MODAL.read_text().split("const HEADS = [", 1)[1].split("];", 1)[0]
    return re.findall(r"key: '(\w+)'", block)


def read(session, **params):
    reply = session.get(API, params=params, timeout=110)
    assert reply.status_code == 200, reply.text[:300]
    data = reply.json()
    kpi = next(k for k in data["kpis"] if k.get("drilldown_type") == "expense_aggregate")
    return data, kpi["expense_breakdown"]


def heads_sum(breakdown):
    return round(sum(breakdown.get(k) or 0 for k in popup_heads()), 2)


@pytest.fixture(scope="module")
def step_owner():
    return login_session("ST7301", "9111107301")


@pytest.fixture(scope="module")
def full_owner():
    return login_session("FU1750", "9017532522")


def test_popup_has_a_head_for_every_part_of_the_total():
    assert {"supplier_advance_in_total", "transfer_kharcha"} <= set(popup_heads())


def test_supplier_advance_is_a_head_and_heads_add_up(step_owner):
    data, eb = read(step_owner, **FY)
    assert eb["supplier_advance_in_total"] == 0   # owner 2026-12-07: the TEST advance is only shown, never in the total
    assert abs(heads_sum(eb) - eb["total"]) < 0.01, (heads_sum(eb), eb["total"])
    card = next(k["value"] for k in data["kpis"] if k.get("drilldown_type") == "cost_total_expense")
    assert card == eb["total"]


def test_site_transfer_is_a_head_when_one_site_is_chosen(full_owner):
    _, eb = read(full_owner, site_ids=SITE_B, **FY)
    assert eb["transfer_kharcha"] == 4800
    assert abs(heads_sum(eb) - eb["total"]) < 0.01, (heads_sum(eb), eb["total"])


def test_gap_to_current_status_card_is_only_the_company_level_heads(full_owner):
    data, eb = read(full_owner, **FY)
    status = full_owner.get(f"{BASE_URL}/api/dashboard/company-report/current_status_v1", params={"from_date": FY["date_from"], "to_date": FY["date_to"]}, timeout=110)
    assert status.status_code == 200, status.text[:300]
    card = status.json()["company_totals"]["total_expense"]
    company_level = eb["fd_loss"] + data["profit_components"]["salary_company_level"]   # Kharcha Pocket 5: byaaj diya sits on the loan's site card
    assert abs(eb["total"] - card - company_level) < 0.01, (eb["total"], card, company_level)
