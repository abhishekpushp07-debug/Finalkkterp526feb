"""Batch1–5 cross-feature sync for FU1750 (GET-only, no writes).

S1 Stock: Inventory page stock = raw stock movements = N05 by-site = site-cost closing stock (after GRN, use, transfers).
S2 Bank: every bank's closing is identical on Bank Book, Reports Bank Book, Bank Reconciliation and Company Money, and equals
   an independent raw sum of every bank-side entry from every module (supplier/staff/loan payments, salary, govt receipts,
   P2 receipts, FD, tax remittance, other income); every bank-referencing entry is counted once or explicitly mirrored.
S3 Module = Detailed Report = Dashboard: every native entry appears exactly once in its Detailed Report; counts/totals = raw.
S4 Scope: site viewers see exactly their own site's rows in the same Detailed Reports; another site is never shown.
Run: python3 tests/sync15/cross_sync.py → test_reports/sync15/cross_sync.json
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

CID = "ba520f66-00a8-4cb7-be9f-2a16f3841947"
TODAY = date.today().isoformat()
FY = f"{date.today().year if date.today().month >= 4 else date.today().year - 1}-04-01"
A, B = "784cea58-f95f-4a1a-9ecb-b02c01269803", "773bec4c-ef2f-417a-a70d-353efdfb07d7"
SITE_NAMES = {A: "Full175 Site A", B: "Full175 Site B"}
IN = {"grn_receive", "transfer_in", "adjustment_plus", "opening_stock", "return_in", "bill_receive"}
OUT = {"consumption", "transfer_out", "adjustment_minus", "return_out", "issue"}
COLLS = ("bills", "challans", "payments", "govt_receipts", "salary_payments", "site_transfers_v2", "p2_deals", "p2_receipts",
         "p2_expenses", "loans_v2", "loan_disbursements_v2", "loan_payments_v2", "other_income", "stock_transactions",
         "inventory_stock", "roznamcha_expenses", "bank_accounts", "expenses", "fd_master", "fd_cash_movements", "fd_income",
         "bill_withholding_remittances", "bg_charges", "bg_master", "staff_advances", "govt_receipt_events")
r2 = lambda v: round(v + 0.0, 2)


class Run:
    def __init__(self, s, who="owner"):
        self.s, self.who, self.checks, self.failures = s, who, 0, []

    def get(self, path, params=None):
        r = self.s.get(f"{BASE_URL}{path}", params={k: v for k, v in (params or {}).items() if v is not None}, timeout=180)
        if r.status_code != 200:
            self.true(f"HTTP {path} {params}", False, f"{r.status_code} {r.text[:160]}")
            return None
        return r.json()

    def eq(self, tag, want, got, tol=0.005):
        self.checks += 1
        if got is None or abs((want or 0) - (got or 0)) > tol:
            self.failures.append(f"{self.who} {tag}: expected {r2(want or 0)} got {got}")

    def true(self, tag, ok, detail=""):
        self.checks += 1
        if not ok:
            self.failures.append(f"{self.who} {tag} {detail}")

    def all_cards(self, path, params):
        cards, page = [], 1
        while True:
            d = self.get(path, {**params, "page": page, "limit": 200})
            if not d:
                return None, None
            cards += d["cards"]
            if page >= d["pages"]:
                return cards, d
            page += 1


async def load():
    out = {}
    for c in COLLS:
        out[c] = await db[c].find({"company_id": CID, "is_deleted": {"$ne": True}}, {"_id": 0}).to_list(None)
    return out


# ── S1 stock ────────────────────────────────────────────────────────────────
def raw_stock(src, cut=TODAY):
    qty, val = defaultdict(float), defaultdict(float)
    for t in src["stock_transactions"]:
        if t["txn_date"] > cut:
            continue
        sign = 1 if t["txn_type"] in IN else -1 if t["txn_type"] in OUT else 0
        for it in t.get("items", []):
            qty[(t["site_id"], it["item_id"])] += sign * it.get("quantity", 0)
            val[t["site_id"]] += sign * (it.get("amount") or 0)
    return qty, val


def s1_stock(run, src):
    qty, val = raw_stock(src)
    mat = defaultdict(float)
    for r in src["inventory_stock"]:
        mat[(r["site_id"], r["item_id"])] += r["quantity"]
    for k in set(qty) | set(mat):
        run.eq(f"S1 inventory_stock qty {k[0][:6]}/{k[1][:6]} = raw movements", qty.get(k, 0), mat.get(k, 0), 0.0005)
    page = run.get("/api/inventory/stock", {"limit": 500})
    if page:
        shown = defaultdict(float)
        for r in page["stocks"]:
            shown[(r["site_id"], r["item_id"])] += r["quantity"]
        for k in set(qty) | set(shown):
            run.eq(f"S1 Inventory page qty {k[0][:6]}/{k[1][:6]} = raw", qty.get(k, 0), shown.get(k, 0), 0.0005)
    dash = run.get("/api/inventory/dashboard")
    n05 = run.get("/api/inventory-reports/by-site", {"date_from": "2000-01-01", "date_to": TODAY})
    for site in (A, B):
        if dash:
            got = next((s["total_value"] for s in dash["sites"] if s["site_id"] == site), 0)
            run.eq(f"S1 Inventory dashboard value {site[:6]} = raw carrying value", val[site], got)
        if n05:
            got = next((s["value"] for s in n05["sections"]["breakdown"] if s["identity"] == site), 0)
            run.eq(f"S1 N05 by-site value {site[:6]} = raw", val[site], got)
        sc = run.get("/api/source-reports/site-cost", {"site_id": site, "from_date": FY, "to_date": TODAY})
        if sc:
            run.eq(f"S1 site-cost closing stock {site[:6]} = raw", val[site], sc["closing_stock_value"])
    if dash and n05:
        run.eq("S1 Inventory dashboard total = N05 total", n05["sections"]["summary"]["total_value"], dash["total_value"])


# ── S2 bank ─────────────────────────────────────────────────────────────────
def mirrored(src, coll, row):
    field = {"expenses": "source_expense_id", "salary_payments": "source_salary_payment_id", "loan_payments_v2": "source_loan_payment_id"}[coll]
    return any(p.get(field) == row["id"] or (row.get("source_payment_id") and p["id"] == row["source_payment_id"]) for p in src["payments"])


def raw_bank(src, cut=TODAY):
    bg_bank = {b["id"]: b.get("bank_account_id") for b in src["bg_master"]}
    flows = defaultdict(lambda: defaultdict(float))  # bank → collection → signed credit
    counted = set()
    def add(coll, row, bank, signed_credit, day):
        if bank and day and day <= cut:
            flows[bank][coll] += signed_credit
            counted.add((coll, row["id"]))
    for p in src["payments"]:
        if not p.get("is_cash"):
            add("payments", p, p.get("bank_account_id"), -p.get("amount", 0), p.get("payment_date"))
    for r in src["govt_receipts"]:
        add("govt_receipts", r, r.get("bank_account_id"), r.get("net_amount", 0), r.get("receipt_date"))
    for r in src["loan_disbursements_v2"]:
        add("loan_disbursements_v2", r, r.get("bank_account_id"), r.get("amount", 0), r.get("date"))
    for r in src["fd_master"]:
        if r.get("funding_basis") not in ("record_only", "opening_balance"):
            add("fd_master", r, r.get("bank_account_id"), -r.get("principal_amount", 0), r.get("start_date"))
    for r in src["fd_cash_movements"]:
        add("fd_cash_movements", r, r.get("bank_account_id"), r.get("amount", 0), r.get("movement_date"))
    for r in src["bill_withholding_remittances"]:
        add("bill_withholding_remittances", r, r.get("bank_account_id"), -r.get("amount", 0), r.get("remittance_date"))
    for r in src["bg_charges"]:
        add("bg_charges", r, r.get("bank_account_id") or bg_bank.get(r.get("bg_id")), -r.get("total_amount", 0), r.get("charge_date"))
    for r in src["p2_receipts"]:
        if r.get("mode") != "cash":
            add("p2_receipts", r, r.get("bank_account_id"), r.get("amount_received", 0), r.get("receipt_date"))
    for r in src["other_income"]:
        if r.get("auto_source") != "fd_interest":
            add("other_income", r, r.get("bank_account_id"), r.get("bank_amount") or 0, r.get("income_date"))
    for r in src["expenses"]:
        if not r.get("is_cash") and "salary_payment_id" not in r and not mirrored(src, "expenses", r):
            add("expenses", r, r.get("bank_account_id"), -r.get("amount", 0), r.get("expense_date"))
    for r in src["salary_payments"]:
        if r.get("payment_mode") != "cash" and not mirrored(src, "salary_payments", r):
            add("salary_payments", r, r.get("bank_account_id"), -r.get("amount", 0), r.get("payment_date"))
    for r in src["loan_payments_v2"]:
        if not mirrored(src, "loan_payments_v2", r):
            add("loan_payments_v2", r, r.get("bank_account_id"), -r.get("amount_total", 0), r.get("date"))
    return flows, counted


def opening(bank, cut):
    events = bank.get("opening_events")
    if events is not None:
        return sum(e["amount"] for e in events if e["effective_date"] <= cut)
    day = str(bank.get("opening_date") or bank.get("opening_balance_date") or "")[:10]
    value = 0 if day and day > cut else bank.get("opening_balance", 0)
    return -value if bank.get("opening_balance_type") in ("dr", "debit") else value


def s2_bank(run, src):
    flows, counted = raw_bank(src)
    banks = {b["id"]: b for b in src["bank_accounts"]}
    want = {bid: r2(opening(b, TODAY) + sum(flows[bid].values())) for bid, b in banks.items()}
    # Every bank-referencing entry is counted once, or is an explicit mirror of a counted entry.
    pay_adv = {p.get("source_staff_advance_id") for p in src["payments"]}
    mirror_receipts = {r.get("source_event_id") for r in src["govt_receipts"]}
    fd_moves = {m["id"] for m in src["fd_cash_movements"]}
    for coll in ("staff_advances", "govt_receipt_events", "fd_income"):
        for row in src[coll]:
            if not row.get("bank_account_id") or (coll == "govt_receipt_events" and not row.get("cash_amount")):
                continue
            ok = (row["id"] in pay_adv if coll == "staff_advances" else row["id"] in mirror_receipts if coll == "govt_receipt_events"
                  else row.get("source_cash_movement_id") in fd_moves or row.get("source_cash_movement_id") is None)
            run.true(f"S2 {coll} {row['id'][:8]} bank effect is mirrored into a counted source", ok)
    for coll in ("payments", "salary_payments", "loan_payments_v2", "p2_receipts", "govt_receipts", "loan_disbursements_v2"):
        for row in src[coll]:
            if row.get("bank_account_id") and row.get("bank_account_id") in banks and not row.get("is_cash") and row.get("mode") != "cash" \
                    and row.get("payment_mode") != "cash":
                run.true(f"S2 {coll} {row['id'][:8]} bank entry counted exactly once", (coll, row["id"]) in counted or
                         (coll in ("salary_payments", "loan_payments_v2") and mirrored(src, coll, row)))
    book = run.get("/api/reports/bank-book", {"from_date": "2000-01-01", "to_date": TODAY})
    rec = run.get("/api/reports/financial/bank-reconciliation", {"from_date": "2000-01-01", "to_date": TODAY})
    money = run.get("/api/simple-reports/company/money-summary", {"date_from": "2000-01-01", "date_to": TODAY})
    fy = run.get("/api/reports/bank-book", {"from_date": FY, "to_date": TODAY})
    for bid, b in banks.items():
        tag = b.get("bank_name")
        if book:
            row = next((x for x in book["banks"] if x["bank_id"] == bid), {})
            run.eq(f"S2 {tag} Reports Bank Book closing = raw", want[bid], row.get("closing_balance"))
            for coll, v in flows[bid].items():
                src_tot = row.get("source_totals", {}).get(coll, {})
                run.eq(f"S2 {tag} Bank Book {coll} = raw", r2(v), r2(src_tot.get("credit", 0) - src_tot.get("debit", 0)))
        one = run.get("/api/source-reports/bank-book", {"bank_account_id": bid, "from_date": "2000-01-01", "to_date": TODAY})
        if one:
            run.eq(f"S2 {tag} Source Bank Book closing = raw", want[bid], one["banks"][0]["closing_balance"])
        if rec:
            row = next((x for x in rec["sections"]["by_bank"] if x["bank_id"] == bid), {})
            run.eq(f"S2 {tag} Bank Reconciliation balance = raw", want[bid], row.get("balance"))
        if money:
            row = next((x for x in money["sections"]["bank_positions"] if x["bank_id"] == bid), {})
            run.eq(f"S2 {tag} Company Money bank closing = raw", want[bid], row.get("closing_balance"))
        if fy:
            row = next((x for x in fy["banks"] if x["bank_id"] == bid), {})
            prev = (date.fromisoformat(FY) - timedelta(days=1)).isoformat()
            before = r2(opening(b, prev) + sum(raw_bank(src, prev)[0][bid].values()))
            run.eq(f"S2 {tag} FY opening = raw closing on the day before FY", before, row.get("opening_balance"))
            run.eq(f"S2 {tag} FY closing = all-time closing", want[bid], row.get("closing_balance"))
    if money:
        run.eq("S2 Company Money total bank = Σ raw", r2(sum(want.values())), money["sections"]["summary"]["company_bank_closing_balance"])
    return want


# ── S3 module ↔ detailed report ↔ dashboard ─────────────────────────────────
def s3_modules(run, src, window, scope=None, send_sites=True):
    s, e = window
    inside = lambda d: d and (not s or d >= s) and d <= e
    site_ok = lambda r: not scope or r.get("site_id") in scope
    specs = [
        ("bills", "/api/detailed-reports/bills", {}, lambda: [r for r in src["bills"] if inside(r.get("bill_date")) and site_ok(r)], "grand_total"),
        ("challans", "/api/detailed-reports/challans", {}, lambda: [r for r in src["challans"] if inside(r.get("challan_date")) and site_ok(r)], None),
        ("payments", "/api/detailed-reports/payments", {}, lambda: [r for r in src["payments"] if inside(r.get("payment_date")) and site_ok(r)], "amount"),
        ("inventory", "/api/detailed-reports/inventory-transactions", {}, lambda: [r for r in src["stock_transactions"] if inside(r.get("txn_date")) and site_ok(r)], "total_amount"),
        ("roznamcha", "/api/detailed-reports/roznamcha", {}, lambda: [r for r in src["roznamcha_expenses"] if inside(r.get("entry_date") or r.get("expense_date")) and site_ok(r)], "amount"),
    ]
    if not scope:
        specs += [
            ("salary payments", "/api/detailed-reports/salary-payments", {}, lambda: [r for r in src["salary_payments"] if inside(r.get("payment_date"))], "amount"),
            ("other income", "/api/detailed-reports/other-income", {}, lambda: [r for r in src["other_income"] if inside(r.get("income_date"))], "total_amount"),
            ("P2 deals", "/api/detailed-reports/p2-deals", {"txn_type": "deals"}, lambda: [r for r in src["p2_deals"] if inside(r.get("deal_date"))], "bill_amount"),
            ("P2 receipts", "/api/detailed-reports/p2-deals", {"txn_type": "receipts"}, lambda: [r for r in src["p2_receipts"] if inside(r.get("receipt_date"))], "amount_received"),
            ("P2 commission postings", "/api/detailed-reports/p2-deals", {"txn_type": "expenses"}, lambda: [r for r in src["p2_expenses"] if inside(r.get("expense_date"))], "amount"),
            ("site transfers", "/api/detailed-reports/site-transfers", {}, lambda: [r for r in src["site_transfers_v2"] if inside(r.get("transfer_date"))], None),
            ("loan draws", "/api/detailed-reports/loans", {"txn_type": "disbursements"}, lambda: [r for r in src["loan_disbursements_v2"] if inside(r.get("date"))], None),
            ("loan payments", "/api/detailed-reports/loans", {"txn_type": "payments"}, lambda: [r for r in src["loan_payments_v2"] if inside(r.get("date"))], None),
        ]
    tag0 = f"{s or 'ALL'}..{e} scope={'company' if not scope else ','.join(x[:6] for x in scope)}{'' if send_sites else ' (no site picked)'}"
    for name, path, extra, raw_rows, amount in specs:
        cards, d = run.all_cards(path, {"date_from": s, "date_to": e, "sites": ",".join(scope) if scope and send_sites else None, **extra})
        if cards is None:
            continue
        rows = raw_rows()
        ids = lambda xs: sorted((x.get("source_id") if x.get("source_type") == "transfer" else x.get("id") or x.get("source_id")) for x in xs)
        run.true(f"S3 {tag0} {name}: every entry appears once in its Detailed Report", ids(cards) == ids(rows),
                 f"report {len(cards)} vs raw {len(rows)}; missing {set(ids(rows)) - set(ids(cards))} extra {set(ids(cards)) - set(ids(rows))}")
        if amount:
            run.eq(f"S3 {tag0} {name} total = raw", r2(sum((r.get(amount) or 0) if amount != "grand_total" else (r.get("grand_total") or 0) for r in rows)), d["summary"]["total_amount"])
        if scope:
            run.true(f"S3 {tag0} {name}: no other site's entry shown", all(c.get("site_id") in scope for c in cards if c.get("site_id")))
    if not scope:
        stats = run.get("/api/dashboard/stats", {"from_date": s or "2000-01-01", "to_date": e})
        if stats:
            ext = [r for r in src["bills"] if inside(r.get("bill_date")) and r.get("bill_type") != "site_transfer_bill"
                   and r.get("document_type") != "site_to_site" and r.get("status") != "cancelled"]
            run.eq(f"S3 {tag0} Dashboard bills = raw external bills", r2(sum(r.get("grand_total") if r.get("grand_total") is not None else r.get("total_amount", 0) for r in ext)), stats["bills"]["total_amount"])
            run.eq(f"S3 {tag0} Dashboard bill count", len(ext), stats["bills"]["total"], 0)
            pays = [r for r in src["payments"] if inside(r.get("payment_date"))]
            run.eq(f"S3 {tag0} Dashboard payments = Detailed payments = raw", r2(sum(r.get("amount", 0) for r in pays)), stats["payments"]["total_amount"])
            rec = [r for r in src["govt_receipts"] if inside(r.get("receipt_date"))]
            run.eq(f"S3 {tag0} Dashboard govt receipts net = raw", r2(sum(r.get("net_amount", 0) for r in rec)), stats["receipts"]["total_amount"])


def main():
    src = asyncio.run(load())
    owner = Run(login_session("FU1750", "9017532522"))
    s1_stock(owner, src)
    print("S1 stock checks", owner.checks, "failures", len(owner.failures), flush=True)
    banks = s2_bank(owner, src)
    print("S2 bank checks", owner.checks, "failures", len(owner.failures), flush=True)
    for w in (("2000-01-01", TODAY), (FY, TODAY), ("2026-07-01", "2026-09-30"), ("2026-01-01", "2026-03-31"), ("2026-08-05", "2026-08-07")):
        s3_modules(owner, src, w)
        for scope in ([A], [B]):
            s3_modules(owner, src, w, scope)
    print("S3 module checks", owner.checks, "failures", len(owner.failures), flush=True)
    viewers = []
    for role, phone, site in (("site_a_viewer", "9017532602", A), ("site_b_viewer", "9017532603", B)):
        v = Run(login_session("FU1750", phone), role)
        for w in (("2000-01-01", TODAY), (FY, TODAY)):
            s3_modules(v, src, w, [site])
            s3_modules(v, src, w, [site], send_sites=False)
        other = B if site == A else A
        for path in ("bills", "payments", "challans", "roznamcha", "other-income", "inventory-transactions", "total-expense"):
            r = v.s.get(f"{BASE_URL}/api/detailed-reports/{path}", params={"sites": other, "limit": 200}, timeout=120)
            v.true(f"S4 {path}: asking for the other site is refused", r.status_code == 403, f"{r.status_code}")
        r = v.s.get(f"{BASE_URL}/api/other-expenses/summary", params={"site_id": other}, timeout=120)
        v.true("S4 other-expenses summary: other site refused", r.status_code == 403, f"{r.status_code}")
        own = v.get("/api/other-expenses/summary", {"date_from": "2000-01-01", "date_to": TODAY})
        if own:
            names = {x["site"] for x in own["by_site"]}
            v.true("S4 other-expenses summary shows only own site", names <= {SITE_NAMES[site]}, str(names))
        te = v.get("/api/detailed-reports/total-expense", {"date_from": "2000-01-01", "date_to": TODAY, "limit": 200})
        if te:
            loan_site = {l["id"]: l.get("site_id") for l in src["loans_v2"]}
            v.true("S4 total-expense shows only own site", all(loan_site.get(c.get("loan_id")) == site if c.get("expense_module") == "Loan Interest"
                                                               else c.get("site_id") in (None, site) and c.get("site_name") in (SITE_NAMES[site], "—") for c in te["cards"]),
                   str({(c.get("site_name"), c.get("expense_module")) for c in te["cards"]}))
        viewers.append({"role": role, "checks": v.checks, "failures": v.failures})
        owner.checks += v.checks
        owner.failures += v.failures
    print("S4 scope checks done", flush=True)
    out = {"checks": owner.checks, "failures": owner.failures, "bank_closing": {b["bank_name"]: banks[b["id"]] for b in src["bank_accounts"]},
           "viewers": viewers, "generated": TODAY}
    json.dump(out, open("/app/test_reports/sync15/cross_sync.json", "w"), indent=1)
    print("checks", owner.checks, "failures", len(owner.failures))
    for f in owner.failures[:80]:
        print("  ", f)


if __name__ == "__main__":
    main()
