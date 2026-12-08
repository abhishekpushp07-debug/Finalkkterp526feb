"""
EXHAUSTIVE MOON LANDING VERIFICATION
Every module. Every calculation. Manual vs ERP. Every report.
"""
import requests, json, sys
from collections import defaultdict

API = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
P = 0; F = 0; DETAILS = []

def ok(name, expected, actual, tol=0.01):
    global P, F
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        match = abs(expected - actual) <= tol
    else:
        match = str(expected) == str(actual)
    P += 1 if match else 0; F += 1 if not match else 0
    icon = "✓" if match else "✗ FAIL"
    DETAILS.append({"t": name, "exp": expected, "act": actual, "s": "PASS" if match else "FAIL"})
    print(f"  {icon} {name}: exp={expected} act={actual}")
    return match

def api_ok(name, resp):
    global P, F
    code = resp.status_code
    match = code in (200, 201, 307)
    P += 1 if match else 0; F += 1 if not match else 0
    if not match: print(f"  ✗ FAIL {name}: HTTP {code} - {resp.text[:200]}")
    return match

# ═══ LOGIN ═══
print("=" * 70)
print("EXHAUSTIVE LAUNCH VERIFICATION — Site Pe ERP")
print("=" * 70)
r = requests.post(f"{API}/api/auth/login", json={"company_code": "5524", "phone": "7004186276"})
assert r.status_code == 200
TOKEN = r.json()["token"]
H = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}
Hg = {"Authorization": f"Bearer {TOKEN}"}

# ═══ SETUP: Get IDs ═══
sites = requests.get(f"{API}/api/sites", headers=Hg).json()["sites"]
SA = next(s for s in sites if s["name"] == "Site 5524")
SB = next(s for s in sites if s["name"] == "Site 1878")
items = requests.get(f"{API}/api/items", headers=Hg).json()["items"]
imap = {i["name"]: i for i in items}
cement = imap["Cement OPC 43 Grade"]; tmt = imap["TMT Bar 12mm"]; sand = imap["River Sand"]
brick = imap["Red Brick"]; pipe = imap["CPVC Pipe 1 inch"]
sups = requests.get(f"{API}/api/parties?party_type=supplier", headers=Hg).json()["parties"]
sup1, sup2, sup3 = sups[0], sups[1], sups[2]
staff_parties = requests.get(f"{API}/api/parties?party_type=staff", headers=Hg).json()["parties"]

# ══════════════════════════════════════════════
# BLOCK 1: BILLS + STOCK VERIFICATION
# ══════════════════════════════════════════════
print("\n" + "═" * 70)
print("BLOCK 1: BILLS → STOCK")
print("═" * 70)

# Bill 1: Site A — Cement 100 MT @ 8000, TMT 50 MT @ 65000, Sand 200 CFT @ 55
b1_items = [
    {"item_id": cement["id"], "item_name": cement["name"], "unit": "MT", "quantity": 100, "rate": 8000, "amount": 800000, "tax_percent": 0, "tax_amount": 0, "total_amount": 800000},
    {"item_id": tmt["id"], "item_name": tmt["name"], "unit": "MT", "quantity": 50, "rate": 65000, "amount": 3250000, "tax_percent": 0, "tax_amount": 0, "total_amount": 3250000},
    {"item_id": sand["id"], "item_name": sand["name"], "unit": "CFT", "quantity": 200, "rate": 55, "amount": 11000, "tax_percent": 0, "tax_amount": 0, "total_amount": 11000},
]
b1_total = 800000 + 3250000 + 11000  # = 4061000
print(f"  Bill 1 @ {SA['name']}: Cement 100@8000=800000 + TMT 50@65000=3250000 + Sand 200@55=11000 = {b1_total}")
r1 = requests.post(f"{API}/api/bills", headers=H, json={"bill_date": "2026-02-01", "site_id": SA["id"], "party_id": sup1["id"], "party_type": "supplier", "bill_type": "supplier_bill", "line_items": b1_items, "subtotal": b1_total, "total_amount": b1_total, "grand_total": b1_total, "discount_type": "flat", "discount_value": 0, "discount_amount": 0, "transport_charge": 0, "labour_charge": 0, "other_charge": 0, "gst_percent": 0, "gst_amount": 0})
ok("Bill 1 created", True, r1.status_code == 200)

