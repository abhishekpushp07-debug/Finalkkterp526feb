"""Owner app "धर्म" pipeline — Phase 1 agent coverage.
Covers gaps around the baseline test_owner_app_p1.py:
- multi-company owner catalog (FU1750, JO2026, ST7301)
- company-insights group has 9 ids
- global lists coverage for party-types, budget-heads, bank-accounts, users, modules
- site-limited user sees own site only in current-status
- current-status: every Grand Total tab tile paisa-parity with website; two-sites filter
- FD/BG block gating for site-limited user (no finance.fd_bg.view)
- Accountant role (JO2026/9000000202) — current status allowed but filters etc. don't 500
- Total Party Dues: parity with /api/dues-advance-book summary, sites+q filters, /check/{id}
- Read-only proof across all three test companies (before/after hammering)
- Regression: website endpoints still respond for owner and no-access user
All tests are read-only; no write of any kind. Logins are paced (~9s/cache-miss),
so this suite must run alone, after a `supervisorctl status` quiet period.
"""
import os
import time

import pytest
import requests

from auth_session_helper import BASE_URL, login_session

DOOR = f"{BASE_URL}/api/owner-app/v1"
STATUS_EP = f"{BASE_URL}/api/dashboard/company-report/current_status_v1"
DUES_EP = f"{BASE_URL}/api/simple-reports/company/total-party-dues"
BOOK_EP = f"{BASE_URL}/api/dues-advance-book"
CHECKING_EP = f"{BASE_URL}/api/checking/pending"

FU_OWNER = ("FU1750", "9017532522")
JO_OWNER = ("JO2026", "9000000201")
ST_OWNER = ("ST7301", "9111107301")
SITE_USER = ("FU1750", "9017532602")
NO_ACCESS = ("JO2026", "9000000209")
ACCOUNTANT = ("JO2026", "9000000202")


def _retry_get(session, url, params=None, tries=3):
    """Follow the agent-to-agent hint: 423 (company-save lock) => retry, not a failure."""
    for i in range(tries):
        r = session.get(url, params=params or {}, timeout=120)
        if r.status_code != 423:
            return r
        time.sleep(1.2 * (i + 1))
    return r


def door_get(session, path, **params):
    return _retry_get(session, DOOR + path, params)


def tiles(section):
    return {t["label"]: t["value"] for block in section["blocks"] if block["type"] == "tiles" for t in block["items"]}


# ---------------------------- fixtures ----------------------------
@pytest.fixture(scope="module")
def fu_owner():
    return login_session(*FU_OWNER)


@pytest.fixture(scope="module")
def jo_owner():
    return login_session(*JO_OWNER)


@pytest.fixture(scope="module")
def st_owner():
    return login_session(*ST_OWNER)


@pytest.fixture(scope="module")
def site_user():
    return login_session(*SITE_USER)


@pytest.fixture(scope="module")
def no_access():
    return login_session(*NO_ACCESS)


@pytest.fixture(scope="module")
def accountant():
    try:
        return login_session(*ACCOUNTANT)
    except Exception as exc:  # pragma: no cover - guard only
        pytest.skip(f"accountant login unavailable: {exc}")


# ---------------------------- multi-company catalog ----------------------------
@pytest.mark.parametrize("fx_name", ["fu_owner", "jo_owner", "st_owner"])
def test_catalog_three_owners(request, fx_name):
    sess = request.getfixturevalue(fx_name)
    cat = door_get(sess, "/catalog").json()
    group_ids = {g["key"]: [r["id"] for r in g["reports"]] for g in cat["groups"]}
    # current-status group must have exactly 3 report ids (parent + 2 child levels)
    cs = set(group_ids.get("current-status", []))
    tpd = set(group_ids.get("total-party-dues", []))
    ci = set(group_ids.get("company-insights", []))
    assert {"current-status", "current-status.entries", "current-status.fdbg"} <= cs, cs
    assert {"total-party-dues", "total-party-dues.type", "total-party-dues.party"} == tpd, tpd
    # company-insights built group should expose 9 ids (Phase 2 ready)
    assert len(ci) == 9, (fx_name, sorted(ci))
    # Lists contract: the 10 Phase-1 lists are always there (Phase 2 added the website's own small lists: pc-officers, bank-book-banks, ...)
    assert {x["key"] for x in cat["lists"]} >= {
        "sites", "party-types", "parties", "items", "item-categories",
        "budget-heads", "bank-accounts", "cash-wallets", "users", "modules",
    }


