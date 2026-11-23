"""Speed work safety net: the same question must give the same answer before and after a change.
    python golden.py save  [filter]   -> keep today's answers in ./golden/
    python golden.py check [filter]   -> compare with the kept answers, print every difference
    python golden.py save-all / check-all [filter] -> the same for EVERY GET call that needs no id (kept in ./golden_all/)
Both print the database round trips of each call (commands, and "stages" = groups that had to wait for one another).
Runs the app in-process with the tokens kept in /tmp/t_<COMPANY>_<phone> (read-only GET calls)."""
import asyncio
import json
import logging
import os
import sys
import time
from pathlib import Path

BACKEND = os.environ.get("GOLDEN_BACKEND", "/app/backend")   # point at an older copy of the code to save its answers
sys.path.insert(0, BACKEND)
os.chdir(BACKEND)
from pymongo import monitoring  # noqa: E402


class Listener(monitoring.CommandListener):
    def __init__(self):
        self.open, self.spans = {}, []

    def started(self, event):
        self.open[event.request_id] = (event.command_name, time.perf_counter())

    def _end(self, event):
        name, start = self.open.pop(event.request_id, (event.command_name, time.perf_counter()))
        if name not in ("hello", "isMaster", "ismaster", "ping", "endSessions", "saslStart", "saslContinue"):
            self.spans.append((start, time.perf_counter()))

    succeeded = failed = _end

    def take(self):
        spans, self.spans = sorted(self.spans), []
        stages, edge = 0, -1.0
        for start, end in spans:
            if start > edge:
                stages += 1
            edge = max(edge, end)
        return len(spans), stages


listener = Listener()
monitoring.register(listener)
logging.disable(logging.CRITICAL)
import httpx  # noqa: E402
import server  # noqa: E402

OWNERS = ["NI0901_9111100901", "FU1750_9017532522", "JO2026_9000000201", "WA2606_9111102606", "ST7301_9111107301"]
STAFF = ["NI0901_9111100902", "NI0901_9111100903", "FU1750_9017532604", "JO2026_9000000203", "JO2026_9000000202", "ST7301_9111107303", "WA2606_9111102607"]
OWNER_CALLS = [
    "checking/pending", "checking/pending?module=bills", "checking/pending?include_legacy=true",
    "kpi/pack?from_date=2025-11-23&to_date=2026-11-23", "kpi/pack?from_date=2026-04-01&to_date=2026-11-23",
    "dashboard/company-report/current_status_v1?site_id=all",
    "simple-reports/company/detailed-analysis", "simple-reports/company/detailed-analysis?date_from=2026-10-01&date_to=2026-11-23",
    "reports/operations/summary-dashboard?period=fy", "reports/operations/summary-dashboard?period=month",
    "reports/site-profit", "reports/site-profit?from_date=2026-04-01&to_date=2026-11-23",
    "documents/status", "drive/home", "owner-alerts/summary",
    "challans?page=1&limit=100", "bills?limit=100&page=1", "payments?page=1&limit=100", "expenses?page=1&limit=100",
    "sites", "projects", "auth/me",
    "employee-tracking/summary?date_from=2026-11-01&date_to=2026-11-22", "employee-tracking/summary?date_from=2026-11-21&date_to=2026-11-21",
    "employee-tracking/daily?day=2026-11-21", "employee-tracking/me?date_from=2026-11-01&date_to=2026-11-22",
]
STAFF_CALLS = ["checking/pending", "checking/pending?include_legacy=true", "kpi/pack?from_date=2025-11-23&to_date=2026-11-23",
               "simple-reports/company/detailed-analysis", "reports/operations/summary-dashboard?period=fy", "reports/site-profit",
               "dashboard/company-report/current_status_v1?site_id=all", "drive/home", "challans?page=1&limit=100", "bills?limit=100&page=1",
               "employee-tracking/summary?date_from=2026-11-01&date_to=2026-11-22", "employee-tracking/me?date_from=2026-11-01&date_to=2026-11-22",
               "employee-tracking/daily?day=2026-11-21", "employee-score/me?date_from=2026-11-01&date_to=2026-11-22"]
# Changes on every call by nature; never a business figure.
VOLATILE = {"perf", "perf_ms", "db_time_ms", "server_time_ms", "computed_at", "generated_at", "server_time", "elapsed_ms", "duration_ms", "took_ms", "query_ms", "db_queries", "cache_hit", "cached", "request_id", "as_of_ts", "now"}
HOME = Path("/app/tests/speed/golden")
SKIP = ("export", "download", "backup", "/ceo/", "pdf", "excel", "xlsx", "/health", "docs", "openapi", "stream", "/ws")


