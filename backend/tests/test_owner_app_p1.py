"""Owner app "धर्म" pipeline, Phase 1: catalog, global lists, Current Status, Total Party Dues, Report check.
Read-only against the preview test companies. Run alone (not with other suites): logins are paced."""
import pytest

from auth_session_helper import BASE_URL, login_session

DOOR = f"{BASE_URL}/api/owner-app/v1"
OWNER, SITE_USER, NO_ACCESS = ("FU1750", "9017532522"), ("FU1750", "9017532602"), ("JO2026", "9000000209")
STATUS = f"{BASE_URL}/api/dashboard/company-report/current_status_v1"
DUES = f"{BASE_URL}/api/simple-reports/company/total-party-dues"


@pytest.fixture(scope="module")
def owner():
    return login_session(*OWNER)


@pytest.fixture(scope="module")
def site_user():
    return login_session(*SITE_USER)


@pytest.fixture(scope="module")
def no_access():
    return login_session(*NO_ACCESS)


def get(session, path, **params):
    return session.get(DOOR + path, params=params, timeout=120)


def tiles(section):
    return {t["label"]: t["value"] for block in section["blocks"] if block["type"] == "tiles" for t in block["items"]}


def test_version_and_catalog(owner):
    version = get(owner, "/version").json()
    assert version["pipeline"] == "owner-app/v1" and version["guide_version"] and version["person"]["owner"] is True
    catalog = get(owner, "/catalog").json()
    ids = {r["id"] for g in catalog["groups"] for r in g["reports"]}
    assert {"current-status", "current-status.entries", "total-party-dues", "total-party-dues.type", "total-party-dues.party"} <= ids
    report = next(r for g in catalog["groups"] for r in g["reports"] if r["id"] == "current-status")
    assert [f["key"] for f in report["filters"]] == ["sites", "date_from", "date_to"] and report["levels"][0] == "Company"
    assert {"sites", "party-types", "parties", "items", "item-categories", "budget-heads", "bank-accounts", "cash-wallets", "users", "modules"} <= {x["key"] for x in catalog["lists"]}


def test_door_needs_a_sign_in():
    import requests
    assert requests.get(DOOR + "/catalog", timeout=60).status_code == 401
    assert requests.get(DOOR + "/reports/current-status", headers={"Authorization": "Bearer nope"}, timeout=60).status_code == 401


def test_rights_are_the_websites(no_access, site_user, owner):
    # Phase 2: "Mera samay" and "Mahine ka score" are open to every signed-in person on the website, so they are the only group here.
    assert [g["key"] for g in get(no_access, "/catalog").json()["groups"] if g["reports"]] == ["employee-tracking"]
    assert get(no_access, "/reports/current-status").status_code == 403
    assert get(no_access, "/reports/total-party-dues").status_code == 403
    assert get(no_access, "/lists/sites").status_code == 403
    mine = [s["name"] for s in get(site_user, "/lists/sites").json()["items"]]
    assert len(mine) == 1 and len(get(owner, "/lists/sites").json()["items"]) > 1
    cards = get(site_user, "/reports/current-status").json()["entities"]
    assert [c["title"] for c in cards] == mine


@pytest.mark.parametrize("key,path,rows", [("sites", "/api/sites", "sites"), ("parties", "/api/parties", "data"), ("items", "/api/items", "data"),
                                           ("item-categories", "/api/masters/item-categories", "categories"), ("cash-wallets", "/api/roznamcha/wallets", "wallets")])
def test_list_is_the_websites_list(owner, key, path, rows):
    mine = get(owner, f"/lists/{key}", limit=200).json()
    theirs = owner.get(BASE_URL + path, params={"limit": 200}, timeout=120).json()
    assert [x["id"] for x in mine["items"]] == [x["id"] for x in theirs[rows]]
    page = theirs.get("page") if isinstance(theirs.get("page"), dict) else {}
    assert mine["total"] in (len(theirs[rows]), theirs.get("total"), page.get("total_count"))


def test_list_pages_and_searches(owner):
    first = get(owner, "/lists/parties", limit=2).json()
    assert len(first["items"]) == 2 and first["next"]
    second = get(owner, "/lists/parties", limit=2, after=first["next"]).json()
    assert second["items"] and not {x["id"] for x in first["items"]} & {x["id"] for x in second["items"]}
    lenders = get(owner, "/lists/parties", type="lender").json()["items"]
    assert lenders and all(x["type"] == "lender" for x in lenders)
    name = lenders[0]["name"]
    assert any(x["id"] == lenders[0]["id"] for x in get(owner, "/lists/parties", search=name[:6]).json()["items"])


def test_current_status_is_the_websites_number(owner):
    site = owner.get(STATUS, params={"site_id": "all"}, timeout=120).json()
    mine = get(owner, "/reports/current-status").json()
    g, head = site["company_totals"], tiles(mine)
    assert head["Current Status"] == (g.get("status_value") or 0) and head["Total Expense"] == (g.get("total_expense") or 0)
    assert head["Bill Value"] == g.get("total_bill_value") and head["Gross Received"] == g.get("gross_received")
    assert mine["applied"]["period"] == {"kind": "range", "from": site["filters"]["from_date"], "to": site["filters"]["to_date"], "text": mine["applied"]["period"]["text"]}
    for card, row in zip(mine["entities"], site["site_table"]):
        assert card["key"] == row["site_id"] and card["blocks"][0]["value"] == (row.get("status_value") or 0)


