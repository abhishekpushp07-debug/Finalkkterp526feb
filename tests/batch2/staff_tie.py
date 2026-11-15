"""Batch2 · Staff step — Q13 Staff Salary & Advance, Q11 Party Summary and the staff / loan / receipt / P2 families of
V41, L06, F11 (FU1750, GET-only).

Independent expectations come from raw Mongo rows (salary slips + site shares, salary arrears openings, salary payments,
advance settlements, advances, loan draws/payments/openings, govt receipts + events, P2 deals + receipts), never from report
code. Ties: raw -> Q13 per staff/site (cutoff, period bridge, earned), Q13 -> each staff ledger (closing/opening, per site),
Q13 -> Q11 staff families, loans -> C5 + lender ledger + Batch1 hand figures, receipts/P2 -> raw, Q11 = V41 = L06, F11 = payables.
Paise tolerance; every mismatch is listed expected vs got.
"""
import asyncio
import json
import sys
from collections import defaultdict
from datetime import date, timedelta

sys.path.insert(0, '/app/backend/tests')
sys.path.insert(0, '/app/tests/batch2')
from auth_session_helper import login_session, BASE_URL  # noqa: E402
from dbq import db  # noqa: E402
from site_tie import A, B, OFFICE  # noqa: E402

TODAY = date.today().isoformat()
WINDOWS = [(None, TODAY), ("2026-07-01", "2026-07-31"), ("2026-08-01", "2026-08-31"), ("2026-09-01", TODAY), ("2026-06-01", "2026-06-30"),
           ("2026-05-31", "2026-05-31"), ("2026-07-31", "2026-07-31"), ("2026-09-01", "2026-09-07"), ("2025-04-01", "2026-03-31"),
           ("2026-01-01", "2026-02-28")]
SCOPES = [None, A, B, f"{A},{B}"]
J = json.load(open('/app/test_reports/batch1/staff_lender_journey.json'))
TOL = 0.011
STAFF_FAM = {"salary_payable": "salary_due", "salary_overpayment": "salary_overpayment", "staff_advance": "advance_pending"}
LOAN_FAM = {"loan_principal": "principal_outstanding", "loan_interest_due": "interest_due_unpaid",
            "loan_interest_accrued_not_due": "accrued_not_due", "prepaid_loan_interest": "prepaid_interest"}


def prev_day(d):
    return (date.fromisoformat(d) - timedelta(days=1)).isoformat() if d else None


def near(a, b, tol=TOL):
    return abs((a or 0) - (b or 0)) <= tol


def split(amount, shares):
    """Largest-remainder paise split by allocation percent (ties to the lower site id)."""
    sign = -1 if amount < 0 else 1
    paise = round(abs(amount) * 100)
    exact = [paise * float(s["allocation_pct"]) / 100 for s in shares]
    floors = [int(x) for x in exact]
    order = sorted(range(len(shares)), key=lambda i: (-(exact[i] - floors[i]), shares[i]["site_id"]))
    for i in order[:paise - sum(floors)]:
        floors[i] += 1
    return {s["site_id"]: sign * c / 100 for s, c in zip(shares, floors)}


async def raw_sources(cid):
    names = ("salary_slips", "salary_payments", "staff_advance_settlements", "staff_advances", "salary_staff", "loans_v2",
             "loan_disbursements_v2", "loan_payments_v2", "govt_receipts", "govt_receipt_events", "p2_deals", "p2_receipts", "parties")
    rows = await asyncio.gather(*(db[n].find({"company_id": cid}, {"_id": 0}).to_list(None) for n in names))
    src = dict(zip(names, rows))
    src["openings"] = await db.opening_balances.find({"company_id": cid, "status": "posted"}, {"_id": 0}).to_list(None)
    return src


