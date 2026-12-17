"""The single list of the pipeline's reports. The app's catalog and the App Agent guide (docs/owner-app/REPORTS.md) are both made from it."""
from fastapi import HTTPException

from . import (first50, planned, r_books, r_checking, r_dues, r_family, r_govt, r_history, r_insights, r_more, r_ledgers, r_p2, r_pc, r_registers,
               r_registers2, r_status, r_subcontract, r_tracking, r_wp, universal)
from .kit import Ask

GROUPS = [("current-status", "Current Status"), ("total-party-dues", "Total Party Dues"), ("company-insights", "Company Insights"), ("universal-report", "Universal Report"),
          ("books", "Books"), ("ledgers", "Individual ledgers"), ("p2", "P2 reports"), ("pc", "PC reports"), ("subcontract", "Subcontract"), ("work-programme", "Work Programme"),
          ("govt-money", "Government money"), ("employee-tracking", "Employee tracking"), ("global-history", "Global history"), ("checking", "Checking dashboard"), ("registers", "Registers"), *r_family.GROUPS, *r_more.GROUPS]
MODULES = (r_status, r_dues, r_insights, universal, r_books, r_ledgers, r_p2, r_pc, r_subcontract, r_wp, r_govt, r_tracking, r_history, r_checking, r_registers, r_registers2, r_family, r_more)
REPORTS = {spec["id"]: spec for module in MODULES for spec in module.REPORTS}
REPORTS.update({spec["id"]: spec for spec in planned.REPORTS if spec["id"] not in REPORTS})   # not built yet: in the guide, not in the app
for _id in {*first50.NEW_25, *first50.NEW_30, *first50.FORMS}:   # W-28 / 5.5: the Naye 25, the 30 and every दिखाओ form: Excel / PDF
    REPORTS[_id]["files"] = REPORTS[_id].get("files") or ["excel", "pdf"]
for _id, _of in first50.FORM_OF.items():   # W-47: a form named like its report also says the website box it is in ("Audit Trail (Full Reports)")
    REPORTS[_id] = {**REPORTS[_id], "name": f"{REPORTS[_id]['name']} ({r_family.FAMILIES[REPORTS[_id]['family']]['title']})"} if REPORTS[_id]["name"] == REPORTS[_of]["name"] else REPORTS[_id]
PHASE = {"current-status": 1, "total-party-dues": 1}   # every other group is Phase 2
CHECKS = {key: fn for module in MODULES for key, fn in getattr(module, "CHECKS", {}).items()}


def allowed(user, spec):
    """The same rule as the website's page: Owner / Super Admin, or any one of the page's rights."""
    if user.get("is_owner") or user.get("is_super_admin") or spec.get("anyone"):   # anyone = the website opens this page for every signed-in person
        return True
    if spec.get("wide") and user.get("assigned_site_ids") and not user.get("is_admin") and not (spec.get("sites_ok") and user.get("client_portal")):   # the website's own rule: company-wide reports are not for a site-limited person
        return False
    keys = user.get("permission_keys", [])
    also = spec.get("also")   # a second right the website also asks for (Subcontract money: a bill maker)
    return not spec.get("boss") and any(key in keys for key in spec["rights"]) and (not also or any(key in keys for key in also))


def public(spec, user):
    return {"id": spec["id"], "name": spec["name"], "group": spec["group"], "level_of": spec.get("child_of"), "about": spec["meaning"],
            "website": spec["website"], "levels": spec["levels"], "available": bool(spec.get("read")) and allowed(user, spec),
            "built": bool(spec.get("read")), "door": spec.get("door") or "reports", "files": spec.get("files") or [], "either": spec.get("either") or [],
            **({"form_of": first50.FORM_OF[spec["id"]]} if spec["id"] in first50.FORM_OF else {}),   # 5.5.1 (R-BUG-610): a दिखाओ form names its report
            "filters": [{**{k: f[k] for k in ("key", "label", "kind", "list", "about", "choices", "default", "hidden")}, "required": bool(f.get("required"))}
                        for f in spec["filters"]]}


def catalog(user):
    """The phone's 105 (first50.py) with their levels; each one's other forms ride along under `dikhao` (not counted in the 105)."""
    lone = alone(user, first50.PHONE)
    rows = [{**public(spec, user), "dikhao": forms(spec["id"], user)} for spec in REPORTS.values() if first50.sent(REPORTS, spec["id"]) or spec["id"] in lone]
    return [{"key": key, "name": name, "reports": [r for r in rows if r["group"] == key and r["built"] and r["available"]]} for key, name in GROUPS]


def forms(report_id: str, user: dict) -> list[dict]:
    """"दिखाओ": the other built forms of one report that this person may open, in the owner's order."""
    return [public(REPORTS[v], user) for v in first50.DIKHAO.get(report_id, ()) if (REPORTS.get(v) or {}).get("read") and allowed(user, REPORTS[v])]


def alone(user: dict, parents: tuple) -> set:
    """R-BUG-505: a form this person may open while its report is closed to him is shown on its own (no other way in)."""
    may = {r for r in {*parents, *(v for k in parents for v in first50.DIKHAO.get(k, ()))} if REPORTS[r].get("read") and allowed(user, REPORTS[r])}
    return {v for k in parents if k not in may for v in first50.DIKHAO.get(k, ()) if v in may}


def find(report_id):
    spec = REPORTS.get(report_id)
    if not spec or not spec.get("read"):
        raise HTTPException(404, "No such report")
    return spec


async def run(reader, user, report_id, query):
    """One report, read and shaped. Returns (section, ask)."""
    spec = find(report_id)
    if not allowed(user, spec):
        raise HTTPException(403, "This report is not in your access.")
    ask = Ask(reader, user, spec, query)
    section = await spec["read"](ask)
    return section, ask
