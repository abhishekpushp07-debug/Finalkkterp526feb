"""Owner app "धर्म" pipeline, Phase 2: every report group of the owner's list, the Universal Report door, rights, and read-only proof.
Read-only against the preview test companies. Run alone (not with other suites): logins are paced."""
import json
import time

import pytest
import requests
from auth_session_helper import BASE_URL, login_session

DOOR = f"{BASE_URL}/api/owner-app/v1"
SITE = BASE_URL + "/api"
OWNERS = {"FU": ("FU1750", "9017532522"), "JO": ("JO2026", "9000000201"), "ST": ("ST7301", "9111107301")}
SITE_USER, NO_ACCESS, ACCOUNTANT = ("FU1750", "9017532602"), ("JO2026", "9000000209"), ("JO2026", "9000000202")
GROUPS = ["current-status", "total-party-dues", "company-insights", "universal-report", "books", "ledgers", "p2", "pc", "subcontract", "work-programme", "govt-money", "employee-tracking",
          "global-history", "checking"]


@pytest.fixture(scope="module")
def owner():
    return login_session(*OWNERS["ST"])


@pytest.fixture(scope="module")
def owners():
    return {key: login_session(*who) for key, who in OWNERS.items()}


@pytest.fixture(scope="module")
def site_user():
    return login_session(*SITE_USER)


@pytest.fixture(scope="module")
def no_access():
    return login_session(*NO_ACCESS)


@pytest.fixture(scope="module")
def accountant():
    return login_session(*ACCOUNTANT)


def get(session, path, **params):
    for _ in range(4):   # 423 = the company is being saved right now: the website's own short wait
        answer = session.get(DOOR + path, params=params, timeout=180)
        if answer.status_code != 423:
            return answer
        time.sleep(2)
    return answer


def web(session, path, **params):
    return session.get(SITE + path, params=params, timeout=180)


def tiles(section, block=0):
    return {t["label"]: t["value"] for t in [x for x in section["blocks"] if x["type"] == "tiles"][block]["items"]}


def catalog_of(session):
    return {r["id"]: r for g in get(session, "/catalog").json()["groups"] for r in g["reports"]}


def test_every_group_of_the_owners_list_is_built(owner):
    groups = get(owner, "/catalog").json()["groups"]
    assert [g["key"] for g in groups] == GROUPS and all(g["reports"] for g in groups)
    reports = [r for g in groups for r in g["reports"]]
    assert len(reports) == 60 and all(r["built"] and r["available"] for r in reports)   # 55 + S9 Subcontract + Work Programme (2026-12-03)
    assert {r["door"] for r in reports} == {"reports", "universal"} and [r["id"] for r in reports if r["door"] == "universal"] == ["universal-report"]


def test_every_top_report_opens_for_the_owner(owner):
    for report in [r for r in catalog_of(owner).values() if not r["level_of"] and r["door"] == "reports"]:
        params = {}
        for f in [f for f in report["filters"] if f["required"]]:
            params[f["key"]] = get(owner, f"/lists/{f['list']}", limit=5).json()["items"][0]["id"]
        answer = get(owner, f"/reports/{report['id']}", **params)
        assert answer.status_code == 200, (report["id"], answer.text[:200])
        body = answer.json()
        assert body["report"]["id"] == report["id"] and body["blocks"] and "applied" in body and body["levels"] == report["levels"], report["id"]


def test_report_check_is_ok_in_all_three_companies(owners):
    for key, session in owners.items():
        body = get(session, "/check").json()
        bad = [(r["report"]["id"], c["name"], c["left"], c["right"]) for r in body["reports"] for c in r["checks"] if not c["ok"]]
        closed = [(r["report"]["id"], r["error"]) for r in body["reports"] if not r["opens"]]
        assert body["ok"] and not bad and not closed and len(body["reports"]) == 35, (key, bad, closed)   # 31 + S9 report and cards + Real Stock Status, Work Programme
        assert all(r["checks"] for r in body["reports"]), key   # every report has its own tie to the website


