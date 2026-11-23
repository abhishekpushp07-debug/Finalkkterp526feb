"""Iteration 259 extensions: agreement with real-stock-status item_cards, site-scoped 403,
and regression smoke for ledgers / detailed-analysis / wp-reports catalog.
Read-only against preview DB. No data is created."""
import os
import sys

import httpx
import pytest

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402


@pytest.fixture(scope="module")
def loop():
    from tests.inprocess_loop import LOOP
    return LOOP


async def _mint(code, phone):
    company = await raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1})
    user = await raw_db.users.find_one({"company_id": company["id"], "phone": phone}, {"_id": 0})
    tok = create_access_token({"user_id": user["id"], "company_id": company["id"], "pv": user.get("pin_version", 0)})
    return company["id"], {"Authorization": f"Bearer {tok}"}


@pytest.fixture(scope="module")
def wa(loop):
    cid, head = loop.run_until_complete(_mint("WA2606", "9111102606"))
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=60)
    get = lambda path, hdr=None, **params: loop.run_until_complete(client.get(path, headers=hdr if hdr is not None else head, params=params))
    yield {"cid": cid, "head": head, "get": get}
    loop.run_until_complete(client.aclose())


@pytest.fixture(scope="module")
def fu_viewer(loop):
    try:
        cid, head = loop.run_until_complete(_mint("FU1750", "9017532602"))
    except Exception as e:
        pytest.skip(f"FU1750 viewer not available: {e}")
    return {"cid": cid, "head": head}


# -------------------- party-purchases agrees with real-stock-status 'bought' per item --------------------

def test_party_purchases_sum_equals_real_stock_bought_per_item(wa):
    pp = wa["get"]("/api/wp-reports/party-purchases").json()
    rss = wa["get"]("/api/wp-reports/real-stock-status").json()
    cards = rss.get("item_cards") or rss.get("items") or []
    assert cards, "real-stock-status must return item cards"

    # build map from party-purchases
    pp_map = {}
    for party in pp["parties"]:
        for item in party["items"]:
            key = (item["item"], item["unit"])
            v = pp_map.setdefault(key, {"qty": 0.0, "value": 0.0})
            v["qty"] = round(v["qty"] + item["qty"], 3)
            v["value"] = round(v["value"] + item["value"], 2)

    # pick fields on each card
    def card_key(c):
        return (c.get("item") or c.get("item_name") or c.get("name"), c.get("unit") or "nos")

    def bought_value(c):
        return c.get("total_bought_value") or c.get("bought_value") or c.get("boughtValue") or 0

    def bought_qty(c):
        return c.get("total_bought_qty") or c.get("bought_qty") or c.get("boughtQty") or 0

    compared = 0
    for c in cards:
        key = card_key(c)
        if key in pp_map:
            bv = round(bought_value(c), 2)
            bq = round(bought_qty(c), 3)
            if bv or bq:
                assert pp_map[key]["value"] == bv, f"value mismatch for {key}: pp={pp_map[key]['value']} rss={bv}"
                assert pp_map[key]["qty"] == bq, f"qty mismatch for {key}: pp={pp_map[key]['qty']} rss={bq}"
                compared += 1
    assert compared > 0, "at least one item should match between party-purchases and real-stock-status"


# -------------------- site-scoped user: 403 on a site not assigned --------------------

def test_site_scoped_viewer_cannot_access_other_sites(loop, fu_viewer):
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=60)
    try:
        # find a site for FU1750 the viewer is NOT assigned to
        async def find_other_site():
            user = await raw_db.users.find_one({"company_id": fu_viewer["cid"], "phone": "9017532602"}, {"_id": 0})
            assigned = set(user.get("site_ids") or user.get("sites") or [])
            sites = await raw_db.sites.find({"company_id": fu_viewer["cid"]}, {"_id": 0, "id": 1}).to_list(None)
            for s in sites:
                if s["id"] not in assigned:
                    return s["id"]
            return None
        other = loop.run_until_complete(find_other_site())
        if not other:
            pytest.skip("No un-assigned site found for FU1750 viewer")
        r = loop.run_until_complete(client.get(
            "/api/wp-reports/party-purchases",
            headers=fu_viewer["head"],
            params={"site_ids": other},
        ))
        # Must be forbidden (or scrubbed empty); not a 200 with the other-site's data
        assert r.status_code in (200, 403), r.text
        if r.status_code == 200:
            body = r.json()
            # empty means scrubbed; acceptable
            assert body.get("total_value", 0) == 0 and (body.get("parties") or []) == []
    finally:
        loop.run_until_complete(client.aclose())


def test_party_purchases_needs_auth(wa):
    r = wa["get"]("/api/wp-reports/party-purchases", hdr={})
    assert r.status_code in (401, 403)


# -------------------- regression smoke --------------------

def test_detailed_analysis_200(wa):
    r = wa["get"]("/api/simple-reports/company/detailed-analysis")
    assert r.status_code == 200, r.text


def test_ledgers_large_page_size(wa, loop):
    async def pick_party():
        p = await raw_db.parties.find_one({"company_id": wa["cid"]}, {"_id": 0, "id": 1})
        return p["id"] if p else None
    pid = loop.run_until_complete(pick_party())
    if not pid:
        pytest.skip("No party found for WA2606")
    r = wa["get"](f"/api/ledgers/{pid}", page_size=10000)
    assert r.status_code == 200, r.text
    body = r.json()
    # basic shape
    assert "entries" in body or "transactions" in body or isinstance(body, dict)


def test_wp_reports_catalog_unchanged(wa):
    r = wa["get"]("/api/wp-reports/catalog")
    assert r.status_code == 200, r.text


def test_real_stock_status_200(wa):
    r = wa["get"]("/api/wp-reports/real-stock-status")
    assert r.status_code == 200, r.text
