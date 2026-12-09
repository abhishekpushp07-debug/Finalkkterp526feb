"""REPORT_LANE_V1 (scale plan 11 Dec 2026): heavy reads run in a separate helper process with its own CPU, so a company's big
report never holds up anyone's routine screens in the main server. The helper runs this very same app (same sign-in checks, same
company rules, same consistency check); it only answers reads the main server already found heavy (fair_share). If the helper fails
or takes too long it is stopped, the answer is a clear "try again" (503), and the next heavy read starts a fresh helper.
The helper is a daemon child with a parent watch: it never keeps a stopping/reloading server alive, and never outlives it."""
import asyncio
import logging
import multiprocessing
import os
import threading
import time
import uuid

from starlette.responses import JSONResponse

LIMIT_S = 180
KEYS = ("type", "asgi", "http_version", "method", "scheme", "path", "raw_path", "root_path", "query_string", "headers", "client", "server")
CHILD = "SITEPE_REPORT_LANE"
stats = {"served": 0, "failed": 0, "restarted": 0}
logger = logging.getLogger("perf")
_lane: dict = {}


def in_child() -> bool:
    return os.environ.get(CHILD) == "1"


# ── the helper process ──

def _helper(conn, parent):
    os.environ[CHILD] = "1"

    def watch():
        while os.getppid() == parent:
            time.sleep(2)
        os._exit(0)   # the main server went away: the helper must not stay behind
    threading.Thread(target=watch, daemon=True).start()
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    from server import app
    import shared_state
    loop.run_until_complete(shared_state.ensure_ready())   # same Redis / MongoDB choice as the main server (a far Redis is never used)
    while True:
        try:
            token, scope = conn.recv()
        except EOFError:
            os._exit(0)
        t0 = time.perf_counter()
        try:
            status, headers, body = loop.run_until_complete(_run(app, scope))
        except Exception as error:   # noqa: BLE001  answered as a plain server error, the helper carries on
            status, headers, body = 500, [(b"content-type", b"application/json")], f'{{"detail": "{type(error).__name__}"}}'.encode()
        conn.send((token, (status, headers, body, (time.perf_counter() - t0) * 1000)))   # the token = whose reply this is


async def _run(app, scope):
    out, given = {"status": 500, "headers": [], "body": []}, False

    async def receive():
        nonlocal given
        if not given:
            given = True
            return {"type": "http.request", "body": b"", "more_body": False}
        await asyncio.Event().wait()   # the person stays connected; Starlette stops listening when the answer is done

    async def send(message):
        if message["type"] == "http.response.start":
            out["status"], out["headers"] = message["status"], list(message.get("headers", []))
        elif message["type"] == "http.response.body":
            out["body"].append(message.get("body", b""))
    await app(dict(scope), receive, send)
    return out["status"], out["headers"], b"".join(out["body"])


# ── the main server side ──

def _stop():
    proc, conn = _lane.pop("proc", None), _lane.pop("conn", None)
    if proc is not None and proc.is_alive():
        proc.kill()
    if conn is not None:
        conn.close()


def _start():
    mine, theirs = multiprocessing.get_context("spawn").Pipe()
    proc = multiprocessing.get_context("spawn").Process(target=_helper, args=(theirs, os.getpid()), daemon=True, name="report-lane")
    proc.start()
    theirs.close()
    _lane.update(proc=proc, conn=mine, waiting=None)
    loop = asyncio.get_running_loop()

    def hand_over(answer):
        if _lane.get("conn") is not mine:   # R-BUG-174: an old helper's late reply or pipe close never reaches the new helper's request
            stats["dropped"] = stats.get("dropped", 0) + 1
            return
        token, waiting = _lane.get("waiting") or (None, None)
        if not isinstance(answer, BaseException):
            if answer[0] != token:   # a late reply of a request that already gave up: never handed to anyone else
                stats["dropped"] = stats.get("dropped", 0) + 1
                return
            answer = answer[1]
        if waiting is not None and not waiting.done():
            waiting.set_result(answer)

    def read():   # a daemon thread: plain blocking reads, never keeps a stopping server alive
        while True:
            try:
                answer = mine.recv()
            except (EOFError, OSError) as error:
                answer = error
            try:
                loop.call_soon_threadsafe(hand_over, answer)
            except RuntimeError:   # the server's loop already closed (shutdown): nobody is waiting
                return
            if isinstance(answer, BaseException):
                return
    threading.Thread(target=read, daemon=True, name="report-lane-reader").start()


async def _ask(plain):
    lock = _lane.setdefault("lock", asyncio.Lock())
    async with lock:   # one heavy read at a time in the helper; fair_share decides whose turn it is
        if "proc" not in _lane or not _lane["proc"].is_alive():
            if "proc" in _lane:
                stats["restarted"] += 1
                logger.warning("REPORT_LANE|helper not alive (exit %s); starting a fresh one", _lane["proc"].exitcode)
                _stop()
            _start()
        token, waiting = uuid.uuid4().hex, asyncio.get_running_loop().create_future()
        _lane["waiting"] = (token, waiting)
        _lane["conn"].send((token, plain))
        try:
            answer = await asyncio.wait_for(waiting, LIMIT_S)
        except TimeoutError:
            logger.warning("REPORT_LANE|helper took over %ss on %s; stopped", LIMIT_S, plain.get("path"))
            _stop()   # stuck: stop it; the next heavy read starts a fresh helper
            raise
        if isinstance(answer, BaseException):
            logger.warning("REPORT_LANE|helper stopped answering (%s); a fresh one starts on the next heavy read", type(answer).__name__)
            _stop()
            raise answer
        return answer


async def serve(scope, receive, send):
    """Answers one heavy read through the helper; returns the helper's own working time in ms (None when it failed)."""
    try:
        import speed_rollout
        from asgi_middlewares import _token_company
        plain = {k: scope[k] for k in KEYS if k in scope}
        plain["headers"] = speed_rollout.child_headers(plain.get("headers", []), _token_company(scope))
        status, headers, body, worked = await _ask(plain)
    except (TimeoutError, EOFError, OSError):
        stats["failed"] += 1
        await JSONResponse({"detail": "Report abhi ban nahi paayi. Thodi der me phir kholiye."}, status_code=503,
                           headers={"Retry-After": "3"})(scope, receive, send)
        return None
    stats["served"] += 1
    await send({"type": "http.response.start", "status": status, "headers": headers})
    await send({"type": "http.response.body", "body": body})
    return worked
