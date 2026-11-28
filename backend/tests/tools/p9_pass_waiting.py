"""Pocket 9 tidy-up: the Step Checker passes the P2 test entries that today's test runs left waiting in ST7301.
Nothing is deleted. Each entry is opened and really waited 30 seconds. It refuses to start if anything waiting is not a TEST deal of today."""
import datetime
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

TAG = datetime.datetime.now().strftime("%H%M%S")
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
OUT = f"/app/test_reports/pocket9/pass_waiting_{TAG}.json"
P2 = ("p2_deals", "p2_receipts")
owner, checker = login_session("ST7301", "9111107301"), login_session("ST7301", "9111107303")


def get(s, path, **params):
    r = s.get(f"{BASE_URL}{path}", params=params, timeout=110)
    assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"
    return r.json()


def waiting():
    return [e for e in get(checker, "/api/checking/pending")["entries"] if e.get("_module") in P2]


deals = {d["deal_no"]: d for d in get(owner, "/api/p2/deals", limit=200)["deals"]}
rows = waiting()
strangers = [e["_ref"] for e in rows if not (lambda d: d and d["deal_date"] == TODAY and str(d.get("notes") or "").startswith("TEST"))(deals.get(e["_ref"].split(" · ")[0]))]
assert not strangers, f"not a TEST deal of today, nothing was touched: {strangers}"
rows.sort(key=lambda e: (e["_ref"].split(" · ")[0], e["_module"] != "p2_deals", e["_ref"]))
log = {"tag": TAG, "date": TODAY, "found": len(rows), "passed": [], "fails": []}
for e in rows:
    ahead = (e.get("_date") or "") > TODAY
    opened = checker.post(f"{BASE_URL}/api/checking/{e['_module']}/{e['id']}/open", json={"page_session_id": f"p9 tidy {TAG} {e['id']}"}, timeout=110).json()
    time.sleep((opened.get("remaining_seconds") or 0) + 1)
    comment = "TEST p9 tidy-up: dated ahead, made before the date rule was added" if ahead else "TEST p9 tidy-up"
    r = checker.post(f"{BASE_URL}/api/checking/{e['_module']}/{e['id']}/verify", json={"checked_status": "checked", "checkbox_confirmed": True, "comment": comment,
                     "request_id": f"p9 tidy {TAG} {e['id']}"}, timeout=110)
    (log["passed"] if r.status_code == 200 else log["fails"]).append([e["_label"], e["_ref"], e["_amount"], e.get("_date"), r.status_code, "" if r.status_code == 200 else r.text[:200]])
    print(("PASS " if r.status_code == 200 else "FAIL ") + f"{e['_label']} {e['_ref']} {e['_amount']} {e.get('_date')}", flush=True)
    json.dump(log, open(OUT, "w"), indent=1)
log["still_waiting"] = [e["_ref"] for e in waiting()]
json.dump(log, open(OUT, "w"), indent=1)
print("DONE passed", len(log["passed"]), "fails", log["fails"], "still waiting", log["still_waiting"], "| journal", OUT, flush=True)
