"""Batch3 · Site cards (Current Status) + Q07/Q09/Q10/J25/J26/J27/L02/R03 — FU1750 GET-only deep tie.

1. Every site card number (and the company card) is recomputed from RAW Mongo rows for 12 windows x 6 site scopes.
2. Every card drilldown total and its row sum equals the card number it opens.
3. Cross-report bridges: card total expense + loan interest + FD loss = Q07 = J26 = L02 = J27 = E02; card status bridges to profit.
4. Q09 equals the supplier positions (Q01) and V41 outstanding; Q10 equals raw unchecked counts; J25 equals Q06 by
   project; R03 equals raw bills and raw stock movements (and its CSV export).
"""
import asyncio
import csv
import io
import json
import sys
from collections import defaultdict
from datetime import date

sys.path.insert(0, '/app/backend/tests')
sys.path.insert(0, '/app/tests/batch2')
from auth_session_helper import login_session, BASE_URL  # noqa: E402
from dbq import db  # noqa: E402
from site_tie import A, B, OFFICE, close, inside  # noqa: E402

TODAY = date.today().isoformat()
FY = f"{date.today().year if date.today().month >= 4 else date.today().year - 1}-04-01"
F_OFFICE = "043c81f8-38ac-4a8a-b99a-c4312b2f4244"
SITES = [A, B, F_OFFICE, OFFICE]
WINDOWS = [("2000-01-01", TODAY), (FY, TODAY), ("2026-01-01", "2026-01-31"), ("2026-03-06", "2026-03-17"),
           ("2026-04-11", "2026-04-17"), ("2026-07-01", "2026-09-30"), ("2026-09-01", "2026-09-07"), ("2025-04-01", "2026-03-31"),
           ("2026-03-16", "2026-03-16"), ("2026-07-21", "2026-08-01"), ("2026-08-03", "2026-08-13"), ("2026-08-14", "2026-08-14")]
DRILL_WINDOWS = [("2000-01-01", TODAY), (FY, TODAY), ("2026-03-06", "2026-03-17"), ("2026-07-21", "2026-08-01")]
SCOPES = [None, A, B, f"{A},{B}", OFFICE, F_OFFICE]
CUTOFFS = ["2026-01-31", "2026-03-31", "2026-04-17", "2026-08-31", TODAY]
PAYABLE_TYPES = {"supplier", "labour_contractor", "subcontractor", "government", "bank"}  # govt/bank settle bills like suppliers (user rule 2026-11-15)
MIRRORS = {"salary", "salary_payout_reversal", "loan", "staff_advance", "staff_advance_refund", "staff_advance_refund_reversal"}
IN_TYPES = {"grn_receive", "transfer_in", "adjustment_plus", "opening_stock", "return_in", "bill_receive"}
OUT_TYPES = {"consumption", "transfer_out", "adjustment_minus", "return_out", "issue"}
BILL_KIND = {"supplier_bill": "material", "labour_bill": "labour", "subcontractor_bill": "subcontract"}
CARD = ("total_bill_value", "non_supplier_cost", "other_cost", "transfer_sent", "transfer_received", "transfer_net_effect",
        "total_cost", "total_expense", "gross_received", "cheque_received", "effective_revenue", "retention_money",
        "income_from_source", "status_value", "govt_expense")
DRILL = {"bill_value": ("total_bill_value", "total_value"), "non_supplier_cost": ("non_supplier_cost", "total_amount"),
         "other_cost": ("other_cost", "total_amount"), "total_cost": ("total_cost", "total_amount"),
         "total_expense": ("total_expense", "total_amount"), "transfer_net": ("transfer_net_effect", "amount"),
         "gross_received": ("gross_received", "gross"), "cheque_received": ("cheque_received", "net"),
         "income_from_source": ("income_from_source", "total_amount"), "retention_money": ("retention_money", "retention"),
         "interest_accrued": ("interest_accrued", "amount"), "bg_amount": ("bg_amount", "amount"),
         "p2_receivables": ("p2_receivables", "amount"), "retention_outstanding": ("retention_outstanding", "amount")}
