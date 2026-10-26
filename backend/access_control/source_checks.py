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
    # These older handlers aggregate whole-company data and shared caches. Do not
    # pretend a caller-supplied site filter scopes every branch. New source-report
    # endpoints keep their independently validated site/company contracts.
    restricted = user.get("assigned_site_ids") and not (user.get("is_owner") or user.get("is_admin"))
    if restricted and route.startswith("/api/reports/") and route != "/api/reports/catalog":
        raise HTTPException(403, "Legacy report requires company-wide scope; use a permitted source report")
    # Several older payroll list/report/staff handlers expose full multi-site
    # records. Keep only source-validated operations available to restricted
    # actors until each remaining branch has a complete allocation-scope proof.
    salary_routes = route == "/api/salary" or route.startswith(("/api/salary/", "/api/salary-v2/"))
    scoped_salary = {
        ("GET", "/api/salary-v2/export/salary-register"),
        ("POST", "/api/salary-v2/payments"),
        ("POST", "/api/salary-v2/slips/{slip_id}/lock"),
        ("POST", "/api/salary-v2/slips/{slip_id}/unlock"),
    }
    if restricted and salary_routes and (method, route) not in scoped_salary:
        raise HTTPException(403, "This payroll view/action requires company-wide scope until allocation-scoped access is available")