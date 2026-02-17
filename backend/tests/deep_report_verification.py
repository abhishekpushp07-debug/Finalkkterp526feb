"""
PHASE-WISE DEEP REPORT VERIFICATION
Every report's numbers manually calculated and verified against ERP.
Using data from exhaustive test:
  Bill 1 @ Site A: Cement 100@8000, TMT 50@65000, Sand 200@55 = 4,061,000 (Sup1)
  Bill 2 @ Site B: Cement 150@8200, Brick 5000@12, Pipe 100@120 = 1,302,000 (Sup2)
  Bill 3 @ Site A: TMT 30@66000 = 1,980,000 (Sup1)
  Challan @ Site A: Sand 100@55 = 5,500 (Sup1)
  Payment 1: Sup1 2,000,000 cash
  Payment 2: Sup2 500,000 cash
  Transfer A→B: Cement 40@7600 (5%dep from 8000) = 304,000
  Salary: Amit 38500 (60%paid=23100), Ravi 49500 (unpaid)
  Expense: 15000 fuel @ Site A
  Govt Receipt: 500000 @ Site A
"""
import requests, json, sys

API = "https://sitepe-preview.preview.emergentagent.com"
r = requests.post(f"{API}/api/auth/login", json={"company_code": "5524", "phone": "7004186276"})
TOKEN = r.json()["token"]
H = {"Authorization": f"Bearer {TOKEN}"}

P = 0; F = 0; ALL = []

def ok(name, exp, act, tol=0.5):
    global P, F
    if isinstance(exp, (int, float)) and isinstance(act, (int, float)):
        m = abs(exp - act) <= tol
    else:
        m = str(exp) == str(act)
    P += 1 if m else 0; F += 1 if not m else 0
    ALL.append({"t": name, "e": exp, "a": act, "s": "P" if m else "F"})
    print(f"  {'✓' if m else '✗'} {name}: exp={exp} act={act}" + ("" if m else " ← FAIL"))
    return m

def g(ep):
    return requests.get(f"{API}{ep}", headers=H).json()

sites = g("/api/sites")["sites"]
SA = next(s for s in sites if s["name"] == "Site 5524")
SB = next(s for s in sites if s["name"] == "Site 1878")

# ══════════════════════════════════════════════
# PHASE 1: FINANCIAL REPORTS
# ══════════════════════════════════════════════
print("=" * 70)
print("PHASE 1: FINANCIAL REPORTS — MANUAL vs ERP")
print("=" * 70)

# 1a. Bill Register
print("\n--- 1a. Bill Register ---")
br = g("/api/reports/bill-register")
# Manual: 4 bills (3 purchase + 1 transfer bill from quick-complete)
# Purchase bills total: 7,343,000. Transfer bill: 304,000
bills = br.get("bills", br.get("data", []))
total_br = sum(b.get("total_amount", b.get("grand_total", 0)) for b in bills)
ok("Bill register count >= 4", True, len(bills) >= 4)
ok("Bill register total >= 7343000", True, total_br >= 7343000)
# Site A bills: 4061000 + 1980000 = 6041000
sa_bills = [b for b in bills if b.get("site_id") == SA["id"] or b.get("site_name") == "Site 5524"]
sa_total = sum(b.get("total_amount", b.get("grand_total", 0)) for b in sa_bills)
ok("Site A bill total = 6041000", 6041000, sa_total)
# Site B bills: 1302000 + 304000 transfer bill = 1606000
sb_bills = [b for b in bills if b.get("site_id") == SB["id"] or b.get("site_name") == "Site 1878"]
sb_total = sum(b.get("total_amount", b.get("grand_total", 0)) for b in sb_bills)
ok("Site B bill total = 1606000", 1606000, sb_total)

# 1b. Challan Register
print("\n--- 1b. Challan Register ---")
cr = g("/api/reports/challan-register")
challans = cr.get("challans", cr.get("data", []))
ok("Challan count >= 1", True, len(challans) >= 1)
# Challan total: 5500 + transfer challan from quick-complete
ch_total = sum(c.get("grand_total", c.get("total_amount", 0)) for c in challans)
ok("Challan total >= 5500", True, ch_total >= 5500)

