"""
ORACLE.PY DEEP CALCULATION VERIFIER — World Class Standard
===========================================================
Tests EVERY canonical function in oracle.py:
  - 14 individual computation functions (C1-C13 + snapshot)
  - 7 composite formula verifications
  - 3 business rule assertions
  - Cross-check oracle vs dashboard API values
  - Multi-scenario: company-level, per-site, date-range variations

Run: cd /app/backend && python tests/test_oracle_deep.py
"""
import asyncio
import os
import sys
import httpx
import pymongo
import json
from datetime import datetime, timezone, timedelta
from collections import defaultdict

# Add backend to path
sys.path.insert(0, "/app/backend")

db_sync = pymongo.MongoClient("mongodb://localhost:27017")["test_database"]

CID = "d584ffa5-3c0f-5558-9f95-eda8944789ae"
now = datetime.now(timezone.utc)
FY_START = f"{now.year if now.month >= 4 else now.year - 1}-04-01"
TODAY = now.strftime("%Y-%m-%d")

API_URL = ""
with open("/app/frontend/.env") as f:
    for line in f:
        if line.startswith("REACT_APP_BACKEND_URL="):
            API_URL = line.split("=", 1)[1].strip().rstrip("/")


class V:
    """Verification tracker."""
    def __init__(self):
        self.items = []
        self.pass_c = self.fail_c = self.warn_c = self.info_c = 0

    def ok(self, name, expected, actual, section, detail=""):
        self.pass_c += 1
        self.items.append({"s": "PASS", "n": name, "e": expected, "a": actual, "sec": section, "d": detail})

    def fail(self, name, expected, actual, section, detail=""):
        self.fail_c += 1
        self.items.append({"s": "FAIL", "n": name, "e": expected, "a": actual, "sec": section, "d": detail})

    def warn(self, name, expected, actual, section, detail=""):
        self.warn_c += 1
        self.items.append({"s": "WARN", "n": name, "e": expected, "a": actual, "sec": section, "d": detail})

    def info(self, name, detail, section=""):
        self.info_c += 1
        self.items.append({"s": "INFO", "n": name, "e": "", "a": "", "sec": section, "d": detail})

    def check_num(self, name, expected, actual, section, tol=1.0):
        if expected is None or actual is None:
            self.warn(name, expected, actual, section, "None value")
            return
        diff = abs(expected - actual)
        pct = (diff / abs(expected) * 100) if expected != 0 else (0 if actual == 0 else 100)
        if diff <= tol:
            self.ok(name, expected, actual, section, f"diff={diff:.2f}")
        elif pct < 0.1:
            self.ok(name, expected, actual, section, f"rounding diff={diff:.2f} ({pct:.4f}%)")
        else:
            self.fail(name, expected, actual, section, f"diff={diff:.2f} ({pct:.2f}%)")

    def report(self):
        print(f"\n{'='*80}")
        print(f"  ORACLE DEEP VERIFICATION REPORT")
        print(f"  PASS: {self.pass_c}  |  FAIL: {self.fail_c}  |  WARN: {self.warn_c}  |  INFO: {self.info_c}")
        print(f"  Total: {len(self.items)}")
        print(f"{'='*80}")

        for sev, icon, label in [("FAIL", "❌", "FAILURES"), ("WARN", "⚠️", "WARNINGS"),
                                  ("INFO", "ℹ️", "INFO"), ("PASS", "✅", "PASSES")]:
            matches = [i for i in self.items if i["s"] == sev]
            if not matches:
                continue
            print(f"\n  {icon} {label} ({len(matches)}):")
            for i in matches:
                if sev == "PASS":
                    print(f"    ✓ [{i['sec']}] {i['n']}: {i['e']} ≈ {i['a']}")
                else:
                    print(f"    ✗ [{i['sec']}] {i['n']}")
                    print(f"      Expected: {i['e']}  |  Actual: {i['a']}")
                    print(f"      Detail: {i['d']}")

        r = {"timestamp": datetime.now(timezone.utc).isoformat(),
             "summary": {"pass": self.pass_c, "fail": self.fail_c, "warn": self.warn_c, "info": self.info_c},
             "findings": self.items}
        with open("/app/test_reports/oracle_deep_verification.json", "w") as fp:
            json.dump(r, fp, indent=2, default=str)
        print(f"\n  Report: /app/test_reports/oracle_deep_verification.json")
        return r


# ── Independent MongoDB calculators (ground truth) ───────────────────────────

