"""Compare server-side latency old vs new backend through the MongoDB latency proxy (GET-only, one fresh connection per call)."""
import statistics
import sys
import time

import requests

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session  # noqa: E402

PATHS = ["/api/auth/me", "/api/sites", "/api/projects", "/api/party-types", "/api/saved-filters", "/api/masters/smart/parties",
         "/api/dashboard/stats", "/api/kpi/pack", "/api/dashboard/company-report/current_status_v1",
         "/api/simple-reports/company/detailed-analysis", "/api/bills", "/api/payments", "/api/simple-reports/suppliers/due-summary"]
PORTS = [int(p) for p in (sys.argv[3:] or ["8921", "8922"])]


def timed(port, path, auth):
    vals = []
    for _ in range(5):
        t0 = time.perf_counter()
        r = requests.get(f"http://127.0.0.1:{port}{path}", headers={"Authorization": auth, "Connection": "close"}, timeout=120)
        vals.append((time.perf_counter() - t0) * 1000)
        assert r.status_code == 200, (port, path, r.status_code, r.text[:200])
    return statistics.median(vals)


if __name__ == "__main__":
    code, phone = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("FU1750", "9017532522")
    auth = login_session(code, phone).headers["Authorization"]
    total = {p: 0 for p in PORTS}
    for path in PATHS:
        row = [timed(p, path, auth) for p in PORTS]
        for p, v in zip(PORTS, row):
            total[p] += v
        print(f"{path:58s} " + "  ".join(f"{p}:{v:6.0f}ms" for p, v in zip(PORTS, row)))
    print("TOTAL", {p: round(v) for p, v in total.items()})