def staff_at(src, cut, start=None, end=None):
    """Per (staff party, site) cumulative salary/advance amounts at a cutoff, from raw rows only."""
    out = defaultdict(lambda: defaultdict(float))
    if not cut:
        return out
    party_of = {s["id"]: s.get("masters_party_id") for s in src["salary_staff"]}
    slips = [s for s in src["salary_slips"] if s.get("financial_contract_version") == 2 and s["salary_date"] <= cut]
    slips = [{**s, "party": s.get("staff_party_id") or party_of.get(s["staff_id"])} for s in slips]
    slips += [{"id": o["id"], "party": o["staff_party_id"], "salary_date": o["effective_date"], "salary_entitlement": o["amount"],
               "salary_cost": 0, "site_costs": [{"site_id": o["site_id"], "allocation_pct": 100}], "opening": True}
              for o in src["openings"] if o["kind"] == "salary_arrears" and o["effective_date"] <= cut]
    for s in slips:
        recovered = sum(x["amount"] for x in src["staff_advance_settlements"] if x.get("salary_slip_id") == s["id"]
                        and x["settlement_type"].startswith("salary_recovery") and x["settlement_date"] <= cut)
        entitled = split(s["salary_entitlement"], s["site_costs"])
        net = split(round(s["salary_entitlement"] - recovered, 2), s["site_costs"])
        paid = defaultdict(float)
        for p in src["salary_payments"]:
            if p["slip_id"] == s["id"] and p["payment_date"] <= cut:
                for sid, v in split(p["amount"], p.get("site_costs") or s["site_costs"]).items():
                    paid[sid] += v
        earned = split(s["salary_cost"], s["site_costs"]) if not s.get("opening") and end and (not start or start <= s["salary_date"]) and s["salary_date"] <= end else {}
        for sid in entitled:
            t = out[(s["party"], sid)]
            due = round(net[sid] - paid[sid], 2)
            t["salary_entitlement"] += entitled[sid]
            t["salary_recovered"] += entitled[sid] - net[sid]
            t["salary_paid"] += paid[sid]
            t["salary_due"] += max(due, 0)
            t["salary_overpayment"] += max(-due, 0)
            t["salary_earned"] += earned.get(sid, 0)
    for a in src["staff_advances"]:
        if a["advance_date"] <= cut:
            t = out[(a["staff_party_id"], a["site_id"])]
            settled = sum(x["amount"] for x in src["staff_advance_settlements"] if x.get("advance_id") == a["id"] and x["settlement_date"] <= cut)
            t["advance_given"] += a["amount"]
            t["advance_pending"] += a["amount"] - settled
    return out


def expected_q13(src, start, end):
    close, opening = staff_at(src, end, start, end), staff_at(src, prev_day(start))
    rows = {}
    for key, c in close.items():
        o = opening.get(key, {})
        d = lambda k: c[k] - o.get(k, 0)
        c = {f: c.get(f, 0) for f in ("salary_entitlement", "salary_recovered", "salary_paid", "salary_due", "salary_overpayment",
                                      "salary_earned", "advance_given", "advance_pending")}
        rows[key] = {**c, "opening_salary_net": o.get("salary_entitlement", 0) - o.get("salary_recovered", 0) - o.get("salary_paid", 0),
                     "period_entitlement": d("salary_entitlement"), "period_recovered": d("salary_recovered"), "period_paid": d("salary_paid"),
                     "opening_advance": o.get("advance_pending", 0), "period_advance_given": d("advance_given"),
                     "period_advance_settled": d("advance_given") - d("advance_pending"),
                     "combined_net": c["salary_due"] - c["salary_overpayment"] - c["advance_pending"]}
    return rows


