"""Owner 2026-12-14: the phone gets the first 50 reports (with their levels and "दिखाओ" forms); every other built report is kept for later.
5.2 (2026-12-16): + the Naye 25 in Home's own box (Important first, the app's 2nd story); Check everything stays the first 50.
5.5 (2026-12-17): + the Aur kaam 30, more groups of that box."""
from owner_app import check, first50, home, naye, registry

OWNER = {"is_owner": True, "permission_keys": []}


def test_fifty_unique_built_and_home_inside() -> None:
    reports = registry.REPORTS
    assert len(first50.FIRST_50) == 50 == len(set(first50.FIRST_50))
    assert all((reports.get(k) or {}).get("read") and not reports[k].get("child_of") for k in (*first50.FIRST_50, *first50.FORMS))
    assert not set(first50.FIRST_50) & first50.FORMS
    assert {first50.root(reports, k) for k in home.ON_HOME} <= set(first50.FIRST_50)


def test_catalog_more_and_later() -> None:
    groups = registry.catalog(OWNER)
    rows = [r for g in groups for r in g["reports"]]
    tops = [r["id"] for r in rows if not r["level_of"]]
    assert sorted(tops) == sorted(first50.PHONE) and len(tops) == 105
    assert all(first50.root(registry.REPORTS, r["id"]) in first50.PHONE for r in rows)
    shown = {r["id"]: [f["id"] for f in r["dikhao"]] for r in rows}
    assert shown["full.financial.payments-analysis"][:2] == ["quick.payments.summary", "quick.payments.by-bank"] and shown["current-status"] == []
    more = {r["id"] for g in home.more(OWNER) for r in g["reports"]}
    assert more == set(first50.FIRST_50) - home.ON_HOME and len(more) == 23
    assert all("dikhao" in r for g in home.more(OWNER) for r in g["reports"])   # R-BUG-507
    held = first50.later(registry.REPORTS)
    assert held and not set(held) & (set(first50.PHONE) | first50.FORMS) and "employee-tracking" in held and "pc.summary" not in held and len(held) == 68


def test_forms_follow_rights() -> None:
    nobody = {"permission_keys": []}
    assert all(f["available"] for g in registry.catalog(OWNER) for r in g["reports"] for f in r["dikhao"])
    assert registry.forms("full.financial.payments-analysis", nobody) == []


def test_naye_25_box_and_story() -> None:
    reports = registry.REPORTS
    assert len(first50.NEW_25) == 25 == len(set(first50.NEW_25)) and not set(first50.NEW_25) & (set(first50.FIRST_50) | first50.FORMS)
    assert all((reports.get(k) or {}).get("read") and not reports[k].get("child_of") for k in first50.NEW_25)
    box = naye.naye(OWNER)
    assert box["story"] == {"place": 2, "name": "Important", "group": "important"}
    assert [r["report"] for g in box["groups"] for r in g["reports"]] == list(first50.NEW_25 + first50.NEW_30)
    assert {g["box"] for g in box["groups"][:7]} == {"Naye reports"} and {g["box"] for g in box["groups"][7:]} == {"Aur kaam ki reports"}
    assert [r["report"] for r in box["groups"][0]["reports"]][:3] == ["full.projects.site-performance", "quick.company.gross-profit", "quick.company.net-profit"]
    assert naye.naye({"permission_keys": []}) == {"name": "Naye reports", "story": None, "groups": []}


def test_form_alone_when_its_report_is_closed() -> None:
    """R-BUG-505: Labour-register staff (no bill making) see Subcontract cards on their own; a Loans Register reader sees it without Loan & Interest."""
    labour = {"permission_keys": ["operations.labour_register.view"]}
    assert "subcontract.cards" in {r["id"] for g in home.more(labour) for r in g["reports"]}
    assert "subcontract.cards" in {r["id"] for g in registry.catalog(labour) for r in g["reports"]}
    reader = {"permission_keys": ["reports.detailed_reports.view"]}
    assert {"report": "register.loans", "name": "Loans Register", "form_of": "loan-interest"} in naye.naye(reader)["groups"][0]["reports"]


def test_check_everything_stays_the_first_50() -> None:
    import inspect
    assert "first50.FIRST_50" in inspect.getsource(check.every) and "NEW_25" not in inspect.getsource(check.every)


def test_aur_kaam_30_and_the_75_unchanged() -> None:
    """5.5 (owner 2026-12-17): 30 more from "Baad me"; the first 75 and Home's 35 lines stay exactly as they were."""
    reports = registry.REPORTS
    assert len(first50.NEW_30) == 30 == len(set(first50.NEW_30)) and not set(first50.NEW_30) & (set(first50.FIRST_50 + first50.NEW_25) | first50.FORMS)
    assert first50.PHONE[:75] == first50.FIRST_50 + first50.NEW_25 and sum(len(rows) for _, _, rows in home.HOME) == 35
    assert all(reports[k].get("read") and not reports[k].get("child_of") and reports[k]["files"] == ["excel", "pdf"] and k in registry.CHECKS for k in first50.NEW_30)
    assert reports["quick.people.transactions"]["either"] == ["party_types", "parties"]
    assert first50.place(reports, "inventory.dead-stock") == "Aur kaam ki reports (#102)" and first50.place(reports, "pc.summary").startswith("दिखाओ")
    staff = {"permission_keys": ["finance.pc.view"]}   # only PC rights: only the PC report (and its forms) in its part
    assert [(g["box"], [r["report"] for r in g["reports"]]) for g in naye.naye(staff)["groups"]] == [("Aur kaam ki reports", ["pc.site-wise"])]