COLLECTIONS = ("bills", "payments", "expenses", "salary_slips", "salary_payments", "roznamcha_expenses", "govt_receipts",
               "other_income", "fd_income", "p2_deals", "p2_expenses", "bg_expenses", "site_transfers_v2", "stock_transactions",
               "fd_cash_movements", "challans", "sites", "projects")


async def raw(cid):
    rows = await asyncio.gather(*[db[n].find({"company_id": cid, "is_deleted": {"$ne": True}}, {"_id": 0}).to_list(None) for n in COLLECTIONS])
    return dict(zip(COLLECTIONS, rows))


def line_value(items):
    total = 0.0
    for line in items or []:
        amount = line.get("amount")
        if amount is None and line.get("rate") is not None:
            amount = (line.get("quantity") or 0) * line["rate"]
        total += amount or 0
    return total


def card_expected(src, start, end):
    """Independent site card numbers from raw rows."""
    e = defaultdict(lambda: defaultdict(float))
    for b in src["bills"]:
        if inside(b["bill_date"], start, end) and b.get("bill_type") != "site_transfer_bill":
            amount = b.get("grand_total") if b.get("grand_total") is not None else b.get("total_amount", 0)
            e[b["site_id"]]["total_bill_value"] += amount
            e[b["site_id"]]["bill_" + BILL_KIND.get(b.get("bill_type"), "other_bills")] += amount
    for p in src["payments"]:
        if (inside(p["payment_date"], start, end) and p.get("party_type") not in PAYABLE_TYPES and p.get("source_module") not in MIRRORS
                and not p.get("source_expense_id") and p.get("cost_basis") != "liability_settlement"):
            e[p["site_id"]]["non_supplier_cost"] += p["amount"]
    for x in src["expenses"]:
        if inside(x["expense_date"], start, end) and x.get("expense_type") != "salary":
            e[x["site_id"]]["dk"] += x["amount"]
    v2_slips = {s["id"] for s in src["salary_slips"] if s.get("financial_contract_version") == 2}
    for s in src["salary_slips"]:
        if s["id"] in v2_slips and inside(s.get("salary_date"), start, end):
            for share in s.get("site_costs") or []:
                e[share["site_id"]]["salary"] += share["cost"]
    slip_costs = {s["id"]: s.get("site_costs") or [] for s in src["salary_slips"]}
    for sp in src["salary_payments"]:
        if inside(sp["payment_date"], start, end):
            for x in sp.get("site_costs") or slip_costs.get(sp.get("slip_id")) or []:
                e[x["site_id"]]["salary_paid"] += sp["amount"] * x["allocation_pct"] / 100
                if sp.get("slip_id") not in v2_slips and sp.get("financial_contract_version") != 2:
                    e[x["site_id"]]["salary"] += sp["amount"] * x["allocation_pct"] / 100
    for w in src["roznamcha_expenses"]:
        if inside(w.get("entry_date") or w.get("expense_date"), start, end):
            e[w["site_id"]]["wallet"] += w["amount"]
    posts = defaultdict(list)
    for x in src["p2_expenses"]:
        posts[x["p2_deal_id"]].append(x)
    for d in src["p2_deals"]:
        office = d.get("office_site_id") or d.get("site_id")
        for x in posts[d["id"]] or [{"expense_date": d.get("deal_date"), "amount": d.get("commission_amount", 0)}]:
            if inside(x.get("expense_date"), start, end):
                e[x.get("site_id") or office]["p2"] += x.get("amount", 0)
    for x in src["bg_expenses"]:
        if inside(x["expense_date"], start, end):
            e[x["site_id"]]["bg"] += x["amount"]
    for g in src["govt_receipts"]:
        if inside(g["receipt_date"], start, end):
            ded = g.get("deduction_expense")
            row = e[g["site_id"]]
            row["govt_expense"] += ded if ded is not None else sum(g.get(k, 0) or 0 for k in ("tds_deduction", "gst_deduction", "other_deduction"))
            row["gross_received"] += g.get("gross_amount", 0) or 0
            row["cheque_received"] += g.get("net_amount", 0) or 0
            row["retention_money"] += g.get("retention_deduction", 0) or 0
            rec = g.get("recognized_revenue")
            row["effective_revenue"] += rec if rec is not None else (g.get("gross_amount", 0) or 0) - (g.get("retention_deduction", 0) or 0)
    for o in src["other_income"]:
        if inside(o["income_date"], start, end) and o.get("auto_source") != "fd_interest":
            e[o["site_id"]]["income_from_source"] += o.get("total_amount", 0) or 0
    for f in src["fd_income"]:
        if inside(f["income_date"], start, end):
            e[f["site_id"]]["income_from_source"] += f["amount"]
    for f in src["fd_cash_movements"]:
        if inside(f["movement_date"], start, end):
            e[f["site_id"]]["fd_loss"] += f.get("principal_loss", 0) or 0
    transfers = {t["id"]: t for t in src["site_transfers_v2"]}
    for t in src["stock_transactions"]:
        if t["txn_type"] == "transfer_in" and t.get("transfer_id") in transfers and inside(t["txn_date"], start, end):
            value = round(line_value(t.get("items")), 2)
            e[transfers[t["transfer_id"]]["source_site_id"]]["transfer_sent"] += value
            e[transfers[t["transfer_id"]]["destination_site_id"]]["transfer_received"] += value
    for row in e.values():
        row["other_cost"] = row["dk"] + row["salary"] + row["wallet"] + row["p2"] + row["bg"] + row["govt_expense"]
        row["total_cost"] = row["non_supplier_cost"] + row["other_cost"]
        row["total_expense"] = row["total_bill_value"] + row["total_cost"]
        row["transfer_net_effect"] = row["transfer_sent"] - row["transfer_received"]
        income = row["effective_revenue"] + row["income_from_source"]
        tn = round(row["transfer_net_effect"], 2)
        row["status_value"] = income + tn - row["total_expense"] if tn >= 0 else income - (row["total_expense"] + abs(tn))
    return e


