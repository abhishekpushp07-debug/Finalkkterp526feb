"""
WORLD-CLASS KPI BUSINESS LOGIC VERIFIER — V2
==============================================
Per-query-level verification matching exact API query patterns.
Identifies REAL bugs vs expected behavior.

Run: cd /app/backend && python tests/test_business_logic_v2.py
"""
import os
import httpx
import pymongo
import json
from datetime import datetime, timezone, date, timedelta
from collections import defaultdict

# ── Config ────────────────────────────────────────────────────────────────────
API_URL = ""
try:
    with open("/app/frontend/.env") as f:
        for line in f:
            if line.startswith("REACT_APP_BACKEND_URL="):
                API_URL = line.split("=", 1)[1].strip().rstrip("/")
except Exception:
    API_URL = "http://localhost:8001"

COMPANY_ID = "d584ffa5-3c0f-5558-9f95-eda8944789ae"
COMPANY_CODE = "GC0001"
PHONE = "9000000001"

now = datetime.now(timezone.utc)
FY_START = f"{now.year if now.month >= 4 else now.year - 1}-04-01"
TODAY = now.strftime("%Y-%m-%d")

db = pymongo.MongoClient("mongodb://localhost:27017")["test_database"]


def get_token():
    r = httpx.post(f"{API_URL}/api/auth/login", json={
        "phone": PHONE, "password": "admin123", "company_code": COMPANY_CODE
    }, timeout=30)
    return r.json()["token"]


def api_get(token, path):
    r = httpx.get(f"{API_URL}{path}", headers={"Authorization": f"Bearer {token}"}, timeout=60)
    return r.status_code, r.json() if r.status_code == 200 else r.text


class Findings:
    def __init__(self):
        self.items = []

    def add(self, severity, kpi, expected, actual, detail, section=""):
        self.items.append({
            "severity": severity, "kpi": kpi, "expected": expected,
            "actual": actual, "detail": detail, "section": section
        })

    def compare_num(self, kpi, expected, actual, section="", tol=1.0):
        if expected is None or actual is None:
            self.add("SKIP", kpi, expected, actual, "One/both None", section)
            return
        diff = abs(expected - actual)
        pct = (diff / abs(expected) * 100) if expected != 0 else (0 if actual == 0 else 100)
        if diff <= tol:
            self.add("PASS", kpi, expected, actual, f"Match (diff={diff:.2f})", section)
        elif pct < 1:
            self.add("WARN", kpi, expected, actual, f"Rounding diff: {diff:.2f} ({pct:.4f}%)", section)
        else:
            self.add("FAIL", kpi, expected, actual, f"MISMATCH: diff={diff:.2f} ({pct:.2f}%)", section)

    def report(self):
        pass_c = sum(1 for f in self.items if f["severity"] == "PASS")
        fail_c = sum(1 for f in self.items if f["severity"] == "FAIL")
        warn_c = sum(1 for f in self.items if f["severity"] == "WARN")
        bug_c = sum(1 for f in self.items if f["severity"] == "BUG")
        info_c = sum(1 for f in self.items if f["severity"] == "INFO")
        skip_c = sum(1 for f in self.items if f["severity"] == "SKIP")

        print(f"\n{'='*80}")
        print(f"  VERIFICATION REPORT")
        print(f"{'='*80}")
        print(f"  PASS: {pass_c}  |  FAIL: {fail_c}  |  BUG: {bug_c}  |  WARN: {warn_c}  |  INFO: {info_c}  |  SKIP: {skip_c}")
        print(f"  Total: {len(self.items)}")

        for sev, label in [("BUG", "CODE BUGS (Logic error in source code)"),
                           ("FAIL", "FAILURES (Data mismatch — API vs Ground Truth)"),
                           ("WARN", "WARNINGS (Minor issues)"),
                           ("INFO", "INFO (Notes)"),
                           ("PASS", "PASSES")]:
            matches = [f for f in self.items if f["severity"] == sev]
            if not matches:
                continue
            icon = {"BUG": "🔴", "FAIL": "❌", "WARN": "⚠️", "INFO": "ℹ️", "PASS": "✅"}.get(sev, "")
            print(f"\n  {'='*60}")
            print(f"  {icon} {label}")
            print(f"  {'='*60}")
            for f in matches:
                if sev == "PASS":
                    print(f"  ✓ [{f['section']}] {f['kpi']}: expected={f['expected']} actual={f['actual']}")
                else:
                    print(f"  ✗ [{f['section']}] {f['kpi']}")
                    print(f"    Expected: {f['expected']}")
                    print(f"    Actual:   {f['actual']}")
                    print(f"    Detail:   {f['detail']}")
                    print()

        # Save
        report = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "summary": {"pass": pass_c, "fail": fail_c, "bug": bug_c, "warn": warn_c, "info": info_c},
            "findings": self.items
        }
        with open("/app/test_reports/business_logic_v2.json", "w") as fp:
            json.dump(report, fp, indent=2, default=str)
        print(f"\n  Report saved to: /app/test_reports/business_logic_v2.json")
        return report