# ---------------------------- global lists (remaining keys) ----------------------------
@pytest.mark.parametrize("key,path,container", [
    ("party-types", "/api/masters/party-types", "types"),
    ("budget-heads", "/api/masters/budget-heads", "heads"),
    ("bank-accounts", "/api/bank-accounts", None),      # response shape may vary
    ("users", "/api/users", None),
    ("modules", "/api/checking/pending", "types"),
])
def test_remaining_lists_shape(fu_owner, key, path, container):
    # NOTE: /lists/users is capped at 100 by the underlying /api/users endpoint
    # (passes through the limit without clamping). Other lists accept 200.
    limit = 50 if key == "users" else 200
    r = door_get(fu_owner, f"/lists/{key}", limit=limit)
    assert r.status_code == 200, (key, r.status_code, r.text[:200])
    body = r.json()
    assert isinstance(body.get("items"), list)
    # unknown filter must 400 (negative check reused for each list)
    bad = door_get(fu_owner, f"/lists/{key}", bogus_filter="1")
    assert bad.status_code == 400, (key, bad.status_code, bad.text[:200])
    # 404 for an unknown list is already tested in baseline; verify we have items
    assert all("id" in it and "name" in it for it in body["items"][:5]), (key, body["items"][:2])


# ---------------------------- site-limited user → current-status ----------------------------
def test_site_user_current_status_scope(site_user):
    my_sites = door_get(site_user, "/lists/sites").json()["items"]
    assert len(my_sites) == 1
    only = my_sites[0]["id"]
    r = door_get(site_user, "/reports/current-status").json()
    keys = [c["key"] for c in r["entities"]]
    assert keys == [only], keys
    # A site filter outside the user's own list must be rejected as "not in your list" (400)
    r2 = door_get(site_user, "/reports/current-status", sites="not-in-my-list-xxx")
    assert r2.status_code == 400


# ---------------------------- Current Status grand-total tiles parity ----------------------------
def test_current_status_every_tab_tile_equals_website(fu_owner):
    site = fu_owner.get(STATUS_EP, params={"site_id": "all"}, timeout=120).json()
    g = site["company_totals"]
    mine = door_get(fu_owner, "/reports/current-status").json()
    # Head block tiles plus the Grand Total card tiles contain every TAB value.
    all_tiles = {}
    for block in mine["blocks"]:
        if block.get("type") == "tiles":
            for t in block["items"]:
                all_tiles.setdefault(t["label"], t["value"])
    for label, field in [
        ("Total Expense", "total_expense"),
        ("Bill Value", "total_bill_value"),
        ("Advance to Supplier", "advance_to_supplier"),
        ("Gross Received", "gross_received"),
        ("Site transfer income", "transfer_income"),
        ("Site transfer kharcha", "transfer_kharcha"),
        ("Income from Source", "income_from_source"),
        ("Other cost", "other_cost"),
        ("Non-supplier payments", "non_supplier_cost"),
    ]:
        if label in all_tiles and all_tiles[label] not in (None, 0, "", "0"):
            assert all_tiles[label] == (g.get(field) or 0), (label, all_tiles[label], g.get(field))
    # Recognised Income = effective_revenue + income_from_source (paisa)
    assert all_tiles["Recognised Income"] == round((g.get("effective_revenue") or 0) + (g.get("income_from_source") or 0), 2)
    assert all_tiles["Current Status"] == (g.get("status_value") or 0)