class Run:
    def __init__(self, session):
        self.s, self.failures, self.checks = session, [], 0

    def get(self, path, **params):
        r = self.s.get(f"{BASE_URL}{path}", params={k: v for k, v in params.items() if v is not None}, timeout=180)
        if r.status_code != 200:
            self.failures.append(f"HTTP {r.status_code} {path} {params} {r.text[:200]}")
            return None
        return r.json() if "json" in r.headers.get("content-type", "") else r.text

    def eq(self, tag, want, have, tol=0.011):
        self.checks += 1
        if not close(want, have, tol):
            self.failures.append(f"{tag}: expected {round(want or 0, 2)} got {have}")


def scope_sites(scope):
    return scope.split(",") if scope else SITES


def tie_cards(run, src, start, end, scope, proof):
    cs = run.get("/api/dashboard/company-report/current_status_v1", site_id=scope or "all", from_date=start, to_date=end)
    if not cs:
        return None
    tag = f"CARD {start}..{end} scope={scope and ','.join(x[:4] for x in scope.split(','))}"
    rows = {r["site_id"]: r for r in cs["site_table"]}
    run.checks += 1
    if set(rows) != set(scope_sites(scope)):
        run.failures.append(f"{tag}: card sites {sorted(rows)} != scope {sorted(scope_sites(scope))}")
    exp = card_expected(src, start, end)
    for sid, row in rows.items():
        want = exp.get(sid, {})
        for col in CARD:
            run.eq(f"{tag} {row['site_name']} {col}", want.get(col, 0), row.get(col, 0), 0.02 if col.startswith("transfer") or col == "status_value" else 0.011)
        comp = row["cost_components"]
        for key, raw_key in (("daily_kharch", "dk"), ("salary", "salary"), ("wallet", "wallet"), ("p2_commission", "p2"),
                             ("bg_charges", "bg"), ("govt_deductions", "govt_expense")):
            run.eq(f"{tag} {row['site_name']} component {key}", want.get(raw_key, 0), comp[key])
        run.eq(f"{tag} {row['site_name']} salary paid", want.get("salary_paid", 0), row["salary_paid"], 0.03)
        run.eq(f"{tag} {row['site_name']} card other = Σ components", sum(comp.values()), row["other_cost"])
        run.eq(f"{tag} {row['site_name']} total cost = nsc + other", row["non_supplier_cost"] + row["other_cost"], row["total_cost"])
        run.eq(f"{tag} {row['site_name']} total expense = bills + total cost", row["total_bill_value"] + row["total_cost"], row["total_expense"])
        run.eq(f"{tag} {row['site_name']} transfer net = sent − received", row["transfer_sent"] - row["transfer_received"], row["transfer_net_effect"])
    totals = cs["company_totals"]
    for col in ("total_bill_value", "non_supplier_cost", "other_cost", "transfer_net_effect", "total_cost", "total_expense", "gross_received",
                "cheque_received", "income_from_source", "status_value", "effective_revenue", "retention_money", "salary_earned", "salary_paid"):
        run.eq(f"{tag} company {col} = Σ site cards", sum(r[col] for r in rows.values()), totals[col])
    if scope is None:
        run.eq(f"{tag} company transfer net is zero (internal)", 0, totals["transfer_net_effect"])
        proof[f"{start}..{end}"] = {"company": {k: totals[k] for k in ("total_bill_value", "other_cost", "transfer_net_effect", "total_expense",
                                                                       "effective_revenue", "income_from_source", "status_value", "interest_accrued")},
                                    "sites": {r["site_name"]: {k: r[k] for k in ("total_bill_value", "non_supplier_cost", "other_cost", "transfer_net_effect",
                                                                              "total_cost", "total_expense", "gross_received", "cheque_received",
                                                                              "effective_revenue", "income_from_source", "status_value", "interest_accrued")}
                                              for r in rows.values()}}
    return cs


