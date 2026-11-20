# Order-free entry (iteration 229): last-rate hint API + category-filtered supplier/party pickers
import pytest
from auth_session_helper import BASE_URL, login_session

IRON = "c4e17592-4fb4-469e-bec0-9420d5e0b16f"
ELEC = "a64d579f-fa9e-4a17-b672-6a6fff59ab69"
CONS = "63134e87-350a-46d2-bb6d-cdb115dedaad"
RAKESH = "b6d6a951-0bf5-4f65-b70a-b09c9478f7b5"
BIJLI = "43aff4aa-83ec-4536-bb00-c627eefacea2"
NOCAT = "9420efd7-d6b6-4780-8fc7-e4e8b705605a"
IRON8 = "327fb74a-9d6c-4774-a5ab-04180b260b3e"
WIRE = "7cdfeb74-d901-4079-8ff6-30149e6a0cd9"
SURVEY = "51053f39-1981-4b76-a45d-34d2d10a330e"


@pytest.fixture(scope="module")
def owner():
    return login_session("FU1750", "9017532522")


def _ids(rows):
    return {p["id"] for p in rows}


# Last rates: party + items -> rate/unit/date/source
def test_last_rates_rakesh_iron(owner):
    r = owner.get(f"{BASE_URL}/api/masters/smart/last-rates", params={"party_id": RAKESH, "item_ids": f"{IRON8},{SURVEY}"})
    assert r.status_code == 200, r.text
    rates = r.json()["rates"]
    print(rates)
    assert IRON8 in rates
    row = rates[IRON8]
    assert row["rate"] == 60
    assert row["unit"] == "T1KG"
    assert str(row["date"]).startswith("2026-11-19")
    assert row["source"] in ("GRN", "Challan")
    assert SURVEY not in rates


# Challan auto-creates a grn_receive stock row (source_challan_id); the hint must say Challan, not GRN.
# FU1750: the only Rakesh+Iron 8mm GRN-type row is ea91e693 = 'Auto from Challan CH00001' -> expected 'Challan'.
def test_challan_rate_not_labeled_grn(owner):
    r = owner.get(f"{BASE_URL}/api/masters/smart/last-rates", params={"party_id": RAKESH, "item_ids": IRON8})
    assert r.json()["rates"][IRON8]["source"] == "Challan", r.json()


def test_last_rates_empty_inputs(owner):
    r = owner.get(f"{BASE_URL}/api/masters/smart/last-rates", params={"party_id": RAKESH, "item_ids": ""})
    assert r.status_code == 200 and r.json()["rates"] == {}
    r = owner.get(f"{BASE_URL}/api/masters/smart/last-rates", params={"party_id": NOCAT, "item_ids": IRON8})
    assert r.status_code == 200 and r.json()["rates"] == {}
    r = owner.get(f"{BASE_URL}/api/masters/smart/last-rates", params={"item_ids": IRON8})
    assert r.status_code == 422


def test_last_rates_requires_auth():
    import requests
    r = requests.get(f"{BASE_URL}/api/masters/smart/last-rates", params={"party_id": RAKESH, "item_ids": IRON8})
    assert r.status_code in (401, 403)


def test_last_rates_cross_company_isolated():
    jo = login_session("JO2026", "9000000201")
    r = jo.get(f"{BASE_URL}/api/masters/smart/last-rates", params={"party_id": RAKESH, "item_ids": IRON8})
    assert r.status_code == 200
    assert r.json()["rates"] == {}


# Supplier picker filtered by ALL categories
def test_suppliers_iron_only_rakesh(owner):
    r = owner.get(f"{BASE_URL}/api/masters/smart/suppliers", params={"category_ids": IRON})
    assert r.status_code == 200, r.text
    ids = _ids(r.json()["suppliers"])
    assert RAKESH in ids and BIJLI not in ids and NOCAT not in ids


def test_suppliers_electricals(owner):
    r = owner.get(f"{BASE_URL}/api/masters/smart/suppliers", params={"category_ids": ELEC})
    ids = _ids(r.json()["suppliers"])
    assert {RAKESH, BIJLI} <= ids and NOCAT not in ids


def test_suppliers_all_of_two(owner):
    r = owner.get(f"{BASE_URL}/api/masters/smart/suppliers", params={"category_ids": f"{IRON},{ELEC}"})
    ids = _ids(r.json()["suppliers"])
    assert ids == {RAKESH} or (RAKESH in ids and BIJLI not in ids)


def test_suppliers_none_match(owner):
    r = owner.get(f"{BASE_URL}/api/masters/smart/suppliers", params={"category_ids": f"{IRON},{CONS}"})
    assert r.status_code == 200
    assert r.json()["suppliers"] == []


def test_suppliers_unfiltered_unchanged(owner):
    r = owner.get(f"{BASE_URL}/api/masters/smart/suppliers", params={"limit": 100})
    ids = _ids(r.json()["suppliers"])
    assert {RAKESH, BIJLI, NOCAT} <= ids


def test_suppliers_search_plus_category(owner):
    r = owner.get(f"{BASE_URL}/api/masters/smart/suppliers", params={"category_ids": ELEC, "search": "bijli"})
    ids = _ids(r.json()["suppliers"])
    assert BIJLI in ids and RAKESH not in ids


# Party picker filtered by categories
def _parties(resp):
    d = resp.json()
    return d.get("parties", d) if isinstance(d, dict) else d


def test_parties_category_filter(owner):
    r = owner.get(f"{BASE_URL}/api/masters/smart/parties", params={"category_ids": IRON})
    assert r.status_code == 200, r.text
    ids = _ids(_parties(r))
    assert RAKESH in ids and BIJLI not in ids and NOCAT not in ids
    r = owner.get(f"{BASE_URL}/api/masters/smart/parties", params={"category_ids": CONS})
    ids = _ids(_parties(r))
    assert "090f1b13-6130-4a17-879a-9f1f92f03f40" in ids and RAKESH not in ids


def test_parties_unfiltered(owner):
    r = owner.get(f"{BASE_URL}/api/masters/smart/parties")
    ids = _ids(_parties(r))
    assert {RAKESH, BIJLI, NOCAT} <= ids