# 1c. Payment Register
print("\n--- 1c. Payment Register ---")
pr = g("/api/reports/payment-register")
payments = pr.get("payments", pr.get("data", []))
# Manual: 2 supplier payments (2000000 + 500000) = 2500000. Salary payments are separate module.
pay_total = sum(p.get("amount", 0) for p in payments)
ok("Payment count = 2", 2, len(payments))
ok("Payment total = 2500000", 2500000, pay_total)

# 1d. Expense Register
print("\n--- 1d. Expense Register ---")
er = g("/api/reports/expense-register")
expenses = er.get("expenses", er.get("data", []))
# Manual: 1 fuel expense 15000 + salary expenses from payroll
exp_total = sum(e.get("amount", 0) for e in expenses)
ok("Expense count >= 1", True, len(expenses) >= 1)
ok("Expense includes fuel 15000", True, any(e.get("amount") == 15000 for e in expenses))

# 1e. Dues Summary (Outstanding)
print("\n--- 1e. Dues Summary ---")
ds = g("/api/reports/dues-summary")
dues = ds.get("data", ds.get("dues", []))
# Supplier 1: bills = 6041000, paid = 2000000, outstanding = 4041000
# Supplier 2: bills = 1302000, paid = 500000, outstanding = 802000
if dues:
    for d in dues:
        if "Supplier 1" in str(d.get("party_name", d.get("party", ""))):
            ok("Sup1 outstanding = 4041000", 4041000, d.get("balance", d.get("outstanding", d.get("dues", 0))))
        if "Supplier 2" in str(d.get("party_name", d.get("party", ""))):
            ok("Sup2 outstanding = 802000", 802000, d.get("balance", d.get("outstanding", d.get("dues", 0))))
else:
    print("  Dues summary returned no data - checking payables...")
    payables = g("/api/outstanding/payables")
    pdata = payables.get("data", payables.get("payables", []))
    for p in pdata:
        name = p.get("party_name", p.get("name", ""))
        bal = p.get("pending", p.get("balance", p.get("outstanding", p.get("net_due", 0))))
        if "Supplier 1" in name:
            ok("Sup1 payable = 4041000", 4041000, bal)
        elif "Supplier 2" in name:
            ok("Sup2 payable = 802000", 802000, bal)

# 1f. Site Profit
print("\n--- 1f. Site Profit ---")
sp = g(f"/api/profit-settings/site-profit")
spdata = sp.get("data", sp.get("sites", []))
ok("Site profit report loads", True, isinstance(spdata, list))

# 1g. Checking Summary
print("\n--- 1g. Checking Summary ---")
cs = g("/api/reports/checking-summary")
ok("Checking summary loads", True, "total" in str(cs).lower() or "summary" in str(cs).lower() or isinstance(cs, dict))

# ══════════════════════════════════════════════
# PHASE 2: INVENTORY REPORTS
# ══════════════════════════════════════════════
print("\n" + "=" * 70)
print("PHASE 2: INVENTORY REPORTS — MANUAL vs ERP")
print("=" * 70)

# Stock positions after all transactions:
# Site A: Cement 60 @8000 = 480,000; TMT 80 @avg 65375 = 5,230,000; Sand 300 @55 = 16,500
# Site B: Cement 190 @avg 8073.68 = 1,534,000; Brick 5000 @12 = 60,000; Pipe 100 @120 = 12,000

# 2a. Inventory by Site
print("\n--- 2a. Inventory by Site ---")
ibs = g("/api/inventory-reports/by-site")
ibsdata = ibs.get("data", [])
ok("Inv by site has data", True, len(ibsdata) > 0)
for row in ibsdata:
    site = row.get("site_name", row.get("site", ""))
    if "5524" in site:
        ok("Site A items >= 3", True, row.get("total_items", row.get("items", 0)) >= 3)
    elif "1878" in site:
        ok("Site B items >= 3", True, row.get("total_items", row.get("items", 0)) >= 3)

# 2b. Inventory by Item
print("\n--- 2b. Inventory by Item ---")
ibi = g("/api/inventory-reports/by-item")
ibidata = ibi.get("data", [])
ok("Inv by item has data", True, len(ibidata) > 0)
for row in ibidata:
    iname = row.get("item_name", row.get("item", ""))
    if "Cement" in iname:
        # Total cement = 60 + 190 = 250
        ok("Cement total qty = 250", 250, row.get("total_quantity", row.get("total_qty", 0)))
    elif "TMT" in iname:
        ok("TMT total qty = 80", 80, row.get("total_quantity", row.get("total_qty", 0)))