def tie_drills(run, cs, start, end, scope):
    rows = {r["site_id"]: r for r in cs["site_table"]}
    targets = [(sid, row) for sid, row in rows.items()] + ([(None, cs["company_totals"])] if scope is None else [])
    for sid, card in targets:
        for field, (card_key, row_key) in DRILL.items():
            d = run.get("/api/simple-reports/company/partb-drilldown", field=field, site_id=sid, date_from=start, date_to=end)
            if d is None:
                continue
            name = card.get("site_name", "company")
            total = d.get("meta", {}).get("total", d.get("total"))
            want = card.get(card_key)
            if card_key == "interest_accrued" and want is None:
                want = card.get("total_interest_accrued")
            run.eq(f"DRILL {start}..{end} {name} {field} total = card", want or 0, total, 0.011)
            run.eq(f"DRILL {start}..{end} {name} {field} Σ rows = total", total or 0, round(sum((r.get(row_key) or 0) for r in d["rows"]), 2), 0.011)
            if "reconciliation_difference" in d.get("meta", {}):
                run.eq(f"DRILL {start}..{end} {name} {field} reconciliation difference", 0, d["meta"]["reconciliation_difference"])


def tie_cross(run, src, start, end, cs):
    tag = f"CROSS {start}..{end}"
    cards = {r["site_id"]: r for r in cs["site_table"]}
    exp = card_expected(src, start, end)
    q07 = run.get("/api/simple-reports/sites/cost-split", date_from=start, date_to=end)
    j26 = run.get("/api/reports/projects/site-performance", period="custom", from_date=start, to_date=end)
    l02 = run.get("/api/reports/site-profit", from_date=start, to_date=end)
    j27 = run.get("/api/reports/projects/cost-analysis", period="custom", from_date=start, to_date=end)
    e02 = run.get("/api/expense-reports/by-site", date_from=start, date_to=end)
    c5 = run.get("/api/source-reports/loan-interest", from_date=max(start, "2026-01-01"), to_date=end, limit=50)
    if not all((q07, j26, l02, j27, e02, c5)):
        return
    c5_site = defaultdict(float)
    for r in c5["rows"]:
        c5_site[r["site_id"]] += r["period_interest_cost"]
    q = {r["site_id"]: r for r in q07["table"]}
    j = {r["site_id"]: r for r in j26["sections"]["by_site"]}
    lp = {r["site_id"]: r for r in l02["sites"]}
    e2 = {r["site_id"]: r for r in e02["by_site"]}
    for sid, card in cards.items():
        n = card["site_name"]
        row, perf, want = q.get(sid, {}), j.get(sid, {}), exp.get(sid, {})
        interest = c5_site.get(sid, 0)
        run.eq(f"{tag} {n} card interest reference = C5", interest, card.get("interest_accrued") or 0, 0.05)
        run.eq(f"{tag} {n} Q07 interest = C5", interest, row.get("interest", 0), 0.05)
        bridge = card["total_expense"] + row.get("interest", 0) + want.get("fd_loss", 0)
        run.eq(f"{tag} {n} card total expense + interest + FD loss = Q07 total", bridge, row.get("total", 0))
        run.eq(f"{tag} {n} Q07 bills = card bills", card["total_bill_value"], sum(row.get(k, 0) for k in ("material", "labour", "subcontract", "other_bills")))
        for kind in ("material", "labour", "subcontract", "other_bills"):
            run.eq(f"{tag} {n} Q07 {kind} = raw", want.get("bill_" + kind, 0), row.get(kind, 0))
        run.eq(f"{tag} {n} Q07 salary = card salary", card["cost_components"]["salary"], row.get("salary", 0))
        other = card["non_supplier_cost"] + card["other_cost"] - card["cost_components"]["salary"] + want.get("fd_loss", 0)
        run.eq(f"{tag} {n} Q07 other = card other parts + FD loss", other, row.get("other", 0))
        run.eq(f"{tag} {n} Q07 columns add to total", sum(row.get(k, 0) for k in ("material", "labour", "subcontract", "other_bills", "salary", "interest", "other")), row.get("total", 0))
        run.eq(f"{tag} {n} E02 total = Q07 total", row.get("total", 0), e2.get(sid, {}).get("total", 0))
        run.eq(f"{tag} {n} J26 total expense = Q07 total", row.get("total", 0), perf.get("total_expense", 0))
        run.eq(f"{tag} {n} J26 revenue = card recognised revenue", card["effective_revenue"], perf.get("revenue", 0))
        run.eq(f"{tag} {n} J26 net receipts = card cheque received", card["cheque_received"], perf.get("net_receipts", 0))
        run.eq(f"{tag} {n} J26 other income = card", card["income_from_source"], perf.get("other_income", 0))
        run.eq(f"{tag} {n} J26 revenue + other income = total revenue", perf.get("revenue", 0) + perf.get("other_income", 0), perf.get("total_revenue", 0))
        run.eq(f"{tag} {n} J26 net profit = total revenue − total expense", perf.get("total_revenue", 0) - perf.get("total_expense", 0), perf.get("net_profit", 0))
        run.eq(f"{tag} {n} J26 gross profit = revenue − (expense − interest)", perf.get("revenue", 0) - (perf.get("total_expense", 0) - perf.get("interest", 0)), perf.get("gross_profit", 0))
        run.eq(f"{tag} {n} card status − transfer − interest − FD loss = J26 net profit",
               card["status_value"] - card["transfer_net_effect"] - row.get("interest", 0) - want.get("fd_loss", 0), perf.get("net_profit", 0), 0.02)
        lrow = lp.get(sid)
        if perf.get("total_revenue") or perf.get("total_expense"):
            run.checks += 1
            if not lrow:
                run.failures.append(f"{tag} {n} missing from L02")
                continue
            for lk, jk in (("total_cost", "total_expense"), ("profit", "net_profit"), ("total_revenue", "total_revenue"), ("total_bills", "supplier_bills"),
                           ("salary", "salary"), ("interest", "interest"), ("other_income", "other_income"), ("recognized_revenue", "revenue")):
                run.eq(f"{tag} {n} L02 {lk} = J26 {jk}", perf.get(jk, 0), lrow.get(lk, 0))
            run.eq(f"{tag} {n} L02 gross receipts = card gross", card["gross_received"], lrow["gross_receipts"])
            run.eq(f"{tag} {n} L02 net receipts = card cheque", card["cheque_received"], lrow["net_receipts"])
            run.eq(f"{tag} {n} L02 bills + other = total cost", lrow["total_bills"] + lrow["other_cost"], lrow["total_cost"])
            run.eq(f"{tag} {n} L02 revenue − cost = profit", lrow["total_revenue"] - lrow["total_cost"], lrow["profit"])
        else:
            run.checks += 1
            if lrow:
                run.failures.append(f"{tag} {n} zero site listed in L02")
    for col in ("total_cost", "total_profit", "total_revenue", "total_receipts"):
        key = {"total_cost": "total_cost", "total_profit": "profit", "total_revenue": "total_revenue", "total_receipts": "net_receipts"}[col]
        run.eq(f"{tag} L02 {col} = Σ rows (rounded)", sum(r[key] for r in l02["sites"]), l02[col])
        run.checks += 1
        if round(l02[col], 2) != l02[col]:
            run.failures.append(f"{tag} L02 {col} not rounded: {l02[col]}")
    summary = q07["sections"]["summary"]
    for k in ("material", "labour", "subcontract", "other_bills", "salary", "interest", "other", "total"):
        run.eq(f"{tag} Q07 summary {k} = Σ rows", sum(r[k] for r in q07["table"]), summary[k])
    run.eq(f"{tag} Q07 other breakdown = summary other", sum(x["amount"] for x in q07["sections"]["other_cost_breakdown"]), summary["other"])
    by_site_src = defaultdict(float)
    for r in q07["sections"]["cost_sources"]:
        by_site_src[r.get("site_id")] += r["amount"]
    for r in q07["table"]:
        run.eq(f"{tag} Q07 {r['site']} Σ cost sources = total", by_site_src.get(r["site_id"], 0), r["total"])
    js = j27["sections"]
    for k in ("total_cost", "salary", "interest"):
        run.eq(f"{tag} J27 {k} = Q07", summary["total" if k == "total_cost" else k], js["summary"][k])
    run.eq(f"{tag} J27 other cost = Q07 other", summary["other"], js["summary"]["other_cost"])
    run.eq(f"{tag} J27 bills + expenses = total", js["summary"]["total_bills"] + js["summary"]["total_expenses"], js["summary"]["total_cost"])
    run.eq(f"{tag} J27 Σ bill types = total bills", sum(x["amount"] for x in js["by_bill_type"]), js["summary"]["total_bills"])
    run.eq(f"{tag} J27 Σ cost kinds = total expenses", sum(x["amount"] for x in js["by_cost_kind"]), js["summary"]["total_expenses"])
    run.checks += 1
    if {r["site_id"]: r["total"] for r in js["by_site"]} != {r["site_id"]: r["total"] for r in q07["table"]}:
        run.failures.append(f"{tag} J27 by_site != Q07 table")


