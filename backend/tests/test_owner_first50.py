"""Owner 2026-12-14: the phone gets the first 50 reports (with their levels and "दिखाओ" forms); every other built report is kept for later."""
from owner_app import first50, home, registry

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
    assert sorted(tops) == sorted(first50.FIRST_50)
    assert all(first50.root(registry.REPORTS, r["id"]) in first50.FIRST_50 for r in rows)
    shown = {r["id"]: [f["id"] for f in r["dikhao"]] for r in rows}
    assert shown["full.financial.payments-analysis"][:2] == ["quick.payments.summary", "quick.payments.by-bank"] and shown["current-status"] == []
    more = {r["id"] for g in home.more(OWNER) for r in g["reports"]}
    assert more == set(first50.FIRST_50) - home.ON_HOME and len(more) == 23
    held = first50.later(registry.REPORTS)
    assert held and not set(held) & (set(first50.FIRST_50) | first50.FORMS) and "pc.summary" in held


def test_forms_follow_rights() -> None:
    nobody = {"permission_keys": []}
    assert all(f["available"] for g in registry.catalog(OWNER) for r in g["reports"] for f in r["dikhao"])
    assert registry.forms("full.financial.payments-analysis", nobody) == []