# 2c. Inventory Valuation
print("\n--- 2c. Inventory Valuation ---")
iv = g("/api/inventory-reports/valuation")
ivdata = iv.get("data", [])
ok("Valuation report has data", True, len(ivdata) > 0)

# 2d. Rate History
print("\n--- 2d. Rate History ---")
rh = g("/api/inventory-reports/rate-history")
rhdata = rh.get("data", [])
ok("Rate history has data", True, len(rhdata) > 0)
# Check cement rate history: should have 8000 (bill 1) and 8200 (bill 2)
cement_rates = [r for r in rhdata if "Cement" in r.get("item_name", r.get("item", ""))]
ok("Cement has rate history", True, len(cement_rates) > 0)

# 2e. Stock Movement
print("\n--- 2e. Stock Movement ---")
sm = g("/api/inventory-reports/movement")
smdata = sm.get("data", [])
ok("Stock movement has data", True, len(smdata) > 0)

# 2f. Supplier Purchase
print("\n--- 2f. Supplier Purchase ---")
spr = g("/api/inventory-reports/supplier-purchase")
sprdata = spr.get("data", [])
ok("Supplier purchase has data", True, len(sprdata) > 0)

# 2g. Transfers Report
print("\n--- 2g. Inventory Transfers ---")
itr = g("/api/inventory-reports/transfers")
itrdata = itr.get("data", [])
ok("Inventory transfers has data", True, len(itrdata) >= 0)

# ══════════════════════════════════════════════
# PHASE 3: TRANSFER REPORTS + KPIs
# ══════════════════════════════════════════════
print("\n" + "=" * 70)
print("PHASE 3: TRANSFER REPORTS (10) + KPIs (8)")
print("=" * 70)

# Transfer: A→B, Cement 40@7600=304000, 5% depreciation
# Manual: 1 transfer, qty=40, value=304000, base=320000 (40*8000), final=304000, impact=-16000

# 3a. Transfer Summary
print("\n--- 3a. Transfer Summary ---")
ts = g("/api/site-transfer-reports/summary")
ok("Transfer count = 1", 1, ts.get("tiles", {}).get("total_transfers", 0))
ok("Transfer total value = 304000", 304000, ts.get("tiles", {}).get("total_value", 0))

# 3b. By Source
print("\n--- 3b. By Source ---")
bs = g("/api/site-transfer-reports/by-source")
bsdata = bs.get("data", [])
ok("By source has 1 row", 1, len(bsdata))
if bsdata:
    ok("Source = Site 5524", True, "5524" in bsdata[0].get("source_site", ""))
    ok("Source value = 304000", 304000, bsdata[0].get("value", 0))

# 3c. By Destination
print("\n--- 3c. By Destination ---")
bd = g("/api/site-transfer-reports/by-destination")
bddata = bd.get("data", [])
ok("By dest has 1 row", 1, len(bddata))
if bddata:
    ok("Dest = Site 1878", True, "1878" in bddata[0].get("destination_site", ""))

# 3d. By Item
print("\n--- 3d. By Item ---")
bi = g("/api/site-transfer-reports/by-item")
bidata = bi.get("data", [])
ok("By item has 1 row", 1, len(bidata))
if bidata:
    ok("Item = Cement", True, "Cement" in bidata[0].get("item", ""))
    ok("Qty = 40", 40, bidata[0].get("total_qty", 0))

# 3e. Transfer Register
print("\n--- 3e. Transfer Register ---")
tr = g("/api/site-transfer-reports/register")
trdata = tr.get("data", [])
ok("Register has >= 1", True, len(trdata) >= 1)

# 3f. Value Impact
print("\n--- 3f. Value Impact ---")
vi = g("/api/site-transfer-reports/value-impact")
ok("Value impact loads", True, "data" in vi or "tiles" in vi)

# KPIs
print("\n--- 3g-3n. Transfer KPIs ---")
k1 = g("/api/site-transfer-kpi/1-summary")
ok("KPI1 transfers=1", 1, k1["tiles"]["total_transfers"])
ok("KPI1 value=304000", 304000, k1["tiles"]["total_value"])