def tie_q09(run, scope, cutoff):
    tag = f"Q09 {cutoff} scope={scope and scope[:9]}"
    q9 = run.get("/api/simple-reports/sites/due-snapshot", date_to=cutoff, site_ids=scope)
    q1 = run.get("/api/simple-reports/suppliers/due-summary", date_to=cutoff, site_ids=scope)
    v41 = run.get("/api/reports/parties/outstanding-summary", to_date=cutoff, site_id=scope)
    if not all((q9, q1, v41)):
        return
    kinds = {"supplier": "suppliers_due", "labour": "labour_due", "labour_contractor": "labour_due", "subcontractor": "subcontract_due"}
    want = defaultdict(lambda: defaultdict(float))
    for p in q1["table"]:
        w = want[p["site_id"]]
        w[kinds.get(p["type"], "other_due")] += p["supplier_liability"]
        w["payable_now"] += p["payable_now"]
        w["held_retention"] += p["held_retention"]
        w["withholding_due"] += p["tax_due"]
        w["unapplied_advance"] += p["unapplied_advance"]
    v = defaultdict(lambda: defaultdict(float))
    for r in v41["sections"]["payables"] + v41["sections"]["receivables"]:
        v[r["site_id"]][r["family"]] += r["amount"] or 0
    rows = {r["site_id"]: r for r in q9["table"]}
    allowed = set(scope_sites(scope))
    run.checks += 1
    if set(rows) - allowed:
        run.failures.append(f"{tag}: rows outside scope {set(rows) - allowed}")
    for sid in set(rows) | set(want):
        row, w = rows.get(sid, {}), want.get(sid, {})
        for col in ("suppliers_due", "labour_due", "subcontract_due", "other_due", "payable_now", "held_retention", "withholding_due", "unapplied_advance"):
            run.eq(f"{tag} {sid[:4]} {col} = Q01 positions", w.get(col, 0), row.get(col, 0))
        trade = sum(row.get(k, 0) for k in ("suppliers_due", "labour_due", "subcontract_due", "other_due"))
        run.eq(f"{tag} {sid[:4]} total = trade + withholding", trade + row.get("withholding_due", 0), row.get("total_due", 0))
        run.eq(f"{tag} {sid[:4]} trade = payable now + held retention", row.get("payable_now", 0) + row.get("held_retention", 0), trade)
        run.eq(f"{tag} {sid[:4]} trade = V41 supplier current + retention", v[sid]["supplier_current"] + v[sid]["supplier_retention"], trade)
        run.eq(f"{tag} {sid[:4]} withholding = V41", v[sid]["supplier_withholding"], row.get("withholding_due", 0))
        run.eq(f"{tag} {sid[:4]} unapplied advance = V41", v[sid]["supplier_unapplied_advance"], row.get("unapplied_advance", 0))
    run.eq(f"{tag} tile = Σ rows", sum(r["total_due"] for r in q9["table"]), q9["tiles"]["total_due"])