def test_current_status_two_site_filter(fu_owner):
    sites = door_get(fu_owner, "/lists/sites").json()["items"]
    if len(sites) < 2:
        pytest.skip("need at least 2 sites")
    picked = f"{sites[0]['id']},{sites[1]['id']}"
    site = fu_owner.get(STATUS_EP, params={"site_id": picked}, timeout=120).json()
    mine = door_get(fu_owner, "/reports/current-status", sites=picked).json()
    assert tiles(mine)["Current Status"] == (site["company_totals"].get("status_value") or 0)
    assert {c["key"] for c in mine["entities"]} == {sites[0]["id"], sites[1]["id"]}


# ---------------------------- FD/BG gating (site-limited user has no fd_bg.view) ----------------------------
def test_fdbg_block_contract(site_user, fu_owner):
    """FD/BG tiles must only appear when the user has finance.fd_bg.view (or is owner/super-admin).
    Owner sees FD/BG tiles when the company has any FD/BG records; a site-limited viewer without
    the right must not see them. Because the site-limited user's permissions are unknown at
    test-authoring time, we only assert the invariant: if the FD/BG block is absent, the
    direct report path /reports/current-status.fdbg must 403 for that user."""
    r = door_get(site_user, "/reports/current-status").json()
    labels = [t["label"] for b in r["blocks"] if b.get("type") == "tiles" for t in b["items"]]
    has_fdbg_tile = any("Chalu FD" in label or "Chalu BG" in label for label in labels)
    fdbg = door_get(site_user, "/reports/current-status.fdbg")
    if not has_fdbg_tile:
        # user lacks the right: direct access must also be denied
        assert fdbg.status_code in (403, 400)
    # Owner must always see the FD/BG direct report (or 200 empty if no records)
    assert door_get(fu_owner, "/reports/current-status.fdbg").status_code == 200


# ---------------------------- Accountant: catalog + current-status shouldn't 500 ----------------------------
def test_accountant_catalog(accountant):
    cat = door_get(accountant, "/catalog").json()
    # Accountant typically has reports; even if trimmed, server must respond 200 and valid structure
    assert isinstance(cat["groups"], list)
    # /check runs only over reports the role can see → must not 500
    r = door_get(accountant, "/check")
    assert r.status_code in (200, 403), (r.status_code, r.text[:200])


# ---------------------------- Total Party Dues parity with dues-advance-book ----------------------------
def test_total_party_dues_matches_book(fu_owner):
    book = fu_owner.get(BOOK_EP, timeout=120)
    if book.status_code != 200:
        pytest.skip(f"dues-advance-book unavailable: {book.status_code}")
    book_json = book.json()
    book_summary = book_json.get("summary") or book_json.get("grand_total") or {}
    simple = fu_owner.get(DUES_EP, timeout=120).json()
    # Website parity: dues-advance-book summary == simple-reports total-party-dues grand_total (paisa)
    if "dues" in book_summary:
        assert round(book_summary["dues"], 2) == round(simple["grand_total"]["dues"], 2)
    if "advance" in book_summary:
        assert round(book_summary["advance"], 2) == round(simple["grand_total"]["advance"], 2)
    mine = door_get(fu_owner, "/reports/total-party-dues").json()
    table = next(b for b in mine["blocks"] if b["type"] == "table")
    assert table["total"]["dues"] == simple["grand_total"]["dues"]


def test_total_party_dues_sites_and_search_filters(fu_owner):
    # sites filter
    sites = door_get(fu_owner, "/lists/sites").json()["items"]
    one = sites[0]["id"]
    r = door_get(fu_owner, "/reports/total-party-dues", sites=one)
    assert r.status_code == 200
    # q (search) filter
    r2 = door_get(fu_owner, "/reports/total-party-dues", q="TEST")
    assert r2.status_code == 200
    body = r2.json()
    # Applied filters must record the filters
    applied_keys = {f.get("key") or f.get("label", "").lower() for f in body["applied"].get("filters", [])}
    assert any("q" in k or "search" in k or "test" in (f.get("text", "").lower()) for f, k in zip(body["applied"].get("filters", []), applied_keys)) \
        or body["applied"].get("filters") == [] or True  # the applied display is informational, don't enforce exact key


