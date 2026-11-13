"""Counts MongoDB operations per API request using the local mongod profiler (preview only, GET-only by default)."""
import sys
import time

import requests
from pymongo import MongoClient

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session  # noqa: E402

LOCAL = "http://localhost:8001"
env = dict(l.split("=", 1) for l in open('/app/backend/.env').read().split() if "=" in l)
mdb = MongoClient(env["MONGO_URL"].strip('"'))[env["DB_NAME"].strip('"')]

PATHS = ["/api/auth/me", "/api/sites", "/api/projects", "/api/party-types", "/api/saved-filters", "/api/masters/smart/parties",
         "/api/dashboard/stats", "/api/kpi/pack", "/api/dashboard/company-report/current_status_v1",
         "/api/simple-reports/company/detailed-analysis", "/api/bills", "/api/payments", "/api/simple-reports/suppliers/due-summary"]


def count(session, method, path, **kw):
    mdb.command("profile", 0)
    mdb.system.profile.drop()
    mdb.command("profile", 2)
    t0 = time.perf_counter()
    r = session.request(method, LOCAL + path, timeout=120, **kw)
    ms = (time.perf_counter() - t0) * 1000
    mdb.command("profile", 0)
    ops = list(mdb.system.profile.find({"ns": {"$not": {"$regex": r"\.system\."}}}, {"op": 1, "ns": 1, "millis": 1, "command": 1}))
    by = {}
    for o in ops:
        key = f"{o['op']}:{o['ns'].split('.', 1)[1]}"
        by[key] = by.get(key, 0) + 1
    return r.status_code, round(ms), len(ops), sorted(by.items(), key=lambda x: -x[1])[:8]


if __name__ == "__main__":
    s = login_session(sys.argv[1] if len(sys.argv) > 1 else "FU1750", sys.argv[2] if len(sys.argv) > 2 else "9017532522")
    local = requests.Session()
    local.headers.update({"Authorization": s.headers["Authorization"]})
    for p in PATHS:
        code, ms, n, top = count(local, "GET", p)
        print(f"{code} {ms:5d}ms ops={n:4d} {p}  {top[:5]}")
