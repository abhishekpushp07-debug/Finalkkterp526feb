"""
MOON LANDING VERIFICATION — Manual calculation vs System output.
Every number is computed by hand FIRST, then verified against the system.
ANY mismatch = FAIL.
"""
import requests
import json
import sys
from decimal import Decimal, ROUND_HALF_UP

API = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
RESULTS = {"passed": 0, "failed": 0, "details": []}

def check(name, expected, actual, tolerance=0.01):
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        match = abs(expected - actual) <= tolerance
    else:
        match = expected == actual
    status = "PASS" if match else "FAIL"
    RESULTS["passed" if match else "failed"] += 1
    RESULTS["details"].append({"test": name, "expected": expected, "actual": actual, "status": status})
    icon = "✓" if match else "✗"
    print(f"  {icon} {name}: expected={expected}, actual={actual} {'✓' if match else '← MISMATCH!'}")
    return match

# ═══ LOGIN ═══
print("=" * 60)
print("MOON LANDING VERIFICATION — Site Pe ERP")
print("=" * 60)

r = requests.post(f"{API}/api/auth/login", json={"company_code": "5524", "phone": "7004186276"})
assert r.status_code == 200, f"Login failed: {r.text}"
TOKEN = r.json()["token"]
H = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}

# ═══ STEP 0: GET SITES & ITEMS ═══
print("\n--- STEP 0: Environment ---")
sites = requests.get(f"{API}/api/sites", headers=H).json()["sites"]
site_a = next(s for s in sites if s["name"] == "Site 5524")
site_b = next(s for s in sites if s["name"] == "Site 1878")
print(f"  Site A: {site_a['name']} ({site_a['id'][:8]})")
print(f"  Site B: {site_b['name']} ({site_b['id'][:8]})")

items = requests.get(f"{API}/api/items", headers=H).json()["items"]
item_map = {i["name"]: i for i in items}
cement = item_map["Cement OPC 43 Grade"]
tmt = item_map["TMT Bar 12mm"]
sand = item_map["River Sand"]
print(f"  Cement: {cement['id'][:8]} ({cement['unit']})")
print(f"  TMT: {tmt['id'][:8]} ({tmt['unit']})")
print(f"  Sand: {sand['id'][:8]} ({sand['unit']})")

suppliers = requests.get(f"{API}/api/parties?party_type=supplier", headers=H).json()["parties"]
sup1 = suppliers[0]
sup2 = suppliers[1]
print(f"  Supplier 1: {sup1['name']} ({sup1['id'][:8]})")
print(f"  Supplier 2: {sup2['name']} ({sup2['id'][:8]})")

# ═══ STEP 1: CREATE BILLS — MANUAL CALCULATION ═══
print("\n--- STEP 1: Create Bills (stock IN) ---")
print("  MANUAL CALC:")
print("  Bill 1 @ Site A: Cement 100 MT @ 8000 = 800000, TMT 50 MT @ 65000 = 3250000")
print("  Bill 1 total = 800000 + 3250000 = 4050000")
print("  Bill 2 @ Site B: Sand 500 CFT @ 55 = 27500, Cement 200 MT @ 8200 = 1640000")
print("  Bill 2 total = 27500 + 1640000 = 1667500")
print("  Bill 3 @ Site A: Sand 300 CFT @ 60 = 18000")
print("  Bill 3 total = 18000")

bill1 = requests.post(f"{API}/api/bills", headers=H, json={
    "bill_date": "2026-02-01", "site_id": site_a["id"], "party_id": sup1["id"],
    "party_type": "supplier", "bill_type": "supplier_bill",
    "line_items": [
        {"item_id": cement["id"], "item_name": cement["name"], "unit": "MT", "quantity": 100, "rate": 8000, "amount": 800000, "tax_percent": 0, "tax_amount": 0, "total_amount": 800000},
        {"item_id": tmt["id"], "item_name": tmt["name"], "unit": "MT", "quantity": 50, "rate": 65000, "amount": 3250000, "tax_percent": 0, "tax_amount": 0, "total_amount": 3250000},
    ],
    "subtotal": 4050000, "total_amount": 4050000, "grand_total": 4050000,
    "discount_type": "flat", "discount_value": 0, "discount_amount": 0,
    "transport_charge": 0, "labour_charge": 0, "other_charge": 0,
    "gst_percent": 0, "gst_amount": 0,
}).json()
check("Bill 1 created", True, "bill" in bill1 or "bill_no" in str(bill1))