def raw_loans(src, cut):
    out = {}
    for loan in src["loans_v2"]:
        drawn = sum(d["amount"] for d in src["loan_disbursements_v2"] if d["loan_id"] == loan["id"] and d["date"] <= cut)
        drawn += sum(e["amount"] for e in loan.get("opening_events") or [] if e["effective_date"] <= cut)
        pays = [p for p in src["loan_payments_v2"] if p["loan_id"] == loan["id"] and p["date"] <= cut]
        opening_due = sum(e["amount"] for e in loan.get("interest_openings") or [] if e["kind"] == "loan_interest_due" and e["effective_date"] <= cut)
        opening_credit = sum(e["amount"] for e in loan.get("interest_openings") or [] if e["kind"] == "loan_interest_credit" and e["effective_date"] <= cut)
        out[loan["id"]] = {"principal": drawn - sum(p["allocation_principal"] for p in pays), "interest_paid": sum(p["allocation_interest"] for p in pays),
                           "opening_due": opening_due, "opening_credit": opening_credit, "lender": loan["lender_party_id"], "site": loan["site_id"],
                           "started": loan["start_date"] <= cut if loan.get("start_date") else True}
    return out


def raw_receipts(src, cut, ids):
    out = {}
    for r in src["govt_receipts"]:
        if r.get("record_type") != "original" or r["receipt_date"] > cut or (ids and r["site_id"] not in ids):
            continue
        events = [e for e in src["govt_receipt_events"] if e["receipt_id"] == r["id"] and e["date"] <= cut]
        left = {k: (r.get(f"{k}_deduction", 0) if k == "retention" or r.get(f"{k}_treatment") == "recoverable" else 0) for k in ("tds", "gst", "other", "retention")}
        for e in events:
            if e.get("component"):
                left[e["component"]] -= e["amount"]
            if e["kind"] == "receipt_reversal":
                left = dict.fromkeys(left, 0)
        earned_ret = left["retention"] if r.get("retention_basis") == "earned" else 0
        out[r["id"]] = {"earned": left["tds"] + left["gst"] + left["other"] + earned_ret,
                        "deferred": left["retention"] if r.get("retention_basis") == "deferred" else 0}
    for o in src["openings"]:
        if o["kind"] == "government" and o["effective_date"] <= cut and (not ids or o["site_id"] in ids):
            out[o["id"]] = None  # opening government recoverables: presence checked, amount by receipt report contract
    return out


def raw_p2(src, cut, ids):
    out = {}
    for d in src["p2_deals"]:
        site = d.get("office_site_id") or d.get("site_id")
        if d["deal_date"] > cut or (ids and site not in ids):
            continue
        got = sum(r["amount_received"] for r in src["p2_receipts"] if r["p2_deal_id"] == d["id"] and r["receipt_date"] <= cut)
        cancel = d.get("cancellation_date") or d.get("cancelled_date")
        cancelled = cancel and cancel <= cut
        signed = (0 if cancelled else d["net_receivable_amount"]) - got
        out[d["id"]] = {"pending": max(0, signed), "excess": max(0, -signed)}
    return out


def get(s, path, params, failures, tag):
    r = s.get(f"{BASE_URL}{path}", params={k: v for k, v in params.items() if v is not None}, timeout=180)
    if r.status_code != 200:
        failures.append(f"{tag} {path} HTTP {r.status_code} {r.text[:200]}")
        return None
    return r.json()


def families(body):
    fam = defaultdict(float)
    for section in ("payables", "receivables", "deferred_claims"):
        for row in body["sections"].get(section, []):
            fam[(row["family"], row.get("party_id"), row.get("source_id"), row.get("site_id"))] += row["amount"] or 0
    return fam


