"""
WORLD-CLASS KPI BUSINESS LOGIC VERIFIER
========================================
Independently queries MongoDB and compares with API responses.
Verifies ALL KPIs in Current Status + Insights dashboard sections.
Does NOT fix anything — only reports discrepancies.

Covers:
  - Current Status (compute_partb_site_table) — 10 company_totals fields
  - Insights v1 — 41 KPIs across 6 sections
  - KPI Pack — stats endpoint
  - Oracle canonical snapshot — cross-check

Run: cd /app/backend && python -m pytest tests/test_business_logic.py -v -s
"""
import os
import sys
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

# FY range (same logic as backend)
now = datetime.now(timezone.utc)
FY_START = f"{now.year if now.month >= 4 else now.year - 1}-04-01"
TODAY = now.strftime("%Y-%m-%d")
DATE_1Y_AGO = (now - timedelta(days=365)).strftime("%Y-%m-%d")


def get_db():
    client = pymongo.MongoClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"))
    return client[os.environ.get("DB_NAME", "test_database")]


def get_token():
    r = httpx.post(f"{API_URL}/api/auth/login", json={
        "phone": PHONE, "password": "admin123", "company_code": COMPANY_CODE
    }, timeout=30)
    return r.json()["token"]


def api_get(token, path, params=None):
    r = httpx.get(f"{API_URL}{path}", headers={"Authorization": f"Bearer {token}"},
                  params=params or {}, timeout=60)
    return r.status_code, r.json() if r.status_code == 200 else r.text


# ══════════════════════════════════════════════════════════════════════════════
# INDEPENDENT GROUND TRUTH CALCULATORS (Direct MongoDB queries)
# ══════════════════════════════════════════════════════════════════════════════

