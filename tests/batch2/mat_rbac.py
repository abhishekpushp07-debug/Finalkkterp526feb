"""Batch2 · Materials step · access scope for Q08/I23/N04/N05: site viewers see only their own site stock (GET-only)."""
import json
import sys

sys.path.insert(0, '/app/backend/tests')
sys.path.insert(0, '/app/tests/batch2')
from auth_session_helper import login_session, BASE_URL  # noqa: E402
from site_tie import A, B, OFFICE, TODAY  # noqa: E402

VIEWERS = {"site_a_viewer": ("9017532602", A), "site_b_viewer": ("9017532603", B), "read_only": ("9017532604", A)}
Q08, I23 = "/api/simple-reports/sites/material-summary", "/api/reports/inventory/site-wise-stock"
N04, N05 = "/api/inventory-reports/by-item", "/api/inventory-reports/by-site"
WINDOWS = (("2000-01-01", TODAY), ("2026-07-01", "2026-07-31"), ("2026-08-01", TODAY))


def get(s, path, start, end, scope=None):
    if path == Q08:
        p = {"date_from": start, "date_to": end, **({"site_ids": scope} if scope else {})}
    elif path == I23:
        p = {"from_date": start, "to_date": end, **({"site_id": scope} if scope else {})}
    else:
        p = {"date_from": start, "date_to": end, **({"sites": scope} if scope else {})}
    return s.get(f"{BASE_URL}{path}", params=p, timeout=180)


def site_rows(path, body):
    if path == Q08:
        sec = body["sections"]
        return [(r["site_id"], r["item_id"], r["wp_stage_id"], r["closing_qty"], r["closing_value"]) for r in sec["positions"]], sec["in_transit"]
    if path == I23:
        return [(r["site_id"], None, None, None, r["closing_value"]) for r in body["sections"]["by_site"]], []
    if path == N05:
        return [(r["identity"], None, None, None, r["value"]) for r in body["data"]], []
    return None, None


def main():
    owner = login_session("FU1750", "9017532522")
    failures, probes = [], []
    for role, (phone, own) in VIEWERS.items():
        s = login_session("FU1750", phone)
        for start, end in WINDOWS:
            for path in (Q08, I23, N05, N04):
                mine = get(s, path, start, end)
                probes.append({"role": role, "report": path.split('/')[-1], "window": f"{start}..{end}", "http": mine.status_code})
                if mine.status_code != 200:
                    failures.append(f"{role} {path} default {mine.status_code} {mine.text[:150]}")
                    continue
                full = get(owner, path, start, end, own).json()
                if path == N04:
                    # N04 is per item; for a single-site actor it must equal the owner's view filtered to that site.
                    m = {tuple(r["identity"]): (r["quantity"], r["value"]) for r in mine.json()["data"]}
                    o = {tuple(r["identity"]): (r["quantity"], r["value"]) for r in full["data"]}
                    if m != o:
                        failures.append(f"{role} N04 {start}..{end} differs from owner own-site view: {set(m.items()) ^ set(o.items())}")
                    continue
                rows, transit = site_rows(path, mine.json())
                leaks = [r for r in rows if r[0] != own]
                if leaks:
                    failures.append(f"{role} {path} default leaks other sites {leaks[:3]}")
                if path == Q08:
                    bad = [t for t in transit if own not in (t.get("source_site_id"), t.get("destination_site_id"))]
                    if bad:
                        failures.append(f"{role} Q08 transit rows not touching own site {bad[:2]}")
                orows, _ = site_rows(path, full)
                if sorted(rows) != sorted(orows):
                    failures.append(f"{role} {path} {start}..{end} own-site rows differ from owner view")
        for foreign in {A, B, OFFICE} - {own}:
            for path in (Q08, I23, N05, N04):
                r = get(s, path, "2000-01-01", TODAY, foreign)
                probes.append({"role": role, "report": path.split('/')[-1], "foreign": foreign[:4], "http": r.status_code})
                if r.status_code != 403:
                    failures.append(f"{role} {path} foreign site {foreign[:4]} returned {r.status_code}")
        print(role, "done", flush=True)
    other = login_session("JO2026", "9000000201")
    for path in (Q08, I23, N05, N04):
        r = get(other, path, "2000-01-01", TODAY, A)
        rows = []
        if r.status_code == 200:
            rows, _ = site_rows(path, r.json()) if path != N04 else (r.json().get("data", []), [])
        probes.append({"role": "other_company_owner", "report": path.split('/')[-1], "foreign": A[:4], "http": r.status_code, "rows": len(rows or [])})
        if rows:
            failures.append(f"cross-company owner sees FU1750 {path} rows {rows[:2]}")
    json.dump({"probes": probes, "failures": failures}, open('/app/test_reports/batch2/mat_rbac.json', 'w'), indent=1)
    print("probes", len(probes), "failures", len(failures))
    for f in failures:
        print("  ", f)


if __name__ == "__main__":
    main()