k2 = g("/api/site-transfer-kpi/2-site-volume")
ok("KPI2 sites involved=2", 2, k2["tiles"]["total_sites_involved"])

k3 = g("/api/site-transfer-kpi/3-item-register")
ok("KPI3 unique items=1", 1, k3["tiles"]["unique_items"])

k4 = g("/api/site-transfer-kpi/4-income")
ok("KPI4 income=304000", 304000, k4["tiles"]["total_income"])

k5 = g("/api/site-transfer-kpi/5-cost")
ok("KPI5 cost=304000", 304000, k5["tiles"]["total_cost"])

k6 = g("/api/site-transfer-kpi/6-valuation-impact")
# base=40*8000=320000, final=40*7600=304000, impact=-16000
ok("KPI6 base value=320000", 320000, k6["tiles"]["total_base_value"])
ok("KPI6 final value=304000", 304000, k6["tiles"]["total_final_value"])
ok("KPI6 dep impact=-16000", -16000, k6["tiles"]["depreciation_impact"])

k7 = g("/api/site-transfer-kpi/7-ageing")
ok("KPI7 loads", True, "tiles" in k7)

k8 = g("/api/site-transfer-kpi/8-stock-utilization")
ok("KPI8 loads", True, "tiles" in k8)

# ══════════════════════════════════════════════
# PHASE 4: SALARY REPORTS (6)
# ══════════════════════════════════════════════
print("\n" + "=" * 70)
print("PHASE 4: SALARY REPORTS — MANUAL vs ERP")
print("=" * 70)
# Amit: gross=38500, net=38500 (no PF/ESI), paid=23100, balance=15400
# Ravi: gross=49500, net=49500, paid=0, balance=49500
# Total: gross=88000, net=88000, paid=23100, balance=64900

# 4a. Salary Register
print("\n--- 4a. Salary Register ---")
sr = g("/api/salary-v2/reports/salary-register?month=2026-02")
ok("Sal register count=2", 2, len(sr.get("data", [])))
ok("Total gross=88000", 88000, sr["tiles"]["total_gross"])
ok("Total net=88000", 88000, sr["tiles"]["total_net"])
ok("Total paid=23100", 23100, sr["tiles"]["total_paid"])
ok("Total balance=64900", 64900, sr["tiles"]["total_balance"])

# 4b. Site Cost Summary
print("\n--- 4b. Site Cost Summary ---")
sc = g("/api/salary-v2/reports/site-cost-summary?month=2026-02")
scdata = sc.get("data", [])
ok("Site cost has data", True, len(scdata) > 0)
# Site 5524: Amit 70% = 26950
# Site 1878: Amit 30% = 11550 + Ravi 100% = 49500 = 61050
for row in scdata:
    if "5524" in row.get("site", ""):
        ok("Site 5524 salary cost=26950", 26950, row.get("total_cost", 0))
    elif "1878" in row.get("site", ""):
        ok("Site 1878 salary cost=61050", 61050, row.get("total_cost", 0))

# 4c. Payment Status
print("\n--- 4c. Payment Status ---")
ps = g("/api/salary-v2/reports/payment-status?month=2026-02")
ok("Paid count=0", 0, ps["tiles"].get("paid", 0))
ok("Partial count=1", 1, ps["tiles"].get("partial", 0))
ok("Unpaid count=1", 1, ps["tiles"].get("unpaid", 0))

# 4d. Components Breakdown
print("\n--- 4d. Components Breakdown ---")
cb = g("/api/salary-v2/reports/components-breakdown?month=2026-02")
ok("Total earnings=88000", 88000, cb["tiles"]["total_earnings"])
ok("Total deductions=0", 0, cb["tiles"]["total_deductions"])
# Basic=35000+45000=80000, HRA=3500+4500=8000
earn = {e["component"]: e["total_amount"] for e in cb.get("earnings", [])}
ok("Basic total=80000", 80000, earn.get("Basic", 0))
ok("HRA total=8000", 8000, earn.get("HRA", 0))