def gt_net_receipts(cid, d_from, d_to, site_ids=None):
    q = {"company_id": cid, "receipt_date": {"$gte": d_from, "$lte": d_to}}
    if site_ids: q["site_id"] = {"$in": site_ids}
    docs = list(db_sync.govt_receipts.find(q, {"_id": 0, "gross_amount": 1, "net_amount": 1,
                "tds_deduction": 1, "gst_deduction": 1, "retention_deduction": 1, "other_deduction": 1}))
    gross = sum(d.get("gross_amount", 0) for d in docs)
    tds = sum(d.get("tds_deduction", 0) for d in docs)
    gst = sum(d.get("gst_deduction", 0) for d in docs)
    ret = sum(d.get("retention_deduction", 0) for d in docs)
    oth = sum(d.get("other_deduction", 0) for d in docs)
    net = sum(d.get("net_amount", 0) for d in docs)
    eff_rev = round(gross - ret, 2)
    ge = round(tds + gst + oth, 2)
    return {"net": round(net, 2), "gross": round(gross, 2), "eff_rev": eff_rev,
            "tds": round(tds, 2), "gst": round(gst, 2), "ret": round(ret, 2),
            "oth": round(oth, 2), "ge": ge, "count": len(docs)}

def gt_other_income(cid, d_from, d_to, site_ids=None):
    q = {"company_id": cid, "income_date": {"$gte": d_from, "$lte": d_to}}
    if site_ids: q["site_id"] = {"$in": site_ids}
    agg = list(db_sync.other_income.aggregate([{"$match": q}, {"$group": {"_id": None, "t": {"$sum": "$total_amount"}, "c": {"$sum": 1}}}]))
    return round(agg[0]["t"], 2) if agg else 0.0, (agg[0]["c"] if agg else 0)

def gt_bills(cid, d_from, d_to, site_ids=None, include_transfers=False):
    q = {"company_id": cid, "bill_date": {"$gte": d_from, "$lte": d_to}}
    if not include_transfers: q["bill_type"] = {"$ne": "site_transfer_bill"}
    if site_ids: q["site_id"] = {"$in": site_ids}
    agg = list(db_sync.bills.aggregate([{"$match": q}, {"$group": {"_id": None, "t": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}, "c": {"$sum": 1}}}]))
    return round(agg[0]["t"], 2) if agg else 0.0, (agg[0]["c"] if agg else 0)

def gt_transfer_bills(cid, d_from, d_to, site_ids=None):
    q = {"company_id": cid, "bill_type": "site_transfer_bill", "bill_date": {"$gte": d_from, "$lte": d_to}}
    if site_ids: q["site_id"] = {"$in": site_ids}
    agg = list(db_sync.bills.aggregate([{"$match": q}, {"$group": {"_id": None, "t": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}, "c": {"$sum": 1}}}]))
    return round(agg[0]["t"], 2) if agg else 0.0

def gt_payments(cid, d_from, d_to, site_ids=None, ptype=None):
    q = {"company_id": cid, "payment_date": {"$gte": d_from, "$lte": d_to}, "source_module": {"$nin": ["salary", "loan"]}}
    if ptype == "supplier": q["party_type"] = "supplier"
    elif ptype == "non_supplier": q["party_type"] = {"$ne": "supplier"}
    if site_ids: q["site_id"] = {"$in": site_ids}
    agg = list(db_sync.payments.aggregate([{"$match": q}, {"$group": {"_id": None, "t": {"$sum": "$amount"}, "c": {"$sum": 1}}}]))
    return round(agg[0]["t"], 2) if agg else 0.0

def gt_daily_kharch(cid, d_from, d_to, site_ids=None):
    q = {"company_id": cid, "expense_type": {"$ne": "salary"}, "expense_date": {"$gte": d_from, "$lte": d_to}}
    if site_ids: q["site_id"] = {"$in": site_ids}
    agg = list(db_sync.expenses.aggregate([{"$match": q}, {"$group": {"_id": None, "t": {"$sum": "$amount"}}}]))
    return round(agg[0]["t"], 2) if agg else 0.0

def gt_salary(cid, d_from, d_to):
    q = {"company_id": cid, "payment_date": {"$gte": d_from, "$lte": d_to}}
    agg = list(db_sync.salary_payments.aggregate([{"$match": q}, {"$group": {"_id": None, "t": {"$sum": "$amount"}}}]))
    return round(agg[0]["t"], 2) if agg else 0.0