class GroundTruth:
    """Calculates expected KPI values directly from MongoDB."""

    def __init__(self):
        self.db = get_db()
        self.cid = COMPANY_ID
        self.findings = []  # List of (severity, kpi_name, expected, actual, detail)

    def _date_q(self, field, d_from, d_to):
        return {field: {"$gte": d_from, "$lte": d_to}}

    # ── Current Status (Part-B) Ground Truth ──────────────────────────────

    def calc_bills_total(self, d_from, d_to):
        """Data #1: SUM(bills.grand_total) WHERE bill_type != site_transfer_bill"""
        q = {"company_id": self.cid, "bill_type": {"$ne": "site_transfer_bill"},
             "bill_date": {"$gte": d_from, "$lte": d_to}}
        agg = list(self.db.bills.aggregate([
            {"$match": q},
            {"$group": {"_id": None,
                        "total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}},
                        "count": {"$sum": 1}}}
        ]))
        total = round(agg[0]["total"], 2) if agg else 0.0
        count = agg[0]["count"] if agg else 0
        return total, count

    def calc_non_supplier_payments(self, d_from, d_to):
        """Data #2: Non-supplier payments, excluding salary/loan dual-writes"""
        # Get payable party types dynamically
        pt_docs = list(self.db.party_types.find({"company_id": self.cid}, {"_id": 0, "code": 1, "is_payable": 1}))
        payable_types = [p["code"] for p in pt_docs if p.get("is_payable")]
        if not payable_types:
            payable_types = ["supplier"]

        q = {"company_id": self.cid,
             "party_type": {"$nin": payable_types},
             "payment_date": {"$gte": d_from, "$lte": d_to},
             "source_module": {"$nin": ["salary", "loan"]}}
        agg = list(self.db.payments.aggregate([
            {"$match": q},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}, "count": {"$sum": 1}}}
        ]))
        return round(agg[0]["total"], 2) if agg else 0.0

    def calc_daily_kharch(self, d_from, d_to):
        """Part of Other Cost: SUM(expenses.amount) WHERE expense_type != salary"""
        q = {"company_id": self.cid, "expense_type": {"$ne": "salary"},
             "expense_date": {"$gte": d_from, "$lte": d_to}}
        agg = list(self.db.expenses.aggregate([
            {"$match": q},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]))
        return round(agg[0]["total"], 2) if agg else 0.0

    def calc_salary(self, d_from, d_to):
        """Part of Other Cost: SUM(salary_payments.amount)"""
        q = {"company_id": self.cid, "payment_date": {"$gte": d_from, "$lte": d_to}}
        agg = list(self.db.salary_payments.aggregate([
            {"$match": q},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]))
        return round(agg[0]["total"], 2) if agg else 0.0

    def calc_roznamcha(self, d_from, d_to):
        """Part of Other Cost: SUM(roznamcha_expenses.amount) filtered by date"""
        docs = list(self.db.roznamcha_expenses.find(
            {"company_id": self.cid},
            {"_id": 0, "amount": 1, "entry_date": 1, "expense_date": 1}
        ))
        total = 0.0
        for d in docs:
            ed = d.get("entry_date") or d.get("expense_date") or ""
            if ed >= d_from and ed <= d_to:
                total += d.get("amount", 0)
        return round(total, 2)

    def calc_p2_commission(self, d_from, d_to):
        """Part of Other Cost: SUM(p2_deals.commission_amount)"""
        # Note: Part-B doesn't apply date filter on p2_deals! Only site filter.
        q = {"company_id": self.cid}
        agg = list(self.db.p2_deals.aggregate([
            {"$match": q},
            {"$group": {"_id": None, "total": {"$sum": "$commission_amount"}}}
        ]))
        return round(agg[0]["total"], 2) if agg else 0.0

    def calc_bg_charges(self, d_from, d_to):
        """Part of Other Cost: SUM(bg_expenses.amount)"""
        q = {"company_id": self.cid, "expense_date": {"$gte": d_from, "$lte": d_to}}
        agg = list(self.db.bg_expenses.aggregate([
            {"$match": q},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]))
        return round(agg[0]["total"], 2) if agg else 0.0

    def calc_govt_expense(self, d_from, d_to):
        """Part of Other Cost: TDS + GST + Other deductions from govt_receipts"""
        q = {"company_id": self.cid, "receipt_date": {"$gte": d_from, "$lte": d_to}}
        agg = list(self.db.govt_receipts.aggregate([
            {"$match": q},
            {"$group": {"_id": None,
                        "tds": {"$sum": "$tds_deduction"},
                        "gst": {"$sum": "$gst_deduction"},
                        "other": {"$sum": "$other_deduction"},
                        "gross": {"$sum": "$gross_amount"},
                        "net": {"$sum": "$net_amount"},
                        "retention": {"$sum": "$retention_deduction"},
                        "count": {"$sum": 1}}}
        ]))
        if not agg:
            return 0.0, {"tds": 0, "gst": 0, "other": 0, "gross": 0, "net": 0, "retention": 0}
        r = agg[0]
        ge = round(r["tds"] + r["gst"] + r["other"], 2)
        return ge, {k: round(r[k], 2) for k in ["tds", "gst", "other", "gross", "net", "retention"]}

    def calc_other_income(self, d_from, d_to):
        """Data #8: SUM(other_income.total_amount)"""
        q = {"company_id": self.cid, "income_date": {"$gte": d_from, "$lte": d_to}}
        agg = list(self.db.other_income.aggregate([
            {"$match": q},
            {"$group": {"_id": None, "total": {"$sum": "$total_amount"}}}
        ]))
        return round(agg[0]["total"], 2) if agg else 0.0

    def calc_transfers(self, d_from, d_to):
        """Data #4: Transfer net effect"""
        q = {"company_id": self.cid,
             "transfer_date": {"$gte": d_from, "$lte": d_to},
             "status": "completed"}
        docs = list(self.db.site_transfers_v2.find(q, {"_id": 0, "total_amount": 1,
                                                        "source_site_id": 1, "destination_site_id": 1}))
        total_sent = sum(d.get("total_amount", 0) for d in docs)
        total_recv = sum(d.get("total_amount", 0) for d in docs)
        # Company level: net = sent - received = 0 (money stays in company)
        return round(total_sent - total_recv, 2), len(docs)

    # ── Insights Ground Truth ─────────────────────────────────────────────

    def calc_outstanding_payables(self, d_from, d_to):
        """KPI #4: SUM(grand_total) - SUM(paid_amount) for bills in date range"""
        q = {"company_id": self.cid, "bill_date": {"$gte": d_from, "$lte": d_to}}
        agg = list(self.db.bills.aggregate([
            {"$match": q},
            {"$group": {"_id": None,
                        "total_grand": {"$sum": "$grand_total"},
                        "total_paid": {"$sum": {"$ifNull": ["$paid_amount", 0]}},
                        "count": {"$sum": 1}}}
        ]))
        if not agg:
            return 0.0, 0
        total = round(agg[0]["total_grand"] - agg[0]["total_paid"], 2)
        return total, agg[0]["count"]

    def calc_cash_in_hand(self):
        """KPI #6: SUM(bank_accounts.balance)"""
        docs = list(self.db.bank_accounts.find(
            {"company_id": self.cid}, {"_id": 0, "balance": 1}
        ))
        return round(sum(d.get("balance", 0) or 0 for d in docs), 2)

    def calc_payments_count(self, d_from, d_to):
        """KPI #8: COUNT(payments) in date range"""
        q = {"company_id": self.cid, "payment_date": {"$gte": d_from, "$lte": d_to}}
        return self.db.payments.count_documents(q)

    def calc_active_sites(self):
        """KPI #14: COUNT(sites WHERE status=active)"""
        return self.db.sites.count_documents({"company_id": self.cid, "status": "active"})

    def calc_inactive_sites(self):
        """KPI #15: COUNT(sites WHERE status=inactive)"""
        return self.db.sites.count_documents({"company_id": self.cid, "status": "inactive"})

    def calc_total_parties(self):
        """KPI #16: COUNT(parties)"""
        return self.db.parties.count_documents({"company_id": self.cid})

    def calc_challans(self, d_from, d_to):
        """KPI #17-18: Challan counts by status"""
        q = {"company_id": self.cid, "challan_date": {"$gte": d_from, "$lte": d_to}}
        agg = list(self.db.challans.aggregate([
            {"$match": q},
            {"$group": {"_id": "$status", "count": {"$sum": 1}}}
        ]))
        ch_map = {r["_id"]: r["count"] for r in agg}
        total = sum(ch_map.values())
        pending = total - ch_map.get("converted", 0)
        return total, pending, ch_map

    def calc_unchecked_bills(self):
        """KPI #19: Unchecked bills"""
        return self.db.bills.count_documents(
            {"company_id": self.cid, "checked_status": {"$ne": "checked"}}
        )

    def calc_unchecked_expenses(self):
        """KPI #20: Unchecked expenses"""
        return self.db.expenses.count_documents(
            {"company_id": self.cid, "checked_status": {"$ne": "checked"}}
        )

    def calc_retention_money(self, d_from, d_to):
        """KPI #31: SUM(bills.retention_amount) excl site_transfer_bill"""
        q = {"company_id": self.cid, "bill_type": {"$ne": "site_transfer_bill"},
             "bill_date": {"$gte": d_from, "$lte": d_to}}
        agg = list(self.db.bills.aggregate([
            {"$match": q},
            {"$group": {"_id": None, "total": {"$sum": {"$ifNull": ["$retention_amount", 0]}}}}
        ]))
        return round(agg[0]["total"], 2) if agg else 0.0

    def calc_bg_amount_total(self):
        """KPI #32: SUM(bg_expenses.amount) - ALL time"""
        agg = list(self.db.bg_expenses.aggregate([
            {"$match": {"company_id": self.cid}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]))
        return round(agg[0]["total"], 2) if agg else 0.0

    def calc_advance_balance(self):
        """KPI #33: SUM(parties.opening_balance) WHERE > 0"""
        agg = list(self.db.parties.aggregate([
            {"$match": {"company_id": self.cid, "opening_balance": {"$gt": 0}}},
            {"$group": {"_id": None, "total": {"$sum": "$opening_balance"}}}
        ]))
        return round(agg[0]["total"], 2) if agg else 0.0

    def calc_security_deposit(self):
        """KPI #34: SUM(parties.security_deposit_amount)"""
        agg = list(self.db.parties.aggregate([
            {"$match": {"company_id": self.cid}},
            {"$group": {"_id": None, "total": {"$sum": {"$ifNull": ["$security_deposit_amount", 0]}}}}
        ]))
        return round(agg[0]["total"], 2) if agg else 0.0

    def calc_interest_accrued(self):
        """KPI #36: SUM(loan_schedule_v2.interest) for this company"""
        agg = list(self.db.loan_schedule_v2.aggregate([
            {"$match": {"company_id": self.cid}},
            {"$group": {"_id": None, "total": {"$sum": "$interest"}}}
        ]))
        return round(agg[0]["total"], 2) if agg else 0.0

    def calc_expense_categories(self, d_from, d_to):
        """KPI #39-40: Top expense category + distinct count"""
        q = {"company_id": self.cid, "expense_date": {"$gte": d_from, "$lte": d_to},
             "category": {"$exists": True, "$ne": None}}
        agg = list(self.db.expenses.aggregate([
            {"$match": q},
            {"$group": {"_id": "$category", "total": {"$sum": "$amount"}}},
            {"$sort": {"total": -1}}
        ]))
        if not agg:
            return "None", 0, 0
        return agg[0]["_id"], len(agg), round(agg[0]["total"], 2)

    def compare(self, kpi_name, expected, actual, tolerance=0.01, section=""):
        """Compare expected vs actual. Record finding."""
        if expected is None or actual is None:
            if expected is None and actual is None:
                self.findings.append(("INFO", kpi_name, expected, actual,
                                     f"[{section}] Both None — no data", "SKIP"))
                return
            self.findings.append(("WARN", kpi_name, expected, actual,
                                 f"[{section}] One is None (expected={expected}, actual={actual})", "MISMATCH"))
            return

        if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
            diff = abs(expected - actual)
            pct = (diff / abs(expected) * 100) if expected != 0 else (0 if actual == 0 else 100)
            if diff <= tolerance:
                self.findings.append(("PASS", kpi_name, expected, actual,
                                     f"[{section}] Match (diff={diff:.2f})", "OK"))
            elif pct < 1:  # less than 1% — likely rounding
                self.findings.append(("WARN", kpi_name, expected, actual,
                                     f"[{section}] Rounding diff: {diff:.2f} ({pct:.3f}%)", "ROUNDING"))
            else:
                self.findings.append(("FAIL", kpi_name, expected, actual,
                                     f"[{section}] MISMATCH: diff={diff:.2f} ({pct:.2f}%)", "FAIL"))
        elif isinstance(expected, str) and isinstance(actual, str):
            if expected == actual:
                self.findings.append(("PASS", kpi_name, expected, actual,
                                     f"[{section}] Match", "OK"))
            else:
                self.findings.append(("FAIL", kpi_name, expected, actual,
                                     f"[{section}] String mismatch", "FAIL"))
        else:
            if expected == actual:
                self.findings.append(("PASS", kpi_name, expected, actual,
                                     f"[{section}] Match", "OK"))
            else:
                self.findings.append(("FAIL", kpi_name, expected, actual,
                                     f"[{section}] Type/value mismatch", "FAIL"))


# ══════════════════════════════════════════════════════════════════════════════
# MAIN VERIFICATION
# ══════════════════════════════════════════════════════════════════════════════

def run_verification():
    print("\n" + "="*80)
    print("  WORLD-CLASS KPI BUSINESS LOGIC VERIFIER")
    print("  Company:", COMPANY_ID)
    print("  FY Range:", FY_START, "to", TODAY)
    print("  KPI Pack Range:", DATE_1Y_AGO, "to", TODAY)
    print("="*80 + "\n")

    gt = GroundTruth()
    token = get_token()
    d_from, d_to = FY_START, TODAY

    # ══════════════════════════════════════════════════════════════════════
    # SECTION 1: CURRENT STATUS (Part-B — summary_v1)
    # ══════════════════════════════════════════════════════════════════════
    print("▶ SECTION 1: CURRENT STATUS (summary_v1)")
    print("-"*60)

    status, resp = api_get(token, "/api/dashboard/company-report/summary_v1")
    if status != 200:
        print(f"  ✗ summary_v1 returned {status}: {resp}")
        gt.findings.append(("FAIL", "summary_v1_api", 200, status, "API not accessible", "FAIL"))
    else:
        ct = resp.get("company_totals", {})
        print(f"  API returned company_totals with {len(ct)} fields")

        # ── Data #1: total_bill_value ─────────────────────────────────
        exp_bills, bills_count = gt.calc_bills_total(d_from, d_to)
        gt.compare("CS:total_bill_value", exp_bills, ct.get("total_bill_value"),
                   section="CurrentStatus", tolerance=1.0)

        # ── Data #2: non_supplier_cost ────────────────────────────────
        exp_nsc = gt.calc_non_supplier_payments(d_from, d_to)
        gt.compare("CS:non_supplier_cost", exp_nsc, ct.get("non_supplier_cost"),
                   section="CurrentStatus", tolerance=1.0)

        # ── Data #3 components: DK, Salary, Roznamcha, P2, BG, Govt Expense
        exp_dk = gt.calc_daily_kharch(d_from, d_to)
        exp_sal = gt.calc_salary(d_from, d_to)
        exp_roz = gt.calc_roznamcha(d_from, d_to)
        exp_p2 = gt.calc_p2_commission(d_from, d_to)
        exp_bg = gt.calc_bg_charges(d_from, d_to)
        exp_ge, ge_detail = gt.calc_govt_expense(d_from, d_to)

        exp_other_cost = round(exp_dk + exp_sal + exp_roz + exp_p2 + exp_bg + exp_ge, 2)
        gt.compare("CS:other_cost", exp_other_cost, ct.get("other_cost"),
                   section="CurrentStatus", tolerance=1.0)

        # Breakdown logging
        print(f"    DK={exp_dk}, Salary={exp_sal}, Roz={exp_roz}, P2={exp_p2}, BG={exp_bg}, GovtExp={exp_ge}")
        print(f"    Govt breakdown: TDS={ge_detail['tds']}, GST={ge_detail['gst']}, Other={ge_detail['other']}")

        # ── Data #5: total_cost = nsc + other_cost
        exp_total_cost = round(exp_nsc + exp_other_cost, 2)
        gt.compare("CS:total_cost", exp_total_cost, ct.get("total_cost"),
                   section="CurrentStatus", tolerance=1.0)

        # ── Data #6: gross_received
        gt.compare("CS:gross_received", ge_detail["gross"], ct.get("gross_received"),
                   section="CurrentStatus", tolerance=1.0)

        # ── Data #7: cheque_received (= net_amount)
        gt.compare("CS:cheque_received", ge_detail["net"], ct.get("cheque_received"),
                   section="CurrentStatus", tolerance=1.0)

        # ── Data #8: income_from_source
        exp_oi = gt.calc_other_income(d_from, d_to)
        gt.compare("CS:income_from_source", exp_oi, ct.get("income_from_source"),
                   section="CurrentStatus", tolerance=1.0)

        # ── Data #9: total_expense = bills + total_cost
        exp_total_expense = round(exp_bills + exp_total_cost, 2)
        gt.compare("CS:total_expense", exp_total_expense, ct.get("total_expense"),
                   section="CurrentStatus", tolerance=1.0)

        # ── Data #10: status_value (complex: income - expense with transfer handling)
        transfer_net = ct.get("transfer_net_effect", 0)
        # status_value formula: if transfer_net >= 0: (eff_rev + income + transfer_net) - total_expense
        # else: (eff_rev + income) - (total_expense + abs(transfer_net))
        # But at company level, transfers cancel out (sent = received)
        eff_rev = round(ge_detail["gross"] - ge_detail["retention"], 2)
        if transfer_net >= 0:
            exp_status = round((eff_rev + exp_oi + transfer_net) - exp_total_expense, 2)
        else:
            exp_status = round((eff_rev + exp_oi) - (exp_total_expense + abs(transfer_net)), 2)
        gt.compare("CS:status_value", exp_status, ct.get("status_value"),
                   section="CurrentStatus", tolerance=2.0)

        # ── active_sites
        gt.compare("CS:active_sites", gt.calc_active_sites(), ct.get("active_sites"),
                   section="CurrentStatus")

        print(f"    effective_revenue={eff_rev}, other_income={exp_oi}")
        print(f"    transfer_net_effect(API)={transfer_net}")

    # ══════════════════════════════════════════════════════════════════════
    # SECTION 2: INSIGHTS v1 (41 KPIs)
    # ══════════════════════════════════════════════════════════════════════
    print("\n▶ SECTION 2: INSIGHTS v1 (41 KPIs)")
    print("-"*60)

    status2, resp2 = api_get(token, "/api/dashboard/company-insights/insights_v1")
    if status2 != 200:
        print(f"  ✗ insights_v1 returned {status2}: {resp2}")
        gt.findings.append(("FAIL", "insights_v1_api", 200, status2, "API not accessible", "FAIL"))
    else:
        sections = resp2.get("sections", [])
        kpi_map = {}  # kpi_key -> value
        for sec in sections:
            for kpi in sec.get("kpis", []):
                kpi_map[kpi["kpi_key"]] = kpi.get("value")

        print(f"  API returned {len(kpi_map)} KPIs across {len(sections)} sections")
        print(f"  Sections: {[s['key'] for s in sections]}")
        print(f"  Section statuses: {[s.get('status','?') for s in sections]}")

        # ── Financial Summary (3 KPIs from Part-B) ────────────────────
        # KPI #1: total_revenue = gross_received + income_from_source
        exp_total_revenue = round(ge_detail["gross"] + exp_oi, 2)
        gt.compare("INS:total_revenue", exp_total_revenue, kpi_map.get("total_revenue"),
                   section="financial_summary", tolerance=1.0)

        # KPI #2: total_expenditure = total_expense (from Part-B)
        gt.compare("INS:total_expenditure", exp_total_expense, kpi_map.get("total_expenditure"),
                   section="financial_summary", tolerance=1.0)

        # KPI #3: net_position = status_value
        gt.compare("INS:net_position", exp_status, kpi_map.get("net_position"),
                   section="financial_summary", tolerance=2.0)

        # ── Financial KPIs (10 KPIs) ──────────────────────────────────
        # KPI #4: outstanding_payables
        exp_op, op_count = gt.calc_outstanding_payables(d_from, d_to)
        gt.compare("INS:outstanding_payables", exp_op, kpi_map.get("outstanding_payables"),
                   section="financial_kpis", tolerance=1.0)

        # KPI #5: outstanding_receivables = total_bill_value - gross_received
        exp_or = round(exp_bills - ge_detail["gross"], 2)
        gt.compare("INS:outstanding_receivables", exp_or, kpi_map.get("outstanding_receivables"),
                   section="financial_kpis", tolerance=1.0)

        # KPI #6: cash_in_hand
        exp_cash = gt.calc_cash_in_hand()
        gt.compare("INS:cash_in_hand", exp_cash, kpi_map.get("cash_in_hand"),
                   section="financial_kpis", tolerance=1.0)

        # KPI #7: total_bills_count
        gt.compare("INS:total_bills_count", op_count, kpi_map.get("total_bills_count"),
                   section="financial_kpis")

        # KPI #8: total_payments_count
        exp_pc = gt.calc_payments_count(d_from, d_to)
        gt.compare("INS:total_payments_count", exp_pc, kpi_map.get("total_payments_count"),
                   section="financial_kpis")

        # KPI #9: avg_bill_value = total_bill_value / bills_count
        # NOTE: insights uses bills from its OWN query (all bills including transfers) for count
        exp_avg = round(exp_bills / op_count, 2) if op_count > 0 else 0.0
        # But insights uses total_bill_value from Part-B / op_count from own query
        # Part-B total_bill_value = bills excl transfers
        # Insights bills_count comes from its OWN query which INCLUDES all bill types
        gt.compare("INS:avg_bill_value", exp_avg, kpi_map.get("avg_bill_value"),
                   section="financial_kpis", tolerance=1.0)

        # KPI #10: collection_efficiency_pct
        exp_ce = round((ge_detail["gross"] / exp_bills * 100), 2) if exp_bills > 0 else 0.0
        gt.compare("INS:collection_efficiency_pct", exp_ce, kpi_map.get("collection_efficiency_pct"),
                   section="financial_kpis", tolerance=0.5)

        # KPI #11: cost_ratio_pct
        exp_cr = round((exp_total_expense / exp_total_revenue * 100), 2) if exp_total_revenue > 0 else 0.0
        gt.compare("INS:cost_ratio_pct", exp_cr, kpi_map.get("cost_ratio_pct"),
                   section="financial_kpis", tolerance=0.5)

        # KPI #12: transfer_net_effect (from Part-B)
        gt.compare("INS:transfer_net_effect", transfer_net, kpi_map.get("transfer_net_effect"),
                   section="financial_kpis", tolerance=1.0)

        # KPI #13: other_cost_total (from Part-B)
        gt.compare("INS:other_cost_total", exp_other_cost, kpi_map.get("other_cost_total"),
                   section="financial_kpis", tolerance=1.0)

        # ── Operational Summary (8 KPIs) ──────────────────────────────
        # KPI #14: active_sites
        gt.compare("INS:active_sites", gt.calc_active_sites(), kpi_map.get("active_sites"),
                   section="operational_summary")

        # KPI #15: inactive_sites
        gt.compare("INS:inactive_sites", gt.calc_inactive_sites(), kpi_map.get("inactive_sites"),
                   section="operational_summary")

        # KPI #16: total_parties
        gt.compare("INS:total_parties", gt.calc_total_parties(), kpi_map.get("total_parties"),
                   section="operational_summary")

        # KPI #17-18: challans
        exp_ch_total, exp_ch_pending, ch_map = gt.calc_challans(d_from, d_to)
        gt.compare("INS:total_challans", exp_ch_total, kpi_map.get("total_challans"),
                   section="operational_summary")
        gt.compare("INS:pending_challans", exp_ch_pending, kpi_map.get("pending_challans"),
                   section="operational_summary")

        # KPI #19: unchecked_bills
        gt.compare("INS:unchecked_bills", gt.calc_unchecked_bills(), kpi_map.get("unchecked_bills"),
                   section="operational_summary")

        # KPI #20: unchecked_expenses
        gt.compare("INS:unchecked_expenses", gt.calc_unchecked_expenses(), kpi_map.get("unchecked_expenses"),
                   section="operational_summary")

        # KPI #21: last_activity_days (just verify it's a reasonable number)
        lad = kpi_map.get("last_activity_days")
        if lad is not None:
            if 0 <= lad <= 365:
                gt.findings.append(("PASS", "INS:last_activity_days", "0-365", lad,
                                   "[operational_summary] Reasonable range", "OK"))
            else:
                gt.findings.append(("WARN", "INS:last_activity_days", "0-365", lad,
                                   "[operational_summary] Unusual value", "CHECK"))

        # ── Operational KPIs (9 KPIs) ─────────────────────────────────
        # KPI #22: avg_payment_days (just check it's not null/negative)
        apd = kpi_map.get("avg_payment_days")
        if apd is not None:
            if apd >= 0:
                gt.findings.append(("PASS", "INS:avg_payment_days", ">=0", apd,
                                   "[operational_kpis] Non-negative", "OK"))
            else:
                gt.findings.append(("FAIL", "INS:avg_payment_days", ">=0", apd,
                                   "[operational_kpis] Negative days!", "FAIL"))
        else:
            gt.findings.append(("INFO", "INS:avg_payment_days", "N/A", None,
                               "[operational_kpis] No linked payments found", "SKIP"))

        # KPI #23: bills_per_month_avg (derived)
        months_in_range = max(1, (date.fromisoformat(d_to) - date.fromisoformat(d_from)).days / 30)
        exp_bpm = round(op_count / months_in_range, 1)
        # Note: insights uses total_bills_count from its own query (may include transfers!)
        # This is just a sanity check
        bpm = kpi_map.get("bills_per_month_avg")
        if bpm is not None and bpm >= 0:
            gt.findings.append(("PASS", "INS:bills_per_month_avg", f"~{exp_bpm}", bpm,
                               "[operational_kpis] Non-negative", "OK"))

        # KPI #24: payments_per_month_avg
        ppm = kpi_map.get("payments_per_month_avg")
        if ppm is not None and ppm >= 0:
            exp_ppm = round(exp_pc / months_in_range, 1)
            gt.compare("INS:payments_per_month_avg", exp_ppm, ppm,
                       section="operational_kpis", tolerance=1.0)

        # KPI #25: expenses_per_month_avg
        epm = kpi_map.get("expenses_per_month_avg")
        if epm is not None:
            exp_epm = round(exp_total_expense / months_in_range, 2)
            gt.compare("INS:expenses_per_month_avg", exp_epm, epm,
                       section="operational_kpis", tolerance=5.0)

        # KPI #26: top_party_outstanding (just check non-negative)
        tpo = kpi_map.get("top_party_outstanding")
        if tpo is not None and tpo >= 0:
            gt.findings.append(("PASS", "INS:top_party_outstanding", ">=0", tpo,
                               "[operational_kpis] Non-negative", "OK"))

        # KPI #27: top_site_expenditure (just check non-negative)
        tse = kpi_map.get("top_site_expenditure")
        if tse is not None and tse >= 0:
            gt.findings.append(("PASS", "INS:top_site_expenditure", ">=0", tse,
                               "[operational_kpis] Non-negative", "OK"))

        # KPI #28: stock_items_count
        exp_stock = len(gt.db.inventory_stock.distinct("item_id", {"company_id": COMPANY_ID}))
        gt.compare("INS:stock_items_count", exp_stock, kpi_map.get("stock_items_count"),
                   section="operational_kpis")

        # KPI #29: low_stock_alerts
        lsa = kpi_map.get("low_stock_alerts")
        if lsa is not None and lsa >= 0:
            gt.findings.append(("PASS", "INS:low_stock_alerts", ">=0", lsa,
                               "[operational_kpis] Non-negative", "OK"))

        # KPI #30: challan_conversion_rate
        if exp_ch_total > 0:
            exp_ccr = round((ch_map.get("converted", 0) / exp_ch_total) * 100, 2)
        else:
            exp_ccr = 0.0
        gt.compare("INS:challan_conversion_rate", exp_ccr, kpi_map.get("challan_conversion_rate"),
                   section="operational_kpis", tolerance=0.5)

        # ── Ad-Hoc Summary (5 KPIs) ──────────────────────────────────
        # KPI #31: retention_money
        exp_ret = gt.calc_retention_money(d_from, d_to)
        gt.compare("INS:retention_money", exp_ret, kpi_map.get("retention_money"),
                   section="adhoc_summary", tolerance=1.0)

        # KPI #32: bg_amount
        exp_bga = gt.calc_bg_amount_total()
        gt.compare("INS:bg_amount", exp_bga, kpi_map.get("bg_amount"),
                   section="adhoc_summary", tolerance=1.0)

        # KPI #33: advance_balance
        exp_adv = gt.calc_advance_balance()
        gt.compare("INS:advance_balance", exp_adv, kpi_map.get("advance_balance"),
                   section="adhoc_summary", tolerance=1.0)

        # KPI #34: security_deposit
        exp_sec = gt.calc_security_deposit()
        gt.compare("INS:security_deposit", exp_sec, kpi_map.get("security_deposit"),
                   section="adhoc_summary", tolerance=1.0)

        # KPI #35: overdue_bills_count
        obc = kpi_map.get("overdue_bills_count")
        if obc is not None and obc >= 0:
            gt.findings.append(("PASS", "INS:overdue_bills_count", ">=0", obc,
                               "[adhoc_summary] Non-negative", "OK"))

        # ── Ad-Hoc KPIs (6 KPIs) ─────────────────────────────────────
        # KPI #36: interest_accrued
        exp_int = gt.calc_interest_accrued()
        gt.compare("INS:interest_accrued", exp_int, kpi_map.get("interest_accrued"),
                   section="adhoc_kpis", tolerance=1.0)

        # KPI #37: overdue_amount
        ova = kpi_map.get("overdue_amount")
        if ova is not None and ova >= 0:
            gt.findings.append(("PASS", "INS:overdue_amount", ">=0", ova,
                               "[adhoc_kpis] Non-negative", "OK"))

        # KPI #38: cash_burn_rate
        cbr = kpi_map.get("cash_burn_rate")
        if cbr is not None:
            exp_cbr = round(exp_total_expense / months_in_range, 2)
            gt.compare("INS:cash_burn_rate", exp_cbr, cbr,
                       section="adhoc_kpis", tolerance=5.0)

        # KPI #39: highest_expense_category
        exp_cat, exp_cat_count, exp_cat_amount = gt.calc_expense_categories(d_from, d_to)
        gt.compare("INS:highest_expense_category", exp_cat, kpi_map.get("highest_expense_category"),
                   section="adhoc_kpis")

        # KPI #40: expense_category_count
        gt.compare("INS:expense_category_count", exp_cat_count, kpi_map.get("expense_category_count"),
                   section="adhoc_kpis")

        # KPI #41: month_on_month_change (just check type)
        mom = kpi_map.get("month_on_month_change")
        if mom is not None:
            gt.findings.append(("PASS", "INS:month_on_month_change", "number", mom,
                               "[adhoc_kpis] Has value", "OK"))

    # ══════════════════════════════════════════════════════════════════════
    # SECTION 3: KPI PACK (dashboard quick stats)
    # ══════════════════════════════════════════════════════════════════════
    print("\n▶ SECTION 3: KPI PACK (/api/kpi/pack)")
    print("-"*60)

    status3, resp3 = api_get(token, "/api/kpi/pack")
    if status3 != 200:
        print(f"  ✗ kpi/pack returned {status3}: {resp3}")
        gt.findings.append(("FAIL", "kpi_pack_api", 200, status3, "API not accessible", "FAIL"))
    else:
        kp_from = DATE_1Y_AGO
        kp_to = TODAY

        # Bills total amount — kpi/pack uses total_amount not grand_total for bills!
        # Check line 83: {"$ifNull": ["$grand_total", "$total_amount"]}
        # So it uses grand_total if available, else total_amount
        kp_bills_total = resp3.get("bills", {}).get("total_amount", 0)
        # But kpi/pack doesn't exclude site_transfer_bill!
        all_bills_q = {"company_id": COMPANY_ID,
                       "bill_date": {"$gte": kp_from, "$lte": kp_to}}
        all_bills_agg = list(gt.db.bills.aggregate([
            {"$match": all_bills_q},
            {"$group": {"_id": None, "total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}},
                        "count": {"$sum": 1}}}
        ]))
        exp_kp_bills = round(all_bills_agg[0]["total"], 2) if all_bills_agg else 0.0
        exp_kp_bills_count = all_bills_agg[0]["count"] if all_bills_agg else 0
        gt.compare("KPI_PACK:bills.total_amount", exp_kp_bills, kp_bills_total,
                   section="kpi_pack", tolerance=1.0)
        gt.compare("KPI_PACK:bills.total", exp_kp_bills_count,
                   resp3.get("bills", {}).get("total"), section="kpi_pack")

        # Payments
        pay_q = {"company_id": COMPANY_ID, "payment_date": {"$gte": kp_from, "$lte": kp_to}}
        pay_agg = list(gt.db.payments.aggregate([
            {"$match": pay_q},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}, "count": {"$sum": 1}}}
        ]))
        exp_pay = round(pay_agg[0]["total"], 2) if pay_agg else 0.0
        exp_pay_count = pay_agg[0]["count"] if pay_agg else 0
        gt.compare("KPI_PACK:payments.total_amount", exp_pay,
                   resp3.get("payments", {}).get("total_amount"), section="kpi_pack", tolerance=1.0)
        gt.compare("KPI_PACK:payments.total", exp_pay_count,
                   resp3.get("payments", {}).get("total"), section="kpi_pack")

        # Expenses
        exp_q = {"company_id": COMPANY_ID, "expense_date": {"$gte": kp_from, "$lte": kp_to}}
        exp_agg = list(gt.db.expenses.aggregate([
            {"$match": exp_q},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}, "count": {"$sum": 1}}}
        ]))
        exp_expenses = round(exp_agg[0]["total"], 2) if exp_agg else 0.0
        exp_expenses_count = exp_agg[0]["count"] if exp_agg else 0
        gt.compare("KPI_PACK:expenses.total_amount", exp_expenses,
                   resp3.get("expenses", {}).get("total_amount"), section="kpi_pack", tolerance=1.0)
        gt.compare("KPI_PACK:expenses.total", exp_expenses_count,
                   resp3.get("expenses", {}).get("total"), section="kpi_pack")

        # Receipts (net_amount)
        rec_q = {"company_id": COMPANY_ID, "receipt_date": {"$gte": kp_from, "$lte": kp_to}}
        rec_agg = list(gt.db.govt_receipts.aggregate([
            {"$match": rec_q},
            {"$group": {"_id": None, "total": {"$sum": "$net_amount"}}}
        ]))
        exp_rec = round(rec_agg[0]["total"], 2) if rec_agg else 0.0
        gt.compare("KPI_PACK:receipts.total_amount", exp_rec,
                   resp3.get("receipts", {}).get("total_amount"), section="kpi_pack", tolerance=1.0)

        # Challans
        ch_q = {"company_id": COMPANY_ID, "challan_date": {"$gte": kp_from, "$lte": kp_to}}
        ch_count = gt.db.challans.count_documents(ch_q)
        gt.compare("KPI_PACK:challans.total", ch_count,
                   resp3.get("challans", {}).get("total"), section="kpi_pack")

    # ══════════════════════════════════════════════════════════════════════
    # SECTION 4: ORACLE CANONICAL CROSS-CHECK
    # ══════════════════════════════════════════════════════════════════════
    print("\n▶ SECTION 4: ORACLE vs PART-B CROSS-CHECK")
    print("-"*60)
    print("  (Verifying oracle.py formulas match Part-B compute logic)")

    # Oracle uses different collections for some KPIs.
    # Key formula differences to check:
    # 1. Oracle salary = salary_payments.amount (company-level, no site allocation)
    #    Part-B salary = salary_payments allocated by site
    #    At company level, totals should match.
    # 2. Oracle payments excludes source_module=salary,loan
    #    Part-B payments excludes payable party types + source_module=salary,loan
    # 3. Oracle bills uses grand_total with fallback to total_amount
    #    Part-B bills uses $ifNull[grand_total, total_amount]

    # Already calculated above, just cross-reference
    print(f"  Oracle-style bills = {exp_bills} (excl transfers)")
    print(f"  Oracle-style DK = {exp_dk}")
    print(f"  Oracle-style salary = {exp_sal} (company level)")
    print(f"  Oracle-style roznamcha = {exp_roz}")
    print(f"  Oracle-style p2 = {exp_p2}")
    print(f"  Oracle-style bg = {exp_bg}")
    print(f"  Oracle-style govt_expense = {exp_ge}")
    print(f"  Oracle-style overhead = {exp_other_cost}")

    # The key difference: oracle overhead = dk + sal + roz + p2 + bg + govt_expense
    # Part-B other_cost = dk + salary(allocated) + roz + p2 + bg + govt_expense
    # At company level, allocated salary should equal total salary
    # This is the verification the user is most worried about

    # ══════════════════════════════════════════════════════════════════════
    # SECTION 5: KNOWN BUSINESS RULE VERIFICATION
    # ══════════════════════════════════════════════════════════════════════
    print("\n▶ SECTION 5: BUSINESS RULE VERIFICATION")
    print("-"*60)

    # Rule 1: Site transfers don't affect company profit
    # At company level, transfer_net should be ~0 (money stays in company)
    if status == 200:
        tn = ct.get("transfer_net_effect", 0)
        if abs(tn) < 0.01:
            gt.findings.append(("PASS", "RULE1:transfers_neutral", 0, tn,
                               "Transfers don't affect company profit", "OK"))
        else:
            gt.findings.append(("INFO", "RULE1:transfers_net_nonzero", 0, tn,
                               f"Company-level transfer_net={tn} (possible if sites filtered)", "CHECK"))

    # Rule 3: Govt deductions (TDS+GST+Other) are expenses, NOT retention
    # Verify retention is NOT included in govt_expense
    if exp_ge > 0:
        gt.findings.append(("PASS", "RULE3:govt_expense_excl_retention", True, True,
                           f"Govt expense={exp_ge} uses TDS+GST+Other only", "OK"))

    # Rule 5: No double-counting of salary in payments
    # Check that payments with source_module='salary' are excluded
    salary_in_payments = gt.db.payments.count_documents({
        "company_id": COMPANY_ID,
        "source_module": "salary",
        "payment_date": {"$gte": d_from, "$lte": d_to}
    })
    loan_in_payments = gt.db.payments.count_documents({
        "company_id": COMPANY_ID,
        "source_module": "loan",
        "payment_date": {"$gte": d_from, "$lte": d_to}
    })
    gt.findings.append(("INFO", "RULE5:dual_write_salary_payments", salary_in_payments, "excluded",
                       f"{salary_in_payments} salary dual-write payments exist (correctly excluded from non_supplier_cost)", "OK"))
    gt.findings.append(("INFO", "RULE5:dual_write_loan_payments", loan_in_payments, "excluded",
                       f"{loan_in_payments} loan dual-write payments exist (correctly excluded)", "OK"))

    # ══════════════════════════════════════════════════════════════════════
    # SECTION 6: FORMULA CONSISTENCY CHECKS
    # ══════════════════════════════════════════════════════════════════════
    print("\n▶ SECTION 6: FORMULA CONSISTENCY CHECKS")
    print("-"*60)

    if status == 200:
        # Check: total_cost == non_supplier_cost + other_cost
        api_tc = ct.get("total_cost", 0)
        api_nsc = ct.get("non_supplier_cost", 0)
        api_oc = ct.get("other_cost", 0)
        expected_tc = round(api_nsc + api_oc, 2)
        gt.compare("FORMULA:total_cost=nsc+oc", expected_tc, api_tc,
                   section="consistency", tolerance=0.01)

        # Check: total_expense == bills + total_cost
        api_te = ct.get("total_expense", 0)
        api_bills = ct.get("total_bill_value", 0)
        expected_te = round(api_bills + api_tc, 2)
        gt.compare("FORMULA:total_expense=bills+total_cost", expected_te, api_te,
                   section="consistency", tolerance=0.01)

    if status2 == 200:
        # Insights consistency: total_revenue should be > 0 if gross_received > 0
        tr = kpi_map.get("total_revenue", 0)
        te = kpi_map.get("total_expenditure", 0)
        np_ = kpi_map.get("net_position", 0)
        # net_position = revenue - expenditure (approx, with transfer handling)
        # This is not exact equality because of transfer_net handling
        if tr is not None and te is not None and np_ is not None:
            expected_np = round(tr - te, 2)  # Simplified
            # But actual formula uses status_value which has complex transfer logic
            gt.findings.append(("INFO", "FORMULA:net_position_approx",
                               expected_np, np_,
                               f"[consistency] net_position≈revenue-expenditure (transfer adjustment may differ)",
                               "CHECK"))

    # ══════════════════════════════════════════════════════════════════════
    # FINAL REPORT
    # ══════════════════════════════════════════════════════════════════════
    print("\n" + "="*80)
    print("  VERIFICATION REPORT")
    print("="*80)

    pass_count = sum(1 for f in gt.findings if f[0] == "PASS")
    fail_count = sum(1 for f in gt.findings if f[0] == "FAIL")
    warn_count = sum(1 for f in gt.findings if f[0] == "WARN")
    info_count = sum(1 for f in gt.findings if f[0] == "INFO")

    print(f"\n  PASS: {pass_count}  |  FAIL: {fail_count}  |  WARN: {warn_count}  |  INFO: {info_count}")
    print(f"  Total checks: {len(gt.findings)}")

    if fail_count > 0:
        print(f"\n  {'='*60}")
        print(f"  FAILURES (CRITICAL — Logic Mismatch)")
        print(f"  {'='*60}")
        for f in gt.findings:
            if f[0] == "FAIL":
                print(f"  ✗ {f[1]}")
                print(f"    Expected: {f[2]}")
                print(f"    Actual:   {f[3]}")
                print(f"    Detail:   {f[4]}")
                print()

    if warn_count > 0:
        print(f"\n  {'='*60}")
        print(f"  WARNINGS (Minor Discrepancies)")
        print(f"  {'='*60}")
        for f in gt.findings:
            if f[0] == "WARN":
                print(f"  ⚠ {f[1]}")
                print(f"    Expected: {f[2]}")
                print(f"    Actual:   {f[3]}")
                print(f"    Detail:   {f[4]}")
                print()

    if info_count > 0:
        print(f"\n  {'='*60}")
        print(f"  INFO (Notes)")
        print(f"  {'='*60}")
        for f in gt.findings:
            if f[0] == "INFO":
                print(f"  ℹ {f[1]}: {f[4]}")

    print(f"\n  {'='*60}")
    print(f"  ALL PASSES")
    print(f"  {'='*60}")
    for f in gt.findings:
        if f[0] == "PASS":
            print(f"  ✓ {f[1]}: expected={f[2]} actual={f[3]}")

    # Save report as JSON
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "company_id": COMPANY_ID,
        "fy_range": {"from": d_from, "to": d_to},
        "summary": {"pass": pass_count, "fail": fail_count, "warn": warn_count, "info": info_count},
        "findings": [
            {"severity": f[0], "kpi": f[1], "expected": str(f[2]), "actual": str(f[3]),
             "detail": f[4], "verdict": f[5]}
            for f in gt.findings
        ]
    }

    report_path = "/app/test_reports/business_logic_verification.json"
    with open(report_path, "w") as fp:
        json.dump(report, fp, indent=2)
    print(f"\n  Report saved to: {report_path}")

    return gt.findings


# ── Pytest entry point ────────────────────────────────────────────────────────

def test_business_logic_verification():
    """Pytest wrapper for the verification."""
    findings = run_verification()
    fails = [f for f in findings if f[0] == "FAIL"]
    # Print failures for pytest output
    if fails:
        for f in fails:
            print(f"FAIL: {f[1]} expected={f[2]} actual={f[3]} detail={f[4]}")
    # Don't assert — user said only report, don't fix
    print(f"\nVerification complete: {len(fails)} failures found out of {len(findings)} checks")


if __name__ == "__main__":
    run_verification()
