"""Plan 10 Dec speed pockets (read only): server time (Server-Timing) and phone-side time of every request a screen makes, per company.
First call = after a save elsewhere (cold); then 5 more (warm). Target: server p95 150 ms per screen request."""
import json
import re
import statistics
import sys
import time

import requests

sys.path.insert(0, "/app/backend/tests/readiness")
import jan1_report as jr  # noqa: E402
from control_sources import today_ist  # noqa: E402

TODAY = today_ist()
FY = ("2026-04-01", TODAY)
MONTH_AGO = "2026-11-09"


def screens(party_id):
    p = {"date_from": FY[0], "date_to": FY[1]}
    return {
        "Dashboard": [("/api/kpi/pack", {"from_date": MONTH_AGO, "to_date": TODAY}), ("/api/user/widget-settings", {}), ("/api/home/showcase", {}),
                      ("/api/deposits/overdue", {}), ("/api/outstanding/retention-due", {}), ("/api/inventory-reports/low-stock", {})],
        "Analysis": [("/api/simple-reports/company/detailed-analysis", {**p, "include_office": "true"}), ("/api/dashboard/company-insights/insights_v1", {})],
        "Reports": [("/api/dues-advance-book", {}), ("/api/detailed-reports/total-expense", p), ("/api/simple-reports/company/net-profit", p),
                    ("/api/simple-reports/company/partb-drilldown", {"field": "jama_outstanding", **p}),
                    *([(f"/api/ledgers/{party_id}", {"include_links": "true", "paid_from": "true", "page": 1})] if party_id else [])],
        "Checking": [("/api/checking/pending", {})],
        "CA / Tally": [("/api/ca-book/tally", p), ("/api/ca-book/tally/batches", {}), ("/api/ca-book/milaan", p)],
    }


def ms(r):
    m = re.search(r"dur=([\d.]+)", r.headers.get("Server-Timing", ""))
    return float(m.group(1)) if m else None


def run(code, rounds=6):
    c = jr.db.companies.find_one({"code": code})
    u = jr.db.users.find_one({"company_id": c["id"], "is_owner": True})
    s = requests.Session()
    s.headers["Authorization"] = "Bearer " + jr.create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})
    party = jr.db.parties.find_one({"company_id": c["id"], "is_deleted": {"$ne": True}}, {"id": 1})
    out = {}
    for screen, calls in screens(party and party["id"]).items():
        rows = []
        for path, params in calls:
            server, phone, status = [], [], set()
            for _ in range(rounds):
                t0 = time.time()
                r = s.get(jr.API + path, params=params, timeout=180)
                phone.append(round((time.time() - t0) * 1000))
                server.append(ms(r))
                status.add(r.status_code)
            warm = sorted(x for x in server[1:] if x is not None)
            rows.append({"path": path, "status": sorted(status), "first_ms": server[0], "warm_p50": statistics.median(warm) if warm else None,
                         "warm_max": max(warm) if warm else None, "phone_first": phone[0], "phone_p50": statistics.median(phone[1:])})
        out[screen] = rows
    return out


if __name__ == "__main__":
    report = {code: run(code) for code in (sys.argv[1:] or ["ST7301", "WA2606"])}
    label = time.strftime("%H%M")
    open(f"/app/test_reports/screen_speed_{label}.json", "w").write(json.dumps(report, indent=1))
    for code, scr in report.items():
        for screen, rows in scr.items():
            for r in rows:
                flag = "SLOW" if (r["warm_max"] or 0) > 150 or (r["first_ms"] or 0) > 150 else "ok  "
                print(code, f"{screen:10}", flag, f"first {r['first_ms']!s:>7} warm p50 {r['warm_p50']!s:>6} max {r['warm_max']!s:>6} | phone {r['phone_first']}/{r['phone_p50']}",
                      r["status"], r["path"])
    print("saved", f"/app/test_reports/screen_speed_{label}.json")