def gt_interest(cid, d_from, d_to):
    loan_ids = [l["id"] for l in db_sync.loans_v2.find({"company_id": cid, "status": "active"}, {"_id": 0, "id": 1})]
    if not loan_ids: return 0.0
    q = {"loan_id": {"$in": loan_ids}, "period_end_date": {"$gte": d_from, "$lte": d_to}}
    agg = list(db_sync.loan_schedule_v2.aggregate([{"$match": q}, {"$group": {"_id": None, "t": {"$sum": "$interest_due_final"}}}]))
    return round(agg[0]["t"], 2) if agg else 0.0

def gt_bg_charges(cid, d_from, d_to, site_ids=None):
    q = {"company_id": cid, "expense_date": {"$gte": d_from, "$lte": d_to}}
    if site_ids: q["site_id"] = {"$in": site_ids}
    agg = list(db_sync.bg_expenses.aggregate([{"$match": q}, {"$group": {"_id": None, "t": {"$sum": "$amount"}}}]))
    return round(agg[0]["t"], 2) if agg else 0.0

def gt_roznamcha(cid, d_from, d_to, site_ids=None):
    q = {"company_id": cid}
    if site_ids: q["site_id"] = {"$in": site_ids}
    docs = list(db_sync.roznamcha_expenses.find(q, {"_id": 0, "amount": 1, "entry_date": 1, "expense_date": 1}))
    total = 0.0
    for d in docs:
        ed = d.get("entry_date") or d.get("expense_date") or ""
        if ed >= d_from and ed <= d_to:
            total += d.get("amount", 0)
    return round(total, 2)

def gt_p2_commission(cid, d_from, d_to, site_ids=None):
    q = {"company_id": cid, "deal_date": {"$gte": d_from, "$lte": d_to}}
    if site_ids: q["site_id"] = {"$in": site_ids}
    agg = list(db_sync.p2_deals.aggregate([{"$match": q}, {"$group": {"_id": None, "t": {"$sum": "$commission_amount"}}}]))
    return round(agg[0]["t"], 2) if agg else 0.0

def gt_govt_expense(cid, d_from, d_to, site_ids=None):
    q = {"company_id": cid, "receipt_date": {"$gte": d_from, "$lte": d_to}}
    if site_ids: q["site_id"] = {"$in": site_ids}
    agg = list(db_sync.govt_receipts.aggregate([{"$match": q},
        {"$group": {"_id": None, "tds": {"$sum": "$tds_deduction"}, "gst": {"$sum": "$gst_deduction"}, "oth": {"$sum": "$other_deduction"}}}]))
    if not agg: return 0.0
    return round(agg[0]["tds"] + agg[0]["gst"] + agg[0]["oth"], 2)


# ── Oracle caller (async wrapper) ────────────────────────────────────────────

