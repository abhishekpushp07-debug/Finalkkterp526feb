"""Lean probe (read-only): a salary payment's photos open only for people who see that payment in the Salary payments list
(the whole parent slip must be inside their sites). Site-limited people with the salary or Checking right are tried on every
salary payment of their company (up to 400); the Owner must still open every one.
usage: python3 salary_photos.py [CODE ...]"""
import json
import sys
from collections import Counter

sys.path.insert(0, "/app/backend/tests/tools/lean")
from perm_people import API, database, people, session, tag  # noqa: E402


def listed(s):
    seen, page = set(), 1
    while True:
        r = s.get(f"{API}/salary-v2/payments", params={"limit": 200, "page": page}, timeout=120)
        r.raise_for_status()
        rows = r.json()["payments"]
        seen |= {p["id"] for p in rows}
        if len(rows) < 200:
            return seen
        page += 1


def by_rule(db, cid, pids, sites):
    """No salary-list right (Checking only): the same wall, from the parent slip (or posted salary-arrears opening)."""
    ok = set()
    for pay in db.salary_payments.find({"company_id": cid, "id": {"$in": pids}}, {"_id": 0, "id": 1, "slip_id": 1}):
        slip = db.salary_slips.find_one({"company_id": cid, "id": pay.get("slip_id")}, {"_id": 0, "site_costs": 1})
        if slip:
            got = {r.get("site_id") for r in slip.get("site_costs") or []}
            if got and None not in got and got <= set(sites):
                ok.add(pay["id"])
        elif db.opening_balances.find_one({"company_id": cid, "id": pay.get("slip_id"), "kind": "salary_arrears", "status": "posted",
                                           "site_id": {"$in": list(sites)}}, {"_id": 1}):
            ok.add(pay["id"])
    return ok


def main(codes):
    db, counts, problems = database(), Counter(), []
    for company in db.companies.find({"code": {"$in": codes}} if codes else {}, {"_id": 0, "id": 1, "code": 1}):
        pays = [p["id"] for p in db.salary_payments.find({"company_id": company["id"]}, {"_id": 0, "id": 1}).limit(400)]
        if not pays:
            continue
        for c, u in people(db, [company["code"]], owners=True) + people(db, [company["code"]], limited_only=True):
            s = session(c, u)
            keys = set(s.get(f"{API}/auth/me", timeout=60).json()["user"].get("permission_keys") or [])
            if not u.get("is_owner") and not ({"finance.salary.view", "workflow.checking.view"} & keys):
                continue
            mine = listed(s) if (u.get("is_owner") or "finance.salary.view" in keys) else by_rule(db, company["id"], pays, u.get("assigned_site_ids") or [])
            for pid in pays:
                st = s.get(f"{API}/documents/entries/salary_payments/{pid}", timeout=60).status_code
                counts[f"{'owner' if u.get('is_owner') else 'limited'}_{'listed' if pid in mine else 'hidden'}_{st}"] += 1
                if st == 200 and pid not in mine:
                    problems.append(f"{tag(c, u)} opened photos of a salary payment his list hides")
                if st != 200 and pid in mine:
                    problems.append(f"{tag(c, u)} refused photos of a salary payment his list shows ({st})")
    print(json.dumps(dict(sorted(counts.items()))))
    print(f"problems {len(problems)}")
    for p in problems[:10]:
        print(" ", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