def test_rights_are_the_websites(no_access, accountant, site_user):
    assert {g["key"] for g in get(no_access, "/catalog").json()["groups"] if g["reports"]} == {"employee-tracking"}   # own time and score: every signed-in person
    assert set(catalog_of(no_access)) == {"employee-tracking.me", "employee-tracking.score", "employee-tracking.day", "employee-tracking.activity"}
    for report in ("dues-advance-book", "bank-book", "tds-register", "employee-tracking", "employee-tracking.team", "global-history", "checking", "universal-report", "pc.register"):
        assert get(no_access, f"/reports/{report}").status_code == 403, report
    mine = catalog_of(accountant)
    assert not {"universal-report", "global-history", "checking", "employee-tracking", "employee-tracking.team"} & set(mine) and "bank-book" in mine and "tds-register" in mine
    for report in ("universal-report", "global-history", "checking", "employee-tracking.team", "employee-tracking.weekly"):
        assert get(accountant, f"/reports/{report}").status_code == 403, report
    limited = catalog_of(site_user)
    assert "company-insights" not in limited and "current-status" in limited and "checking" in limited   # the website refuses Company Insights to a site-limited person
    assert get(site_user, "/reports/company-insights").status_code == 403


def test_wrong_asks_get_a_clear_line(owner):
    assert get(owner, "/reports/bank-book", nope="1").status_code == 400
    assert get(owner, "/reports/no-such-report").status_code == 404
    empty = get(owner, "/reports/ledger").json()   # a ledger waits for an Individual, as the website's screen does: a line, no figure
    assert [x["type"] for x in empty["blocks"]] == ["note"]
    assert get(owner, "/reports/salary-tds-pending", month="2026-13").status_code == 400
    assert get(owner, "/reports/employee-tracking", day="2099-01-01").status_code == 400
    assert "detail" in get(owner, "/reports/tds-register", quarter="Q9").json()


def test_no_write_door(owner):
    for method in ("post", "put", "patch", "delete"):
        for path in ("/reports/checking", "/reports/global-history", "/reports/bank-book", "/check", "/catalog", "/lists/sites", "/universal/options", "/universal/views"):
            assert getattr(owner, method)(DOOR + path, json={}, timeout=60).status_code in (404, 405), (method, path)
    for path in ("/checking/open", "/checking/verify", "/universal/views", "/universal/usual-order", "/salary-tds/deposits"):
        assert owner.post(DOOR + path, json={}, timeout=60).status_code in (404, 405), path


def test_books_tie_to_the_website(owner):
    book = get(owner, "/reports/dues-advance-book").json()
    site = web(owner, "/dues-advance-book").json()
    shown = tiles(book)
    assert abs(shown["Kul Dues · humein dena hai"] - site["summary"]["dues"]) < 0.005 and abs(shown["Kul Advance · unse lena hai"] - site["summary"]["advance"]) < 0.005
    assert shown["Kitne individuals par dues"] == site["summary"]["dues_count"]
    for report in ("bank-book", "cash-day-book", "audit-book", "loan-interest", "site-cost"):
        check = get(owner, f"/check/{report}").json()
        assert check["opens"] and check["ok"], (report, [c for c in check["checks"] if not c["ok"]], check["error"])


def test_ledger_of_every_individual_type(owner):
    types = get(owner, "/lists/party-types").json()["items"]
    assert len(types) >= 5
    opened = 0
    for kind in types:
        people = get(owner, "/lists/parties", type=kind["id"], limit=1).json()["items"]
        if not people:
            continue
        answer = get(owner, "/reports/ledger", party=people[0]["id"])
        assert answer.status_code == 200, (kind["id"], answer.text[:200])
        assert answer.json()["blocks"], kind["id"]
        opened += 1
    assert opened >= 5
    assert get(owner, "/check/ledger").json()["ok"] and get(owner, "/check/lender-statements").json()["ok"]


