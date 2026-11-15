"""Batch3 · access scope for site cards and Q07/Q09/Q10/J25/J26/J27/L02/R03 (GET-only).

Site viewers see only their own site everywhere (cards, every card drilldown, every report); asking for another site is
refused (403); the company-level drilldown for a viewer covers only permitted sites; another company sees nothing.
"""
import json
import sys

sys.path.insert(0, '/app/backend/tests')
sys.path.insert(0, '/app/tests/batch2')
sys.path.insert(0, '/app/tests/batch3')
from auth_session_helper import login_session, BASE_URL  # noqa: E402
from site_cards_tie import A, B, OFFICE, F_OFFICE, TODAY, DRILL  # noqa: E402

VIEWERS = {"site_a_viewer": ("9017532602", A), "site_b_viewer": ("9017532603", B), "read_only": ("9017532604", A)}
# Owner decision 2026-11-14: a single-site actor sees its own site's FULL share of mixed-site payroll (earned + paid),
# so every own-site number, payroll included, must equal the owner's number for that site.
PAYROLL = set()
SITE_ROWS = {"Q07": lambda d: {r["site_id"]: r for r in d["table"]}, "J26": lambda d: {r["site_id"]: r for r in d["sections"]["by_site"]},
             "J27": lambda d: {r["site_id"]: r for r in d["sections"]["by_site"]}, "L02": lambda d: {r["site_id"]: r for r in d["sites"]}}


def numeric_diff(mine, theirs):
    return {k: (v, theirs.get(k)) for k, v in mine.items() if isinstance(v, (int, float)) and not isinstance(v, bool)
            and abs(v - (theirs.get(k) or 0)) > 0.011}
CS = "/api/dashboard/company-report/current_status_v1"
DRILL_PATH = "/api/simple-reports/company/partb-drilldown"
REPORTS = [("Q07", "/api/simple-reports/sites/cost-split", "site_ids", {"date_from": "2000-01-01", "date_to": TODAY}, lambda d: [r["site_id"] for r in d["table"]]),
           ("Q09", "/api/simple-reports/sites/due-snapshot", "site_ids", {"date_to": TODAY}, lambda d: [r["site_id"] for r in d["table"]]),
           ("Q10", "/api/simple-reports/sites/unchecked-control", "site_ids", {}, lambda d: [r["site"] for r in d["table"]]),
           ("J26", "/api/reports/projects/site-performance", "site_id", {"period": "custom", "from_date": "2000-01-01", "to_date": TODAY}, lambda d: [r["site_id"] for r in d["sections"]["by_site"]]),
           ("J27", "/api/reports/projects/cost-analysis", "site_id", {"period": "custom", "from_date": "2000-01-01", "to_date": TODAY}, lambda d: [r["site_id"] for r in d["sections"]["by_site"]]),
           ("L02", "/api/reports/site-profit", "site_id", {"from_date": "2000-01-01", "to_date": TODAY}, lambda d: [r["site_id"] for r in d["sites"]]),
           ("J25", "/api/reports/projects/overview", "site_id", {}, lambda d: [p["id"] for p in d["sections"]["projects"]])]
NAMES = {A: "Full175 Site A", B: "Full175 Site B"}


