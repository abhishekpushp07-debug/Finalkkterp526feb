"""Lean reports audit (read-only): Bill register / Payment register / Payment history vs the entries themselves, every company.
- bill-register rows = the counting bills of the period (final Rejected out), once each, amount = grand_total;
  summary count / invoice amount / total = rows; checked + unchecked + 2nd opinion counts = bill count.
- payment-register rows = the counting payment documents of the period (a cancelled payment stays as its own row, its reversal
  is its own minus row); total = rows; cash + bank = total; summary net paid = total.
- payment-history summary = payment-register summary (same numbers).
(Each bill / payment = its party-ledger rows is proved by money_sources.py, so register = ledger follows.)
usage: python3 report_registers.py [CODE ...]"""
import sys
import time
from collections import Counter

sys.path.insert(0, "/app/backend/tests/tools/lean")
sys.path.insert(0, "/app/backend")
from perm_people import API, database, people, session  # noqa: E402
from rejected_rule import counting  # noqa: E402

START = "2026-04-01"


def money(x):
    return round(x or 0, 2)


def audit(db, company, owner, problems, counts):
    s = session(company, owner)
    period = {"from_date": START, "to_date": time.strftime("%Y-%m-%d")}
    code = company["code"]
    b = s.get(f"{API}/reports/bill-register", params=period, timeout=180)
    p = s.get(f"{API}/reports/payment-register", params=period, timeout=180)
    h = s.get(f"{API}/reports/parties/payment-history", params=period, timeout=180)
    for name, r in (("bill-register", b), ("payment-register", p), ("payment-history", h)):
        if r.status_code != 200:
            problems.append(f"{code} {name}: HTTP {r.status_code}")
            return
    b, p, h = b.json(), p.json(), h.json()
    q = {"company_id": company["id"], "bill_date": {"$gte": period["from_date"], "$lte": period["to_date"]}}
    bills = {x["id"]: x for x in db.bills.find(counting(q), {"_id": 0, "id": 1, "grand_total": 1})}
    rows = b["data"]
    ids = Counter(r["source_id"] for r in rows)
    counts["bill_rows"] += len(rows)
    if set(ids) != set(bills) or any(v > 1 for v in ids.values()):
        problems.append(f"{code} bill-register: {len(set(ids) - set(bills))} extra, {len(set(bills) - set(ids))} missing, "
                        f"{sum(1 for v in ids.values() if v > 1)} twice")
    for r in rows:
        if r["source_id"] in bills and money(r["amount"]) != money(bills[r["source_id"]]["grand_total"]):
            problems.append(f"{code} {r['bill_no']}: register {r['amount']} vs bill {bills[r['source_id']]['grand_total']}")
    sb = b["sections"]["summary"]
    total = money(sum(r["amount"] for r in rows))
    for label, value in (("bill_count", len(rows)), ("invoice_amount", total), ("total", total)):
        shown = sb.get(label, b.get(label))
        if (money(shown) if label != "bill_count" else shown) != value:
            problems.append(f"{code} bill-register {label} {shown} vs rows {value}")
    states = sum(sb.get(k, 0) for k in ("checked_count", "unchecked_count", "second_opinion_count", "flagged_count"))
    if states != len(rows):
        problems.append(f"{code} bill-register checking counts {states} vs bills {len(rows)}")
    q = {"company_id": company["id"], "payment_date": {"$gte": period["from_date"], "$lte": period["to_date"]}}
    pays = {x["id"]: x for x in db.payments.find(counting(q), {"_id": 0, "id": 1, "amount": 1})}
    rows = p["data"]
    ids = Counter(r["source_id"] for r in rows)
    counts["payment_rows"] += len(rows)
    if set(ids) != set(pays) or any(v > 1 for v in ids.values()):
        problems.append(f"{code} payment-register: {len(set(ids) - set(pays))} extra, {len(set(pays) - set(ids))} missing, "
                        f"{sum(1 for v in ids.values() if v > 1)} twice")
    total = money(sum(r["amount"] for r in rows))
    sp = p["sections"]["summary"]
    for label, shown in (("total", p.get("total")), ("net_paid_amount", sp.get("net_paid_amount")),
                         ("cash + bank", money(sp.get("cash_amount", 0) + sp.get("bank_amount", 0)))):
        if money(shown) != total:
            problems.append(f"{code} payment-register {label} {shown} vs rows {total}")
    for key, value in h["sections"]["summary"].items():
        if key in sp and sp[key] != value:
            problems.append(f"{code} payment-history {key} {value} vs payment-register {sp[key]}")
        counts["history_numbers"] += key in sp


def main(codes):
    db = database()
    problems, counts = [], Counter()
    for company, owner in people(db, codes or None, owners=True):
        counts["companies"] += 1
        audit(db, company, owner, problems, counts)
    print("counts", dict(counts), "problems", len(problems))
    for line in problems[:15]:
        print(" ", line)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
