"""Lean probe (read-only): the entries behind each Loans / P2 / FD / BG Rejected pill.
For every Owner and every site-limited person: GET /api/rejected-counts/{module} count = the pill's count; rows = the first
min(count, 200), newest first; every row is that company's final Rejected entry dated inside the 30-day window and (limited
people) on one of his sites; a module without a pill for him answers 404.
usage: python3 rejected_rows.py [CODE ...]"""
import json
import sys
from collections import Counter

sys.path.insert(0, "/app/backend/tests/tools/lean")
from perm_people import API, database, people, session, tag  # noqa: E402

sys.path.insert(0, "/app/backend")
import checking_types  # noqa: E402
from routers.rejected_counts import ROWS  # noqa: E402


def main(codes):
    db, counts, problems = database(), Counter(), []
    actors = people(db, codes or None, owners=True) + people(db, codes or None, limited_only=True)
    for company, user in actors:
        s = session(company, user)
        pills = s.get(f"{API}/rejected-counts", timeout=60).json()
        have = {m["key"]: m["count"] for m in pills["modules"]}
        mine = set(user.get("assigned_site_ids") or [])
        for module in ROWS:
            r = s.get(f"{API}/rejected-counts/{module}", timeout=60)
            counts[f"http_{r.status_code}"] += 1
            if module not in have:
                if r.status_code != 404:
                    problems.append(f"{tag(company, user)} {module}: no pill but HTTP {r.status_code}")
                continue
            if r.status_code != 200:
                problems.append(f"{tag(company, user)} {module}: HTTP {r.status_code}")
                continue
            d = r.json()
            if d["count"] != have[module] or len(d["rows"]) != min(d["count"], 200) or (d["from"], d["to"]) != (pills["from"], pills["to"]):
                problems.append(f"{tag(company, user)} {module}: count {d['count']} / rows {len(d['rows'])} vs pill {have[module]}")
            field = checking_types.TYPES[module]["date"]
            dates = [x["date"] for x in d["rows"]]
            if dates != sorted(dates, reverse=True):
                problems.append(f"{tag(company, user)} {module}: rows not newest first")
            docs = {x["id"]: x for x in db[module].find({"id": {"$in": [x["id"] for x in d["rows"]]}}, {"_id": 0})}
            for row in d["rows"]:
                doc = docs.get(row["id"]) or {}
                site = doc.get(checking_types.TYPES[module].get("site") or "site_id")
                if doc.get("company_id") != company["id"] or doc.get("checked_status") != "rejected" or doc.get("is_deleted") \
                        or not (pills["from"] <= str(doc.get(field)) <= pills["to"]) or (mine and site not in mine):
                    problems.append(f"{tag(company, user)} {module}: row {row['id'][:8]} outside the pill's rule")
                counts["rows"] += 1
            counts["pills"] += 1
    print(json.dumps(dict(sorted(counts.items()))))
    print(f"people {len(actors)} problems {len(problems)}")
    for p in problems[:15]:
        print(" ", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