def tie_q10(run, src, scope, start, end):
    tag = f"Q10 {start}..{end} scope={scope and scope[:9]}"
    q10 = run.get("/api/simple-reports/sites/unchecked-control", site_ids=scope, date_from=start, date_to=end)
    if not q10:
        return
    names = {s["id"]: s["name"] for s in src["sites"]}
    rows = {r["site"]: r for r in q10["table"]}
    run.checks += 1
    if set(rows) != {names[s] for s in scope_sites(scope)}:
        run.failures.append(f"{tag}: sites {sorted(rows)}")
    for coll, field, col in (("challans", "challan_date", "challans"), ("bills", "bill_date", "bills"), ("payments", "payment_date", "payments"),
                             ("stock_transactions", "txn_date", "inventory")):
        for sid in scope_sites(scope):
            n = sum(1 for d in src[coll] if d.get("site_id") == sid and d.get("checked_status") != "checked" and inside(d.get(field), start, end))
            run.eq(f"{tag} {names[sid]} {col} = raw unchecked count", n, rows.get(names[sid], {}).get(col, 0), 0)
    for col in ("challans", "bills", "payments", "inventory", "total"):
        run.eq(f"{tag} tile {col} = Σ rows", sum(r[col] for r in q10["table"]), q10["tiles"][f"unchecked_{col}_count"], 0)
    for r in q10["table"]:
        run.eq(f"{tag} {r['site']} total = Σ registers", r["challans"] + r["bills"] + r["payments"] + r["inventory"], r["total"], 0)