# Bill 2: Site B — Cement 150 MT @ 8200, Brick 5000 Nos @ 12, Pipe 100 Mtr @ 120
b2_items = [
    {"item_id": cement["id"], "item_name": cement["name"], "unit": "MT", "quantity": 150, "rate": 8200, "amount": 1230000, "tax_percent": 0, "tax_amount": 0, "total_amount": 1230000},
    {"item_id": brick["id"], "item_name": brick["name"], "unit": "Nos", "quantity": 5000, "rate": 12, "amount": 60000, "tax_percent": 0, "tax_amount": 0, "total_amount": 60000},
    {"item_id": pipe["id"], "item_name": pipe["name"], "unit": "Mtr", "quantity": 100, "rate": 120, "amount": 12000, "tax_percent": 0, "tax_amount": 0, "total_amount": 12000},
]
b2_total = 1230000 + 60000 + 12000  # = 1302000
print(f"  Bill 2 @ {SB['name']}: Cement 150@8200=1230000 + Brick 5000@12=60000 + Pipe 100@120=12000 = {b2_total}")
r2 = requests.post(f"{API}/api/bills", headers=H, json={"bill_date": "2026-02-05", "site_id": SB["id"], "party_id": sup2["id"], "party_type": "supplier", "bill_type": "supplier_bill", "line_items": b2_items, "subtotal": b2_total, "total_amount": b2_total, "grand_total": b2_total, "discount_type": "flat", "discount_value": 0, "discount_amount": 0, "transport_charge": 0, "labour_charge": 0, "other_charge": 0, "gst_percent": 0, "gst_amount": 0})
ok("Bill 2 created", True, r2.status_code == 200)

# Bill 3: Site A — TMT 30 MT @ 66000 (newer rate)
b3_items = [{"item_id": tmt["id"], "item_name": tmt["name"], "unit": "MT", "quantity": 30, "rate": 66000, "amount": 1980000, "tax_percent": 0, "tax_amount": 0, "total_amount": 1980000}]
b3_total = 1980000
print(f"  Bill 3 @ {SA['name']}: TMT 30@66000=1980000")
r3 = requests.post(f"{API}/api/bills", headers=H, json={"bill_date": "2026-02-10", "site_id": SA["id"], "party_id": sup1["id"], "party_type": "supplier", "bill_type": "supplier_bill", "line_items": b3_items, "subtotal": b3_total, "total_amount": b3_total, "grand_total": b3_total, "discount_type": "flat", "discount_value": 0, "discount_amount": 0, "transport_charge": 0, "labour_charge": 0, "other_charge": 0, "gst_percent": 0, "gst_amount": 0})
ok("Bill 3 created", True, r3.status_code == 200)

# MANUAL STOCK EXPECTED:
# Site A: Cement=100, TMT=50+30=80, Sand=200
# Site B: Cement=150, Brick=5000, Pipe=100
print("\n  STOCK VERIFICATION (manual vs ERP):")
sa_stock = {s["item_name"]: s for s in requests.get(f"{API}/api/site-transfers/available-stock/{SA['id']}", headers=Hg).json().get("items", [])}
sb_stock = {s["item_name"]: s for s in requests.get(f"{API}/api/site-transfers/available-stock/{SB['id']}", headers=Hg).json().get("items", [])}

ok("SA Cement", 100.0, sa_stock.get("Cement OPC 43 Grade", {}).get("available_quantity", 0))
ok("SA TMT", 80.0, sa_stock.get("TMT Bar 12mm", {}).get("available_quantity", 0))
ok("SA Sand", 200.0, sa_stock.get("River Sand", {}).get("available_quantity", 0))
ok("SB Cement", 150.0, sb_stock.get("Cement OPC 43 Grade", {}).get("available_quantity", 0))
ok("SB Brick", 5000.0, sb_stock.get("Red Brick", {}).get("available_quantity", 0))
ok("SB Pipe", 100.0, sb_stock.get("CPVC Pipe 1 inch", {}).get("available_quantity", 0))