def every_get():
    from fastapi.routing import APIRoute
    return sorted({r.path[5:] for r in server.app.routes if isinstance(r, APIRoute) and "GET" in r.methods and r.path.startswith("/api/")
                   and "{" not in r.path and not any(word in r.path for word in SKIP)})


def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items() if k not in VOLATILE}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value


def diff(old, new, path="", out=None):
    out = [] if out is None else out
    if len(out) >= 12:
        return out
    if type(old) is not type(new) and not (isinstance(old, (int, float)) and isinstance(new, (int, float))):
        out.append(f"{path}: type {type(old).__name__} -> {type(new).__name__}")
    elif isinstance(old, dict):
        for key in sorted(set(old) | set(new)):
            if key not in old:
                out.append(f"{path}.{key}: added")
            elif key not in new:
                out.append(f"{path}.{key}: missing")
            else:
                diff(old[key], new[key], f"{path}.{key}", out)
    elif isinstance(old, list):
        if len(old) != len(new):
            out.append(f"{path}: {len(old)} rows -> {len(new)} rows")
        for i, (a, b) in enumerate(zip(old, new)):
            diff(a, b, f"{path}[{i}]", out)
    elif old != new:
        out.append(f"{path}: {str(old)[:60]!r} -> {str(new)[:60]!r}")
    return out


async def site_variants(client, token):
    """The filters of Company Insights (office off, party types, long period, one site, two sites) for this company's own sites."""
    rows = (await client.get("/api/sites", headers={"Authorization": f"Bearer {token}"})).json()
    rows = rows.get("sites", []) if isinstance(rows, dict) else rows
    ids = sorted(s["id"] for s in rows if isinstance(s, dict) and s.get("id"))[:2]
    base = "simple-reports/company/detailed-analysis"
    calls = [f"{base}?include_office=false", f"{base}?party_types=supplier", f"{base}?date_from=2020-01-01&date_to=2026-11-23",
             f"{base}?party_types=supplier,subcontractor&date_from=2025-04-01&date_to=2026-03-31"]
    if ids:
        calls += [f"{base}?site_ids={ids[0]}", f"{base}?site_ids={','.join(ids)}&include_office=false",
                  f"reports/site-profit?site_ids={ids[0]}", f"reports/operations/summary-dashboard?period=fy&site_ids={ids[0]}"]
    return calls


async def main(mode, only):
    global HOME
    plan = [(w, OWNER_CALLS) for w in OWNERS] + [(w, STAFF_CALLS) for w in STAFF]
    if mode.endswith("-all"):
        mode, HOME = mode[:-4], Path("/app/tests/speed/golden_all")
        plan = [(w, every_get()) for w in OWNERS + STAFF]
    HOME.mkdir(parents=True, exist_ok=True)
    transport = httpx.ASGITransport(app=server.app)
    bad = 0
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
        for who, calls in plan:
            token = Path(f"/tmp/t_{who}").read_text().strip()
            if HOME.name == "golden" and who in OWNERS:
                calls = calls + await site_variants(client, token)
            for call in calls:
                if only and only not in call:
                    continue
                listener.take()
                started = time.perf_counter()
                try:
                    response = await asyncio.wait_for(client.get("/api/" + call, headers={"Authorization": f"Bearer {token}"}), 90)
                except Exception as error:
                    print(f"{who[:6]} {who[7:]} {call[:66]:<66} {type(error).__name__}")
                    continue
                ms = round((time.perf_counter() - started) * 1000)
                commands, stages = listener.take()
                try:
                    body = clean(response.json())
                except ValueError:
                    body = {"_raw": response.text[:500]}
                answer = {"status": response.status_code, "body": body}
                file = HOME / (f"{who}__{call}".replace("/", "_").replace("?", "~").replace("&", "+") + ".json")
                note = ""
                if mode == "save":
                    file.write_text(json.dumps(answer, sort_keys=True, default=str))
                elif not file.exists():
                    note = "  (no saved answer)"
                else:
                    changes = diff(clean(json.loads(file.read_text())), json.loads(json.dumps(answer, sort_keys=True, default=str)))
                    if changes:
                        bad += 1
                        note = "  DIFFERENT:\n      " + "\n      ".join(changes)
                    else:
                        note = "  same"
                print(f"{who[:6]} {who[7:]} {call[:66]:<66} {response.status_code} cmds={commands:<4} stages={stages:<4} {ms:>5}ms{note}")
    print(f"\n{'SAVED' if mode == 'save' else ('ALL SAME' if not bad else f'{bad} ANSWER(S) DIFFERENT')}")
    return bad


if __name__ == "__main__":
    sys.exit(1 if asyncio.run(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "")) else 0)
