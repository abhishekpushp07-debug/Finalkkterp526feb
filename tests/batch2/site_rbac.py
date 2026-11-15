"""Batch2 · Sites step · access scope for Q06/E02: site viewers see only their own site (GET-only)."""
import json
import sys

sys.path.insert(0, '/app/backend/tests')
sys.path.insert(0, '/app/tests/batch2')
from auth_session_helper import login_session, BASE_URL  # noqa: E402
from site_tie import A, B, OFFICE, TODAY  # noqa: E402

VIEWERS = {"site_a_viewer": ("9017532602", A), "site_b_viewer": ("9017532603", B), "read_only": ("9017532604", A)}
# Owner decision 2026-11-14: a single-site actor sees its own site's full payroll COST and PAID share, so those must match.
# Staff salary payable is a person-level balance from whole payroll records (Batch 7 Salary scope) and may still differ.
PAYROLL = {"salary_payable", "total_payables"}
Q06, E02 = "/api/simple-reports/sites/money-snapshot", "/api/expense-reports/by-site"


def main():
    owner = login_session("FU1750", "9017532522")
    failures, probes = [], []
    for role, (phone, own) in VIEWERS.items():
        s = login_session("FU1750", phone)
        for start, end in (("2000-01-01", TODAY), ("2026-04-01", TODAY), ("2026-03-06", "2026-03-17")):
            mine = s.get(f"{BASE_URL}{Q06}", params={"date_from": start, "date_to": end}, timeout=180)
            probes.append({"role": role, "report": "Q06 default", "window": f"{start}..{end}", "http": mine.status_code})
            if mine.status_code != 200:
                failures.append(f"{role} Q06 default {mine.status_code} {mine.text[:150]}")
                continue
            rows = mine.json()["sections"]["sites"]
            if any(r["site_id"] != own for r in rows):
                failures.append(f"{role} Q06 default leaks {[r['site'] for r in rows if r['site_id'] != own]}")
            full = {r["site_id"]: r for r in owner.get(f"{BASE_URL}{Q06}", params={"date_from": start, "date_to": end}, timeout=180).json()["sections"]["sites"]}.get(own, {})
            for r in rows:
                diff = {k: (v, full.get(k)) for k, v in r.items() if k not in PAYROLL and isinstance(v, (int, float)) and abs(v - (full.get(k) or 0)) > 0.011}
                if diff:
                    failures.append(f"{role} {start}..{end} own-site non-payroll differs from owner view: {diff}")
            e = s.get(f"{BASE_URL}{E02}", params={"date_from": start, "date_to": end}, timeout=180)
            probes.append({"role": role, "report": "E02 default", "window": f"{start}..{end}", "http": e.status_code})
            if e.status_code == 200 and any(r.get("site_id") not in (own, None) for r in e.json()["by_site"]):
                failures.append(f"{role} E02 default leaks other sites")
        for foreign in {A, B, OFFICE} - {own}:
            for path, key in ((Q06, "site_ids"), (E02, "sites")):
                r = s.get(f"{BASE_URL}{path}", params={key: foreign}, timeout=120)
                probes.append({"role": role, "report": path.split('/')[-1], "foreign": foreign[:4], "http": r.status_code})
                if r.status_code != 403:
                    failures.append(f"{role} {path} foreign site {foreign[:4]} returned {r.status_code}")
        print(role, "done", flush=True)
    other = login_session("JO2026", "9000000201")
    r = other.get(f"{BASE_URL}{Q06}", params={"site_ids": A}, timeout=120)
    rows = r.json().get("sections", {}).get("sites", []) if r.status_code == 200 else []
    probes.append({"role": "other_company_owner", "report": "Q06", "foreign": A[:4], "http": r.status_code, "rows": len(rows)})
    if rows:
        failures.append(f"cross-company owner sees FU1750 site rows {rows}")
    json.dump({"probes": probes, "failures": failures}, open('/app/test_reports/batch2/site_rbac.json', 'w'), indent=1)
    print("probes", len(probes), "failures", len(failures))
    for f in failures:
        print("  ", f)


if __name__ == "__main__":
    main()