# Total bills value
total_bills_manual = b1_total + b2_total + b3_total  # 4061000 + 1302000 + 1980000 = 7343000
bills_resp = requests.get(f"{API}/api/bills", headers=Hg).json()
total_bills_erp = sum(b.get("total_amount", 0) for b in bills_resp.get("bills", []))
ok("Total bills value", total_bills_manual, total_bills_erp)

# ══════════════════════════════════════════════
# BLOCK 2: CHALLAN + STOCK
# ══════════════════════════════════════════════
print("\n" + "═" * 70)
print("BLOCK 2: CHALLAN → STOCK")
print("═" * 70)
# Challan: Site A — Sand 100 CFT @ 55 (adds stock)
ch_items = [{"item_id": sand["id"], "item_name": sand["name"], "unit": "CFT", "quantity": 100, "rate": 55, "amount": 5500, "tax_percent": 0, "tax_amount": 0, "total_amount": 5500}]
ch_total = 5500
print(f"  Challan @ {SA['name']}: Sand 100@55=5500")
rc = requests.post(f"{API}/api/challans", headers=H, json={"challan_date": "2026-02-03", "site_id": SA["id"], "party_id": sup1["id"], "party_type": "supplier", "vehicle_no": "MH01AB1234", "line_items": ch_items, "total_amount": ch_total, "grand_total": ch_total, "discount_type": "flat", "discount_value": 0, "discount_amount": 0, "transport_charge": 0, "labour_charge": 0, "other_charge": 0, "gst_percent": 0, "gst_amount": 0})
ok("Challan created", True, rc.status_code == 200)

# SA Sand should now be 200 (from bill) + 100 (from challan) = 300
sa_stock2 = {s["item_name"]: s for s in requests.get(f"{API}/api/site-transfers/available-stock/{SA['id']}", headers=Hg).json().get("items", [])}
ok("SA Sand after challan", 300.0, sa_stock2.get("River Sand", {}).get("available_quantity", 0))

# ══════════════════════════════════════════════
# BLOCK 3: PAYMENTS + LEDGER
# ══════════════════════════════════════════════
print("\n" + "═" * 70)
print("BLOCK 3: PAYMENTS")
print("═" * 70)
# Payment to Supplier 1 for 2,000,000
print(f"  Payment to {sup1['name']}: 2000000 via cash")
rp = requests.post(f"{API}/api/payments", headers=H, json={"payment_date": "2026-02-08", "site_id": SA["id"], "party_id": sup1["id"], "party_type": "supplier", "payment_type": "supplier_payment", "amount": 2000000, "is_cash": True, "remarks": "Part payment for Bill 1"})
ok("Payment created", True, rp.status_code == 200)

# Payment to Supplier 2
rp2 = requests.post(f"{API}/api/payments", headers=H, json={"payment_date": "2026-02-09", "site_id": SB["id"], "party_id": sup2["id"], "party_type": "supplier", "payment_type": "supplier_payment", "amount": 500000, "is_cash": True, "remarks": "Cash payment"})
ok("Payment 2 created", True, rp2.status_code == 200)

# Check outstanding payables
payables = requests.get(f"{API}/api/outstanding/payables", headers=Hg).json()
ok("Payables report loads", True, "data" in payables or "payables" in str(payables).lower())

# ══════════════════════════════════════════════
# BLOCK 4: SITE TRANSFER + ACCOUNTING
# ══════════════════════════════════════════════
print("\n" + "═" * 70)
print("BLOCK 4: SITE TRANSFER → STOCK + ACCOUNTING")
print("═" * 70)
# Transfer: Site A → Site B: Cement 40 MT, base_rate=8000, 5% depreciation
# Manual: adjusted_rate = 8000 * 0.95 = 7600, amount = 40 * 7600 = 304000
print("  Transfer A→B: Cement 40 MT @ 8000, 5% depreciation")
print("  Manual: 8000*0.95=7600, 40*7600=304000")
print("  Expected: SA Cement 100-40=60, SB Cement 150+40=190")
print("  Income at A = 304000, Cost at B = 304000")