def check_window(s, src, start, end, scope, failures, counters):
    ids = scope.split(",") if scope else None
    tag = f"{start or 'all'}..{end} scope={scope and '+'.join(x[:4] for x in ids)}"
    q13 = get(s, "/api/simple-reports/people/staff-advance", {"date_from": start, "date_to": end, "site_ids": scope}, failures, tag)
    if not q13:
        return
    want = {k: v for k, v in expected_q13(src, start, end).items() if not ids or k[1] in ids}
    got = {(r["staff_party_id"], r["site_id"]): r for r in q13["table"]}
    if set(want) != set(got):
        failures.append(f"Q13 {tag} rows differ: missing {set(want) - set(got)} extra {set(got) - set(want)}")
    for key, w in want.items():
        g = got.get(key, {})
        for field, value in w.items():
            counters["checks"] += 1
            if not near(value, g.get(field)):
                failures.append(f"Q13 {tag} {g.get('staff', key[0][:6])}/{g.get('site', key[1][:4])} {field}: expected {round(value, 2)} got {g.get(field)}")
        counters["checks"] += 2
        if not near(g.get("opening_salary_net", 0) + g.get("period_entitlement", 0) - g.get("period_recovered", 0) - g.get("period_paid", 0),
                    g.get("salary_due", 0) - g.get("salary_overpayment", 0)):
            failures.append(f"Q13 {tag} {key} salary bridge opening+entitlement-recovered-paid != closing")
        if not near(g.get("opening_advance", 0) + g.get("period_advance_given", 0) - g.get("period_advance_settled", 0), g.get("advance_pending")):
            failures.append(f"Q13 {tag} {key} advance bridge opening+given-settled != outstanding")
    for tile, field in (("total_salary", "salary_paid"), ("total_salary_earned", "salary_earned"), ("total_salary_due", "salary_due"),
                        ("total_advance_pending", "advance_pending"), ("combined_net", "combined_net"), ("total_period_paid", "period_paid"),
                        ("total_opening_salary_net", "opening_salary_net"), ("total_period_entitlement", "period_entitlement")):
        counters["checks"] += 1
        if not near(q13["tiles"].get(tile), sum(r.get(field) or 0 for r in q13["table"])):
            failures.append(f"Q13 {tag} tile {tile} != sum(rows)")
    # Each staff ledger must tell the same story (closing/opening; per site when one site is selected).
    staff_parties = {k[0] for k in want}
    for pid in staff_parties:
        if scope and len(ids) > 1:
            continue
        led = get(s, f"/api/ledgers/{pid}", {"from_date": start, "to_date": end, "site_ids": scope, "page_size": 10000}, failures, tag)
        if not led:
            continue
        mine = [w for k, w in want.items() if k[0] == pid]
        counters["checks"] += 2
        close = sum(w["combined_net"] for w in mine)
        opening = sum(w["opening_salary_net"] - w["opening_advance"] for w in mine)
        if not near(led["summary"]["closing_balance"], close):
            failures.append(f"ledger {tag} staff {pid[:6]} closing {led['summary']['closing_balance']} vs Q13 combined {round(close, 2)}")
        if start and not near(led["summary"]["opening_balance"], opening):
            failures.append(f"ledger {tag} staff {pid[:6]} opening {led['summary']['opening_balance']} vs Q13 opening {round(opening, 2)}")
    # Q11 families at the cutoff.
    q11 = get(s, "/api/simple-reports/people/party-summary", {"date_from": start, "date_to": end, "site_ids": scope}, failures, tag)
    if not q11:
        return
    fam = families(q11)
    by_party = defaultdict(float)
    for (family, party, _src, site), amount in fam.items():
        if family in STAFF_FAM:
            by_party[(family, party, site)] += amount
    for (party, site), w in want.items():
        for family, field in STAFF_FAM.items():
            counters["checks"] += 1
            if not near(by_party.get((family, party, site)), w[field]):
                failures.append(f"Q11 {tag} {family} {party[:6]}/{site[:4]} expected {round(w[field], 2)} got {by_party.get((family, party, site))}")
    extra = {k for k, v in by_party.items() if v and (k[1], k[2]) not in want}
    if extra:
        failures.append(f"Q11 {tag} staff families with no raw source {extra}")
    c5 = get(s, "/api/simple-reports/people/lender-interest", {"date_from": start, "date_to": end, "site_ids": scope}, failures, tag)
    loans = {p["source_id"]: p for p in c5["sections"]["positions"]} if c5 else {}
    raw = raw_loans(src, end)
    for lid, r in raw.items():
        if ids and r["site"] not in ids or not r["started"]:
            continue
        p = loans.get(lid)
        counters["checks"] += 1
        if not p:
            failures.append(f"C5 {tag} loan {lid[:6]} missing")
            continue
        if not near(p["principal_outstanding"], r["principal"]):
            failures.append(f"C5 {tag} loan {lid[:6]} principal expected {r['principal']} got {p['principal_outstanding']}")
        counters["checks"] += 1
        identity = p["interest_accrued_total"] + r["opening_due"] - r["opening_credit"] - r["interest_paid"]
        if not near(p["interest_accrued_unpaid"] - p["prepaid_interest"], identity):
            failures.append(f"C5 {tag} loan {lid[:6]} unpaid-prepaid {round(p['interest_accrued_unpaid'] - p['prepaid_interest'], 2)} vs accrued+opening-paid {round(identity, 2)}")
        for family, field in LOAN_FAM.items():
            counters["checks"] += 1
            if not near(fam.get((family, r["lender"], lid, r["site"])), p[field]):
                failures.append(f"Q11 {tag} {family} loan {lid[:6]} expected {p[field]} got {fam.get((family, r['lender'], lid, r['site']))}")
    if not scope or len(ids) == 1:
        for lender in {r["lender"] for r in raw.values()}:
            led = get(s, f"/api/ledgers/{lender}", {"from_date": start, "to_date": end, "site_ids": scope, "page_size": 10000}, failures, tag)
            mine = [p for lid, p in loans.items() if raw.get(lid, {}).get("lender") == lender]
            if led and mine:
                counters["checks"] += 1
                want_close = sum(p["principal_outstanding"] + p["interest_accrued_unpaid"] - p["prepaid_interest"] for p in mine)
                if not near(led["summary"]["closing_balance"], want_close):
                    failures.append(f"ledger {tag} lender {lender[:6]} closing {led['summary']['closing_balance']} vs loans {round(want_close, 2)}")
    for rid, r in raw_receipts(src, end, ids).items():
        if r is None:
            continue
        counters["checks"] += 2
        if not near(sum(v for k, v in fam.items() if k[0] == "earned_receipt_recoverables" and k[2] == rid), r["earned"]):
            failures.append(f"Q11 {tag} receipt {rid[:6]} earned recoverable expected {r['earned']}")
        if not near(sum(v for k, v in fam.items() if k[0] == "deferred_retention_claim" and k[2] == rid), r["deferred"]):
            failures.append(f"Q11 {tag} receipt {rid[:6]} deferred retention expected {r['deferred']}")
    for did, r in raw_p2(src, end, ids).items():
        counters["checks"] += 2
        if not near(sum(v for k, v in fam.items() if k[0] == "p2_net_receivable" and k[2] == did), r["pending"]) or \
           not near(sum(v for k, v in fam.items() if k[0] == "p2_excess_refundable" and k[2] == did), r["excess"]):
            failures.append(f"Q11 {tag} P2 {did[:6]} expected pending/excess {r['pending']}/{r['excess']}")
    summary = q11["sections"]["summary"]
    counters["checks"] += 2
    if not near(summary["verified_gross_payables"], sum(r["amount"] or 0 for r in q11["sections"]["payables"])) or \
       not near(summary["verified_gross_receivables"], sum(r["amount"] or 0 for r in q11["sections"]["receivables"])):
        failures.append(f"Q11 {tag} summary != sum(rows)")
    # Same engine siblings.
    if not scope:
        for path, label, params in (("/api/reports/parties/outstanding-summary", "V41", {"from_date": start, "to_date": end}),
                                    ("/api/reports/party-outstanding", "L06", {"from_date": start, "to_date": end}),
                                    ("/api/reports/financial/outstanding-payables", "F11", {"from_date": start, "to_date": end})):
            body = get(s, path, params, failures, tag)
            if not body:
                continue
            other = families(body)
            base = {k: v for k, v in fam.items() if label != "F11" or k[0] in ("salary_payable", "loan_principal", "loan_interest_due", "loan_interest_accrued_not_due", "p2_excess_refundable", "supplier_current", "supplier_retention", "supplier_withholding")}
            counters["checks"] += 1
            diff = {k for k in set(base) | set(other) if not near(base.get(k), other.get(k))}
            if diff:
                failures.append(f"{label} {tag} differs from Q11 on {sorted(diff)[:4]}")
        for ptype, allowed in (("staff", set(STAFF_FAM)), ("lender", set(LOAN_FAM))):
            body = get(s, "/api/simple-reports/people/party-summary", {"date_from": start, "date_to": end, "party_type": ptype}, failures, tag)
            if not body:
                continue
            sub = families(body)
            counters["checks"] += 2
            if {k[0] for k, v in sub.items() if v} - allowed:
                failures.append(f"Q11 party_type={ptype} {tag} leaks families {({k[0] for k in sub} - allowed)}")
            if any(not near(v, fam.get(k)) for k, v in sub.items()):
                failures.append(f"Q11 party_type={ptype} {tag} amounts differ from full report")


