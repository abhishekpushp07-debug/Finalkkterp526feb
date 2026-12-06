"""Lean reports audit (read-only): party ledger Excel = party ledger screen, number by number.
For every company and up to N parties with entries: every row's debit / credit / running balance and the summary
opening / totals / closing of GET /api/ledgers/{id} appear in GET /api/ledgers/{id}/export/excel, and the Excel has at least
one line per ledger row. usage: python3 report_ledger_excel.py [CODE ...]"""
import sys
from collections import Counter

sys.path.insert(0, "/app/backend/tests/tools/lean")
from perm_people import API, database, people, session  # noqa: E402
from report_excel import excel_numbers  # noqa: E402

N = 40


def audit(db, company, owner, problems, counts):
    s = session(company, owner)
    ids = set(db.bills.distinct("party_id", {"company_id": company["id"]})) | set(db.payments.distinct("party_id", {"company_id": company["id"]}))
    for pid in sorted(p for p in ids if p)[:N]:
        j = s.get(f"{API}/ledgers/{pid}", params={"page_size": 10000}, timeout=120)
        x = s.get(f"{API}/ledgers/{pid}/export/excel", timeout=180)
        tag = f"{company['code']} {pid[:8]}"
        if j.status_code != 200 or x.status_code != 200:
            problems.append(f"{tag}: JSON {j.status_code} / Excel {x.status_code}")
            continue
        data = j.json()
        want = {round(float(data["summary"][k]), 2) for k in ("opening_balance", "total_debit", "total_credit", "closing_balance")
                if isinstance(data["summary"].get(k), (int, float))}
        for e in data["entries"]:
            want.update(round(float(e[k]), 2) for k in ("debit", "credit", "balance") if isinstance(e.get(k), (int, float)) and e[k])
        have, rows = excel_numbers(x.content)
        missing = [n for n in want if n not in have and -n not in have]
        counts["ledgers"] += 1
        counts["numbers"] += len(want)
        if missing:
            problems.append(f"{tag}: {len(missing)} of {len(want)} numbers not in Excel, e.g. {sorted(missing, key=abs)[-3:]}")
        if rows < len(data["entries"]):
            problems.append(f"{tag}: Excel lines {rows} < ledger rows {len(data['entries'])}")


def main(codes):
    db = database()
    problems, counts = [], Counter()
    for company, owner in people(db, codes or None, owners=True):
        audit(db, company, owner, problems, counts)
    print("counts", dict(counts), "problems", len(problems))
    for line in problems[:15]:
        print(" ", line)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