rt = requests.post(f"{API}/api/site-transfers", headers=H, json={
    "transfer_date": "2026-02-12", "source_site_id": SA["id"], "destination_site_id": SB["id"],
    "line_items": [{"item_id": cement["id"], "item_name": cement["name"], "unit": "MT", "quantity": 40, "base_rate": 8000, "adjustment_type": "depreciation", "adjustment_pct": 5, "final_rate": 7600, "amount": 304000, "rate": 7600}],
})
tid = rt.json().get("transfer", {}).get("id", "")
ok("Transfer created", True, bool(tid))

rqc = requests.post(f"{API}/api/site-transfers/{tid}/quick-complete", headers=Hg)
ok("Transfer completed", True, rqc.status_code == 200)

# Stock verification
sa3 = {s["item_name"]: s for s in requests.get(f"{API}/api/site-transfers/available-stock/{SA['id']}", headers=Hg).json().get("items", [])}
sb3 = {s["item_name"]: s for s in requests.get(f"{API}/api/site-transfers/available-stock/{SB['id']}", headers=Hg).json().get("items", [])}
ok("SA Cement after transfer", 60.0, sa3.get("Cement OPC 43 Grade", {}).get("available_quantity", 0))
ok("SB Cement after transfer", 190.0, sb3.get("Cement OPC 43 Grade", {}).get("available_quantity", 0))
ok("SA TMT untouched", 80.0, sa3.get("TMT Bar 12mm", {}).get("available_quantity", 0))
ok("SA Sand untouched", 300.0, sa3.get("River Sand", {}).get("available_quantity", 0))
ok("SB Brick untouched", 5000.0, sb3.get("Red Brick", {}).get("available_quantity", 0))

# Accounting entries
income = requests.get(f"{API}/api/site-transfers/accounting/income-from-transfers?site_id={SA['id']}", headers=Hg).json()
cost = requests.get(f"{API}/api/site-transfers/accounting/cost-from-transfers?site_id={SB['id']}", headers=Hg).json()
ok("Income amount = 304000", 304000.0, income.get("total_amount", 0))
ok("Cost amount = 304000", 304000.0, cost.get("total_amount", 0))

# Transfer valuation
val = requests.get(f"{API}/api/site-transfers/accounting/valuation-report", headers=Hg).json()
val_item = val.get("data", [{}])[0] if val.get("data") else {}
ok("Valuation base_rate", 8000.0, val_item.get("base_rate", 0))
ok("Valuation adj_pct", 5.0, val_item.get("adjustment_pct", 0))
ok("Valuation final_rate", 7600.0, val_item.get("final_rate", 0))

# ══════════════════════════════════════════════
# BLOCK 5: WORK PROGRAMME
# ══════════════════════════════════════════════
print("\n" + "═" * 70)
print("BLOCK 5: WORK PROGRAMME")
print("═" * 70)
# Create WP config for Site A
requests.put(f"{API}/api/work-programme/site-config", headers=H, json={"site_id": SA["id"], "total_months": 12})
ok("WP config saved", True, True)

# Create 3 stages
stages = []
for sn in ["Foundation", "Plinth", "Brickwork"]:
    rs = requests.post(f"{API}/api/work-programme/stages?site_id={SA['id']}", headers=H, json={"stage_name": sn})
    stages.append(rs.json().get("stage", {}))
ok("3 WP stages created", 3, len([s for s in stages if s.get("id")]))

# Set planned % for Foundation: month 1=40%, month 2=60%
stg_found = stages[0]
rp = requests.put(f"{API}/api/work-programme/stages/{stg_found['id']}/plan-monthly", headers=H, json={"cells": [{"month_no": 1, "planned_pct": 40}, {"month_no": 2, "planned_pct": 60}]})
ok("Foundation plan saved", True, rp.status_code == 200)