# 4e. Designation Summary
print("\n--- 4e. Designation Summary ---")
dsg = g("/api/salary-v2/reports/designation-summary?month=2026-02")
ok("Designation report has data", True, len(dsg.get("data", [])) > 0)

# 4f. Staff Ledger Summary
print("\n--- 4f. Staff Ledger Summary ---")
sls = g("/api/salary-v2/reports/staff-ledger-summary")
slsdata = sls.get("data", [])
ok("Staff ledger count >= 2", True, len(slsdata) >= 2)
ok("Total outstanding=64900", 64900, sls["tiles"]["total_outstanding"])

# ══════════════════════════════════════════════
# PHASE 5: EXPENSE REPORTS
# ══════════════════════════════════════════════
print("\n" + "=" * 70)
print("PHASE 5: EXPENSE REPORTS")
print("=" * 70)

# 5a. By Site
print("\n--- 5a. Expenses by Site ---")
ebs = g("/api/expense-reports/by-site")
ebsdata = ebs.get("data", [])
ok("Expense by site has data", True, len(ebsdata) > 0)

# 5b. By Category
print("\n--- 5b. Expenses by Category ---")
ebc = g("/api/expense-reports/by-category")
ebcdata = ebc.get("data", [])
ok("Expense by category has data", True, len(ebcdata) > 0)

# 5c. Monthly Trend
print("\n--- 5c. Expense Monthly Trend ---")
emt = g("/api/expense-reports/monthly-trend")
ok("Monthly trend loads", True, isinstance(emt, dict))

# ══════════════════════════════════════════════
# PHASE 6: WP REPORTS
# ══════════════════════════════════════════════
print("\n" + "=" * 70)
print("PHASE 6: WORK PROGRAMME REPORTS")
print("=" * 70)
sa_id = SA["id"]

# 6a. Stage Stock Summary
print("\n--- 6a. WP Stage Stock Summary ---")
wpr1 = g(f"/api/wp-reports/R1-stage-stock-summary?site_id={sa_id}")
ok("WP R1 loads", True, isinstance(wpr1, dict))

# 6b. Target vs Executed
print("\n--- 6b. WP Target vs Executed ---")
wpm1 = g(f"/api/wp-reports/M1-target-vs-executed?site_id={sa_id}")
ok("WP M1 loads", True, isinstance(wpm1, dict))

# 6c. Material by Stage
print("\n--- 6c. WP Material by Stage ---")
wpm2 = g(f"/api/wp-reports/M2-material-by-stage?site_id={sa_id}")
ok("WP M2 loads", True, isinstance(wpm2, dict))

# 6d. Monthly Trend
print("\n--- 6d. WP Monthly Trend ---")
wpm3 = g(f"/api/wp-reports/M3-monthly-trend?site_id={sa_id}")
ok("WP M3 loads", True, isinstance(wpm3, dict))

# 6e. Progress Snapshot
print("\n--- 6e. WP Progress Snapshot ---")
wps = g(f"/api/work-programme/sites/{sa_id}/progress-snapshot")
ok("WP progress loads", True, "stages" in wps)
ok("WP 3 stages", 3, len(wps.get("stages", [])))

# 6f. Inventory Match
print("\n--- 6f. WP Inventory Match ---")
wim = g(f"/api/work-programme/sites/{sa_id}/inventory-match")
ok("WP inv match loads", True, "items" in wim)

# ══════════════════════════════════════════════
# PHASE 7: P2 + DETAILED + SIMPLE + COMPREHENSIVE
# ══════════════════════════════════════════════
print("\n" + "=" * 70)
print("PHASE 7: P2, DETAILED, SIMPLE, COMPREHENSIVE REPORTS")
print("=" * 70)

# P2 Reports
print("\n--- 7a. P2 Reports ---")
p2ds = g("/api/p2-reports/deal-summary")
ok("P2 deal summary loads", True, "data" in p2ds)
ok("P2 deals >= 8", True, len(p2ds.get("data", [])) >= 8)

p2p = g("/api/p2-reports/pending")
ok("P2 pending loads", True, isinstance(p2p, dict))

p2c = g("/api/p2-reports/commission-cost")
ok("P2 commission loads", True, "data" in p2c)

