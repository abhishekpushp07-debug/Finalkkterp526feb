"""Batch5 P2 cross-report tie: every other screen/report that shows a P2 commission, collection or receivable.

Oracle from raw sources (see p2_tie.py): commission = dated Office postings incl. contras in the window;
collections = actual receipts in the window by channel/account; receivable = net entitlement − collections at cutoff.
Run: python3 tests/batch5/p2_cross_tie.py → test_reports/batch5/p2_cross_tie.json
"""
import asyncio
import json
import sys

sys.path.insert(0, '/app/tests/batch5')
from p2_tie import Oracle, Run, load, r2, inside, TODAY, OFFICE, SITE_A  # noqa: E402
from auth_session_helper import login_session  # noqa: E402

TREASURY = "d57f6c99-6772-4e4f-b5a9-8a0cf322d1ff"
OFFICE_WALLET = "c2db6549-6af2-494c-b327-79293f78bbab"
WINDOWS = [("2026-04-01", TODAY), ("2026-04-01", "2026-04-30"), ("2026-07-01", "2026-07-31"), ("2026-08-01", "2026-08-31"),
           ("2026-08-05", "2026-08-06"), ("2026-08-07", "2026-08-19"), ("2026-07-28", "2026-08-01"), ("2026-04-11", "2026-07-24"),
           ("2026-07-25", "2026-07-25"), ("2026-08-20", TODAY), ("2026-01-01", TODAY)]


def tie(run, o, s, e, tag):
    comm = r2(sum(p["amount"] for p in o.posts if inside(p["expense_date"], s, e)))
    n_posts = sum(inside(p["expense_date"], s, e) for p in o.posts)
    recs = [r for r in o.receipts if inside(r["receipt_date"], s, e)]
    bank_in = r2(sum(r["amount_received"] for r in recs if r["mode"] != "cash" and r.get("bank_account_id") == TREASURY))
    cash_in = r2(sum(r["amount_received"] for r in recs if r["mode"] == "cash"))
    pending = r2(sum(o.pos(d, e)["pending"] for d in o.deals))
    # Current Status: Office card P2 commission + company P2 receivable reference
    cs = run.get("/api/dashboard/company-report/current_status_v1", {"from_date": s, "to_date": e})
    if cs:
        office = next((r for r in cs["site_table"] if r["site_id"] == OFFICE), {})
        run.eq(f"{tag} Current Status Office P2 commission", comm, (office.get("cost_components") or {}).get("p2_commission"))
        run.eq(f"{tag} Current Status P2 receivables", pending, cs["company_totals"].get("p2_receivables"))
    dd = run.get("/api/simple-reports/company/partb-drilldown", {"field": "other_cost", "site_id": OFFICE, "date_from": s, "date_to": e})
    if dd:
        run.eq(f"{tag} Current Status Office other-cost drill P2 rows", comm, r2(sum(r["total_amount"] for r in dd["rows"] if r["source"] == "P2 commission")))
    dd = run.get("/api/simple-reports/company/partb-drilldown", {"field": "p2_receivables", "date_from": s, "date_to": e})
    if dd:
        run.eq(f"{tag} Current Status P2 receivable drill", pending, r2(sum(r.get("amount") or 0 for r in dd["rows"])))
    # Bank books (source report + legacy reports route) — P2 bank/UPI collections only, never cash
    for path in ("/api/source-reports/bank-book", "/api/reports/bank-book"):
        bb = run.get(path, {"bank_account_id": TREASURY, "from_date": s, "to_date": e})
        if bb:
            bank = next((b for b in bb["banks"] if b["bank_id"] == TREASURY), {})
            run.eq(f"{tag} {path} Treasury P2 credits", bank_in, ((bank.get("source_totals") or {}).get("p2_receipts") or {}).get("credit", 0))
    ms = run.get("/api/simple-reports/company/money-summary", {"date_from": s, "date_to": e})
    if ms:
        bank = next((b for b in ms["sections"]["bank_positions"] if b.get("bank_id") == TREASURY), {})
        run.eq(f"{tag} Company Money Summary Treasury P2 credits", bank_in, ((bank.get("source_totals") or {}).get("p2_receipts") or {}).get("credit", 0))
    # Office wallet: one linked CREDIT per cash collection
    wl = run.get(f"/api/roznamcha/ledger/{OFFICE_WALLET}", {"date_from": s, "date_to": e, "limit": 200})
    if wl:
        run.eq(f"{tag} Office wallet P2 cash credits", cash_in, r2(sum(x["amount"] for x in wl["entries"] if x.get("sub_type") == "P2_COLLECTION" and x["entry_type"] == "CREDIT")))
    # Site Money Snapshot (Office row) and Party Summary receivables
    sm = run.get("/api/simple-reports/sites/money-snapshot", {"date_from": s, "date_to": e})
    if sm:
        row = next((r for r in sm["sections"]["sites"] if r["site_id"] == OFFICE), {})
        run.eq(f"{tag} Site Money Snapshot Office P2 collected", r2(sum(r["amount_received"] for r in recs)), row.get("p2_collected", 0))
        run.eq(f"{tag} Site Money Snapshot P2 commission sources", comm, r2(sum(c["amount"] for c in sm["sections"]["cost_sources"] if c.get("family") == "commission")))
    ps = run.get("/api/simple-reports/people/party-summary", {"date_to": e})
    if ps:
        run.eq(f"{tag} Party Summary P2 receivable", pending, r2(sum(x["amount"] for x in ps["sections"]["receivables"] if x.get("family") == "p2_net_receivable")))
    # Company cost views
    wm = run.get("/api/simple-reports/company/where-money-went", {"date_from": s, "date_to": e})
    if wm:
        run.eq(f"{tag} Where Money Went P2", comm, r2(sum(x.get("amount", 0) for x in wm["table"] if x.get("cost_head") == "P2 Commission")))
    ea = run.get("/api/reports/financial/expenses-analysis", {"period": "custom", "from_date": s, "to_date": e})
    if ea:
        run.eq(f"{tag} Expenses Analysis P2", comm, ea["sections"]["summary"]["p2_commission"])
    oe = run.get("/api/other-expenses/summary", {"date_from": s, "date_to": e})
    if oe:
        run.eq(f"{tag} Other Expenses P2", comm, oe["details"]["p2_commission"]["total"])
    te = run.get("/api/detailed-reports/total-expense", {"expense_types": "p2_commission", "date_from": s, "date_to": e, "limit": 200})
    if te:
        rows = [c for c in te["cards"] if c.get("expense_module") == "P2 Commission"]
        run.eq(f"{tag} D05 Total Expense P2 rows", n_posts, len(rows))
        run.eq(f"{tag} D05 Total Expense P2 amount", comm, r2(sum(c["amount"] for c in rows)))
    for kind in ("cost_p2", "cost_other"):
        kd = run.get("/api/simple-reports/kpi-drilldown", {"type": kind, "date_from": s, "date_to": e})
        if kd:
            got = kd["grand_totals"][0]["value"] if kind == "cost_p2" else next(g["subtotals"]["amount"] for g in kd["groups"] if g["key"] == "P2 Commission")
            run.eq(f"{tag} Insights drilldown {kind} P2", comm, float(got))
    da = run.get("/api/simple-reports/company/detailed-analysis", {"date_from": s, "date_to": e})
    if da:
        run.eq(f"{tag} Insights P2 commission", comm, da["grand_totals"]["p2_commission"])
        run.eq(f"{tag} Insights P2 receivables", pending, da["grand_totals"]["p2_receivables"])
        kpi = next((k for k in da["kpis"] if k["label"] == "Total P2 Commission"), {})
        run.eq(f"{tag} Insights KPI Total P2 Commission", comm, kpi.get("value"))