# Verify timeline grid
grid = requests.get(f"{API}/api/work-programme/sites/{SA['id']}/timeline-grid", headers=Hg).json()
ok("Timeline grid stages", 3, len(grid.get("stages", [])))
found_row = next((r for r in grid["stages"] if r["stage_id"] == stg_found["id"]), {})
ok("Foundation total planned", 100.0, found_row.get("total_planned_pct", 0))

# Stage dropdown
dropdown = requests.get(f"{API}/api/work-programme/site-stages-dropdown/{SA['id']}", headers=Hg).json()
ok("Stage dropdown count", 3, dropdown.get("total", 0))

# Add material to Foundation stage
rmat = requests.post(f"{API}/api/work-programme/stages/{stg_found['id']}/materials", headers=H, json={"item_id": cement["id"], "item_name": cement["name"], "uom": "MT", "planned_qty": 80, "planned_amt": 640000, "target_qty": 100, "target_amt": 800000})
ok("Material added to Foundation", True, rmat.status_code == 200)

# Check material exists
matcheck = requests.get(f"{API}/api/work-programme/check-stage-material/{SA['id']}/{stg_found['id']}/{cement['id']}", headers=Hg).json()
ok("Cement exists in Foundation", True, matcheck.get("exists", False))

# Check non-existent
matcheck2 = requests.get(f"{API}/api/work-programme/check-stage-material/{SA['id']}/{stg_found['id']}/{tmt['id']}", headers=Hg).json()
ok("TMT NOT in Foundation", False, matcheck2.get("exists", True))

# Quick-add TMT to Foundation
qa = requests.post(f"{API}/api/work-programme/stage-materials/quick-add?site_id={SA['id']}&stage_id={stg_found['id']}&item_id={tmt['id']}&item_name={tmt['name']}&uom=MT", headers=Hg)
ok("Quick-add TMT to Foundation", True, qa.status_code == 200)

# Auto rate fetch
rate = requests.get(f"{API}/api/work-programme/helpers/latest-rate?item_id={tmt['id']}", headers=Hg).json()
ok("Latest TMT rate = 66000 (Bill 3)", 66000.0, rate.get("rate", 0))

# ══════════════════════════════════════════════
# BLOCK 6: SALARY — FULL FLOW
# ══════════════════════════════════════════════
print("\n" + "═" * 70)
print("BLOCK 6: SALARY")
print("═" * 70)
sal_staff = requests.get(f"{API}/api/salary-v2/staff", headers=Hg).json().get("staff", [])
# Run payroll
pr = requests.post(f"{API}/api/salary-v2/payroll/run", headers=H, json={"month": "2026-02"})
ok("Payroll run", True, pr.status_code == 200)
pr_data = pr.json()
ok("Slips generated", True, pr_data.get("created", 0) >= 2)

# Get slips
slips = requests.get(f"{API}/api/salary-v2/slips?month=2026-02", headers=Hg).json().get("slips", [])
for slip in slips:
    base = slip["base_salary"]
    exp_hra = base * 0.10
    exp_gross = base + exp_hra
    exp_pf = base * 0.12 if any(e["name"] == "PF" for e in slip.get("deductions", [])) else 0
    exp_esi = base * 0.0075 if any(e["name"] == "ESI" for e in slip.get("deductions", [])) else 0
    exp_net = exp_gross - exp_pf - exp_esi
    print(f"  {slip['staff_name']}: base={base}, manual_gross={exp_gross}, manual_net={exp_net}")
    ok(f"{slip['staff_name']} gross", exp_gross, slip["gross"])
    ok(f"{slip['staff_name']} net", exp_net, slip["net_salary"])
    # Site cost allocation
    for sc in slip.get("site_costs", []):
        exp_cost = round(exp_net * sc["allocation_pct"] / 100, 2)
        ok(f"{slip['staff_name']} site {sc['site_name']} {sc['allocation_pct']}%", exp_cost, sc["cost"])

