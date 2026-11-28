"""Pocket 8: 'Retention Money' of Detailed Company Analysis = retention held back in the receipts (same as the Current Status card
and its own drill-down). It used to be gross − cheque, which is every deduction (TDS, GST, other) and so was wrong. Read-only."""
import pytest

from auth_session_helper import BASE_URL, login_session

FY = ("2026-04-01", "2026-11-30")


@pytest.mark.parametrize("code,phone", [("FU1750", "9017532522"), ("ST7301", "9111107301"), ("WA2606", "9111102606")])
def test_retention_money_is_the_same_on_all_three_screens(code, phone):
    s = login_session(code, phone)
    analysis = s.get(f"{BASE_URL}/api/simple-reports/company/detailed-analysis", params={"date_from": FY[0], "date_to": FY[1]}, timeout=110).json()
    status = s.get(f"{BASE_URL}/api/dashboard/company-report/current_status_v1", params={"from_date": FY[0], "to_date": FY[1]}, timeout=110).json()
    drill = s.get(f"{BASE_URL}/api/simple-reports/company/partb-drilldown", params={"field": "retention_money", "date_from": FY[0], "date_to": FY[1]}, timeout=110).json()
    card = status["company_totals"]["retention_money"]
    assert analysis["grand_totals"]["retention_money"] == card == drill["meta"]["total"]
    by_site = {r["site_id"]: r["retention_money"] for r in status.get("site_table") or status.get("sites") or []}
    for row in analysis["site_table"]:
        assert row["retention_money"] == by_site.get(row["site_id"], 0), row["site_name"]
