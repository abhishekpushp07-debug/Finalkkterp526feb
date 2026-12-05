"""Install a guard on every API route before its dependencies execute."""
from functools import wraps
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.routing import APIRoute, request_response
from .catalog import build_catalog, POLICIES
from business_commands.context import request_context


def install_access_guards(app):
    from deps import get_current_user
    build_catalog(app)
    for route in app.routes:
        if not isinstance(route, APIRoute) or not route.path.startswith("/api"):
            continue
        handler = route.get_route_handler()

        def wrap(original, path):
            @wraps(original)
            async def guarded(request):
                policy = POLICIES.get((request.method, path))
                if not policy:
                    raise HTTPException(403, "Endpoint permission has not been registered")
                context = request_context.get()
                if context is not None:
                    context["route_template"] = path
                    context["peer_ip"] = request.client.host if request.client else None
                if policy["kind"] in ("public", "platform"):
                    return await original(request)
                token = request.headers.get("authorization", "")
                credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token[7:]) if token.lower().startswith("bearer ") else None
                user = await get_current_user(credentials)
                if user.get("ca_only"):   # a CA's sign-in opens the Audit (CA) book and nothing else
                    from ca_book.lens import CA_PATHS
                    if not path.startswith(CA_PATHS):
                        raise HTTPException(403, "This sign-in can open only the Audit (CA) book")
                if policy["kind"] != "self":
                    if user.get("is_ceo"):
                        raise HTTPException(403, "Platform identity cannot access company resources")
                    key = policy["permission"]
                    if not user.get("is_super_admin") and (policy.get("review_required") or key not in user.get("permission_keys", [])):
                        raise HTTPException(403, f"Permission denied: {key}")
                    if path.startswith(("/api/access-control/", "/api/global-audit")) and path not in ("/api/global-audit/record", "/api/global-audit/effects"):
                        from .service import require_super
                        require_super(user)
                    from .source_checks import check_delegated_read, guard_legacy_report_scope
                    guard_legacy_report_scope(user, path, request.method)
                    check_delegated_read(user, path, request)
                    from .site_narrow import narrow
                    narrow(user, path, request)
                    if context is not None:
                        context["authorized_permission"] = key
                if context is not None:
                    context["actor"] = {k: user.get(k) for k in ("id", "name", "company_id")}
                if path.startswith("/api/reports/"):
                    from .report_reader import report_context
                    from transaction_queries import site_scope
                    from ledger_periods import validate_period
                    requested = request.query_params.get("site_id") or request.query_params.get("site_ids")
                    site_scope(user, requested)
                    cutoff = request.query_params.get("to_date") or request.query_params.get("date_to")
                    validate_period(request.query_params.get("from_date") or request.query_params.get("date_from"), cutoff)
                    report_token = report_context.set({"user": user, "requested": requested, "cutoff": cutoff})
                    try:
                        return await original(request)
                    finally:
                        report_context.reset(report_token)
                return await original(request)
            return guarded
        route.app = request_response(wrap(handler, route.path))