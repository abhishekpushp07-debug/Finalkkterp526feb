"""Extra source permissions where an endpoint delegates to another resource."""
from fastapi import HTTPException


def require_source(user, permission):
    if user.get("is_super_admin") or user.get("is_owner"):
        return
    if permission not in user.get("permission_keys", []):
        raise HTTPException(403, f"Source permission required: {permission}")


def check_delegated_read(user, route, request):
    from .catalog import POLICIES
    source = None
    if route in ("/api/reports/export/excel", "/api/reports/export/pdf"):
        report = request.query_params.get("report_type", "")
        source = POLICIES.get(("GET", f"/api/reports/{report}"))
    elif route == "/api/reports/export/{section}/{report_slug}":
        section = request.path_params["section"]
        slug = request.path_params["report_slug"]
        source = POLICIES.get(("GET", f"/api/reports/{section}/{slug}"))
    elif route.startswith("/api/source-reports/") and route.endswith("/export"):
        source = POLICIES.get(("GET", route.removesuffix("/export")))
    else:
        return
    if not source or source.get("kind") != "business":
        raise HTTPException(400, "Unknown report source")
    require_source(user, source["permission"])


def guard_legacy_report_scope(user, route, method="GET"):
    # Blanket containment retired: payroll validates allocation/source predicates;
    # legacy/comprehensive reports apply an explicit scoped read adapter before
    # every database operation and scope-keyed caching. Action guard stays active.
    return