def main():
    owner = login_session("FU1750", "9017532522")
    failures, probes = [], []

    def probe(s, role, label, path, params, expect=200):
        r = s.get(f"{BASE_URL}{path}", params=params, timeout=180)
        probes.append({"role": role, "check": label, "http": r.status_code, "expected": expect})
        if r.status_code != expect:
            failures.append(f"{role} {label}: HTTP {r.status_code} expected {expect} {r.text[:120]}")
            return None
        return r.json() if expect == 200 else None

    full = {r["site_id"]: r for r in owner.get(f"{BASE_URL}{CS}", params={"site_id": "all", "from_date": "2000-01-01", "to_date": TODAY}, timeout=180).json()["site_table"]}
    for role, (phone, own) in VIEWERS.items():
        s = login_session("FU1750", phone)
        foreign = [x for x in (A, B, OFFICE, F_OFFICE) if x != own]
        mine = probe(s, role, "card default", CS, {"site_id": "all", "from_date": "2000-01-01", "to_date": TODAY})
        if mine:
            rows = mine["site_table"]
            if [r["site_id"] for r in rows] != [own]:
                failures.append(f"{role} card default shows {[r['site_name'] for r in rows]}")
            for r in rows:
                diff = {**numeric_diff(r, full[own]), **{f"cost_components.{k}": v for k, v in
                        numeric_diff(r.get("cost_components") or {}, full[own].get("cost_components") or {}).items()}}
                if diff:
                    failures.append(f"{role} own card differs from owner (incl. payroll): {diff}")
                probes.append({"role": role, "check": "own card vs owner (all fields incl. salary)", "equal": not diff,
                               "salary_earned": r.get("salary_earned"), "salary_paid": r.get("salary_paid")})
            for field, (card_key, _) in DRILL.items():
                d = probe(s, role, f"drill {field} company-level", DRILL_PATH, {"field": field, "date_from": "2000-01-01", "date_to": TODAY})
                if d is None:
                    continue
                total = d.get("meta", {}).get("total", d.get("total"))
                card = rows[0].get(card_key) or 0
                if card_key not in PAYROLL and abs((total or 0) - card) > 0.011:
                    failures.append(f"{role} drill {field} company-level total {total} != own card {card}")
                text = json.dumps(d["rows"])
                for other in foreign:
                    if other in NAMES and NAMES[other] in text and field != "transfer_net":
                        failures.append(f"{role} drill {field} company-level shows {NAMES[other]}")
        for other in foreign:
            probe(s, role, f"card foreign {other[:4]}", CS, {"site_id": other}, 403)
            for field in DRILL:
                probe(s, role, f"drill {field} foreign {other[:4]}", DRILL_PATH, {"field": field, "site_id": other}, 403)
            probe(s, role, f"R03 foreign {other[:4]}", "/api/source-reports/site-cost", {"site_id": other, "from_date": "2000-01-01", "to_date": TODAY}, 403)
            for rid, path, key, params, _ in REPORTS:
                probe(s, role, f"{rid} foreign {other[:4]}", path, {**params, key: other}, 403)
        probe(s, role, "card two sites incl foreign", CS, {"site_id": f"{A},{B}"}, 403)
        probe(s, role, "R03 own", "/api/source-reports/site-cost", {"site_id": own, "from_date": "2000-01-01", "to_date": TODAY})
        opts = probe(s, role, "R03 site options", "/api/source-reports/site-cost/options", {})
        if opts and [x["id"] for x in opts["sites"]] != [own]:
            failures.append(f"{role} R03 options list {[x['name'] for x in opts['sites']]}")
        for rid, path, key, params, ids in REPORTS:
            d = probe(s, role, f"{rid} default", path, params)
            if d is None:
                continue
            got = ids(d)
            if rid in SITE_ROWS:
                theirs = SITE_ROWS[rid](owner.get(f"{BASE_URL}{path}", params={**params, key: own}, timeout=180).json()).get(own, {})
                diff = numeric_diff(SITE_ROWS[rid](d).get(own, {}), theirs)
                probes.append({"role": role, "check": f"{rid} own-site row vs owner (incl. salary)", "equal": not diff})
                if diff:
                    failures.append(f"{role} {rid} own-site row differs from owner: {diff}")
            allowed = {own, NAMES.get(own)} if rid != "J25" else set()
            if rid == "J25":
                if got:
                    failures.append(f"{role} J25 shows project(s) whose sites are partly outside scope: {got}")
            elif set(got) - allowed:
                failures.append(f"{role} {rid} default leaks {set(got) - allowed}")
        print(role, "done", flush=True)
    other = login_session("JO2026", "9000000201")
    r = other.get(f"{BASE_URL}{CS}", params={"site_id": A}, timeout=120)
    rows = r.json().get("site_table", []) if r.status_code == 200 else []
    probes.append({"role": "other_company_owner", "check": "card FU1750 site", "http": r.status_code, "rows": len(rows)})
    if rows:
        failures.append(f"cross-company owner sees FU1750 card {rows}")
    for field in DRILL:
        r = other.get(f"{BASE_URL}{DRILL_PATH}", params={"field": field, "site_id": A, "date_from": "2000-01-01", "date_to": TODAY}, timeout=120)
        body = r.json() if r.status_code == 200 else {}
        probes.append({"role": "other_company_owner", "check": f"drill {field} FU1750 site", "http": r.status_code, "rows": len(body.get("rows", []))})
        if body.get("rows"):
            failures.append(f"cross-company owner drill {field} returns FU1750 rows")
    r = other.get(f"{BASE_URL}/api/source-reports/site-cost", params={"site_id": A, "from_date": "2000-01-01", "to_date": TODAY}, timeout=120)
    probes.append({"role": "other_company_owner", "check": "R03 FU1750 site", "http": r.status_code})
    if r.status_code == 200:
        failures.append("cross-company owner opens FU1750 R03")
    json.dump({"probes": probes, "failures": failures}, open('/app/test_reports/batch3/site_cards_rbac.json', 'w'), indent=1)
    print("probes", len(probes), "failures", len(failures))
    for f in failures:
        print("  ", f)


if __name__ == "__main__":
    main()