def get_active_site_ids():
    return [s["id"] for s in db.sites.find(
        {"company_id": COMPANY_ID, "status": "active"}, {"_id": 0, "id": 1}
    )]


def get_payable_types():
    pt = list(db.party_types.find({"company_id": COMPANY_ID}, {"_id": 0, "code": 1, "is_payable": 1}))
    return [p["code"] for p in pt if p.get("is_payable")]


def run_verification():
    print(f"\n{'='*80}")
    print(f"  WORLD-CLASS KPI BUSINESS LOGIC VERIFIER — V2")
    print(f"  Company: {COMPANY_ID}")
    print(f"  FY Range: {FY_START} to {TODAY}")
    print(f"{'='*80}\n")

    f = Findings()
    token = get_token()
    d_from, d_to = FY_START, TODAY
    active_ids = get_active_site_ids()
    payable_types = get_payable_types() or ["supplier"]

    print(f"  Active sites: {len(active_ids)}")
    print(f"  Payable types: {payable_types}")

    # ═══════════════════════════════════════════════════════════════════════
    # SECTION 1: CURRENT STATUS (summary_v1) — Matched to Part-B queries
    # ═══════════════════════════════════════════════════════════════════════
    print(f"\n▶ SECTION 1: CURRENT STATUS (summary_v1)")
    print("-"*60)

    sc, resp = api_get(token, "/api/dashboard/company-report/summary_v1")
    if sc != 200:
        f.add("FAIL", "summary_v1_endpoint", 200, sc, "API not accessible", "api")
        ct = {}
    else:
        ct = resp.get("company_totals", {})

    if ct:
        # ── Data #1: Bills (active sites, excl transfers) ────────────
        q1 = {"company_id": COMPANY_ID, "bill_type": {"$ne": "site_transfer_bill"},
              "bill_date": {"$gte": d_from, "$lte": d_to}, "site_id": {"$in": active_ids}}
        agg1 = list(db.bills.aggregate([
            {"$match": q1},
            {"$group": {"_id": None, "total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}},
                        "count": {"$sum": 1}}}
        ]))
        exp_bills = round(agg1[0]["total"], 2) if agg1 else 0.0
        exp_bills_count = agg1[0]["count"] if agg1 else 0
        f.compare_num("total_bill_value", exp_bills, ct.get("total_bill_value"), "PartB-Data#1")
        print(f"  total_bill_value: expected={exp_bills} actual={ct.get('total_bill_value')} (from {exp_bills_count} bills)")

        # ── Data #2: Non-supplier payments (active sites, excl salary/loan) ──
        q2 = {"company_id": COMPANY_ID, "party_type": {"$nin": payable_types},
              "payment_date": {"$gte": d_from, "$lte": d_to},
              "source_module": {"$nin": ["salary", "loan"]},
              "site_id": {"$in": active_ids}}
        agg2 = list(db.payments.aggregate([
            {"$match": q2},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]))
        exp_nsc = round(agg2[0]["total"], 2) if agg2 else 0.0
        f.compare_num("non_supplier_cost", exp_nsc, ct.get("non_supplier_cost"), "PartB-Data#2")

        # ── Data #3a: DK (non-salary expenses, active sites) ─────────
        q3a = {"company_id": COMPANY_ID, "expense_type": {"$ne": "salary"},
               "expense_date": {"$gte": d_from, "$lte": d_to},
               "site_id": {"$in": active_ids}}
        agg3a = list(db.expenses.aggregate([
            {"$match": q3a},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]))
        exp_dk = round(agg3a[0]["total"], 2) if agg3a else 0.0

        # ── Data #3b: Salary (salary_payments → staff allocations to active sites) ──
        sal_pmts = list(db.salary_payments.find(
            {"company_id": COMPANY_ID, "payment_date": {"$gte": d_from, "$lte": d_to}},
            {"_id": 0, "amount": 1, "staff_id": 1}
        ))
        staff_ids = {p["staff_id"] for p in sal_pmts if p.get("staff_id")}
        staff_alloc = {}
        if staff_ids:
            for s in db.salary_staff.find({"id": {"$in": list(staff_ids)}, "company_id": COMPANY_ID},
                                          {"_id": 0, "id": 1, "site_allocations": 1}):
                staff_alloc[s["id"]] = s.get("site_allocations", [])
        exp_sal = 0.0
        for pmt in sal_pmts:
            amt = pmt.get("amount", 0) or 0
            allocs = staff_alloc.get(pmt.get("staff_id", ""), [])
            if not allocs:
                continue
            total_pct = sum(a.get("allocation_pct", 0) for a in allocs) or 100
            for alloc in allocs:
                sid = alloc.get("site_id", "")
                if sid not in active_ids:
                    continue
                pct = alloc.get("allocation_pct", 0) / total_pct
                exp_sal += amt * pct
        exp_sal = round(exp_sal, 2)

        # ── Data #3c: Roznamcha (active sites, date filtered) ────────
        roz_docs = list(db.roznamcha_expenses.find(
            {"company_id": COMPANY_ID, "site_id": {"$in": active_ids}},
            {"_id": 0, "amount": 1, "entry_date": 1, "expense_date": 1}
        ))
        exp_roz = 0.0
        for e in roz_docs:
            ed = e.get("entry_date") or e.get("expense_date") or ""
            if ed >= d_from and ed <= d_to:
                exp_roz += e.get("amount", 0)
        exp_roz = round(exp_roz, 2)

        # ── Data #3d: P2 Commission (active sites, no date filter) ───
        q3d = {"company_id": COMPANY_ID, "site_id": {"$in": active_ids}}
        agg3d = list(db.p2_deals.aggregate([
            {"$match": q3d},
            {"$group": {"_id": None, "total": {"$sum": "$commission_amount"}}}
        ]))
        exp_p2 = round(agg3d[0]["total"], 2) if agg3d else 0.0

        # ── Data #3e: BG (active sites, date filtered) ───────────────
        q3e = {"company_id": COMPANY_ID, "expense_date": {"$gte": d_from, "$lte": d_to},
               "site_id": {"$in": active_ids}}
        agg3e = list(db.bg_expenses.aggregate([
            {"$match": q3e},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]))
        exp_bg = round(agg3e[0]["total"], 2) if agg3e else 0.0

        # ── Data #6/#7: Govt Receipts (active sites, date filtered) ──
        qr = {"company_id": COMPANY_ID, "receipt_date": {"$gte": d_from, "$lte": d_to},
              "site_id": {"$in": active_ids}}
        aggr = list(db.govt_receipts.aggregate([
            {"$match": qr},
            {"$group": {"_id": None, "gross": {"$sum": "$gross_amount"}, "net": {"$sum": "$net_amount"},
                        "tds": {"$sum": "$tds_deduction"}, "gst": {"$sum": "$gst_deduction"},
                        "other": {"$sum": "$other_deduction"}, "retention": {"$sum": "$retention_deduction"}}}
        ]))
        if aggr:
            exp_gross = round(aggr[0]["gross"], 2)
            exp_cheque = round(aggr[0]["net"], 2)
            exp_ge = round(aggr[0]["tds"] + aggr[0]["gst"] + aggr[0]["other"], 2)
            exp_retention = round(aggr[0]["retention"], 2)
        else:
            exp_gross = exp_cheque = exp_ge = exp_retention = 0.0

        # ── Data #3 Total: other_cost
        exp_other_cost = round(exp_dk + exp_sal + exp_roz + exp_p2 + exp_bg + exp_ge, 2)
        f.compare_num("other_cost", exp_other_cost, ct.get("other_cost"), "PartB-Data#3")
        print(f"  other_cost breakdown: DK={exp_dk} SAL={exp_sal} ROZ={exp_roz} P2={exp_p2} BG={exp_bg} GE={exp_ge}")

        # ── Data #5: total_cost
        exp_total_cost = round(exp_nsc + exp_other_cost, 2)
        f.compare_num("total_cost", exp_total_cost, ct.get("total_cost"), "PartB-Data#5")

        # ── Data #6: gross_received
        f.compare_num("gross_received", exp_gross, ct.get("gross_received"), "PartB-Data#6")

        # ── Data #7: cheque_received
        f.compare_num("cheque_received", exp_cheque, ct.get("cheque_received"), "PartB-Data#7")

        # ── Data #8: income_from_source (active sites)
        q8 = {"company_id": COMPANY_ID, "income_date": {"$gte": d_from, "$lte": d_to},
              "site_id": {"$in": active_ids}}
        agg8 = list(db.other_income.aggregate([
            {"$match": q8},
            {"$group": {"_id": None, "total": {"$sum": "$total_amount"}}}
        ]))
        exp_income = round(agg8[0]["total"], 2) if agg8 else 0.0
        f.compare_num("income_from_source", exp_income, ct.get("income_from_source"), "PartB-Data#8")

        # ── Data #9: total_expense
        exp_total_expense = round(exp_bills + exp_total_cost, 2)
        f.compare_num("total_expense", exp_total_expense, ct.get("total_expense"), "PartB-Data#9")

        # ── Data #10: status_value
        eff_rev = round(exp_gross - exp_retention, 2)
        transfer_net = ct.get("transfer_net_effect", 0)
        if transfer_net >= 0:
            exp_status = round((eff_rev + exp_income + transfer_net) - exp_total_expense, 2)
        else:
            exp_status = round((eff_rev + exp_income) - (exp_total_expense + abs(transfer_net)), 2)
        f.compare_num("status_value", exp_status, ct.get("status_value"), "PartB-Data#10")

        f.compare_num("active_sites", len(active_ids), ct.get("active_sites"), "PartB-Meta")

    # ═══════════════════════════════════════════════════════════════════════
    # SECTION 2: INSIGHTS v1 — Per-KPI Verification
    # ═══════════════════════════════════════════════════════════════════════
    print(f"\n▶ SECTION 2: INSIGHTS v1 (41 KPIs)")
    print("-"*60)

    sc2, resp2 = api_get(token, "/api/dashboard/company-insights/insights_v1")
    if sc2 != 200:
        f.add("FAIL", "insights_v1_endpoint", 200, sc2, "API not accessible", "api")
    else:
        kpi_map = {}
        for sec in resp2.get("sections", []):
            for kpi in sec.get("kpis", []):
                kpi_map[kpi["kpi_key"]] = kpi.get("value")

        print(f"  {len(kpi_map)} KPIs returned")

        # ── FINANCIAL SUMMARY (3 KPIs from Part-B) ────────────────────
        # These use Part-B company_totals — should match our verified Part-B values
        if ct:
            exp_revenue = round(exp_gross + exp_income, 2)
            f.compare_num("total_revenue", exp_revenue, kpi_map.get("total_revenue"), "INS:financial_summary")
            f.compare_num("total_expenditure", exp_total_expense, kpi_map.get("total_expenditure"), "INS:financial_summary")
            f.compare_num("net_position", exp_status, kpi_map.get("net_position"), "INS:financial_summary")

        # ── FINANCIAL KPIS (10 KPIs) ──────────────────────────────────

        # KPI #4: outstanding_payables — OWN QUERY on ALL bills (no site filter, includes transfers!)
        q_op = {"company_id": COMPANY_ID, "bill_date": {"$gte": d_from, "$lte": d_to}}
        agg_op = list(db.bills.aggregate([
            {"$match": q_op},
            {"$group": {"_id": None, "grand": {"$sum": "$grand_total"},
                        "paid": {"$sum": {"$ifNull": ["$paid_amount", 0]}},
                        "count": {"$sum": 1}}}
        ]))
        if agg_op:
            exp_op = round(agg_op[0]["grand"] - agg_op[0]["paid"], 2)
            exp_all_bills_count = agg_op[0]["count"]
        else:
            exp_op = 0.0
            exp_all_bills_count = 0
        f.compare_num("outstanding_payables", exp_op, kpi_map.get("outstanding_payables"), "INS:financial_kpis")

        # KPI #5: outstanding_receivables — from Part-B (active sites only)
        if ct:
            exp_or = round(exp_bills - exp_gross, 2)
            f.compare_num("outstanding_receivables", exp_or, kpi_map.get("outstanding_receivables"), "INS:financial_kpis")

        # KPI #6: cash_in_hand — OWN QUERY
        bank_docs = list(db.bank_accounts.find({"company_id": COMPANY_ID}, {"_id": 0, "balance": 1}))
        exp_cash = round(sum(d.get("balance", 0) or 0 for d in bank_docs), 2)
        f.compare_num("cash_in_hand", exp_cash, kpi_map.get("cash_in_hand"), "INS:financial_kpis")

        # KPI #7: total_bills_count — from outstanding_payables query (ALL bills, ALL types)
        f.compare_num("total_bills_count", exp_all_bills_count, kpi_map.get("total_bills_count"), "INS:financial_kpis")

        # KPI #8: total_payments_count — OWN QUERY (ALL payments, no site filter)
        exp_pc = db.payments.count_documents(
            {"company_id": COMPANY_ID, "payment_date": {"$gte": d_from, "$lte": d_to}}
        )
        f.compare_num("total_payments_count", exp_pc, kpi_map.get("total_payments_count"), "INS:financial_kpis")

        # KPI #9: avg_bill_value — DERIVED: Part-B total_bill_value / own-query bills_count
        # THIS IS A KNOWN MIXING BUG — numerator from Part-B (active sites, excl transfers),
        # denominator from own query (ALL sites, ALL types)
        if ct:
            api_avg = kpi_map.get("avg_bill_value")
            partb_bills = ct.get("total_bill_value", 0)
            own_count = exp_all_bills_count  # from outstanding_payables query

            # What the API does: Part-B total_bill_value / own bills_count
            expected_api_avg = round(partb_bills / own_count, 2) if own_count > 0 else 0.0

            if abs(expected_api_avg - api_avg) <= 0.01:
                # Matches the API's BUGGY formula — report as BUG
                correct_avg_partb = round(partb_bills / exp_bills_count, 2) if exp_bills_count > 0 else 0.0
                correct_avg_all = round(agg_op[0]["grand"] / own_count, 2) if own_count > 0 else 0.0

                f.add("BUG", "avg_bill_value", f"~{correct_avg_partb} (if Part-B consistent) or ~{correct_avg_all} (if all-bills consistent)",
                      api_avg,
                      f"DATA SOURCE MIXING: numerator=Part-B total_bill_value ({partb_bills}, active sites excl transfers) "
                      f"/ denominator=own-query bills_count ({own_count}, ALL sites ALL types). "
                      f"Result is {api_avg} instead of meaningful value. "
                      f"File: company_insights.py line ~724",
                      "INS:financial_kpis")
            else:
                f.compare_num("avg_bill_value", expected_api_avg, api_avg, "INS:financial_kpis")

        # KPI #10: collection_efficiency_pct — Part-B consistent
        if ct and exp_bills > 0:
            exp_ce = round((exp_gross / exp_bills) * 100, 2)
            f.compare_num("collection_efficiency_pct", exp_ce, kpi_map.get("collection_efficiency_pct"), "INS:financial_kpis")
        elif ct and exp_bills == 0:
            f.compare_num("collection_efficiency_pct", 0.0, kpi_map.get("collection_efficiency_pct"), "INS:financial_kpis")

        # KPI #11: cost_ratio_pct — Part-B consistent
        if ct:
            exp_rev = round(exp_gross + exp_income, 2)
            exp_cr = round((exp_total_expense / exp_rev) * 100, 2) if exp_rev > 0 else 0.0
            f.compare_num("cost_ratio_pct", exp_cr, kpi_map.get("cost_ratio_pct"), "INS:financial_kpis")

        # KPI #12: transfer_net_effect — from Part-B
        if ct:
            f.compare_num("transfer_net_effect", ct.get("transfer_net_effect"), kpi_map.get("transfer_net_effect"), "INS:financial_kpis")

        # KPI #13: other_cost_total — from Part-B
        if ct:
            f.compare_num("other_cost_total", ct.get("other_cost"), kpi_map.get("other_cost_total"), "INS:financial_kpis")

        # ── DATA SCOPE INCONSISTENCY CHECK ────────────────────────────
        # outstanding_payables uses ALL bills, outstanding_receivables uses Part-B (active sites)
        if ct:
            api_op = kpi_map.get("outstanding_payables", 0)
            api_or = kpi_map.get("outstanding_receivables", 0)
            if api_op > 0 and api_or < 0:
                f.add("BUG", "outstanding_receivables_vs_payables_scope",
                      "Both should use same data scope",
                      f"payables={api_op:.2f} (ALL sites), receivables={api_or:.2f} (active sites only)",
                      "outstanding_payables queries ALL bills (no site_id filter, includes transfers) "
                      "while outstanding_receivables=Part-B total_bill_value-gross_received (active sites only, excl transfers). "
                      "This creates a paradox: payables shows 98B+ but receivables shows -291K. "
                      "File: company_insights.py lines 686-697 vs 676",
                      "INS:financial_kpis:scope")

        # ── OPERATIONAL SUMMARY (8 KPIs) ──────────────────────────────
        f.compare_num("active_sites", len(active_ids), kpi_map.get("active_sites"), "INS:operational_summary")

        exp_inactive = db.sites.count_documents({"company_id": COMPANY_ID, "status": "inactive"})
        f.compare_num("inactive_sites", exp_inactive, kpi_map.get("inactive_sites"), "INS:operational_summary")

        exp_parties = db.parties.count_documents({"company_id": COMPANY_ID})
        f.compare_num("total_parties", exp_parties, kpi_map.get("total_parties"), "INS:operational_summary")

        ch_agg = list(db.challans.aggregate([
            {"$match": {"company_id": COMPANY_ID, "challan_date": {"$gte": d_from, "$lte": d_to}}},
            {"$group": {"_id": "$status", "count": {"$sum": 1}}}
        ]))
        ch_map = {r["_id"]: r["count"] for r in ch_agg}
        exp_ch_total = sum(ch_map.values())
        exp_ch_pending = exp_ch_total - ch_map.get("converted", 0)
        f.compare_num("total_challans", exp_ch_total, kpi_map.get("total_challans"), "INS:operational_summary")
        f.compare_num("pending_challans", exp_ch_pending, kpi_map.get("pending_challans"), "INS:operational_summary")

        exp_ub = db.bills.count_documents({"company_id": COMPANY_ID, "checked_status": {"$ne": "checked"}})
        f.compare_num("unchecked_bills", exp_ub, kpi_map.get("unchecked_bills"), "INS:operational_summary")

        exp_ue = db.expenses.count_documents({"company_id": COMPANY_ID, "checked_status": {"$ne": "checked"}})
        f.compare_num("unchecked_expenses", exp_ue, kpi_map.get("unchecked_expenses"), "INS:operational_summary")

        # last_activity_days
        lad = kpi_map.get("last_activity_days")
        if lad is not None and lad < 0:
            f.add("WARN", "last_activity_days", ">=0", lad,
                  f"Negative value ({lad} days) means future-dated transactions exist in DB. "
                  "Seeded data has dates beyond today.", "INS:operational_summary")
        elif lad is not None:
            f.add("PASS", "last_activity_days", ">=0", lad, "Non-negative", "INS:operational_summary")

        # ── OPERATIONAL KPIS (9 KPIs) ─────────────────────────────────
        apd = kpi_map.get("avg_payment_days")
        if apd is None:
            f.add("INFO", "avg_payment_days", "N/A", None,
                  "No bill-linked payments found — expected if payment.bill_references is empty", "INS:operational_kpis")
        elif apd >= 0:
            f.add("PASS", "avg_payment_days", ">=0", apd, "Non-negative", "INS:operational_kpis")
        else:
            f.add("WARN", "avg_payment_days", ">=0", apd, "Negative!", "INS:operational_kpis")

        # bills_per_month_avg — derived from #7 (own-query bills_count)
        months = max(1, (date.fromisoformat(d_to) - date.fromisoformat(d_from)).days / 30)
        exp_bpm = round(exp_all_bills_count / months, 1)
        f.compare_num("bills_per_month_avg", exp_bpm, kpi_map.get("bills_per_month_avg"), "INS:operational_kpis")

        # payments_per_month_avg — derived from #8
        exp_ppm = round(exp_pc / months, 1)
        f.compare_num("payments_per_month_avg", exp_ppm, kpi_map.get("payments_per_month_avg"), "INS:operational_kpis")

        # expenses_per_month_avg — derived from Part-B total_expense (active sites)
        if ct:
            exp_epm = round(ct.get("total_expense", 0) / months, 2)
            f.compare_num("expenses_per_month_avg", exp_epm, kpi_map.get("expenses_per_month_avg"), "INS:operational_kpis")

        # top_party_outstanding — OWN QUERY on ALL bills (no site filter)
        tpo = kpi_map.get("top_party_outstanding")
        if tpo is not None and tpo >= 0:
            f.add("PASS", "top_party_outstanding", ">=0", tpo, "Non-negative", "INS:operational_kpis")

        # top_site_expenditure — OWN QUERY on ALL bills+expenses (no site filter)
        tse = kpi_map.get("top_site_expenditure")
        if tse is not None and tse >= 0:
            f.add("PASS", "top_site_expenditure", ">=0", tse, "Non-negative", "INS:operational_kpis")

        # stock_items_count
        exp_stock = len(db.inventory_stock.distinct("item_id", {"company_id": COMPANY_ID}))
        f.compare_num("stock_items_count", exp_stock, kpi_map.get("stock_items_count"), "INS:operational_kpis")

        # low_stock_alerts
        lsa = kpi_map.get("low_stock_alerts")
        if lsa is not None and lsa >= 0:
            f.add("PASS", "low_stock_alerts", ">=0", lsa, "Non-negative", "INS:operational_kpis")

        # challan_conversion_rate
        if exp_ch_total > 0:
            exp_ccr = round(((exp_ch_total - exp_ch_pending) / exp_ch_total) * 100, 2)
        else:
            exp_ccr = 0.0
        f.compare_num("challan_conversion_rate", exp_ccr, kpi_map.get("challan_conversion_rate"), "INS:operational_kpis")

        # ── ADHOC SUMMARY (5 KPIs) ───────────────────────────────────
        # retention_money — bills with retention_amount, excl transfers
        q_ret = {"company_id": COMPANY_ID, "bill_type": {"$ne": "site_transfer_bill"},
                 "bill_date": {"$gte": d_from, "$lte": d_to}}
        agg_ret = list(db.bills.aggregate([
            {"$match": q_ret},
            {"$group": {"_id": None, "total": {"$sum": {"$ifNull": ["$retention_amount", 0]}}}}
        ]))
        exp_ret = round(agg_ret[0]["total"], 2) if agg_ret else 0.0
        f.compare_num("retention_money", exp_ret, kpi_map.get("retention_money"), "INS:adhoc_summary")

        # bg_amount — ALL bg_expenses (no date filter in insights!)
        agg_bg = list(db.bg_expenses.aggregate([
            {"$match": {"company_id": COMPANY_ID}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]))
        exp_bg_all = round(agg_bg[0]["total"], 2) if agg_bg else 0.0
        f.compare_num("bg_amount", exp_bg_all, kpi_map.get("bg_amount"), "INS:adhoc_summary")

        # advance_balance — parties with opening_balance > 0
        agg_adv = list(db.parties.aggregate([
            {"$match": {"company_id": COMPANY_ID, "opening_balance": {"$gt": 0}}},
            {"$group": {"_id": None, "total": {"$sum": "$opening_balance"}}}
        ]))
        exp_adv = round(agg_adv[0]["total"], 2) if agg_adv else 0.0
        f.compare_num("advance_balance", exp_adv, kpi_map.get("advance_balance"), "INS:adhoc_summary")

        # security_deposit
        agg_sec = list(db.parties.aggregate([
            {"$match": {"company_id": COMPANY_ID}},
            {"$group": {"_id": None, "total": {"$sum": {"$ifNull": ["$security_deposit_amount", 0]}}}}
        ]))
        exp_sec = round(agg_sec[0]["total"], 2) if agg_sec else 0.0
        f.compare_num("security_deposit", exp_sec, kpi_map.get("security_deposit"), "INS:adhoc_summary")

        # overdue_bills_count
        obc = kpi_map.get("overdue_bills_count")
        if obc is not None and obc >= 0:
            f.add("PASS", "overdue_bills_count", ">=0", obc, "Non-negative", "INS:adhoc_summary")

        # ── ADHOC KPIS (6 KPIs) ──────────────────────────────────────
        # interest_accrued
        agg_int = list(db.loan_schedule_v2.aggregate([
            {"$match": {"company_id": COMPANY_ID}},
            {"$group": {"_id": None, "total": {"$sum": "$interest"}}}
        ]))
        exp_int = round(agg_int[0]["total"], 2) if agg_int else 0.0
        f.compare_num("interest_accrued", exp_int, kpi_map.get("interest_accrued"), "INS:adhoc_kpis")

        # overdue_amount
        ova = kpi_map.get("overdue_amount")
        if ova is not None and ova >= 0:
            f.add("PASS", "overdue_amount", ">=0", ova, "Non-negative", "INS:adhoc_kpis")

        # cash_burn_rate — derived from Part-B total_expense / months
        if ct:
            exp_cbr = round(ct.get("total_expense", 0) / months, 2)
            f.compare_num("cash_burn_rate", exp_cbr, kpi_map.get("cash_burn_rate"), "INS:adhoc_kpis")

        # highest_expense_category — OWN QUERY
        q_cat = {"company_id": COMPANY_ID, "expense_date": {"$gte": d_from, "$lte": d_to},
                 "category": {"$exists": True, "$ne": None}}
        agg_cat = list(db.expenses.aggregate([
            {"$match": q_cat},
            {"$group": {"_id": "$category", "total": {"$sum": "$amount"}}},
            {"$sort": {"total": -1}}
        ]))
        exp_cat = agg_cat[0]["_id"] if agg_cat else "None"
        f.compare_num("expense_category_count", len(agg_cat), kpi_map.get("expense_category_count"), "INS:adhoc_kpis")
        if exp_cat == kpi_map.get("highest_expense_category"):
            f.add("PASS", "highest_expense_category", exp_cat, kpi_map.get("highest_expense_category"), "Match", "INS:adhoc_kpis")
        else:
            f.add("FAIL", "highest_expense_category", exp_cat, kpi_map.get("highest_expense_category"), "Category mismatch", "INS:adhoc_kpis")

        # month_on_month_change
        mom = kpi_map.get("month_on_month_change")
        if mom is not None:
            f.add("PASS", "month_on_month_change", "number", mom, "Has value", "INS:adhoc_kpis")

    # ═══════════════════════════════════════════════════════════════════════
    # SECTION 3: KPI PACK
    # ═══════════════════════════════════════════════════════════════════════
    print(f"\n▶ SECTION 3: KPI PACK (/api/kpi/pack)")
    print("-"*60)

    DATE_1Y_AGO = (now - timedelta(days=365)).strftime("%Y-%m-%d")
    sc3, resp3 = api_get(token, "/api/kpi/pack")
    if sc3 != 200:
        f.add("FAIL", "kpi_pack_endpoint", 200, sc3, "API not accessible", "api")
    else:
        kp_from, kp_to = DATE_1Y_AGO, TODAY

        # Bills
        qkb = {"company_id": COMPANY_ID, "bill_date": {"$gte": kp_from, "$lte": kp_to}}
        akb = list(db.bills.aggregate([
            {"$match": qkb},
            {"$group": {"_id": None, "total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}, "count": {"$sum": 1}}}
        ]))
        f.compare_num("KPI_PACK:bills.total_amount",
                      round(akb[0]["total"], 2) if akb else 0.0,
                      resp3.get("bills", {}).get("total_amount"), "kpi_pack")
        f.compare_num("KPI_PACK:bills.count",
                      akb[0]["count"] if akb else 0,
                      resp3.get("bills", {}).get("total"), "kpi_pack")

        # Payments
        qkp = {"company_id": COMPANY_ID, "payment_date": {"$gte": kp_from, "$lte": kp_to}}
        akp = list(db.payments.aggregate([
            {"$match": qkp},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}, "count": {"$sum": 1}}}
        ]))
        f.compare_num("KPI_PACK:payments.total_amount",
                      round(akp[0]["total"], 2) if akp else 0.0,
                      resp3.get("payments", {}).get("total_amount"), "kpi_pack")
        f.compare_num("KPI_PACK:payments.count",
                      akp[0]["count"] if akp else 0,
                      resp3.get("payments", {}).get("total"), "kpi_pack")

        # Expenses
        qke = {"company_id": COMPANY_ID, "expense_date": {"$gte": kp_from, "$lte": kp_to}}
        ake = list(db.expenses.aggregate([
            {"$match": qke},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}, "count": {"$sum": 1}}}
        ]))
        f.compare_num("KPI_PACK:expenses.total_amount",
                      round(ake[0]["total"], 2) if ake else 0.0,
                      resp3.get("expenses", {}).get("total_amount"), "kpi_pack")
        f.compare_num("KPI_PACK:expenses.count",
                      ake[0]["count"] if ake else 0,
                      resp3.get("expenses", {}).get("total"), "kpi_pack")

        # Receipts
        qkr = {"company_id": COMPANY_ID, "receipt_date": {"$gte": kp_from, "$lte": kp_to}}
        akr = list(db.govt_receipts.aggregate([
            {"$match": qkr},
            {"$group": {"_id": None, "total": {"$sum": "$net_amount"}}}
        ]))
        f.compare_num("KPI_PACK:receipts.total_amount",
                      round(akr[0]["total"], 2) if akr else 0.0,
                      resp3.get("receipts", {}).get("total_amount"), "kpi_pack")

        # Challans
        qkc = {"company_id": COMPANY_ID, "challan_date": {"$gte": kp_from, "$lte": kp_to}}
        f.compare_num("KPI_PACK:challans.count",
                      db.challans.count_documents(qkc),
                      resp3.get("challans", {}).get("total"), "kpi_pack")

    # ═══════════════════════════════════════════════════════════════════════
    # SECTION 4: FORMULA CONSISTENCY + BUSINESS RULES
    # ═══════════════════════════════════════════════════════════════════════
    print(f"\n▶ SECTION 4: FORMULA CONSISTENCY + BUSINESS RULES")
    print("-"*60)

    if ct:
        # Rule: total_cost = nsc + other_cost (internal consistency)
        f.compare_num("FORMULA:total_cost=nsc+oc",
                      round(ct.get("non_supplier_cost", 0) + ct.get("other_cost", 0), 2),
                      ct.get("total_cost"), "consistency", 0.01)

        # Rule: total_expense = bills + total_cost
        f.compare_num("FORMULA:total_expense=bills+tc",
                      round(ct.get("total_bill_value", 0) + ct.get("total_cost", 0), 2),
                      ct.get("total_expense"), "consistency", 0.01)

        # Rule: Company-level transfers should net to ~0
        tn = ct.get("transfer_net_effect", 0)
        if abs(tn) < 0.01:
            f.add("PASS", "RULE:transfers_neutral", 0, tn, "Net zero at company level", "business_rules")
        else:
            f.add("INFO", "RULE:transfers_nonzero", 0, tn,
                  f"Non-zero transfer_net ({tn}) — expected if only active sites shown", "business_rules")

    # ═══════════════════════════════════════════════════════════════════════
    # SECTION 5: DATA SCOPE ANALYSIS
    # ═══════════════════════════════════════════════════════════════════════
    print(f"\n▶ SECTION 5: DATA SCOPE ANALYSIS")
    print("-"*60)

    total_bills = db.bills.count_documents({"company_id": COMPANY_ID})
    active_bills = db.bills.count_documents({"company_id": COMPANY_ID, "site_id": {"$in": active_ids}})
    total_payments = db.payments.count_documents({"company_id": COMPANY_ID})
    active_payments = db.payments.count_documents({"company_id": COMPANY_ID, "site_id": {"$in": active_ids}})

    f.add("INFO", "DATA:scope_mismatch",
          f"Active site data: {active_bills} bills, {active_payments} payments",
          f"Total data: {total_bills} bills, {total_payments} payments",
          f"Only {active_bills/total_bills*100:.1f}% of bills and {active_payments/total_payments*100:.1f}% of payments "
          f"belong to active sites. Part-B (Current Status) only shows active site data. "
          f"Some Insights KPIs query ALL data (outstanding_payables, top_party, top_site, unchecked_bills). "
          f"This is BY DESIGN but creates visible inconsistency in dashboard numbers.",
          "data_scope")

    return f.report()


if __name__ == "__main__":
    run_verification()
