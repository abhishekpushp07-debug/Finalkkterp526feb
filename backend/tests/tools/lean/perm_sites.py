"""Lean privacy audit (read-only): a site-limited person's party money = the Owner's for that person's sites only.
For every site-limited person who can sign in, and every party with entries on his sites:
- his party ledger (no filter) never has a row the Owner's ledger with site_ids = his sites lacks; same rows + closing, except
  salary rows of a slip shared with a site outside his (whole slip hidden by design: access_control/salary_scope.py);
- his Dues & Advance Book row = the Owner's book with site_ids = his sites (same parties, same balances);
- his ledger never has a row from another site (row site_id outside his sites).
usage: python3 perm_sites.py [CODE ...]"""
import sys
from collections import Counter

sys.path.insert(0, "/app/backend/tests/tools/lean")
from perm_people import API, database, people, session, tag  # noqa: E402

MAX_PARTIES = 60


def row_of(e):
    return (e.get("date"), e.get("type"), round(e.get("debit") or 0, 2), round(e.get("credit") or 0, 2), e.get("reference") or e.get("ref_no"))


def rows_of(data):
    return sorted(row_of(e) for e in data.get("entries", []))


def check(db, company, user, owner, problems, counts):
    mine = user["assigned_site_ids"]
    s = session(company, user)
    sites = ",".join(mine)
    tg = tag(company, user)
    party_ids = set()
    for coll in ("bills", "payments"):
        party_ids.update(db[coll].distinct("party_id", {"company_id": company["id"], "site_id": {"$in": mine}}))
    party_ids = sorted(p for p in party_ids if p)[:MAX_PARTIES]
    for pid in party_ids:
        a = s.get(f"{API}/ledgers/{pid}", params={"page_size": 10000}, timeout=120)
        b = owner.get(f"{API}/ledgers/{pid}", params={"page_size": 10000, "site_ids": sites}, timeout=120)
        if a.status_code == 403:
            counts["ledger_refused_no_right"] += 1
            continue
        if a.status_code != 200 or b.status_code != 200:
            problems.append(f"{tg} party {pid[:8]}: HTTP {a.status_code}/{b.status_code}")
            continue
        a, b = a.json(), b.json()
        counts["ledgers"] += 1
        extra = Counter(rows_of(a)) - Counter(rows_of(b))
        missing = [e for e in b.get("entries", []) if (Counter([row_of(e)]) - Counter(rows_of(a)))]
        if extra:
            problems.append(f"{tg} party {pid[:8]}: {sum(extra.values())} rows the Owner-for-his-sites does not have")
        elif missing and all(str(e.get("type", "")).startswith("salary_") for e in missing):
            counts["narrower_by_salary_rule"] += 1   # a slip shared with another site stays whole-hidden (access_control/salary_scope.py)
        elif missing:
            problems.append(f"{tg} party {pid[:8]}: {len(missing)} rows missing vs Owner-for-his-sites ({sorted({e.get('type') for e in missing})[:4]})")
        elif abs(a["summary"]["closing_balance"] - b["summary"]["closing_balance"]) >= 0.005:
            problems.append(f"{tg} party {pid[:8]}: closing {a['summary']['closing_balance']} vs owner-for-his-sites {b['summary']['closing_balance']}")
        outside = [e for e in a.get("entries", []) if e.get("site_id") and e["site_id"] not in mine]
        if outside:
            problems.append(f"{tg} party {pid[:8]}: {len(outside)} rows from other sites")
    a = s.get(f"{API}/dues-advance-book", params={"show": "all"}, timeout=180)
    b = owner.get(f"{API}/dues-advance-book", params={"show": "all", "site_ids": sites}, timeout=180)
    if a.status_code == 403:
        counts["dues_refused_no_right"] += 1
        return
    if a.status_code != 200 or b.status_code != 200:
        problems.append(f"{tg} dues book HTTP {a.status_code}/{b.status_code}")
        return
    flat = lambda d: {p["id"]: round(p["balance"], 2) for t in d.get("types", []) for p in t.get("parties", [])}  # noqa: E731
    fa, fb = flat(a.json()), flat(b.json())
    counts["dues_rows"] += len(fa)
    if fa != fb:
        diff = [k for k in set(fa) | set(fb) if fa.get(k) != fb.get(k)]
        problems.append(f"{tg} dues book: {len(diff)} parties differ from owner-for-his-sites")


def main(codes):
    db = database()
    problems, counts = [], Counter()
    owners = {c["code"]: (c, u) for c, u in people(db, codes or None, owners=True)}
    for company, user in people(db, codes or None, limited_only=True):
        if company["code"] not in owners:
            counts["no_owner"] += 1
            continue
        counts["people"] += 1
        check(db, company, user, session(*owners[company["code"]]), problems, counts)
    print("counts", dict(counts), "problems", len(problems))
    for line in problems[:15]:
        print(" ", line)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