def test_current_status_site_and_date_filters(owner):
    sites = get(owner, "/lists/sites").json()["items"]
    one = sites[0]["id"]
    span = {"date_from": "2026-04-01", "date_to": "2026-06-30"}
    site = owner.get(STATUS, params={"site_id": one, "from_date": span["date_from"], "to_date": span["date_to"]}, timeout=120).json()
    mine = get(owner, "/reports/current-status", sites=one, **span).json()
    assert tiles(mine)["Current Status"] == (site["company_totals"].get("status_value") or 0)
    assert [c["key"] for c in mine["entities"]] == [one] and mine["applied"]["filters"][0]["text"] == sites[0]["name"]
    assert mine["applied"]["period"]["from"] == "2026-04-01" and mine["applied"]["period"]["to"] == "2026-06-30"


def test_entries_behind_a_tab(owner):
    card = next(b for b in get(owner, "/reports/current-status").json()["blocks"] if b["type"] == "tiles" and any(t.get("key") == "total_bill_value" for t in b["items"]))
    tab = next(t for t in card["items"] if t["key"] == "total_bill_value")
    drill = get(owner, f"/reports/{tab['open']['report']}", **tab["open"]["params"]).json()
    assert next(b for b in drill["blocks"] if b["type"] == "headline")["value"] == tab["value"]
    table = next(b for b in drill["blocks"] if b["type"] == "table")
    assert table["page"]["total"] >= len(table["rows"]) and not any(c["key"].endswith("_id") for c in table["columns"])


def test_total_party_dues_levels_add_up(owner):
    site = owner.get(DUES, timeout=120).json()
    mine = get(owner, "/reports/total-party-dues").json()
    table = next(b for b in mine["blocks"] if b["type"] == "table")
    assert table["total"]["dues"] == site["grand_total"]["dues"] and table["total"]["advance"] == site["grand_total"]["advance"]
    assert round(sum(r["dues"] for r in table["rows"]), 2) == site["grand_total"]["dues"]
    lender = next(r for r in table["rows"] if r["type"] == "Lender")
    kind = get(owner, f"/reports/{lender['_open']['report']}", **lender["_open"]["params"]).json()
    people = next(b for b in kind["blocks"] if b["type"] == "table")
    assert round(sum(-r["status"] for r in people["rows"] if r["remark"] == "DUE"), 2) == lender["dues"]
    assert all(round(r["principal"] + r["interest"] + r["other"], 2) == round(-r["status"], 2) for r in people["rows"] if r["remark"] == "DUE")
    person = get(owner, f"/reports/{people['rows'][0]['_open']['report']}", **people["rows"][0]["_open"]["params"]).json()
    assert person["title"] == people["rows"][0]["party"] and person["entities"]


def test_total_party_dues_filters(owner):
    one = get(owner, "/reports/total-party-dues", party_types="lender").json()
    site = owner.get(DUES, params={"party_types": "lender"}, timeout=120).json()
    assert next(b for b in one["blocks"] if b["type"] == "table")["total"]["dues"] == site["grand_total"]["dues"]
    assert one["applied"]["filters"][0]["text"] == "Lender" and one["applied"]["period"]["kind"] == "as_of"


def test_report_check_is_ok(owner):
    body = get(owner, "/check").json()
    assert body["ok"] is True and {r["report"]["id"] for r in body["reports"]} >= {"current-status", "total-party-dues"}
    assert all(r["opens"] and r["checks"] and all(c["ok"] for c in r["checks"]) for r in body["reports"])


@pytest.mark.parametrize("path,params,status,word", [
    ("/reports/nope", {}, 404, "No such report"), ("/lists/nope", {}, 404, "No such list"),
    ("/reports/current-status", {"date_from": "31-12-2026"}, 400, "YYYY-MM-DD"), ("/reports/current-status", {"bogus": "1"}, 400, "Unknown filter"),
    ("/reports/current-status", {"sites": "not-a-site"}, 400, "not in your list"), ("/reports/current-status.entries", {"field": "hack"}, 400, "choose one of"),
    ("/reports/current-status", {"date_from": "2026-12-01", "date_to": "2026-01-01"}, 400, "could not be read"), ("/lists/sites", {"x": "1"}, 400, "Unknown list filter"),
    ("/reports/total-party-dues.party", {"type": "lender", "party": "zzz"}, 400, "not in the list")])
def test_a_broken_ask_gets_a_plain_line(owner, path, params, status, word):
    answer = get(owner, path, **params)
    assert answer.status_code == status and word in answer.json()["detail"]


def test_pipeline_only_reads(owner):
    """The website's own numbers are the same before and after the pipeline is used; the door has no address that writes a record."""
    before = (owner.get(STATUS, params={"site_id": "all"}, timeout=120).json()["company_totals"], owner.get(DUES, timeout=120).json()["grand_total"])
    for path in ("/reports/current-status", "/reports/total-party-dues", "/check", "/catalog", "/lists/parties"):
        assert get(owner, path).status_code == 200
    after = (owner.get(STATUS, params={"site_id": "all"}, timeout=120).json()["company_totals"], owner.get(DUES, timeout=120).json()["grand_total"])
    assert before == after
    for method in ("post", "put", "delete", "patch"):
        assert getattr(owner, method)(DOOR + "/reports/current-status", timeout=60).status_code in (403, 405)
