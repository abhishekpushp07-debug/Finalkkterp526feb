"""Pure-ASGI versions of the three request wrappers (BaseHTTPMiddleware adds a task group and a
response re-wrap per layer, a measurable cost at 500+ users). Behaviour, headers and logs are unchanged."""
import asyncio
import json
import logging
import time
import uuid

from fastapi import HTTPException
from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse

import fair_share
import report_lane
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


READ_REPLAYS, REPLAY_WAITS_MS, REPLAY_MAX_IN_FLIGHT = 2, (0, 25, 50, 100, 150, 200), 48


class BusinessRequestMetadata:
    """Request context for safe saves; a GET that overlapped a save is answered 423 (retry) instead of mixed data.
    READ_REPLAY_V1: the server itself reads again (up to twice, after the save finishes) instead of making the phone wait 2 s."""

    def __init__(self, app, request_context, raw_db):
        self.app, self.request_context, self.raw_db = app, request_context, raw_db
        self.in_flight = 0
        import speed_rollout
        speed_rollout.meter["busy"] = lambda: self.in_flight

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        import speed_rollout
        way = speed_rollout.forced_from(scope, report_lane.in_child())   # plan 10 Dec: a quiet-check read / the helper answers this way
        held = speed_rollout.forced.set(way) if way else None
        check = speed_rollout.check_way(scope)
        fresh = speed_rollout.checking.set(check) if check else None
        try:
            return await self.serve(scope, receive, send)
        finally:
            if fresh:
                speed_rollout.checking.reset(fresh)
            if held:
                speed_rollout.forced.reset(held)

    async def serve(self, scope, receive, send):
        if scope["method"] != "GET":
            return await self.once(scope, receive, send, True)
        from feature_flags import flag_mode
        import prewarm
        company = _token_company(scope)   # each switch can be on for only some companies (CANARY)
        replay = flag_mode("READ_REPLAY_V1", company) == "new"
        from business_commands.context import inner_reads   # 'keep ready' reads and a save's live proof token stay here, never in the helper
        fair = company and not prewarm.is_replay(scope) and not report_lane.in_child() and Headers(scope=scope).get("x-inner-read") not in inner_reads and flag_mode("FAIR_SHARE_V1", company) == "new"
        send = prewarm.watch(scope, send, company)
        import speed_rollout
        if speed_rollout.sample(scope, company):   # 1 in 10, idle only: compared the other way after it is answered
            send, rev = speed_rollout.capture(scope, send, company)
            await speed_rollout.note_revision(self.raw_db, company, rev)
        self.in_flight += 1
        worked = None
        try:
            if fair and fair_share.is_heavy(scope["path"]):
                try:
                    async with fair_share.turn(company):
                        if flag_mode("REPORT_LANE_V1", company) == "new":
                            worked = await report_lane.serve(scope, receive, send)   # its own process: the main server stays free
                        else:
                            worked = await self.timed_reads(scope, receive, send, replay)
                except HTTPException as busy:
                    await JSONResponse({"detail": busy.detail}, status_code=busy.status_code, headers=busy.headers)(scope, receive, send)
            else:
                worked = await self.timed_reads(scope, receive, send, replay)
        finally:
            self.in_flight -= 1
            if fair and worked is not None:
                fair_share.learn(scope["path"], worked, self.in_flight)

    async def timed_reads(self, scope, receive, send, replay):
        begun = time.perf_counter()
        await self.reads(scope, receive, send, replay)
        return (time.perf_counter() - begun) * 1000

    async def reads(self, scope, receive, send, replay):
        if not replay:
            return await self.once(scope, receive, send, True)
        for attempt in range(READ_REPLAYS + 1):
            last = attempt == READ_REPLAYS or self.in_flight > REPLAY_MAX_IN_FLIGHT   # busy server: no extra work, the phone retries
            company = await self.once(scope, receive if attempt == 0 else _empty_body(receive), send, last)
            if company is None:
                return
            await self.wait_for_save(company)

    async def wait_for_save(self, company_id):
        for ms in REPLAY_WAITS_MS:
            await asyncio.sleep(ms / 1000)
            if not await self.raw_db.business_locks.find_one({"_id": company_id}, {"_id": 1}):
                return

    async def once(self, scope, receive, send, last):
        """One full run. Returns the company id when this GET met a save and was held back for a re-read (never when `last`)."""
        headers = Headers(scope=scope)
        client = scope.get("client")
        context = {"path": scope["path"], "method": scope["method"], "key": headers.get("idempotency-key"),
                   "request_id": str(uuid.uuid4()), "peer_ip": client[0] if client else None,
                   "inner_read": headers.get("x-inner-read"), "app_inner": headers.get("x-owner-app-inner"), "dry_run": headers.get("x-dry-run"),
                   "app_values": headers.get("x-app-values")}
        token = self.request_context.set(context)
        replaced, held, begun = False, False, time.perf_counter()

        async def wrapped(message):
            nonlocal replaced, held
            if replaced:
                return
            if message["type"] == "http.response.start":
                if not last and message["status"] == 423 and context.get("company_id"):
                    replaced = held = True   # a save holds the company right now: read again once it is done
                    return
                if context.get("company_id") and context["method"] == "GET" and not context.get("own_lock"):
                    from business_commands.service import read_was_disturbed
                    if await read_was_disturbed(self.raw_db, context):
                        replaced = True
                        if not last:
                            held = True
                            return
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
        return context["company_id"] if held else None


def _token_company(scope):
    """Which company's turn a read takes (FAIR_SHARE_V1): from the signed sign-in token; a bad token just gets no turn and is refused later."""
    from auth import decode_access_token
    value = Headers(scope=scope).get("authorization", "")
    payload = decode_access_token(value[7:]) if value[:7].lower() == "bearer " else None
    return (payload or {}).get("company_id")


def _empty_body(receive):
    """A re-read must not wait for a request body that was already taken: a GET has an empty one."""
    given = False

    async def again():
        nonlocal given
        if not given:
            given = True
            return {"type": "http.request", "body": b"", "more_body": False}
        return await receive()
    return again