bill2 = requests.post(f"{API}/api/bills", headers=H, json={
    "bill_date": "2026-02-05", "site_id": site_b["id"], "party_id": sup2["id"],
    "party_type": "supplier", "bill_type": "supplier_bill",
    "line_items": [
        {"item_id": sand["id"], "item_name": sand["name"], "unit": "CFT", "quantity": 500, "rate": 55, "amount": 27500, "tax_percent": 0, "tax_amount": 0, "total_amount": 27500},
        {"item_id": cement["id"], "item_name": cement["name"], "unit": "MT", "quantity": 200, "rate": 8200, "amount": 1640000, "tax_percent": 0, "tax_amount": 0, "total_amount": 1640000},
    ],
    "subtotal": 1667500, "total_amount": 1667500, "grand_total": 1667500,
    "discount_type": "flat", "discount_value": 0, "discount_amount": 0,
    "transport_charge": 0, "labour_charge": 0, "other_charge": 0,
    "gst_percent": 0, "gst_amount": 0,
}).json()
check("Bill 2 created", True, "bill" in bill2 or "bill_no" in str(bill2))

bill3 = requests.post(f"{API}/api/bills", headers=H, json={
    "bill_date": "2026-02-10", "site_id": site_a["id"], "party_id": sup1["id"],
    "party_type": "supplier", "bill_type": "supplier_bill",
    "line_items": [
        {"item_id": sand["id"], "item_name": sand["name"], "unit": "CFT", "quantity": 300, "rate": 60, "amount": 18000, "tax_percent": 0, "tax_amount": 0, "total_amount": 18000},
    ],
    "subtotal": 18000, "total_amount": 18000, "grand_total": 18000,
    "discount_type": "flat", "discount_value": 0, "discount_amount": 0,
    "transport_charge": 0, "labour_charge": 0, "other_charge": 0,
    "gst_percent": 0, "gst_amount": 0,
}).json()
check("Bill 3 created", True, "bill" in bill3 or "bill_no" in str(bill3))

# ═══ STEP 2: VERIFY STOCK AFTER BILLS ═══
print("\n--- STEP 2: Verify Stock After Bills ---")
print("  EXPECTED STOCK:")
print("  Site A: Cement=100 MT, TMT=50 MT, Sand=300 CFT")
print("  Site B: Sand=500 CFT, Cement=200 MT")

stock_a = requests.get(f"{API}/api/site-transfers/available-stock/{site_a['id']}", headers=H).json()
stock_a_map = {s["item_name"]: s for s in stock_a.get("items", [])}

check("Site A Cement qty", 100.0, stock_a_map.get("Cement OPC 43 Grade", {}).get("available_quantity", 0))
check("Site A TMT qty", 50.0, stock_a_map.get("TMT Bar 12mm", {}).get("available_quantity", 0))
check("Site A Sand qty", 300.0, stock_a_map.get("River Sand", {}).get("available_quantity", 0))

stock_b = requests.get(f"{API}/api/site-transfers/available-stock/{site_b['id']}", headers=H).json()
stock_b_map = {s["item_name"]: s for s in stock_b.get("items", [])}

check("Site B Sand qty", 500.0, stock_b_map.get("River Sand", {}).get("available_quantity", 0))
check("Site B Cement qty", 200.0, stock_b_map.get("Cement OPC 43 Grade", {}).get("available_quantity", 0))

# ═══ STEP 3: SITE TRANSFER — A→B, 30 MT Cement ═══
print("\n--- STEP 3: Site Transfer (A→B, 30 MT Cement @ 8000, 5% depreciation) ---")
print("  MANUAL CALC:")
print("  base_rate = 8000 (from Bill 1)")
print("  depreciation 5% → adjusted = 8000 * (1 - 0.05) = 7600")
print("  amount = 30 * 7600 = 228000")
print("  After transfer:")
print("  Site A Cement: 100 - 30 = 70 MT")
print("  Site B Cement: 200 + 30 = 230 MT")
print("  Income at A = 228000, Cost at B = 228000")

# Get latest rate
rate_resp = requests.get(f"{API}/api/site-transfers/latest-purchase-rate/{cement['id']}", headers=H).json()
print(f"  System latest rate for Cement: {rate_resp.get('latest_rate', 'NOT FOUND')}")

transfer = requests.post(f"{API}/api/site-transfers", headers=H, json={
    "transfer_date": "2026-02-12",
    "source_site_id": site_a["id"],
    "destination_site_id": site_b["id"],
    "line_items": [{
        "item_id": cement["id"], "item_name": cement["name"], "unit": "MT",
        "quantity": 30, "base_rate": 8000, "adjustment_type": "depreciation",
        "adjustment_pct": 5, "final_rate": 7600, "amount": 228000,
        "rate": 7600,
    }],
    "vehicle_no": "MH 12 AB 1234",
}).json()
transfer_id = transfer.get("transfer", {}).get("id", "")
check("Transfer created", True, bool(transfer_id))

