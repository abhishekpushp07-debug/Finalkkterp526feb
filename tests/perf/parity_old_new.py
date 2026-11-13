"""Old tree (8921) vs new tree (8922): identical JSON for money endpoints (GET-only). Volatile timing fields ignored."""
import json
import sys

import requests

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session  # noqa: E402

VOLATILE = {"elapsed_ms", "db_queries", "generated_at", "server_time_ms", "computed_at", "as_of", "timing", "perf", "query_ms", "cache"}
USERS = [("FU1750", "9017532522"), ("FU1750", "9017532602"), ("GC0001", "9000000001"), ("JO2026", "9000000201"), ("LO2600", "9000999000")]
CALLS = [("/api/dashboard/company-report/current_status_v1", {}), ("/api/dashboard/company-report/current_status_v1", {"from_date": "2026-01-01", "to_date": "2026-09-30"}),
         ("/api/dashboard/company-report/summary_v1", {}), ("/api/kpi/pack", {}), ("/api/dashboard/stats", {}),
         ("/api/simple-reports/company/detailed-analysis", {}), ("/api/simple-reports/suppliers/due-summary", {}), ("/api/bills", {}), ("/api/payments", {}),
         ("/api/auth/me", {}), ("/api/sites", {}), ("/api/party-types", {}), ("/api/projects", {}),
         ("/api/ledgers/ab3ad76f-af39-47e9-b954-a5b346cdc283", {}), ("/api/ledgers/d2ce362c-03f4-430d-839b-43b25bc7a792", {}),
         ("/api/ledgers/7b042d6b-931d-4ae1-9774-678befb656a4", {}), ("/api/ledgers/9d91e929-84a1-429c-928f-65b8086719d4", {})]


def strip(o):
    if isinstance(o, dict):
        return {k: strip(v) for k, v in o.items() if k not in VOLATILE}
    if isinstance(o, list):
        return [strip(v) for v in o]
    return o


def main():
    bad = 0
    for code, phone in USERS:
        auth = login_session(code, phone).headers["Authorization"]
        for path, params in CALLS:
            out = []
            for port in (8921, 8922):
                r = requests.get(f"http://127.0.0.1:{port}{path}", params=params, headers={"Authorization": auth}, timeout=180)
                out.append((r.status_code, strip(r.json()) if r.headers.get("content-type", "").startswith("application/json") else r.text))
            same = out[0] == out[1]
            bad += not same
            print("SAME" if same else "DIFF", code, phone[-4:], path, params, out[0][0], out[1][0])
            if not same:
                a, b = json.dumps(out[0][1], sort_keys=True), json.dumps(out[1][1], sort_keys=True)
                i = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))
                print("   old:", a[max(0, i - 120):i + 120]); print("   new:", b[max(0, i - 120):i + 120])
    print("DIFFS", bad)


if __name__ == "__main__":
    main()