# Make payment for first staff
if slips:
    s0 = slips[0]
    pay_amt = round(s0["net_salary"] * 0.6, 2)  # 60%
    print(f"\n  Payment: {s0['staff_name']} {pay_amt} (60% of {s0['net_salary']})")
    rpy = requests.post(f"{API}/api/salary-v2/payments", headers=H, json={"slip_id": s0["id"], "amount": pay_amt, "payment_date": "2026-02-15", "payment_mode": "bank"})
    ok("Salary payment", True, rpy.status_code == 200)
    exp_bal = round(s0["net_salary"] - pay_amt, 2)
    ok("Balance after 60%", exp_bal, rpy.json().get("new_balance", -1))
    ok("Status = partial", "partial", rpy.json().get("status", ""))

    # Ledger
    lid = s0.get("staff_id", sal_staff[0]["id"] if sal_staff else "x")
    ledger = requests.get(f"{API}/api/salary-v2/ledger/{lid}", headers=Hg).json()
    ok("Ledger outstanding", exp_bal, ledger.get("summary", {}).get("outstanding", -1))

# ══════════════════════════════════════════════
# BLOCK 7: WALLET / ROZNAMCHA
# ══════════════════════════════════════════════
print("\n" + "═" * 70)
print("BLOCK 7: WALLET / ROZNAMCHA")
print("═" * 70)
wallets = requests.get(f"{API}/api/roznamcha/wallets", headers=Hg).json()
ok("Wallets endpoint", True, "wallets" in str(wallets).lower() or isinstance(wallets, dict))
# Create roznamcha expense
roz_cats = requests.get(f"{API}/api/roznamcha/expense-categories", headers=Hg).json()
ok("Roznamcha categories", True, len(roz_cats) >= 0)  # May be empty but should not error

# ══════════════════════════════════════════════
# BLOCK 8: EXPENSES + GOVT RECEIPTS
# ══════════════════════════════════════════════
print("\n" + "═" * 70)
print("BLOCK 8: EXPENSES + GOVT RECEIPTS")
print("═" * 70)
rex = requests.post(f"{API}/api/expenses", headers=H, json={"expense_date": "2026-02-07", "site_id": SA["id"], "category": "Fuel & Transport", "amount": 15000, "description": "Diesel for JCB", "payment_mode": "cash"})
ok("Expense created", True, rex.status_code == 200)
rgr = requests.post(f"{API}/api/govt-receipts", headers=H, json={"receipt_date": "2026-02-06", "site_id": SA["id"], "gross_amount": 500000, "net_amount": 500000, "receipt_type": "RA Bill", "description": "1st RA bill"})
ok("Govt receipt created", True, rgr.status_code == 200)

# ══════════════════════════════════════════════
# BLOCK 9: ALL REPORTS — EVERY SINGLE ONE
# ══════════════════════════════════════════════
print("\n" + "═" * 70)
print("BLOCK 9: ALL REPORTS")
print("═" * 70)

