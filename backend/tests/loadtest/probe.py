"""LOADTEST probe: every manifest company answers its own screens with its own data (owner + one staff)."""
import json
import sys

import requests

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
import fixture  # noqa: E402

B = "http://localhost:8001"
PATHS = ["/api/auth/me", "/api/sites", "/api/parties?limit=5", "/api/kpi/pack", "/api/dashboard/stats", "/api/bills?limit=50",
         "/api/expenses?limit=50", "/api/payments?limit=50", "/api/challans?limit=50"]


def size(body):
    if isinstance(body, list):
        return len(body)
    if isinstance(body, dict):
        for k in ("data", "items", "bills", "expenses", "payments", "challans", "entries"):
            if isinstance(body.get(k), list):
                return len(body[k])
    return "-"


if __name__ == "__main__":
    m = json.load(open("/app/test_reports/loadtest/manifest.json"))
    tok = fixture.tokens(m)
    for c in m["companies"][: int(sys.argv[1]) if len(sys.argv) > 1 else 3]:
        for who, t in [("owner", tok[c["id"]][0])] + ([("staff", tok[c["id"]][1])] if c["staff_ids"] else []):
            for p in PATHS:
                r = requests.get(B + p, headers={"Authorization": "Bearer " + t}, timeout=60)
                body = r.json() if "json" in r.headers.get("content-type", "") else None
                print(c["code"], who, p, r.status_code, round(r.elapsed.total_seconds() * 1000), size(body), r.text[:90] if r.status_code != 200 else "")