def test_p2_and_pc_views(owner):
    for report in ("p2.deal-summary", "p2.pending", "p2.receipts", "p2.commission-cost", "pc.register", "pc.site-wise", "pc.officer-wise", "pc.summary"):
        assert get(owner, f"/reports/{report}").status_code == 200, report
        check = get(owner, f"/check/{report}").json()
        assert check["opens"] and check["ok"], (report, check)


def test_government_money_ties_to_the_website(owner):
    shown = tiles(get(owner, "/reports/tds-register", quarter="FY").json())
    fy = next(f["value"] for f in get(owner, "/reports/tds-register", quarter="FY").json()["applied"]["filters"] if f["key"] == "fy")
    site = web(owner, "/reports/tds-register", fy=fy, quarter="FY").json()["tiles"]
    assert abs(shown["Individual TDS cut"] - site["tds"]) < 0.005 and abs(shown["Individual TDS to deposit"] - site["to_deposit"]) < 0.005
    assert abs(shown["Individual TDS deposited"] - site["deposited"]) < 0.005 and abs(shown["Govt TDS"] - site["govt_tds"]) < 0.005
    pending = web(owner, "/salary-tds/pending").json()
    assert abs(tiles(get(owner, "/reports/salary-tds-pending").json())["Salary TDS to deposit"] - pending["total"]) < 0.005
    tax = web(owner, "/reports/financial/tax-summary", period="fy").json()["sections"]["summary"]
    assert abs(tiles(get(owner, "/reports/tax-summary").json())["GST on purchases"] - tax["recorded_purchase_tax"]) < 0.005
    one = get(owner, "/lists/sites", limit=1).json()["items"][0]["id"]
    assert get(owner, "/reports/tds-register", sites=one).status_code == 200
    page = get(owner, "/reports/tds-register", quarter="FY", tab="individuals", table="individuals", offset=100).json()
    table = next(x for x in page["blocks"] if x["type"] == "table")
    assert table["page"]["offset"] == 100 and len(table["rows"]) == min(100, max(0, table["page"]["total"] - 100))


def test_employee_tracking_is_the_websites(owner, accountant):
    day = get(owner, "/reports/employee-tracking").json()
    table = next(x for x in day["blocks"] if x["type"] == "table")
    person = table["rows"][0]["_open"]
    assert get(owner, f"/reports/{person['report']}", **person["params"]).status_code == 200
    someone = person["params"]["user"]
    assert get(accountant, "/reports/employee-tracking.me").status_code == 200 and get(accountant, "/reports/employee-tracking.score").status_code == 200
    assert get(accountant, "/reports/employee-tracking.day", user=someone, day=person["params"]["day"]).status_code == 403   # only one's own day
    assert get(accountant, "/reports/employee-tracking.activity", user=someone, day=person["params"]["day"]).status_code == 403
    assert get(accountant, "/reports/employee-tracking.checks", user=someone, day=person["params"]["day"]).status_code == 403
    for report in ("employee-tracking", "employee-tracking.team", "employee-tracking.weekly", "employee-tracking.score"):
        assert get(owner, f"/check/{report}").json()["ok"], report


def test_global_history_is_safe_and_paged(owner, site_user):
    first = get(owner, "/reports/global-history", limit=5).json()
    site = web(owner, "/global-audit", limit=5).json()
    table = next(x for x in first["blocks"] if x["type"] == "table")
    assert len(table["rows"]) == len(site["events"]) and len(first["entities"]) == len(table["rows"])
    text = json.dumps(first).lower()
    assert not [word for word in ("old_values", "new_values", "pin_hash", "password_hash") if word in text]
    assert table["page"]["more"] and table["page"]["after"]
    second = get(owner, "/reports/global-history", limit=5, **table["page"]["after"]).json()
    later = next(x for x in second["blocks"] if x["type"] == "table")
    assert not {r["entity"] for r in table["rows"]} & {r["entity"] for r in later["rows"]}
    assert get(site_user, "/reports/global-history").status_code == 403


