"""K1: salary Payment Status report opens for every company, including old (legacy) slips without dated history."""
import pytest

from auth_session_helper import BASE_URL, login_session

OWNERS = [("ST7301", "9111107301"), ("WA2606", "9111102606"), ("FU1750", "9017532522"), ("NI0901", "9111100901"), ("JO2026", "9000000201")]
VARIANTS = [{}, {"month": "2026-03"}, {"date_to": "2026-11-30"}, {"payment_status": "partial"}]


@pytest.mark.parametrize("code,phone", OWNERS)
def test_payment_status_opens_for_every_company(code, phone):
    session = login_session(code, phone)
    for params in VARIANTS:
        r = session.get(f"{BASE_URL}/api/salary-v2/reports/payment-status", params=params, timeout=120)
        assert r.status_code == 200, f"{code} {params}: {r.status_code} {r.text[:200]}"
        body = r.json()
        assert body["tiles"]["total_slips"] == len(body["data"])


def test_old_slips_show_unavailable_not_a_crash():
    session = login_session("JO2026", "9000000201")
    body = session.get(f"{BASE_URL}/api/salary-v2/reports/payment-status", timeout=120).json()
    missing = {m["source_id"] for m in body["sections"]["missing_history"]}
    legacy = [row for row in body["data"] if row["source_id"] in missing]
    assert legacy, "JO2026 keeps its old slips"
    for row in legacy:
        assert row["status"] == "unavailable" and row["net_salary"] is None and row["paid"] is None and row["balance"] is None
    assert body["tiles"]["paid"] + body["tiles"]["partial"] + body["tiles"]["unpaid"] == len(body["data"]) - len(legacy)