async def call_oracle():
    from report_logic_canonical.oracle import (
        canonical_net_receipts, canonical_other_income, canonical_total_revenue,
        canonical_bills, canonical_transfer_bills, canonical_payments,
        canonical_daily_kharch, canonical_salary, canonical_interest,
        canonical_bg_charges, canonical_roznamcha, canonical_p2_commission,
        canonical_govt_expense, canonical_overhead, canonical_gross_profit,
        canonical_net_profit, canonical_party_outstanding, canonical_snapshot,
    )

    v = V()
    d_from, d_to = FY_START, TODAY

    print(f"\n{'='*80}")
    print(f"  ORACLE.PY DEEP CALCULATION VERIFIER")
    print(f"  Company: {CID}  |  Range: {d_from} → {d_to}")
    print(f"{'='*80}")

    # ══════════════════════════════════════════════════════════════════════
    # PHASE 1: Individual Function Verification (14 functions)
    # ══════════════════════════════════════════════════════════════════════
    print(f"\n▶ PHASE 1: Individual Function Verification (company-level)")
    print("-"*60)

    # C1a: Net Receipts
    oracle_nr, nr_d = await canonical_net_receipts(CID, d_from, d_to)
    gt_nr = gt_net_receipts(CID, d_from, d_to)
    v.check_num("C1:net_receipts", gt_nr["net"], oracle_nr, "phase1_individual")
    v.check_num("C1:effective_revenue", gt_nr["eff_rev"], nr_d["effective_revenue"], "phase1_individual")
    v.check_num("C1:gross_amount", gt_nr["gross"], nr_d["gross"], "phase1_individual")
    v.check_num("C1:tds_deduction", gt_nr["tds"], nr_d["tds"], "phase1_individual")
    v.check_num("C1:gst_deduction", gt_nr["gst"], nr_d["gst_tds"], "phase1_individual")
    v.check_num("C1:retention", gt_nr["ret"], nr_d["retention"], "phase1_individual")
    v.check_num("C1:other_deduction", gt_nr["oth"], nr_d["other_deductions"], "phase1_individual")
    v.check_num("C1:govt_expense", gt_nr["ge"], nr_d["govt_expense"], "phase1_individual")

    # C1b: Other Income
    oracle_oi, _ = await canonical_other_income(CID, d_from, d_to)
    gt_oi, _ = gt_other_income(CID, d_from, d_to)
    v.check_num("C1b:other_income", gt_oi, oracle_oi, "phase1_individual")

    # C1c: Total Revenue
    oracle_tr, tr_d = await canonical_total_revenue(CID, d_from, d_to)
    exp_tr = round(gt_nr["eff_rev"] + gt_oi, 2)
    v.check_num("C1c:total_revenue", exp_tr, oracle_tr, "phase1_individual")
    # Verify formula: effective_revenue + other_income
    v.check_num("C1c:formula_check", round(nr_d["effective_revenue"] + oracle_oi, 2), oracle_tr, "phase1_formula")

    # C2: Bills (excl transfers)
    oracle_bills, bills_d = await canonical_bills(CID, d_from, d_to)
    gt_b, gt_bc = gt_bills(CID, d_from, d_to)
    v.check_num("C2:bills_total", gt_b, oracle_bills, "phase1_individual")
    v.check_num("C2:bills_count", gt_bc, bills_d["count"], "phase1_individual")

    # C2b: Transfer Bills
    oracle_xfer, _ = await canonical_transfer_bills(CID, d_from, d_to)
    gt_xf = gt_transfer_bills(CID, d_from, d_to)
    v.check_num("C2b:transfer_bills", gt_xf, oracle_xfer, "phase1_individual")

    # C3: Payments (all, excl salary/loan)
    oracle_pmts_all, _ = await canonical_payments(CID, d_from, d_to)
    gt_pa = gt_payments(CID, d_from, d_to)
    v.check_num("C3a:payments_all", gt_pa, oracle_pmts_all, "phase1_individual")

    # C3b: Non-supplier payments
    oracle_nsup, _ = await canonical_payments(CID, d_from, d_to, party_type_filter="non_supplier")
    gt_ns = gt_payments(CID, d_from, d_to, ptype="non_supplier")
    v.check_num("C3b:payments_nonsup", gt_ns, oracle_nsup, "phase1_individual")

    # C3c: Supplier payments
    oracle_sup, _ = await canonical_payments(CID, d_from, d_to, party_type_filter="supplier")
    gt_sp = gt_payments(CID, d_from, d_to, ptype="supplier")
    v.check_num("C3c:payments_supplier", gt_sp, oracle_sup, "phase1_individual")

    # C3 additivity: all = nsup + sup
    v.check_num("C3:additivity_all=nsup+sup", round(oracle_nsup + oracle_sup, 2), oracle_pmts_all, "phase1_formula")

    # C4: Daily Kharch
    oracle_dk, _ = await canonical_daily_kharch(CID, d_from, d_to)
    gt_dk = gt_daily_kharch(CID, d_from, d_to)
    v.check_num("C4:daily_kharch", gt_dk, oracle_dk, "phase1_individual")

    # C5: Salary
    oracle_sal, _ = await canonical_salary(CID, d_from, d_to)
    gt_sal = gt_salary(CID, d_from, d_to)
    v.check_num("C5:salary", gt_sal, oracle_sal, "phase1_individual")

    # C6: Interest
    oracle_int, int_d = await canonical_interest(CID, d_from, d_to)
    gt_int = gt_interest(CID, d_from, d_to)
    v.check_num("C6:interest", gt_int, oracle_int, "phase1_individual")

    # C7: BG Charges
    oracle_bg, _ = await canonical_bg_charges(CID, d_from, d_to)
    gt_bg = gt_bg_charges(CID, d_from, d_to)
    v.check_num("C7:bg_charges", gt_bg, oracle_bg, "phase1_individual")

    # C8: Roznamcha
    oracle_roz, _ = await canonical_roznamcha(CID, d_from, d_to)
    gt_roz = gt_roznamcha(CID, d_from, d_to)
    v.check_num("C8:roznamcha", gt_roz, oracle_roz, "phase1_individual")

    # C9: P2 Commission
    oracle_p2, _ = await canonical_p2_commission(CID, d_from, d_to)
    gt_p2 = gt_p2_commission(CID, d_from, d_to)
    v.check_num("C9:p2_commission", gt_p2, oracle_p2, "phase1_individual")

    # C10: Govt Expense
    oracle_ge, ge_d = await canonical_govt_expense(CID, d_from, d_to)
    gt_ge = gt_govt_expense(CID, d_from, d_to)
    v.check_num("C10:govt_expense", gt_ge, oracle_ge, "phase1_individual")

    # ══════════════════════════════════════════════════════════════════════
    # PHASE 2: Composite Formula Verification (7 formulas)
    # ══════════════════════════════════════════════════════════════════════
    print(f"\n▶ PHASE 2: Composite Formula Verification")
    print("-"*60)

    # F1: Overhead = dk + sal + roz + p2 + bg + ge
    oracle_oh, oh_d = await canonical_overhead(CID, d_from, d_to)
    exp_oh = round(oracle_dk + oracle_sal + oracle_roz + oracle_p2 + oracle_bg + oracle_ge, 2)
    v.check_num("F1:overhead=dk+sal+roz+p2+bg+ge", exp_oh, oracle_oh, "phase2_formula")
    # Verify breakdown matches
    bd = oh_d["breakdown"]
    v.check_num("F1:overhead_bd_dk", oracle_dk, bd["dk"], "phase2_formula")
    v.check_num("F1:overhead_bd_salary", oracle_sal, bd["salary"], "phase2_formula")
    v.check_num("F1:overhead_bd_roznamcha", oracle_roz, bd["roznamcha"], "phase2_formula")
    v.check_num("F1:overhead_bd_p2", oracle_p2, bd["p2_commission"], "phase2_formula")
    v.check_num("F1:overhead_bd_bg", oracle_bg, bd["bg_charges"], "phase2_formula")
    v.check_num("F1:overhead_bd_ge", oracle_ge, bd["govt_expense"], "phase2_formula")

    # F2: Gross Profit = eff_rev - bills - nsup - overhead
    oracle_gp, gp_d = await canonical_gross_profit(CID, d_from, d_to)
    eff_rev = nr_d["effective_revenue"]
    exp_gp = round(eff_rev - oracle_bills - oracle_nsup - oracle_oh, 2)
    v.check_num("F2:gross_profit=effrev-bills-nsup-oh", exp_gp, oracle_gp, "phase2_formula")
    v.check_num("F2:gp_d_eff_rev", eff_rev, gp_d["effective_revenue"], "phase2_formula")
    v.check_num("F2:gp_d_bills", oracle_bills, gp_d["bills"], "phase2_formula")
    v.check_num("F2:gp_d_nsup", oracle_nsup, gp_d["non_supplier_payments"], "phase2_formula")
    v.check_num("F2:gp_d_overhead", oracle_oh, gp_d["overhead"], "phase2_formula")

    # F3: Net Profit = (eff_rev + oi) - bills - nsup - overhead - interest
    oracle_np, np_d = await canonical_net_profit(CID, d_from, d_to)
    exp_np = round((eff_rev + oracle_oi) - oracle_bills - oracle_nsup - oracle_oh - oracle_int, 2)
    v.check_num("F3:net_profit=(effrev+oi)-bills-nsup-oh-int", exp_np, oracle_np, "phase2_formula")
    v.check_num("F3:np_d_total_revenue", round(eff_rev + oracle_oi, 2), np_d["total_revenue"], "phase2_formula")
    v.check_num("F3:np_d_interest", oracle_int, np_d["interest"], "phase2_formula")

    # F4: Gross - Net = other_income - interest
    exp_diff = round(oracle_oi - oracle_int, 2)
    actual_diff = round(oracle_np - oracle_gp, 2)
    v.check_num("F4:net-gross=oi-interest", exp_diff, actual_diff, "phase2_formula")

    # F5: Govt expense from C1 should equal C10
    v.check_num("F5:C1_ge==C10_ge", nr_d["govt_expense"], oracle_ge, "phase2_formula")

    # F6: net_receipts should equal gross - all_deductions
    exp_net_check = round(gt_nr["gross"] - gt_nr["tds"] - gt_nr["gst"] - gt_nr["ret"] - gt_nr["oth"], 2)
    v.check_num("F6:net=gross-tds-gst-ret-oth", exp_net_check, oracle_nr, "phase2_formula")

    # F7: payments all = supplier + non_supplier (already tested in phase1)

    # ══════════════════════════════════════════════════════════════════════
    # PHASE 3: Canonical Snapshot Consistency
    # ══════════════════════════════════════════════════════════════════════
    print(f"\n▶ PHASE 3: Canonical Snapshot Consistency")
    print("-"*60)

    snap = await canonical_snapshot(CID, d_from, d_to)
    vals = snap["values"]

    v.check_num("SNAP:net_receipts", oracle_nr, vals["net_receipts"], "phase3_snapshot")
    v.check_num("SNAP:effective_revenue", eff_rev, vals["effective_revenue"], "phase3_snapshot")
    v.check_num("SNAP:other_income", oracle_oi, vals["other_income"], "phase3_snapshot")
    v.check_num("SNAP:total_revenue", oracle_tr, vals["total_revenue"], "phase3_snapshot")
    v.check_num("SNAP:bills_external", oracle_bills, vals["bills_external"], "phase3_snapshot")
    v.check_num("SNAP:bills_transfers", oracle_xfer, vals["bills_transfers"], "phase3_snapshot")
    v.check_num("SNAP:payments_total", oracle_pmts_all, vals["payments_total"], "phase3_snapshot")
    v.check_num("SNAP:payments_supplier", oracle_sup, vals["payments_supplier"], "phase3_snapshot")
    v.check_num("SNAP:payments_nonsup", oracle_nsup, vals["payments_nonsup"], "phase3_snapshot")
    v.check_num("SNAP:daily_kharch", oracle_dk, vals["daily_kharch"], "phase3_snapshot")
    v.check_num("SNAP:salary", oracle_sal, vals["salary"], "phase3_snapshot")
    v.check_num("SNAP:interest", oracle_int, vals["interest"], "phase3_snapshot")
    v.check_num("SNAP:bg_charges", oracle_bg, vals["bg_charges"], "phase3_snapshot")
    v.check_num("SNAP:roznamcha", oracle_roz, vals["roznamcha"], "phase3_snapshot")
    v.check_num("SNAP:p2_commission", oracle_p2, vals["p2_commission"], "phase3_snapshot")
    v.check_num("SNAP:govt_expense", oracle_ge, vals["govt_expense"], "phase3_snapshot")
    v.check_num("SNAP:overhead", oracle_oh, vals["overhead"], "phase3_snapshot")
    v.check_num("SNAP:gross_profit", oracle_gp, vals["gross_profit"], "phase3_snapshot")
    v.check_num("SNAP:net_profit", oracle_np, vals["net_profit"], "phase3_snapshot")

    # ══════════════════════════════════════════════════════════════════════
    # PHASE 4: Business Rule Assertions
    # ══════════════════════════════════════════════════════════════════════
    print(f"\n▶ PHASE 4: Business Rule Assertions")
    print("-"*60)

    # Rule 1: Transfer bills excluded from P&L
    bills_with_xfer, _ = await canonical_bills(CID, d_from, d_to, include_transfers=True)
    bills_without_xfer = oracle_bills
    expected_with = round(bills_without_xfer + oracle_xfer, 2)
    v.check_num("R1:bills_incl_xfer=excl+xfer", expected_with, bills_with_xfer, "phase4_rules")

    # Rule 2: Effective revenue = Gross - Retention (not Net)
    v.check_num("R2:eff_rev=gross-ret", round(gt_nr["gross"] - gt_nr["ret"], 2), eff_rev, "phase4_rules")

    # Rule 3: Govt expense = TDS + GST + Other (NOT retention)
    v.check_num("R3:ge=tds+gst+oth", round(gt_nr["tds"] + gt_nr["gst"] + gt_nr["oth"], 2), oracle_ge, "phase4_rules")

    # Rule 5: Salary/Loan payments excluded from payments aggregation
    # Check: salary payments in DB
    sal_pmts_count = db_sync.payments.count_documents({
        "company_id": CID, "source_module": "salary",
        "payment_date": {"$gte": d_from, "$lte": d_to}
    })
    loan_pmts_count = db_sync.payments.count_documents({
        "company_id": CID, "source_module": "loan",
        "payment_date": {"$gte": d_from, "$lte": d_to}
    })
    all_pmts_no_excl = list(db_sync.payments.aggregate([
        {"$match": {"company_id": CID, "payment_date": {"$gte": d_from, "$lte": d_to}}},
        {"$group": {"_id": None, "t": {"$sum": "$amount"}}}
    ]))
    total_all_pmts = round(all_pmts_no_excl[0]["t"], 2) if all_pmts_no_excl else 0
    excl_pmts = list(db_sync.payments.aggregate([
        {"$match": {"company_id": CID, "payment_date": {"$gte": d_from, "$lte": d_to},
                    "source_module": {"$in": ["salary", "loan"]}}},
        {"$group": {"_id": None, "t": {"$sum": "$amount"}}}
    ]))
    excl_total = round(excl_pmts[0]["t"], 2) if excl_pmts else 0
    expected_oracle_pmts = round(total_all_pmts - excl_total, 2)
    v.check_num("R5:payments_excl_salary_loan", expected_oracle_pmts, oracle_pmts_all, "phase4_rules")
    v.info("R5:excluded_counts", f"salary_module={sal_pmts_count}, loan_module={loan_pmts_count}", "phase4_rules")

    # Rule 6: Daily kharch excludes salary expenses
    sal_exp_count = db_sync.expenses.count_documents({
        "company_id": CID, "expense_type": "salary",
        "expense_date": {"$gte": d_from, "$lte": d_to}
    })
    all_exp_total = list(db_sync.expenses.aggregate([
        {"$match": {"company_id": CID, "expense_date": {"$gte": d_from, "$lte": d_to}}},
        {"$group": {"_id": None, "t": {"$sum": "$amount"}}}
    ]))
    total_all_exp = round(all_exp_total[0]["t"], 2) if all_exp_total else 0
    sal_exp_total = list(db_sync.expenses.aggregate([
        {"$match": {"company_id": CID, "expense_type": "salary", "expense_date": {"$gte": d_from, "$lte": d_to}}},
        {"$group": {"_id": None, "t": {"$sum": "$amount"}}}
    ]))
    sal_exp_amt = round(sal_exp_total[0]["t"], 2) if sal_exp_total else 0
    v.check_num("R6:dk=all_exp-salary_exp", round(total_all_exp - sal_exp_amt, 2), oracle_dk, "phase4_rules")

    # ══════════════════════════════════════════════════════════════════════
    # PHASE 5: Per-Site Verification (pick 1 active site)
    # ══════════════════════════════════════════════════════════════════════
    print(f"\n▶ PHASE 5: Per-Site Verification")
    print("-"*60)

    active_sites = [s["id"] for s in db_sync.sites.find({"company_id": CID, "status": "active"}, {"_id": 0, "id": 1})]
    if active_sites:
        test_site = active_sites[0]
        sids = [test_site]
        print(f"  Testing site: {test_site}")

        # Verify per-site oracle calls match ground truth
        s_nr, s_nr_d = await canonical_net_receipts(CID, d_from, d_to, sids)
        s_gt_nr = gt_net_receipts(CID, d_from, d_to, sids)
        v.check_num("SITE:net_receipts", s_gt_nr["net"], s_nr, "phase5_site")

        s_bills, _ = await canonical_bills(CID, d_from, d_to, sids)
        s_gt_b, _ = gt_bills(CID, d_from, d_to, sids)
        v.check_num("SITE:bills", s_gt_b, s_bills, "phase5_site")

        s_dk, _ = await canonical_daily_kharch(CID, d_from, d_to, sids)
        s_gt_dk = gt_daily_kharch(CID, d_from, d_to, sids)
        v.check_num("SITE:daily_kharch", s_gt_dk, s_dk, "phase5_site")

        s_nsup, _ = await canonical_payments(CID, d_from, d_to, sids, "non_supplier")
        s_gt_ns = gt_payments(CID, d_from, d_to, sids, "non_supplier")
        v.check_num("SITE:payments_nsup", s_gt_ns, s_nsup, "phase5_site")

        s_bg, _ = await canonical_bg_charges(CID, d_from, d_to, sids)
        s_gt_bg = gt_bg_charges(CID, d_from, d_to, sids)
        v.check_num("SITE:bg_charges", s_gt_bg, s_bg, "phase5_site")

        s_ge, _ = await canonical_govt_expense(CID, d_from, d_to, sids)
        s_gt_ge = gt_govt_expense(CID, d_from, d_to, sids)
        v.check_num("SITE:govt_expense", s_gt_ge, s_ge, "phase5_site")

        # Salary is company-level (no site filter)
        v.info("SITE:salary", "Salary is company-level, no site filter applied", "phase5_site")

    # ══════════════════════════════════════════════════════════════════════
    # PHASE 6: Cross-Check Oracle vs Dashboard API
    # ══════════════════════════════════════════════════════════════════════
    print(f"\n▶ PHASE 6: Oracle vs Dashboard API Cross-Check")
    print("-"*60)

    # Get active site IDs (Part-B only uses active sites)
    token = httpx.post(f"{API_URL}/api/auth/login", json={
        "phone": "9000000001", "password": "admin123", "company_code": "GC0001"
    }, timeout=30).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    r = httpx.get(f"{API_URL}/api/dashboard/company-report/summary_v1", headers=headers, timeout=60)
    if r.status_code == 200:
        ct = r.json().get("company_totals", {})

        # Part-B uses active sites only, so call oracle with active site filter
        partb_nr, partb_nr_d = await canonical_net_receipts(CID, d_from, d_to, active_sites)
        partb_oi, _ = await canonical_other_income(CID, d_from, d_to, active_sites)
        partb_bills, _ = await canonical_bills(CID, d_from, d_to, active_sites)
        partb_nsup, _ = await canonical_payments(CID, d_from, d_to, active_sites, "non_supplier")
        partb_dk, _ = await canonical_daily_kharch(CID, d_from, d_to, active_sites)
        partb_bg, _ = await canonical_bg_charges(CID, d_from, d_to, active_sites)
        partb_ge, _ = await canonical_govt_expense(CID, d_from, d_to, active_sites)
        partb_roz, _ = await canonical_roznamcha(CID, d_from, d_to, active_sites)
        partb_p2, _ = await canonical_p2_commission(CID, d_from, d_to, active_sites)

        v.check_num("API_VS_ORACLE:total_bill_value", partb_bills, ct.get("total_bill_value"), "phase6_api_cross")
        v.check_num("API_VS_ORACLE:non_supplier_cost", partb_nsup, ct.get("non_supplier_cost"), "phase6_api_cross")
        v.check_num("API_VS_ORACLE:gross_received", partb_nr_d["gross"], ct.get("gross_received"), "phase6_api_cross")
        v.check_num("API_VS_ORACLE:cheque_received", partb_nr, ct.get("cheque_received"), "phase6_api_cross")
        v.check_num("API_VS_ORACLE:income_from_source", partb_oi, ct.get("income_from_source"), "phase6_api_cross")

        # Other_cost comparison: Part-B uses salary ALLOCATED by site, oracle uses company total
        # At site level they may differ due to allocation logic
        # But for DK, BG, Roznamcha, P2, Govt Expense — should match
        v.info("API_VS_ORACLE:other_cost_note",
               "Part-B salary uses site_allocation from salary_staff. Oracle salary is company-level. "
               "At active-site level these MAY differ. DK, BG, Roz, P2, GE should match.", "phase6_api_cross")

    # ══════════════════════════════════════════════════════════════════════
    # PHASE 7: Edge Cases & Boundary Tests
    # ══════════════════════════════════════════════════════════════════════
    print(f"\n▶ PHASE 7: Edge Cases")
    print("-"*60)

    # E1: Empty date range (future dates only)
    future_from = "2099-01-01"
    future_to = "2099-12-31"
    e_bills, _ = await canonical_bills(CID, future_from, future_to)
    v.check_num("EDGE:empty_range_bills", 0.0, e_bills, "phase7_edge")
    e_pmts, _ = await canonical_payments(CID, future_from, future_to)
    v.check_num("EDGE:empty_range_payments", 0.0, e_pmts, "phase7_edge")
    e_oh, _ = await canonical_overhead(CID, future_from, future_to)
    v.check_num("EDGE:empty_range_overhead", 0.0, e_oh, "phase7_edge")
    e_gp, _ = await canonical_gross_profit(CID, future_from, future_to)
    v.check_num("EDGE:empty_range_gross_profit", 0.0, e_gp, "phase7_edge")

    # E2: Non-existent site
    fake_site = ["00000000-0000-0000-0000-000000000000"]
    f_bills, _ = await canonical_bills(CID, d_from, d_to, fake_site)
    v.check_num("EDGE:fake_site_bills", 0.0, f_bills, "phase7_edge")
    f_nr, _ = await canonical_net_receipts(CID, d_from, d_to, fake_site)
    v.check_num("EDGE:fake_site_receipts", 0.0, f_nr, "phase7_edge")

    # E3: Party Outstanding
    po_total, po_d = await canonical_party_outstanding(CID, d_from, d_to)
    v.info("EDGE:party_outstanding", f"total={po_total}, parties_with_due={po_d['parties_with_due']}", "phase7_edge")
    if po_total >= 0:
        v.ok("EDGE:outstanding_non_negative", ">=0", po_total, "phase7_edge")
    else:
        v.warn("EDGE:outstanding_negative", ">=0", po_total, "phase7_edge", "Negative outstanding means overpaid")

    # E4: Accounting identity: Revenue - Expenditure = Profit
    total_expenditure = round(oracle_bills + oracle_nsup + oracle_oh + oracle_int, 2)
    v.check_num("EDGE:accounting_identity", round(oracle_tr - total_expenditure, 2), oracle_np, "phase7_edge")

    v.report()
    return v


# ── Run ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    asyncio.run(call_oracle())
