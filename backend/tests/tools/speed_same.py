"""Same-answer proof for speed pockets: save every listed GET answer before a change, compare after it.
usage: speed_same.py save|compare CODE PHONE NAME   (answers kept in /root/sal/same/NAME_CODE.json)
Volatile stamps (generated_at, took_ms, ...) are ignored; everything else must be byte-identical."""
import json
import os
import sys

import httpx

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session

QUERY = {"from_date": "2026-04-01", "to_date": "2026-12-05", "date_from": "2026-04-01", "date_to": "2026-12-05"}
ROUTES = [
    ("/api/home/showcase", {}),
    ("/api/simple-reports/company/total-party-dues", QUERY),
    ("/api/dues-advance-book", QUERY),
    ("/api/dues-advance-book", {}),
    ("/api/simple-reports/company/concurrent-parties", QUERY),
    ("/api/simple-reports/company/party-individual-aggregate", QUERY),
    ("/api/simple-reports/company/site-trace", QUERY),
    ("/api/owner-app/v1/check", {}),
    ("/api/reports/operations/user-activity", QUERY),
    ("/api/employee-tracking/summary", QUERY),
]
VOLATILE = {"generated_at", "took_ms", "elapsed_ms", "checked_at", "server_time", "as_of_time", "made_at", "duration_ms", "ms", "seconds"}


def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items() if k not in VOLATILE}
    if isinstance(value, list):
        return [clean(v) for v in value]
    return value


def main(mode, code, phone, name):
    token = login_session(code, phone).headers["Authorization"]
    path = f"/root/sal/same/{name}_{code}.json"
    answers = {}
    with httpx.Client(timeout=300, headers={"Authorization": token}) as client:
        for route, params in ROUTES:
            r = client.get("http://localhost:8001" + route, params=params)
            answers[f"{route}?{sorted(params.items())}"] = {"status": r.status_code, "body": clean(r.json()) if r.headers.get("content-type", "").startswith("application/json") else r.text[:200]}
    if mode == "save":
        os.makedirs("/root/sal/same", exist_ok=True)
        with open(path, "w") as f:
            json.dump(answers, f)
        print("saved", len(answers), {k.split("?")[0]: v["status"] for k, v in answers.items()})
        return
    with open(path) as f:
        before = json.load(f)
    diff = [k for k in before if json.dumps(before[k], sort_keys=True) != json.dumps(answers.get(k), sort_keys=True)]
    print("compared", len(before), "different", len(diff), diff)


if __name__ == "__main__":
    main(*sys.argv[1:5])
