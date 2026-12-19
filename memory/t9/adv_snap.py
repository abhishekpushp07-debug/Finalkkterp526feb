"""Read-only snapshot of money endpoints touched by removing the old supplier-advance switch. Usage: python3 adv_snap.py before|after; compare prints diffs."""
import json
import sys

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session

B = [line.split("=", 1)[1].strip() for line in open("/app/frontend/.env") if line.startswith("REACT_APP_BACKEND_URL")][0]
WHO = [("ST7301", "9111107301"), ("JO2026", "9000000201")]
PATHS = ["/api/simple-reports/company/detailed-analysis", "/api/dashboard/company-report/summary_v1", "/api/dashboard/company-report/current_status_v1",
         "/api/simple-reports/company/site-trace", "/api/expense-reports/summary", "/api/owner-app/v1/reports/current-status",
         "/api/owner-app/v1/reports/expense.summary", "/api/owner-app/v1/reports/company-insights"]
SKIP = ("generated_at", "as_of", "checked_at", "server_time", "cached", "elapsed", "took", "timing", "duration", "ms", "request_id", "now")


def nums(x, path="", out=None):
    out = {} if out is None else out
    if isinstance(x, dict):
        for k, v in x.items():
            if not any(s == k or k.endswith("_" + s) for s in SKIP):
                nums(v, f"{path}.{k}", out)
    elif isinstance(x, list):
        for i, v in enumerate(x):
            nums(v, f"{path}[{i}]", out)
    elif isinstance(x, (int, float, str)) and not isinstance(x, bool):
        out[path] = x
    return out


def snap():
    res = {}
    for code, phone in WHO:
        s = login_session(code, phone)
        for p in PATHS:
            r = s.get(B + p, timeout=280)
            res[f"{code}{p}"] = {"status": r.status_code, "n": nums(r.json()) if r.headers.get("content-type", "").startswith("application/json") else {}}
            print(code, p, r.status_code, len(res[f"{code}{p}"]["n"]), flush=True)
    return res


mode = sys.argv[1]
data = snap()
if mode == "before":
    json.dump(data, open("/tmp/adv_before.json", "w"))
else:
    old = json.load(open("/tmp/adv_before.json"))
    for key, v in data.items():
        o = old.get(key, {"status": None, "n": {}})
        diff = [(k, o["n"].get(k), v["n"].get(k)) for k in sorted(set(o["n"]) | set(v["n"])) if o["n"].get(k) != v["n"].get(k)]
        print("==", key, o["status"], "->", v["status"], "diffs", len(diff), "changed", [d for d in diff if d[1] is not None and "computed_at" not in d[0]][:5])
        for d in diff[:12]:
            print("   ", d)