def tie_j25(run, src):
    j25 = run.get("/api/reports/projects/overview")
    q06 = run.get("/api/simple-reports/sites/money-snapshot")
    q07 = run.get("/api/simple-reports/sites/cost-split", date_to=TODAY)
    if not all((j25, q06, q07)):
        return
    snap = {r["site_id"]: r for r in q06["sections"]["sites"]}
    split = {r["site_id"]: r["total"] for r in q07["table"]}
    for p in j25["sections"]["projects"]:
        sites = [s["id"] for s in src["sites"] if s.get("project_id") == p["id"] and s.get("status") == "active"]
        raw_p = next(x for x in src["projects"] if x["id"] == p["id"])
        run.eq(f"J25 {p['name']} work order = project master", raw_p.get("work_order_value") or 0, p["work_order"])
        run.eq(f"J25 {p['name']} site count", len(sites), p["sites"], 0)
        for col, q6 in (("spent", "total_cost"), ("bill_cost", "bill_cost"), ("salary_cost", "salary_cost"), ("interest_cost", "interest_cost"),
                        ("other_cost", "other_cost"), ("received", "client_received")):
            run.eq(f"J25 {p['name']} {col} = Σ Q06 {q6}", sum(snap.get(s, {}).get(q6, 0) for s in sites), p[col])
        run.eq(f"J25 {p['name']} spent = Σ Q07 totals", sum(split.get(s, 0) for s in sites), p["spent"])
        run.eq(f"J25 {p['name']} spent = bill + salary + interest + other", p["bill_cost"] + p["salary_cost"] + p["interest_cost"] + p["other_cost"], p["spent"])
    summary = j25["sections"]["summary"]
    run.eq("J25 total spent = Σ projects", sum(p["spent"] for p in j25["sections"]["projects"]), summary["total_spent"])
    run.eq("J25 total received = Σ projects", sum(p["received"] for p in j25["sections"]["projects"]), summary["total_received"])
    run.eq("J25 project count", len(src["projects"]), summary["total_projects"], 0)


