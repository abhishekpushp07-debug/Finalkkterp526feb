"""Phase 3 pocket C1: the Home low-stock line asks /api/inventory-reports/low-stock?card=true: the same rows, in the same order,
cut to the fields the line shows; the full report is unchanged; same right."""
import pytest

from auth_session_helper import BASE_URL, login_session

FIELDS = ("item", "item_id", "site", "site_id", "unit", "quantity", "deficit")
OWNERS = [("ST7301", "9111107301"), ("JO2026", "9000000201"), ("WA2606", "9111102606"), ("NI0901", "9111100901"), ("FU1750", "9017532522")]


@pytest.mark.parametrize("code,phone", OWNERS)
def test_card_rows_are_the_report_rows(code, phone):
    s = login_session(code, phone)
    for params in ({"date_to": "2026-11-30"}, {"date_to": "2026-10-31"}):
        full = s.get(f"{BASE_URL}/api/inventory-reports/low-stock", params=params, timeout=120)
        card = s.get(f"{BASE_URL}/api/inventory-reports/low-stock", params={**params, "card": "true"}, timeout=120)
        assert full.status_code == card.status_code == 200
        rows = full.json()["sections"]["breakdown"]
        assert card.json() == {"sections": {"breakdown": [{k: r.get(k) for k in FIELDS} for r in rows]}}
        assert len(card.content) <= len(full.content)


def test_card_keeps_the_right():
    s = login_session("ST7301", "9111107302")
    a = s.get(f"{BASE_URL}/api/inventory-reports/low-stock", params={"date_to": "2026-11-30"}, timeout=60)
    b = s.get(f"{BASE_URL}/api/inventory-reports/low-stock", params={"date_to": "2026-11-30", "card": "true"}, timeout=60)
    assert a.status_code == b.status_code