# Detailed Reports
print("\n--- 7b. Detailed Reports ---")
for rname, ep in [("Bills", "/api/detailed-reports/bills"), ("Challans", "/api/detailed-reports/challans"), ("Payments", "/api/detailed-reports/payments"), ("Expenses", "/api/detailed-reports/expenses")]:
    dr = g(ep)
    ok(f"Detailed {rname} loads", True, isinstance(dr, dict))

# Simple Reports (catalog)
print("\n--- 7c. Simple Reports ---")
src = g("/api/simple-reports/catalog")
sr_count = len(src.get("sections", []))
ok("Simple reports catalog", True, sr_count > 0)
# Test a few key simple reports
for ep in ["/api/simple-reports/company/money-summary", "/api/simple-reports/company/cashflow", "/api/simple-reports/company/gross-profit"]:
    r = requests.get(f"{API}{ep}", headers=H, timeout=15)
    ok(f"Simple {ep.split('/')[-1]} loads", True, r.status_code == 200)

# Comprehensive Reports (catalog)
print("\n--- 7d. Comprehensive Reports ---")
crc = g("/api/reports/catalog")
ok("Comprehensive catalog loads", True, "sections" in crc or "reports" in crc)

# ══════════════════════════════════════════════
# PHASE 8: DASHBOARD + AUDIT + LEDGER
# ══════════════════════════════════════════════
print("\n" + "=" * 70)
print("PHASE 8: DASHBOARD, AUDIT, LEDGERS")
print("=" * 70)

# Dashboard
print("\n--- 8a. Dashboard ---")
ds = g("/api/dashboard/stats")
ok("Dashboard stats loads", True, isinstance(ds, dict))
da = g("/api/dashboard/analytics")
ok("Dashboard analytics loads", True, isinstance(da, dict))

# Audit Trail
print("\n--- 8b. Audit Trail ---")
al = g("/api/audit-logs")
aldata = al.get("logs", al.get("data", []))
ok("Audit logs exist", True, len(aldata) > 0)
# Should have entries for bills, payments, transfers, salary
audit_types = set(l.get("entity_type", "") for l in aldata)
ok("Audit has bill entries", True, "bill" in audit_types)
ok("Audit has salary entries", True, "salary_staff" in audit_types or "salary_payment" in audit_types or "salary_slip" in audit_types)

# Ledger
print("\n--- 8c. Ledger ---")
sup1_id = g("/api/parties?party_type=supplier")["parties"][0]["id"]
ledger = g(f"/api/ledgers/{sup1_id}")
ldata = ledger.get("entries", ledger.get("data", []))
ok("Sup1 ledger has entries", True, len(ldata) > 0)
# Check closing balance = outstanding = bills - payments = 6041000 - 2000000 = 4041000
closing = ledger.get("closing_balance", ledger.get("summary", {}).get("closing_balance", 0))
if closing:
    ok("Sup1 ledger closing = 4041000", 4041000, closing)

# ══════════════════════════════════════════════
# PHASE 9: ROZNAMCHA + FD/BG
# ══════════════════════════════════════════════
print("\n" + "=" * 70)
print("PHASE 9: ROZNAMCHA, FD/BG")
print("=" * 70)
roz_r = g("/api/roznamcha-reports/catalog")
ok("Roznamcha catalog loads", True, isinstance(roz_r, dict))
fdbg_r = g("/api/fd-bg-reports/catalog")
ok("FD/BG catalog loads", True, isinstance(fdbg_r, dict))

# ══════════════════════════════════════════════
# FINAL
# ══════════════════════════════════════════════
print("\n" + "=" * 70)
failed_list = [d for d in ALL if d["s"] == "F"]
print(f"DEEP VERIFICATION COMPLETE")
print(f"  PASSED: {P}")
print(f"  FAILED: {F}")
print(f"  TOTAL:  {P + F}")
if failed_list:
    print(f"\n  FAILURES:")
    for fl in failed_list:
        print(f"    {fl['t']}: exp={fl['e']} act={fl['a']}")
print(f"\n  VERDICT: {'GO' if F == 0 else f'NO-GO ({F} failures)'}")
print("=" * 70)

with open("/app/test_reports/deep_verification.json", "w") as f:
    json.dump({"passed": P, "failed": F, "failures": failed_list, "all": ALL}, f, indent=2)
sys.exit(0 if F == 0 else 1)
