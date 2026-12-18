"""5.5.1 (App Agent W-44 / W-47, review R-BUG-610 / 611 / 612): Category Kharch lines open the phone's own places, no दिखाओ chip repeats its
report's name, every form names its report, and a Full Report shows only the boxes its website report reads."""
import json
from pathlib import Path

import pytest
from fastapi import HTTPException

from owner_app import first50, kit, r_family, r_more, registry

OWNER = {"is_owner": True, "permission_keys": []}
BOX = {"period": "period", "site": "site_id", "date_from": "from_date", "date_to": "to_date"}


def test_kharch_lines_open_the_phones_own_places() -> None:
    assert r_more.kharch_open({"link": "/expenses/e1", "ref": "DK-1"})["path"] == "/entries/expenses/e1"
    wallet = r_more.kharch_open({"link": "/roznamcha/ledger/w1?entry=x&date=2026-12-10", "wallet": "Cash"})
    assert wallet == {"report": "wallet-ledger", "params": {"wallet": "w1", "date_from": "2026-12-10", "date_to": "2026-12-10"}, "title": "Cash"}
    assert r_more.kharch_open({}) is None and r_more.kharch_open({"link": "/somewhere/else"}) is None


def test_no_chip_repeats_its_reports_name_and_every_form_names_its_report() -> None:
    for parent in first50.PHONE:
        forms = registry.forms(parent, OWNER)
        assert registry.REPORTS[parent]["name"] not in [f["name"] for f in forms] and all(f["form_of"] == parent for f in forms)
    assert registry.REPORTS["full.operations.audit-trail"]["name"] == "Audit Trail (Full Reports)"
    assert [s["name"] for s in r_family.REPORTS if s["id"] == "full.operations.audit-trail"] == ["Audit Trail"]   # Reports Hub keeps the website's words


def test_full_reports_offer_only_what_the_website_reads() -> None:
    from routers.reports_comprehensive import router
    live = {r.path.removeprefix(router.prefix): sorted(p.name for p in r.dependant.query_params) for r in router.routes}
    snapshot = json.loads((Path(r_family.__file__).parent / "website_catalogs.json").read_text())["reports"]
    assert all(r["takes"] == live[r["endpoint"]] for r in snapshot)   # the snapshot still says what the website reads
    for spec in (s for s in r_family.REPORTS if s["family"] == "reports"):
        row = next(r for r in snapshot if r_family.report_id("reports", r) == spec["id"])
        keys = [f["key"] for f in spec["filters"] if f["key"] in BOX]
        assert "site" in keys, spec["id"]   # access_control/guard.py narrows every Full Report read to ?site_id / ?site_ids
        assert all(BOX[k] in row["takes"] for k in keys if k != "site") and not (row.get("as_of") and "date_from" in keys), spec["id"]
    names = {s["id"]: [f["key"] for f in s["filters"] if f["key"] in BOX] for s in r_family.REPORTS}
    assert names["full.parties.credit-analysis"] == ["site", "date_to"] and names["full.projects.progress-tracking"] == ["site", "date_to"] and names["full.projects.overview"] == ["site"]
    assert names["full.parties.supplier-analysis"] == ["period", "site", "date_from", "date_to"] == names["full.financial.payments-analysis"]
    spec, params = registry.REPORTS["full.projects.overview"], r_family.FAMILIES["reports"]["params"]   # 5.6 Kai Site Filter: one site as before, many as site_ids
    old_link, many = (kit.Ask(None, OWNER, spec, q) for q in ({"site": "s1", "period": "year"}, {"site": "s1,s2"}))   # a box taken off: left out, no 400
    assert old_link.chosen["site"] == ["s1"] and "period" not in old_link.chosen and params(old_link, spec)["site_id"] == "s1" and params(many, spec)["site_ids"] == "s1,s2"
    with pytest.raises(HTTPException):
        kit.Ask(None, OWNER, registry.REPORTS["full.parties.supplier-analysis"], {"bogus": "1"})