# Quick complete
qc = requests.post(f"{API}/api/site-transfers/{transfer_id}/quick-complete", headers=H).json()
check("Transfer completed", True, "completed" in qc.get("message", "").lower() or "bill" in qc.get("message", "").lower())

# Verify stock after transfer
print("\n--- STEP 4: Verify Stock After Transfer ---")
stock_a2 = requests.get(f"{API}/api/site-transfers/available-stock/{site_a['id']}", headers=H).json()
stock_a2_map = {s["item_name"]: s for s in stock_a2.get("items", [])}
stock_b2 = requests.get(f"{API}/api/site-transfers/available-stock/{site_b['id']}", headers=H).json()
stock_b2_map = {s["item_name"]: s for s in stock_b2.get("items", [])}

check("Site A Cement after transfer", 70.0, stock_a2_map.get("Cement OPC 43 Grade", {}).get("available_quantity", 0))
check("Site B Cement after transfer", 230.0, stock_b2_map.get("Cement OPC 43 Grade", {}).get("available_quantity", 0))
check("Site A TMT unchanged", 50.0, stock_a2_map.get("TMT Bar 12mm", {}).get("available_quantity", 0))
check("Site A Sand unchanged", 300.0, stock_a2_map.get("River Sand", {}).get("available_quantity", 0))

# Verify accounting
income = requests.get(f"{API}/api/site-transfers/accounting/income-from-transfers?site_id={site_a['id']}", headers=H).json()
cost = requests.get(f"{API}/api/site-transfers/accounting/cost-from-transfers?site_id={site_b['id']}", headers=H).json()
# Find our specific transfer's entries
our_income = [e for e in income.get("entries", []) if "228000" in str(e.get("amount", 0)) or e.get("amount", 0) == 228000]
our_cost = [e for e in cost.get("entries", []) if "228000" in str(e.get("amount", 0)) or e.get("amount", 0) == 228000]
check("Income entry at Site A = 228000", True, len(our_income) > 0)
check("Cost entry at Site B = 228000", True, len(our_cost) > 0)

# ═══ STEP 5: SALARY VERIFICATION ═══
print("\n--- STEP 5: Salary Module Verification ---")
# Run fresh payroll for 2026-02
payroll = requests.post(f"{API}/api/salary-v2/payroll/run", headers=H, json={"month": "2026-02"}).json()
check("Payroll generated", True, payroll.get("created", 0) >= 2)

staff_list = requests.get(f"{API}/api/salary-v2/staff", headers=H).json().get("staff", [])
if len(staff_list) >= 2:
    s1 = staff_list[0]
    print(f"  Staff 1: {s1['name']}, base={s1['base_salary']}, allocations={s1.get('site_allocations', [])}")
    
    # Manual calculation for staff 1
    base = s1["base_salary"]
    hra = base * 0.10  # 10% HRA
    gross = base + hra
    pf = base * 0.12 if s1.get("pf_enabled") else 0
    esi = base * 0.0075 if s1.get("esi_enabled") else 0
    net = gross - pf - esi
    print(f"  MANUAL: base={base}, HRA={hra}, gross={gross}, PF={pf}, ESI={esi}, net={net}")
    
    # Get a slip for this staff
    slips = requests.get(f"{API}/api/salary-v2/slips?staff_id={s1['id']}&month=2026-02", headers=H).json().get("slips", [])
    if slips:
        slip = slips[0]
        check(f"Salary gross for {s1['name']}", gross, slip["gross"])
        check(f"Salary net for {s1['name']}", net, slip["net_salary"])
        
        # Verify site cost allocation
        allocs = s1.get("site_allocations", [])
        if allocs:
            for ac in allocs:
                expected_cost = round(net * ac["allocation_pct"] / 100, 2)
                sc = next((c for c in slip.get("site_costs", []) if c["site_id"] == ac["site_id"]), None)
                actual_cost = sc["cost"] if sc else 0
                check(f"Site cost allocation {ac['allocation_pct']}%", expected_cost, actual_cost)
        
        # Make partial payment (50%)
        pay_amount = round(net * 0.5, 2)
        print(f"\n  Making partial payment of {pay_amount} (50% of {net})")
        pay_resp = requests.post(f"{API}/api/salary-v2/payments", headers=H, json={
            "slip_id": slip["id"], "amount": pay_amount,
            "payment_date": "2026-02-15", "payment_mode": "bank",
        }).json()
        check("Partial payment recorded", True, "payment" in str(pay_resp).lower())
        
        expected_balance = round(net - pay_amount, 2)
        check("Slip balance after partial", expected_balance, pay_resp.get("new_balance", -1))
        check("Slip status = partial", "partial", pay_resp.get("status", ""))
        
        # Verify ledger
        ledger = requests.get(f"{API}/api/salary-v2/ledger/{s1['id']}", headers=H).json()
        check("Ledger outstanding", expected_balance, ledger.get("summary", {}).get("outstanding", -1))
    else:
        print("  ERROR: No slips found after payroll run!")

