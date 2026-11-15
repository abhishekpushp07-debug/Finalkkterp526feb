"""Batch2 · Staff step · access scope for Q13/Q11/C5: site viewers see only their own site (GET-only).

Multi-site payroll slips are hidden from single-site actors by design (salary scope), so salary fields may be lower than the
owner's own-site view; advances, loans, receipts and P2 of the own site must match the owner exactly.
"""
import json
import sys

sys.path.insert(0, '/app/backend/tests')
sys.path.insert(0, '/app/tests/batch2')
from auth_session_helper import login_session, BASE_URL  # noqa: E402
from site_tie import A, B, OFFICE, TODAY  # noqa: E402

VIEWERS = {"site_a_viewer": ("9017532602", A), "site_b_viewer": ("9017532603", B), "read_only": ("9017532604", A)}
Q13, Q11, C5 = "/api/simple-reports/people/staff-advance", "/api/simple-reports/people/party-summary", "/api/simple-reports/people/lender-interest"
NON_SALARY = ("advance_given", "advance_pending", "opening_advance", "period_advance_given", "period_advance_settled")
WINDOWS = ((None, TODAY), ("2026-07-01", "2026-07-31"), ("2026-09-01", TODAY))


def rows_of(path, body):
    if path == Q13:
        return [(r["site_id"], r) for r in body["table"]]
    if path == Q11:
        return [(r.get("site_id"), r) for sec in ("payables", "receivables", "deferred_claims") for r in body["sections"].get(sec, [])]
    return [(r.get("site_id"), r) for r in body["sections"]["positions"]]


def main():
    owner = login_session("FU1750", "9017532522")
    failures, probes = [], []
    for role, (phone, own) in VIEWERS.items():
        s = login_session("FU1750", phone)
        for start, end in WINDOWS:
            params = {k: v for k, v in (("date_from", start), ("date_to", end)) if v}
            for path in (Q13, Q11, C5):
                r = s.get(f"{BASE_URL}{path}", params=params, timeout=180)
                probes.append({"role": role, "report": path.split('/')[-1], "window": f"{start}..{end}", "http": r.status_code})
                if r.status_code != 200:
                    failures.append(f"{role} {path} default {r.status_code} {r.text[:150]}")
                    continue
                mine = rows_of(path, r.json())
                leaks = [x for x in mine if x[0] not in (own, None)]
                if leaks:
                    failures.append(f"{role} {path} leaks other sites {[x[0][:4] for x in leaks][:3]}")
                full = rows_of(path, owner.get(f"{BASE_URL}{path}", params={**params, "site_ids": own}, timeout=180).json())
                if path == Q13:
                    o = {x[1]["staff_party_id"]: x[1] for x in full}
                    for _, row in mine:
                        ref = o.get(row["staff_party_id"], {})
                        diff = {k: (row[k], ref.get(k)) for k in NON_SALARY if abs((row[k] or 0) - (ref.get(k) or 0)) > 0.011}
                        if diff:
                            failures.append(f"{role} Q13 {start}..{end} own-site advance fields differ from owner: {diff}")
                        bridge = row["opening_salary_net"] + row["period_entitlement"] - row["period_recovered"] - row["period_paid"]
                        if abs(bridge - (row["salary_due"] - row["salary_overpayment"])) > 0.011:
                            failures.append(f"{role} Q13 {start}..{end} bridge broken in scoped view")
                else:
                    key = (lambda x: (x[1]["family"], x[1].get("source_id"), x[1]["amount"])) if path == Q11 else (lambda x: (x[1]["source_id"], x[1]["principal_outstanding"]))
                    skip = {"salary_payable", "salary_overpayment"}
                    m = sorted(key(x) for x in mine if path != Q11 or x[1]["family"] not in skip)
                    o = sorted(key(x) for x in full if path != Q11 or x[1]["family"] not in skip)
                    if m != o:
                        failures.append(f"{role} {path} {start}..{end} own-site non-salary rows differ from owner view")
        for foreign in {A, B, OFFICE} - {own}:
            for path in (Q13, Q11, C5):
                r = s.get(f"{BASE_URL}{path}", params={"site_ids": foreign}, timeout=120)
                probes.append({"role": role, "report": path.split('/')[-1], "foreign": foreign[:4], "http": r.status_code})
                if r.status_code != 403:
                    failures.append(f"{role} {path} foreign site {foreign[:4]} returned {r.status_code}")
        print(role, "done", flush=True)
    other = login_session("JO2026", "9000000201")
    for path in (Q13, Q11, C5):
        r = other.get(f"{BASE_URL}{path}", params={"site_ids": A}, timeout=120)
        rows = rows_of(path, r.json()) if r.status_code == 200 else []
        probes.append({"role": "other_company_owner", "report": path.split('/')[-1], "foreign": A[:4], "http": r.status_code, "rows": len(rows)})
        if rows:
            failures.append(f"cross-company owner sees FU1750 {path} rows")
    json.dump({"probes": probes, "failures": failures}, open('/app/test_reports/batch2/staff_rbac.json', 'w'), indent=1)
    print("probes", len(probes), "failures", len(failures))
    for f in failures:
        print("  ", f)


if __name__ == "__main__":
    main()