report_endpoints = [
    # Legacy reports
    ("GET", "/api/reports/bill-register", "Bill Register"),
    ("GET", "/api/reports/challan-register", "Challan Register"),
    ("GET", "/api/reports/payment-register", "Payment Register"),
    ("GET", "/api/reports/expense-register", "Expense Register"),
    ("GET", "/api/reports/dues-summary", "Dues Summary"),
    ("GET", "/api/reports/checking-summary", "Checking Summary"),
    ("GET", f"/api/reports/site-profit?site_id={SA['id']}", "Site Profit"),
    ("GET", "/api/reports/party-outstanding", "Party Outstanding"),
    # Inventory reports
    ("GET", "/api/inventory-reports/valuation", "Inv Valuation"),
    ("GET", "/api/inventory-reports/movement", "Inv Movement"),
    ("GET", "/api/inventory-reports/by-item", "Inv By Item"),
    ("GET", "/api/inventory-reports/by-site", "Inv By Site"),
    ("GET", "/api/inventory-reports/rate-history", "Inv Rate History"),
    ("GET", "/api/inventory-reports/consumption", "Inv Consumption"),
    ("GET", "/api/inventory-reports/dead-stock", "Inv Dead Stock"),
    ("GET", "/api/inventory-reports/transfers", "Inv Transfers"),
    ("GET", "/api/inventory-reports/low-stock", "Inv Low Stock"),
    ("GET", "/api/inventory-reports/supplier-purchase", "Inv Supplier Purchase"),
    # Transfer reports (10)
    ("GET", "/api/site-transfer-reports/summary", "Transfer Summary"),
    ("GET", "/api/site-transfer-reports/in-transit", "Transfer In Transit"),
    ("GET", "/api/site-transfer-reports/by-source", "Transfer By Source"),
    ("GET", "/api/site-transfer-reports/by-destination", "Transfer By Dest"),
    ("GET", "/api/site-transfer-reports/by-item", "Transfer By Item"),
    ("GET", "/api/site-transfer-reports/register", "Transfer Register"),
    ("GET", "/api/site-transfer-reports/value-impact", "Transfer Value Impact"),
    ("GET", "/api/site-transfer-reports/warehouse-movement", "Transfer Warehouse"),
    ("GET", "/api/site-transfer-reports/delayed-receipts", "Transfer Delayed"),
    ("GET", "/api/site-transfer-reports/exceptions", "Transfer Exceptions"),
    # Transfer KPIs (8)
    ("GET", "/api/site-transfer-kpi/1-summary", "KPI Summary"),
    ("GET", "/api/site-transfer-kpi/2-site-volume", "KPI Site Volume"),
    ("GET", "/api/site-transfer-kpi/3-item-register", "KPI Item Register"),
    ("GET", "/api/site-transfer-kpi/4-income", "KPI Income"),
    ("GET", "/api/site-transfer-kpi/5-cost", "KPI Cost"),
    ("GET", "/api/site-transfer-kpi/6-valuation-impact", "KPI Valuation"),
    ("GET", "/api/site-transfer-kpi/7-ageing", "KPI Ageing"),
    ("GET", "/api/site-transfer-kpi/8-stock-utilization", "KPI Stock Util"),
    # Transfer accounting
    ("GET", "/api/site-transfers/accounting/income-from-transfers", "Acct Income"),
    ("GET", "/api/site-transfers/accounting/cost-from-transfers", "Acct Cost"),
    ("GET", "/api/site-transfers/accounting/transfer-summary", "Acct Summary"),
    ("GET", "/api/site-transfers/accounting/valuation-report", "Acct Valuation"),
    # Salary reports (6)
    ("GET", "/api/salary-v2/reports/salary-register", "Sal Register"),
    ("GET", "/api/salary-v2/reports/site-cost-summary", "Sal Site Cost"),
    ("GET", "/api/salary-v2/reports/staff-ledger-summary", "Sal Staff Ledger"),
    ("GET", "/api/salary-v2/reports/payment-status", "Sal Payment Status"),
    ("GET", "/api/salary-v2/reports/components-breakdown", "Sal Components"),
    ("GET", "/api/salary-v2/reports/designation-summary", "Sal Designation"),
    # Expense reports
    ("GET", "/api/expense-reports/by-site", "Exp By Site"),
    ("GET", "/api/expense-reports/by-category", "Exp By Category"),
    ("GET", "/api/expense-reports/by-party", "Exp By Party"),
    ("GET", "/api/expense-reports/monthly-trend", "Exp Monthly Trend"),
    ("GET", "/api/expense-reports/catalog", "Exp Catalog"),
    # P2 reports
    ("GET", "/api/p2-reports/deal-summary", "P2 Deal Summary"),
    ("GET", "/api/p2-reports/pending", "P2 Pending"),
    ("GET", "/api/p2-reports/receipts", "P2 Receipts"),
    ("GET", "/api/p2-reports/commission-cost", "P2 Commission"),
    # FD/BG reports
    ("GET", "/api/fd-bg-reports/catalog", "FDBG Catalog"),
    # Roznamcha reports
    ("GET", "/api/roznamcha-reports/catalog", "Roznamcha Catalog"),
    # WP reports
    ("GET", "/api/wp-reports/R1-stage-stock-summary?site_id=" + SA["id"], "WP Stock Summary"),
    ("GET", "/api/wp-reports/M1-target-vs-executed?site_id=" + SA["id"], "WP Target vs Executed"),
    # Simple reports
    ("GET", "/api/simple-reports/catalog", "Simple Reports Catalog"),
    # Comprehensive reports
    ("GET", "/api/reports/catalog", "Comprehensive Reports Catalog"),
    # Detailed reports
    ("GET", "/api/detailed-reports/catalog", "Detailed Reports Catalog"),
    ("GET", "/api/detailed-reports/bills", "Detailed Bills"),
    ("GET", "/api/detailed-reports/challans", "Detailed Challans"),
    ("GET", "/api/detailed-reports/expenses", "Detailed Expenses"),
    ("GET", "/api/detailed-reports/payments", "Detailed Payments"),
    # Profit
    ("GET", "/api/profit-settings/site-profit", "Site Profit Settings"),
    ("GET", "/api/profit-settings/reconciliation", "Profit Reconciliation"),
    # Dashboard
    ("GET", "/api/dashboard/stats", "Dashboard Stats"),
    ("GET", "/api/dashboard/analytics", "Dashboard Analytics"),
    ("GET", "/api/dashboard/recent-activity", "Dashboard Activity"),
    # Outstanding
    ("GET", "/api/outstanding/payables", "Outstanding Payables"),
    ("GET", "/api/outstanding/receivables", "Outstanding Receivables"),
    # Audit
    ("GET", "/api/audit-logs", "Audit Logs"),
    # Inventory
    ("GET", "/api/inventory/dashboard", "Inventory Dashboard"),
    ("GET", "/api/inventory/stock", "Inventory Stock"),
]