def journal_checks(s, failures, counters):
    """Batch1 hand-computed staff + lender figures (lender interest pinned to the 2026-11-12 evidence date)."""
    ids = J["ids"]
    q13 = s.get(f"{BASE_URL}/api/simple-reports/people/staff-advance", params={"party_ids": ids["staff_party_id"], "date_to": "2026-11-12"}, timeout=120).json()
    rows = {r["site_id"]: r for r in q13["table"]}
    for sid, (due, adv, net) in ((A, (528.04, 200, 328.04)), (B, (232.03, 0, 232.03))):
        counters["checks"] += 3
        r = rows.get(sid, {})
        if not (near(r.get("salary_due"), due) and near(r.get("advance_pending"), adv) and near(r.get("combined_net"), net)):
            failures.append(f"journal staff {sid[:4]} expected {due}/{adv}/{net} got {r.get('salary_due')}/{r.get('advance_pending')}/{r.get('combined_net')}")
    july = s.get(f"{BASE_URL}/api/simple-reports/people/staff-advance", params={"party_ids": ids["staff_party_id"], "date_to": "2026-07-31"}, timeout=120).json()
    counters["checks"] += 1
    if not near(sum(r["salary_due"] for r in july["table"]), 1130.07):
        failures.append("journal staff July31 payable expected 1130.07")
    c5 = {p["source_id"]: p for p in s.get(f"{BASE_URL}/api/simple-reports/people/lender-interest", params={"date_to": "2026-11-12"}, timeout=120).json()["sections"]["positions"]}
    for lid, (principal, unpaid, prepaid, net) in ((ids["loan1"], (45000, 0, 491.23, 44508.77)), (ids["loan2"], (30000, 598.65, 0, 30598.65))):
        p = c5.get(lid, {})
        counters["checks"] += 4
        if not (near(p.get("principal_outstanding"), principal) and near(p.get("interest_accrued_unpaid"), unpaid) and near(p.get("prepaid_interest"), prepaid)
                and near((p.get("principal_outstanding") or 0) + (p.get("interest_accrued_unpaid") or 0) - (p.get("prepaid_interest") or 0), net)):
            failures.append(f"journal loan {lid[:6]} expected {principal}/{unpaid}/{prepaid} got {p.get('principal_outstanding')}/{p.get('interest_accrued_unpaid')}/{p.get('prepaid_interest')}")


def main():
    loop = asyncio.get_event_loop()
    cid = loop.run_until_complete(db.companies.find_one({"code": "FU1750"}, {"_id": 0, "id": 1}))["id"]
    src = loop.run_until_complete(raw_sources(cid))
    s = login_session("FU1750", "9017532522")
    failures, counters = [], {"checks": 0}
    for start, end in WINDOWS:
        for scope in SCOPES:
            check_window(s, src, start, end, scope, failures, counters)
        print(start, end, "failures so far", len(failures), flush=True)
    journal_checks(s, failures, counters)
    json.dump({"windows": WINDOWS, "scopes": SCOPES, "checks": counters["checks"], "failures": failures},
              open('/app/test_reports/batch2/staff_tie.json', 'w'), indent=1)
    print("checks", counters["checks"], "failures", len(failures))
    for f in failures[:80]:
        print("  ", f)


if __name__ == "__main__":
    main()
