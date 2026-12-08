"""Lean reports audit (read-only): Outstanding reports vs party ledgers, every company.
- party-outstanding / parties/outstanding-summary / financial/outstanding-payables / -receivables: same summary numbers;
  every summary total = sum of its rows; by_family = rows by family.
- rows with amount None (legacy history missing; report shows them unverified) are left out of sums; such parties skipped.
- old direct salary payments with no slip (refused since: routers/transactions.py 409) are in the ledger only; counted apart.
- per party: payables - receivables (families except supplier_withholding = TDS owed to govt, and p2_* = P2 module, not in
  the party ledger) = party ledger closing at the same cutoff, paisa-exact.
usage: python3 report_outstanding.py [CODE ...]"""
import sys
import time
from collections import Counter, defaultdict

sys.path.insert(0, "/app/backend/tests/tools/lean")
from perm_people import API, database, people, session  # noqa: E402

VARIANTS = ("party-outstanding", "parties/outstanding-summary", "financial/outstanding-payables", "financial/outstanding-receivables")
TOTALS = {"verified_gross_payables": ("payables", None), "verified_gross_receivables": ("receivables", "earned"),
          "supplier_unapplied_advance_amount": ("receivables", "supplier_unapplied_advance"), "staff_advance_amount": ("receivables", "staff_advance")}
OUTSIDE_LEDGER = ("supplier_withholding", "p2_")


def money(x):
    return round(x or 0, 2)


def legacy_salary(db, company, pid, cutoff):
    """Direct staff_salary payments with no slip (made before the slip-link rule): the ledger shows them as salary paid,
    the Outstanding report (slip-based positions) does not."""
    from rejected_rule import counting
    rows = db.payments.find(counting({"company_id": company["id"], "party_id": pid, "payment_type": "staff_salary",
                                      "source_salary_slip_id": None, "source_salary_payment_id": None, "status": {"$ne": "cancelled"},
                                      "payment_date": {"$lte": cutoff}}), {"_id": 0, "amount": 1})
    return money(sum(r.get("amount") or 0 for r in rows))


def audit(db, company, owner, problems, counts):
    s = session(company, owner)
    cutoff = time.strftime("%Y-%m-%d")
    answers = {}
    for name in VARIANTS:
        r = s.get(f"{API}/reports/{name}", params={"to_date": cutoff}, timeout=180)
        if r.status_code != 200:
            problems.append(f"{company['code']} {name}: HTTP {r.status_code}")
            return
        answers[name] = r.json()["sections"]
    base = answers["party-outstanding"]
    for name, sec in answers.items():
        for key, value in sec["summary"].items():
            if key in base["summary"] and base["summary"][key] != value:
                problems.append(f"{company['code']} {name}: summary {key} {value} vs party-outstanding {base['summary'][key]}")
        counts["variant_numbers"] += len(sec["summary"])
    unverified = {r.get("party_id") for k in ("payables", "receivables") for r in base.get(k, []) if r.get("amount") is None}
    counts["unverified_rows"] += sum(1 for k in ("payables", "receivables") for r in base.get(k, []) if r.get("amount") is None)
    pay = [r for r in base.get("payables", []) if r.get("amount") is not None]   # None = legacy history missing, shown unverified
    rec = [r for r in base.get("receivables", []) if r.get("amount") is not None]
    if money(sum(r["amount"] for r in pay)) != money(base["summary"].get("verified_gross_payables")):
        problems.append(f"{company['code']}: payables rows {money(sum(r['amount'] for r in pay))} vs summary {base['summary'].get('verified_gross_payables')}")
    by_family = Counter()
    for r in rec:
        by_family[r["family"]] += r["amount"]
    for row in answers["financial/outstanding-receivables"].get("by_family", []):
        if money(by_family[row["family"]]) != money(row["amount"]):
            problems.append(f"{company['code']}: by_family {row['family']} {row['amount']} vs rows {money(by_family[row['family']])}")
        counts["by_family"] += 1
    for key, family in (("supplier_unapplied_advance_amount", "supplier_unapplied_advance"), ("staff_advance_amount", "staff_advance")):
        if key in base["summary"] and money(by_family[family]) != money(base["summary"][key]):
            problems.append(f"{company['code']}: {key} {base['summary'][key]} vs rows {money(by_family[family])}")
    net = defaultdict(float)
    for rows, sign in ((pay, 1), (rec, -1)):
        for r in rows:
            if r.get("party_id") and not r["family"].startswith(OUTSIDE_LEDGER):
                net[r["party_id"]] += sign * r["amount"]
    for pid, value in net.items():
        if pid in unverified:
            counts["parties_unverified_skipped"] += 1
            continue
        r = s.get(f"{API}/ledgers/{pid}", params={"to_date": cutoff, "page_size": 10000}, timeout=120)
        if r.status_code != 200:
            problems.append(f"{company['code']} {pid[:8]}: ledger HTTP {r.status_code}")
            continue
        counts["parties"] += 1
        body = r.json()   # Kharcha Pocket 2: un-billed challans sit in the ledger (yellow) but are not payable yet
        closing = body["summary"]["closing_balance"] - sum((e.get("debit") or 0) - (e.get("credit") or 0) for e in body["entries"] if e.get("type") == "challan_unbilled")
        legacy = legacy_salary(db, company, pid, cutoff)
        if legacy and abs(closing + legacy - value) < 0.005:
            counts["legacy_slipless_salary_parties"] += 1   # old direct salary payments; new ones need a slip (409 since)
        elif abs(closing - value) >= 0.005:
            problems.append(f"{company['code']} {pid[:8]}: outstanding {money(value)} vs ledger closing {money(closing)}")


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