def test_checking_dashboard_is_read_only_and_ties(owner):
    before = web(owner, "/checking/pending", light="true").json()
    board = get(owner, "/reports/checking").json()
    after = web(owner, "/checking/pending", light="true").json()
    assert before["total"] == after["total"] and [(t["key"], t["count"]) for t in before["types"]] == [(t["key"], t["count"]) for t in after["types"]]
    tabs = tiles(board)
    assert tabs["All Pending"] == sum(1 for e in after["entries"] if e.get("checked_status") == "unchecked")
    assert tabs["2nd Opinion"] == sum(1 for e in after["entries"] if e.get("checked_status") == "flagged")
    flagged = get(owner, "/reports/checking", view="flagged").json()
    listed = next((x for x in flagged["blocks"] if x["type"] == "table" and x["title"] != "Type-wise"), None)
    assert (listed["page"]["total"] if listed else 0) == tabs["2nd Opinion"]
    text = json.dumps(board)
    links = [t["open"]["report"] for t in board["blocks"][1]["items"]] + [r["_open"]["report"] for x in board["blocks"] if x["type"] == "table" for r in x["rows"] if r.get("_open")]
    assert links and set(links) == {"checking"} and "entry_id" not in text   # every link stays on the dashboard: no entry is opened for review from the app


def test_universal_report_door(owner, accountant):
    options = get(owner, "/universal/options").json()
    assert [k["key"] for k in options["books"]] == ["whole", "finance", "site", "stock", "party"] and len(options["chapters"]) == 14
    assert [u["id"] for u in options["units"]] == ["exact"] and [c["key"] for c in options["compare"]] == ["month", "quarter", "year", "custom"]
    assert get(accountant, "/universal/options").status_code == 403
    state = {**options["empty_state"], "sections": ["summary"], "unit": "lakh"}
    assert owner.post(DOOR + "/universal/estimate", json=state, timeout=120).json()["pages"] == owner.post(SITE + "/universal-report/estimate", json=state, timeout=120).json()["pages"]
    job = owner.post(DOOR + "/universal/books", json=state, timeout=120).json()
    for _ in range(80):
        job = get(owner, f"/universal/books/{job['id']}").json()
        if job["status"] in ("done", "failed"):
            break
        time.sleep(1.5)
    assert job["status"] == "done" and job["state"] == state and [s["key"] for s in job["sections"]] == ["summary"]
    mine = get(owner, f"/universal/books/{job['id']}/chapters/summary").json()
    theirs = web(owner, f"/universal-report/jobs/{job['id']}/sections/summary").json()
    assert {k: v for k, v in mine.items() if k not in ("pipeline", "guide_version")} == theirs
    assert get(owner, f"/universal/books/{job['id']}/outline").json()["chapters"] == web(owner, f"/universal-report/jobs/{job['id']}/outline").json()
    assert get(owner, "/universal/books/not-a-book").status_code == 404
    assert owner.post(DOOR + "/universal/books", json={**state, "compare": "custom"}, timeout=120).status_code == 400
    assert get(accountant, f"/universal/books/{job['id']}").status_code == 403


def test_website_numbers_do_not_move(owners):
    for key, session in owners.items():
        before = [web(session, "/dues-advance-book").json()["summary"], web(session, "/dashboard/company-report/current_status_v1").json()["company_totals"],
                  web(session, "/checking/pending", light="true").json()["total"]]
        for report in ("dues-advance-book", "bank-book", "audit-book", "tds-register", "tax-summary", "employee-tracking", "global-history", "checking", "universal-report"):
            assert get(session, f"/reports/{report}").status_code == 200, (key, report)
        after = [web(session, "/dues-advance-book").json()["summary"], web(session, "/dashboard/company-report/current_status_v1").json()["company_totals"],
                 web(session, "/checking/pending", light="true").json()["total"]]
        assert before == after, key


def test_door_needs_a_sign_in():
    for path in ("/reports/bank-book", "/reports/global-history", "/universal/options", "/check"):
        assert requests.get(DOOR + path, timeout=60).status_code == 401, path