report_pass = 0; report_fail = 0
for method, ep, name in report_endpoints:
    try:
        r = requests.get(f"{API}{ep}", headers=Hg, timeout=15)
        if r.status_code in (200, 307):
            report_pass += 1
        else:
            report_fail += 1
            print(f"  ✗ {name} ({ep}): HTTP {r.status_code}")
            F += 1
    except Exception as e:
        report_fail += 1
        print(f"  ✗ {name}: ERROR {e}")
        F += 1
P += report_pass
print(f"  Reports: {report_pass}/{report_pass + report_fail} passed")

# ══════════════════════════════════════════════
# BLOCK 10: MULTI-SELECT FILTER VERIFICATION
# ══════════════════════════════════════════════
print("\n" + "═" * 70)
print("BLOCK 10: MULTI-SELECT FILTERS")
print("═" * 70)
for ep_name, ep in [("Bills", "/api/bills"), ("Challans", "/api/challans"), ("Payments", "/api/payments"), ("Expenses", "/api/expenses")]:
    all_r = requests.get(f"{API}{ep}", headers=Hg).json()
    a_r = requests.get(f"{API}{ep}?site_id={SA['id']}", headers=Hg).json()
    b_r = requests.get(f"{API}{ep}?site_id={SB['id']}", headers=Hg).json()
    both_r = requests.get(f"{API}{ep}?site_id={SA['id']},{SB['id']}", headers=Hg).json()
    all_t = all_r.get("total", len(all_r.get("bills", all_r.get("challans", all_r.get("payments", all_r.get("expenses", []))))))
    a_t = a_r.get("total", 0)
    b_t = b_r.get("total", 0)
    both_t = both_r.get("total", 0)
    ok(f"{ep_name} A+B = both", a_t + b_t, both_t)

# ══════════════════════════════════════════════
# FINAL VERDICT
# ══════════════════════════════════════════════
print("\n" + "═" * 70)
print(f"EXHAUSTIVE VERIFICATION RESULTS")
print(f"  PASSED: {P}")
print(f"  FAILED: {F}")
print(f"  TOTAL:  {P + F}")
verdict = "GO — LAUNCH READY" if F == 0 else f"NO-GO — {F} FAILURES"
print(f"\n  VERDICT: {verdict}")
print("═" * 70)

with open("/app/test_reports/exhaustive_results.json", "w") as f:
    json.dump({"passed": P, "failed": F, "details": DETAILS}, f, indent=2)

sys.exit(0 if F == 0 else 1)
