"""The single list of the pipeline's reports. The app's catalog and the App Agent guide (docs/owner-app/REPORTS.md) are both made from it."""
from fastapi import HTTPException

from . import planned, r_dues, r_insights, r_status
from .kit import Ask

GROUPS = [("current-status", "Current Status"), ("total-party-dues", "Total Party Dues"), ("company-insights", "Company Insights"),
          ("universal-report", "Universal Report"), ("books", "Books"), ("ledgers", "Individual ledgers"), ("p2", "P2 reports"), ("pc", "PC reports"),
          ("govt-money", "Government money"), ("employee-tracking", "Employee tracking"), ("global-history", "Global history"), ("checking", "Checking dashboard")]
MODULES = (r_status, r_dues, r_insights)
REPORTS = {spec["id"]: spec for module in MODULES for spec in module.REPORTS}
REPORTS.update({spec["id"]: spec for spec in planned.REPORTS if spec["id"] not in REPORTS})   # not built yet: in the guide, not in the app
PHASE = {"current-status": 1, "total-party-dues": 1}   # every other group is Phase 2
CHECKS = {key: fn for module in MODULES for key, fn in getattr(module, "CHECKS", {}).items()}


def allowed(user, spec):
    """The same rule as the website's page: Owner / Super Admin, or any one of the page's rights."""
    if user.get("is_owner") or user.get("is_super_admin"):
        return True
    return not spec.get("boss") and any(key in user.get("permission_keys", []) for key in spec["rights"])


def public(spec, user):
    return {"id": spec["id"], "name": spec["name"], "group": spec["group"], "level_of": spec.get("child_of"), "about": spec["meaning"],
            "website": spec["website"], "levels": spec["levels"], "available": bool(spec.get("read")) and allowed(user, spec),
            "built": bool(spec.get("read")),
            "filters": [{k: f[k] for k in ("key", "label", "kind", "list", "about", "choices", "default", "hidden")} for f in spec["filters"]]}


def catalog(user):
    rows = [public(spec, user) for spec in REPORTS.values()]
    return [{"key": key, "name": name, "reports": [r for r in rows if r["group"] == key and r["built"] and r["available"]]} for key, name in GROUPS]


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