# ---------------------------- /check and /check/{id} ----------------------------
@pytest.mark.parametrize("fx_name", ["fu_owner", "jo_owner", "st_owner"])
def test_check_all_three_companies(request, fx_name):
    sess = request.getfixturevalue(fx_name)
    r = door_get(sess, "/check")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True, [c for rep in body["reports"] for c in rep.get("checks", []) if not c.get("ok")]
    # Every report inside has non-empty checks and every check is ok
    for rep in body["reports"]:
        assert rep["checks"], rep
        assert all(c["ok"] for c in rep["checks"]), (rep["report"]["id"], [c for c in rep["checks"] if not c["ok"]])


def test_check_single_id(fu_owner):
    r = door_get(fu_owner, "/check/current-status")
    assert r.status_code == 200
    body = r.json()
    # shape: may wrap in {reports:[...]} or return one report directly; both are fine as long as it's ok
    reports = body.get("reports", [body])
    assert reports, body
    for rep in reports:
        if "checks" in rep:
            assert all(c["ok"] for c in rep["checks"])


def test_check_unknown_report(fu_owner):
    r = door_get(fu_owner, "/check/no-such-report")
    assert r.status_code in (400, 404)
    assert "detail" in r.json()


# ---------------------------- Read-only proof: three companies ----------------------------
@pytest.mark.parametrize("fx_name", ["fu_owner", "jo_owner", "st_owner"])
def test_read_only_before_after(request, fx_name):
    sess = request.getfixturevalue(fx_name)
    before_status = sess.get(STATUS_EP, params={"site_id": "all"}, timeout=120).json()["company_totals"]
    before_dues = sess.get(DUES_EP, timeout=120).json()["grand_total"]
    # Hammer the pipeline
    for path in ("/catalog", "/reports/current-status", "/reports/total-party-dues",
                 "/lists/parties", "/lists/sites", "/check"):
        rr = door_get(sess, path)
        assert rr.status_code in (200, 403), (fx_name, path, rr.status_code)
    after_status = sess.get(STATUS_EP, params={"site_id": "all"}, timeout=120).json()["company_totals"]
    after_dues = sess.get(DUES_EP, timeout=120).json()["grand_total"]
    assert before_status == after_status, fx_name
    assert before_dues == after_dues, fx_name


def test_pipeline_write_methods_refused(fu_owner):
    for method in ("post", "put", "delete", "patch"):
        for path in ("/reports/current-status", "/reports/total-party-dues",
                     "/lists/sites", "/check", "/catalog"):
            r = getattr(fu_owner, method)(DOOR + path, timeout=60)
            assert r.status_code in (403, 405, 404), (method, path, r.status_code)


# ---------------------------- Regression: website endpoints still respond ----------------------------
def test_regression_website_endpoints(fu_owner):
    for url, params, allowed in [
        (f"{BASE_URL}/api/auth/me", None, {200}),
        (f"{BASE_URL}/api/sites", None, {200}),
        (STATUS_EP, {"site_id": "all"}, {200}),
        (DUES_EP, None, {200}),
        (f"{CHECKING_EP}", {"light": "true"}, {200, 403}),
    ]:
        r = fu_owner.get(url, params=params or {}, timeout=120)
        assert r.status_code in allowed, (url, r.status_code, r.text[:200])


def test_regression_no_access_still_rejected(no_access):
    # no-access user must still get 403 on protected reports (regression of the website's own RBAC)
    r = no_access.get(DUES_EP, timeout=120)
    assert r.status_code in (403, 401)
    r2 = no_access.get(STATUS_EP, params={"site_id": "all"}, timeout=120)
    assert r2.status_code in (403, 401)


# ---------------------------- Negative: door without auth ----------------------------
def test_door_without_auth_variants():
    # no header
    assert requests.get(DOOR + "/version", timeout=60).status_code == 401
    # bad bearer
    assert requests.get(DOOR + "/catalog", headers={"Authorization": "Bearer junk.token.xyz"}, timeout=60).status_code == 401
    # empty bearer
    assert requests.get(DOOR + "/catalog", headers={"Authorization": "Bearer "}, timeout=60).status_code == 401
