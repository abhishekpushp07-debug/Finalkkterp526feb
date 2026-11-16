"""GET-only probe of the 10 Batch7 salary reports + D07 on FU1750."""
import json
import sys

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session

s = login_session("FU1750", "9017532522")
R = "/api/salary-v2/reports/"
C = "/api/salary-v2/ctc-reports/"
paths = [R + "salary-register", R + "site-cost-summary", R + "staff-ledger-summary", R + "payment-status",
         R + "components-breakdown", R + "designation-summary", R + "total-report", C + "site-wise", C + "month-wise",
         C + "period-wise", "/api/detailed-reports/salary-payments"]
for p in paths:
    r = s.get(BASE_URL + p, params=dict(a.split("=") for a in sys.argv[1:]), timeout=120)
    body = r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text[:200]
    print("====", p, r.status_code, round(r.elapsed.total_seconds(), 2))
    if isinstance(body, dict):
        secs = body.get("sections") or {}
        print(" keys", list(body.keys()), "sections", {k: (len(v) if isinstance(v, list) else "obj") for k, v in secs.items()})
        print(" summary", json.dumps(secs.get("summary") or body.get("summary") or body.get("tiles"))[:900])
        for k, v in secs.items():
            if isinstance(v, list) and v:
                print(" first", k, json.dumps(v[0])[:700])
        if body.get("cards"):
            print(" card", json.dumps(body["cards"][0])[:700])
    else:
        print(body)