def tie_now(run, o):
    # Outstanding receivables page shows today's open P2 positions only.
    want = {d["deal_no"]: o.pos(d, TODAY)["pending"] for d in o.deals if o.pos(d, TODAY)["pending"] > 0}
    d = run.get("/api/outstanding/receivables")
    if d:
        rows = [r for r in (d.get("receivables") or d.get("rows") or d.get("data") or []) if r.get("type") == "P2"]
        run.true("Outstanding P2 rows = open P2 deals today", {r["deal_no"]: r["pending"] for r in rows} == want, str(rows))


def viewers():
    out = []
    for role, phone, own in (("site_a_viewer", "9017532602", SITE_A),):
        v = Run(login_session("FU1750", phone), role)
        cs = v.get("/api/dashboard/company-report/current_status_v1", {"from_date": "2026-04-01", "to_date": TODAY}, ok=(200, 403))
        if cs and "_status" not in cs:
            v.true("Current Status hides Office P2 from Site A user", not any(r["site_id"] == OFFICE for r in cs["site_table"]) and not cs["company_totals"].get("p2_receivables"))
        for path, params in (("/api/simple-reports/company/where-money-went", {}), ("/api/other-expenses/summary", {}),
                             ("/api/reports/financial/expenses-analysis", {"period": "custom", "from_date": "2026-04-01", "to_date": TODAY}),
                             ("/api/outstanding/receivables", {}), ("/api/simple-reports/sites/money-snapshot", {})):
            d = v.get(path, params, ok=(200, 403))
            if d and "_status" not in d:
                text = json.dumps(d)
                v.true(f"{path} shows no Office P2 to Site A user", "P200001" not in text and "P200002" not in text and '"p2_commission": 308.64' not in text
                       and not any(x.get("cost_head") == "P2 Commission" and x.get("amount") for x in d.get("table", []))
                       and not ((d.get("details") or {}).get("p2_commission") or {}).get("total")
                       and not ((d.get("sections") or {}).get("summary") or {}).get("p2_commission"), text[:200])
        out.append({"role": role, "checks": v.checks, "failures": v.failures})
    return out


def main():
    o = Oracle(*asyncio.run(load()))
    run = Run(login_session("FU1750", "9017532522"), "owner")
    for s, e in WINDOWS:
        tie(run, o, s, e, f"{s}..{e}")
        print(s, e, "checks", run.checks, "failures", len(run.failures), flush=True)
    tie_now(run, o)
    vs = viewers()
    report = {"checks": run.checks + sum(v["checks"] for v in vs), "failures": run.failures + [f for v in vs for f in v["failures"]]}
    with open("/app/test_reports/batch5/p2_cross_tie.json", "w") as f:
        json.dump(report, f, indent=1)
    print("checks", report["checks"], "failures", len(report["failures"]))
    for x in report["failures"][:80]:
        print("  ", x[:300])


if __name__ == "__main__":
    main()