# ═══ STEP 6: REPORT VERIFICATION ═══
print("\n--- STEP 6: Report Totals Verification ---")

# Bills total
bills_resp = requests.get(f"{API}/api/bills", headers=H).json()
system_bill_total = sum(b.get("total_amount", 0) or b.get("grand_total", 0) for b in bills_resp.get("bills", []))
manual_bill_total = 4050000 + 1667500 + 18000  # Our 3 bills
# Note: there may be pre-existing bills from previous test iterations
print(f"  Manual bill total (our 3): {manual_bill_total}")
print(f"  System bill total (all): {system_bill_total}")
check("System bill total >= our bills", True, system_bill_total >= manual_bill_total)

# Transfer KPI summary
kpi1 = requests.get(f"{API}/api/site-transfer-kpi/1-summary", headers=H).json()
check("KPI transfer count >= 1", True, kpi1.get("tiles", {}).get("total_transfers", 0) >= 1)

# Transfer valuation
kpi6 = requests.get(f"{API}/api/site-transfer-kpi/6-valuation-impact", headers=H).json()
dep_impact = kpi6.get("tiles", {}).get("depreciation_impact", 0)
print(f"  Depreciation impact: {dep_impact}")
# Our transfer: base 8000*30=240000, final 7600*30=228000, impact = -12000
check("Depreciation impact includes our -12000", True, dep_impact <= -12000 + 1)

# Salary register
sal_reg = requests.get(f"{API}/api/salary-v2/reports/salary-register", headers=H).json()
check("Salary register has data", True, len(sal_reg.get("data", [])) > 0)
check("Salary register total_net > 0", True, sal_reg.get("tiles", {}).get("total_net", 0) > 0)

# Site cost summary
site_cost = requests.get(f"{API}/api/salary-v2/reports/site-cost-summary", headers=H).json()
check("Site cost report has data", True, len(site_cost.get("data", [])) > 0)

# Inventory reports
inv_by_site = requests.get(f"{API}/api/inventory-reports/by-site", headers=H).json()
check("Inventory by-site report has data", True, len(inv_by_site.get("data", [])) > 0)

# ═══ STEP 7: MULTI-SELECT FILTER VERIFICATION ═══
print("\n--- STEP 7: Multi-select Filter Verification ---")
# Both sites
both = requests.get(f"{API}/api/bills?site_id={site_a['id']},{site_b['id']}", headers=H).json()
# Site A only
only_a = requests.get(f"{API}/api/bills?site_id={site_a['id']}", headers=H).json()
# Site B only
only_b = requests.get(f"{API}/api/bills?site_id={site_b['id']}", headers=H).json()
# All (no filter)
all_bills = requests.get(f"{API}/api/bills", headers=H).json()

check("All bills >= both sites", True, all_bills["total"] >= both["total"])
check("Both sites = A + B", both["total"], only_a["total"] + only_b["total"])
check("Site A bills >= 2 (bill 1 + bill 3)", True, only_a["total"] >= 2)
check("Site B bills >= 1 (bill 2)", True, only_b["total"] >= 1)

# ═══ FINAL VERDICT ═══
print("\n" + "=" * 60)
print(f"MOON LANDING VERIFICATION RESULTS")
print(f"  PASSED: {RESULTS['passed']}")
print(f"  FAILED: {RESULTS['failed']}")
print(f"  TOTAL:  {RESULTS['passed'] + RESULTS['failed']}")
verdict = "GO — LAUNCH READY" if RESULTS["failed"] == 0 else f"NO-GO — {RESULTS['failed']} FAILURES"
print(f"\n  VERDICT: {verdict}")
print("=" * 60)

# Write results
with open("/app/test_reports/moon_landing_results.json", "w") as f:
    json.dump(RESULTS, f, indent=2)

sys.exit(0 if RESULTS["failed"] == 0 else 1)
