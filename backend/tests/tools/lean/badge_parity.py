"""Rejected badge parity (read-only), every company: Owner + every site-limited person.
- badge count = the module list's own total with checked_status=rejected and the badge's 30-day window
  (bills, payments, challans, expenses, govt receipts);
- Owner: sum of all badges = the Checking Status report's Rejected count for the same window, less the entry kinds that
  are not under the Rejected rule (wallet top-up/transfer, PC, Drive file, FD/BG delete).
usage: python3 badge_parity.py [CODE ...]"""
import sys
from collections import Counter

sys.path.insert(0, "/app/backend/tests/tools/lean")
from perm_people import API, database, people, session, tag  # noqa: E402

LISTS = {"bills": ("/bills", "total"), "payments": ("/payments", "total"), "challans": ("/challans", "total"),
         "expenses": ("/expenses", "total"), "govt_receipts": ("/govt-receipts-summary", "summary.count")}
NOT_RULED = ("Wallet", "PC", "Drive file", "FD / BG delete", "FD delete", "BG delete")


def pick(data, path):
    for part in path.split("."):
        data = (data or {}).get(part)
    return data


def check(company, user, problems, counts, owner):
    s = session(company, user)
    d = s.get(f"{API}/rejected-counts", timeout=60).json()
    window = {"checked_status": "rejected", "from_date": d["from"], "to_date": d["to"], "limit": 1}
    for m in d["modules"]:
        if m["key"] not in LISTS:
            continue
        path, field = LISTS[m["key"]]
        r = s.get(API + path, params=window, timeout=60)
        counts["list_checks"] += 1
        shown = pick(r.json(), field) if r.status_code == 200 else f"HTTP {r.status_code}"
        if shown != m["count"]:
            problems.append(f"{tag(company, user)} {m['key']}: badge {m['count']} vs list {shown}")
    if owner:
        r = s.get(f"{API}/reports/operations/checking-status", params={"from_date": d["from"], "to_date": d["to"]}, timeout=180).json()
        ruled = sum(row["rejected"] for row in r["sections"]["by_module"] if not str(row.get("kind", "")).startswith(NOT_RULED))
        counts["owners"] += 1
        if ruled != sum(m["count"] for m in d["modules"]):
            problems.append(f"{tag(company, user)}: badges {sum(m['count'] for m in d['modules'])} vs Checking Status {ruled}")


def main(codes):
    db = database()
    problems, counts = [], Counter()
    for company, user in people(db, codes or None, owners=True):
        check(company, user, problems, counts, True)
    for company, user in people(db, codes or None, limited_only=True):
        counts["limited"] += 1
        check(company, user, problems, counts, False)
    print("counts", dict(counts), "problems", len(problems))
    for line in problems[:15]:
        print(" ", line)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