def tie_r03(run, src, sid, start, end):
    tag = f"R03 {start}..{end} {sid[:4]}"
    r3 = run.get("/api/source-reports/site-cost", site_id=sid, from_date=start, to_date=end)
    if not r3:
        return
    bills = [b for b in src["bills"] if b["site_id"] == sid and b.get("bill_type") != "site_transfer_bill" and inside(b["bill_date"], start, end)]
    amount = lambda b: b.get("grand_total") if b.get("grand_total") is not None else b.get("total_amount", 0)  # noqa: E731
    run.eq(f"{tag} purchase cost = raw bills", sum(amount(b) for b in bills), r3["purchase_cost"])
    by_type = defaultdict(float)
    for b in bills:
        by_type[b["bill_type"]] += amount(b)
    for k, v in by_type.items():
        run.eq(f"{tag} trace {k} = raw", v, r3["trace"]["by_type"].get(k, 0))
    run.eq(f"{tag} trace count", len(bills), r3["trace"]["count"], 0)
    closing = fuel = litres = 0.0
    for t in src["stock_transactions"]:
        if t["site_id"] != sid or t["txn_date"] > end:
            continue
        sign = 1 if t["txn_type"] in IN_TYPES else -1 if t["txn_type"] in OUT_TYPES else 0
        for line in t.get("items", []):
            closing += sign * (line.get("amount") or 0)
            if t.get("usage_type") == "vehicle_fuel" and t["txn_date"] >= start:
                fuel -= sign * (line.get("amount") or 0)
                litres -= sign * (line.get("quantity") or 0)
    run.eq(f"{tag} closing stock value = Σ signed movements", closing, r3["closing_stock_value"])
    run.eq(f"{tag} fuel allocation = raw", fuel, r3["fuel_allocation"])
    run.eq(f"{tag} fuel litres = raw", litres, r3["fuel_net_litres"], 0.0001)
    text = run.get("/api/source-reports/site-cost/export", site_id=sid, from_date=start, to_date=end)
    if isinstance(text, str):
        row = next(csv.DictReader(io.StringIO(text.lstrip("\ufeff"))))
        for k in ("purchase_cost", "closing_stock_value", "fuel_allocation"):
            run.eq(f"{tag} CSV {k} = JSON", r3[k], float(row[k]))


def main():
    cid = asyncio.get_event_loop().run_until_complete(db.companies.find_one({"code": "FU1750"}, {"_id": 0, "id": 1}))["id"]
    src = asyncio.get_event_loop().run_until_complete(raw(cid))
    run = Run(login_session("FU1750", "9017532522"))
    proof = {}
    default = run.get("/api/dashboard/company-report/current_status_v1")
    explicit = run.get("/api/dashboard/company-report/current_status_v1", site_id="all", from_date=FY, to_date=TODAY)
    run.checks += 1
    if default and explicit and default["site_table"] != explicit["site_table"]:
        run.failures.append("CARD default period != explicit FY start..today")
    for start, end in WINDOWS:
        for scope in SCOPES:
            cs = tie_cards(run, src, start, end, scope, proof)
            if cs and (start, end) in DRILL_WINDOWS and scope in (None, f"{A},{B}"):
                tie_drills(run, cs, start, end, scope)
            if cs and scope is None:
                tie_cross(run, src, start, end, cs)
            tie_q10(run, src, scope, start, end)
        for sid in SITES:
            tie_r03(run, src, sid, start, end)
        print(start, end, "checks", run.checks, "failures", len(run.failures), flush=True)
    for cutoff in CUTOFFS:
        for scope in SCOPES:
            tie_q09(run, scope, cutoff)
    tie_j25(run, src)
    out = {"company": "FU1750", "windows": WINDOWS, "scopes": SCOPES, "cutoffs": CUTOFFS, "checks": run.checks,
           "failures": run.failures, "proof_owner_all_sites": proof}
    json.dump(out, open('/app/test_reports/batch3/site_cards_tie.json', 'w'), indent=1)
    print("checks", run.checks, "failures", len(run.failures))
    for f in run.failures[:80]:
        print("  ", f)


if __name__ == "__main__":
    main()
