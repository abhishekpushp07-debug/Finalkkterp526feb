"""Pure-ASGI versions of the three request wrappers (BaseHTTPMiddleware adds a task group and a
response re-wrap per layer, a measurable cost at 500+ users). Behaviour, headers and logs are unchanged."""
import json
import logging
import time
import uuid

from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse

import slow_reads

perf_logger = logging.getLogger("perf")

NO_STORE_PREFIXES = ("/api/masters/", "/api/designations", "/api/report/company/v1/", "/api/dashboard/company-report/")
NO_STORE_PATHS = ("/api/kpi/pack", "/api/dashboard/stats", "/api/reports/bank-book")
VARY = "Authorization, Cookie, X-Client"


def _cache_headers(path, headers):
    if path.startswith(NO_STORE_PREFIXES) or path in NO_STORE_PATHS:
        # Masters / figures must show a just-saved change on the next open (Step 15 audit).
        headers["Cache-Control"] = "private, no-store"
        headers["Vary"] = VARY
    elif path.startswith("/api/feature-flags"):
        headers["Cache-Control"] = "private, max-age=60, stale-while-revalidate=300"
        headers["Vary"] = VARY
    elif "cache-control" not in headers:
        # Company figures are never kept by a browser or proxy unless a route says so.
        headers["Cache-Control"] = "private, no-store"


class ServiceIsolationMiddleware:
    def __init__(self, app, service_role, is_erp_only):
        self.app, self.role, self.is_erp_only = app, service_role, is_erp_only
        self.name = "erp-api" if service_role == "ERP_API" else "app-api"

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/api"):
            return await self.app(scope, receive, send)
        path, method = scope["path"], scope["method"]
        if self.role == "APP_API" and self.is_erp_only(path):
            response = JSONResponse({"detail": "This endpoint is not available on app-api"}, status_code=403, headers={"X-Service": "app-api"})
            return await response(scope, receive, send)
        started = False

        async def wrapped(message):
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                headers = MutableHeaders(scope=message)
                headers["X-Service"] = self.name
                if method == "GET":
                    _cache_headers(path, headers)
                headers.setdefault("X-Content-Type-Options", "nosniff")
                headers.setdefault("Referrer-Policy", "no-referrer")
                headers.setdefault("X-Frame-Options", "DENY")
                headers.setdefault("Strict-Transport-Security", "max-age=31536000")
            await send(message)
        try:
            await self.app(scope, receive, wrapped)
        except Exception as exc:
            perf_logger.error("MIDDLEWARE_ERROR|ServiceIsolation|%s|%s", path, exc, exc_info=True)
            if started:
                raise
            await JSONResponse({"detail": "Internal server error"}, status_code=500)(scope, receive, send)


class PerfMiddleware:
    def __init__(self, app, service_role):
        self.app = app
        self.name = "erp-api" if service_role == "ERP_API" else "app-api"
        self.client = "erp" if service_role == "ERP_API" else "mobile"

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/api"):
            return await self.app(scope, receive, send)
        req_id, start, started = str(uuid.uuid4())[:8], time.perf_counter(), False

        async def wrapped(message):
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
                total_ms = (time.perf_counter() - start) * 1000
                headers = MutableHeaders(scope=message)
                x_client = Headers(scope=scope).get("x-client", "") or self.client
                perf_logger.info("PERF|%s|%s|%s|%s|%s|%.0fms|%dB|status=%d", req_id, self.name, x_client, scope["method"], scope["path"],
                                 total_ms, int(headers.get("content-length", 0) or 0), message["status"])
                headers["X-Request-Id"] = req_id
                headers["Server-Timing"] = f"total;dur={total_ms:.0f}"
            await send(message)
        try:
            await self.app(scope, receive, wrapped)
        except Exception as exc:
            perf_logger.error("PERF_ERROR|%s|%s|%s|%s", req_id, scope["method"], scope["path"], exc, exc_info=True)
            if started:
                raise
            await JSONResponse({"detail": "Internal server error"}, status_code=500)(scope, receive, send)


class BusinessRequestMetadata:
    """Request context for safe saves; a GET that overlapped a save is answered 423 (retry) instead of mixed data."""

    def __init__(self, app, request_context, raw_db):
        self.app, self.request_context, self.raw_db = app, request_context, raw_db

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = Headers(scope=scope)
        client = scope.get("client")
        context = {"path": scope["path"], "method": scope["method"], "key": headers.get("idempotency-key"),
                   "request_id": str(uuid.uuid4()), "peer_ip": client[0] if client else None,
                   "inner_read": headers.get("x-inner-read"), "app_inner": headers.get("x-owner-app-inner")}
        token = self.request_context.set(context)
        replaced, begun = False, time.perf_counter()

        async def wrapped(message):
            nonlocal replaced
            if replaced:
                return
            if message["type"] == "http.response.start":
                if context.get("company_id") and context["method"] == "GET" and not context.get("own_lock"):
                    from business_commands.service import read_was_disturbed
                    if await read_was_disturbed(self.raw_db, context):
                        replaced = True
                        body = json.dumps({"detail": "Company data changed during this read. Retry for a consistent result."}).encode()
                        keep = [(k, v) for k, v in message.get("headers", []) if k.lower().startswith(b"access-control-")]
                        await send({"type": "http.response.start", "status": 423, "headers": keep + [
                            (b"content-type", b"application/json"), (b"content-length", str(len(body)).encode()), (b"retry-after", b"2")]})
                        await send({"type": "http.response.body", "body": body})
                        return
                slow_reads.note(self.raw_db, context, (time.perf_counter() - begun) * 1000)   # time until the answer starts
                out = MutableHeaders(scope=message)
                if context["method"] == "GET" and "read_revision" in context:
                    # Browsers drop their short master-list copies when this number moves (a save by anyone).
                    out["X-Company-Revision"] = str(context["read_revision"])
                if context.get("command_id"):
                    out["X-Business-Command-ID"] = context["command_id"]
                if context.get("command_state"):
                    out["X-Business-Command-State"] = context["command_state"]
            await send(message)
        try:
            await self.app(scope, receive, wrapped)
        finally:
            self.request_context.reset(token)
