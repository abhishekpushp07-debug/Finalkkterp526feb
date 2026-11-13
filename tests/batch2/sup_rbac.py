"""Batch2 Suppliers · access scope: site viewers see only their site's supplier positions (GET-only)."""
import asyncio
import json
import sys

sys.path.insert(0, '/app/backend/tests')
sys.path.insert(0, '/app/tests/batch2')
from auth_session_helper import login_session, BASE_URL  # noqa: E402
from dbq import db  # noqa: E402
from sup_tie import raw_sources, run_window, TODAY  # noqa: E402

VIEWERS = {"site_a_viewer": "9017532602", "site_b_viewer": "9017532603", "read_only": "9017532604"}
SITE_NAMES = {"site_a_viewer": "Full175 Site A", "site_b_viewer": "Full175 Site B", "read_only": "Full175 Site A"}
REPORTS = ["/api/simple-reports/suppliers/due-summary", "/api/reports/dues-summary", "/api/reports/parties/supplier-analysis",
           "/api/simple-reports/people/labour-subcontract", "/api/reports/parties/outstanding-summary"]


def main():
    cid = asyncio.get_event_loop().run_until_complete(db.companies.find_one({"code": "FU1750"}, {"_id": 0, "id": 1}))["id"]
    src = asyncio.get_event_loop().run_until_complete(raw_sources(cid))
    by_name = {v: k for k, v in src["sites"].items()}
    out, failures = [], []
    for role, phone in VIEWERS.items():
        s = login_session("FU1750", phone)
        own = by_name[SITE_NAMES[role]]
        other = [sid for sid in src["sites"] if sid != own and sid in {b.get("site_id") for b in src["bills"]}]
        for start, end in (("2000-01-01", TODAY), ("2026-04-01", TODAY), ("2026-03-06", "2026-03-17")):
            res = run_window(s, src, start, end, own)
            failures += [f"{role} {start}..{end}: {f}" for f in res["failures"]]
            q = s.get(f"{BASE_URL}/api/simple-reports/suppliers/due-summary", params={"date_from": start, "date_to": end}, timeout=120).json()
            leaked = [r for r in q["table"] if r.get("site_id") and r["site_id"] != own]
            if leaked:
                failures.append(f"{role}: default Q01 shows other-site rows {[r['site'] for r in leaked]}")
        for sid in other:
            for path in REPORTS:
                key = "site_ids" if "simple-reports" in path else "site_id"
                r = s.get(f"{BASE_URL}{path}", params={key: sid}, timeout=60)
                body = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
                rows = body.get("table") or (body.get("sections") or {}).get("by_supplier_site") or (body.get("sections") or {}).get("payables") or []
                if r.status_code == 200 and any(x.get("site_id") == sid for x in rows):
                    failures.append(f"{role}: {path} returned rows for foreign site {src['sites'][sid]}")
                out.append({"role": role, "path": path, "foreign_site": src["sites"][sid], "http": r.status_code})
        print(role, "done")
    json.dump({"probes": out, "failures": failures}, open('/app/test_reports/batch2/sup_rbac.json', 'w'), indent=1)
    print("failures", len(failures))
    for f in failures[:30]:
        print("  ", f)
    print(sorted({(o["path"].split('/')[-1], o["http"]) for o in out}))


if __name__ == "__main__":
    main()
