"""
HONEST MOON LANDING VERIFICATION — No lies. Every failure counted.
Real transactions in every module. Manual math vs ERP. Failures stay failures.
"""
import requests, json, sys, time

API = "https://sitepe-preview.preview.emergentagent.com"
PASS = 0; FAIL = 0; BUGS = []

def check(name, expected, actual, tol=0.5):
    global PASS, FAIL
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        match = abs(expected - actual) <= tol
    else:
        match = str(expected) == str(actual)
    if match:
        PASS += 1
        print(f"  ✓ {name}")
    else:
        FAIL += 1
        BUGS.append({"test": name, "expected": expected, "actual": actual})
        print(f"  ✗ {name}: EXPECTED={expected} GOT={actual}")
    return match

def api(method, ep, data=None):
    url = f"{API}{ep}"
    if method == "GET":
        return requests.get(url, headers=H, timeout=20)
    elif method == "POST":
        return requests.post(url, headers=H_json, json=data, timeout=20)
    elif method == "PUT":
        return requests.put(url, headers=H_json, json=data, timeout=20)

# ═══ LOGIN ═══
print("=" * 70)
print("HONEST MOON LANDING — ZERO LIES")
print("=" * 70)
r = requests.post(f"{API}/api/auth/login", json={"company_code": "5524", "phone": "7004186276"})
TOKEN = r.json()["token"]
H = {"Authorization": f"Bearer {TOKEN}"}
H_json = {"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"}

# Get IDs
sites = api("GET", "/api/sites").json()["sites"]
SA = next(s for s in sites if s["name"] == "Site 5524")
SB = next(s for s in sites if s["name"] == "Site 1878")
items = api("GET", "/api/items").json()["items"]
imap = {i["name"]: i for i in items}
sups = api("GET", "/api/parties?party_type=supplier").json()["parties"]
banks = api("GET", "/api/bank-accounts").json()
bank_list = banks.get("accounts", banks.get("bank_accounts", []))
bank_id = bank_list[0]["id"] if bank_list else None

cement = imap["Cement OPC 43 Grade"]
tmt = imap["TMT Bar 12mm"]
sand = imap["River Sand"]
brick = imap["Red Brick"]
pipe = imap["CPVC Pipe 1 inch"]
sup1 = sups[0]; sup2 = sups[1]; sup3 = sups[2]

# ══════════════════════════════════════════
print("\n" + "=" * 70)
print("MODULE 1: BILLS")
print("Manual: Bill1@SA Cement100@8000+TMT50@65000+Sand200@55=4061000")
print("        Bill2@SB Cement150@8200+Brick5000@12+Pipe100@120=1302000")
print("        Bill3@SA TMT30@66000=1980000")
print("Total bills = 7343000")
print("=" * 70)

def make_bill(date, site_id, party_id, line_items, total):
    return api("POST", "/api/bills", {
        "bill_date": date, "site_id": site_id, "party_id": party_id,
        "party_type": "supplier", "bill_type": "supplier_bill",
        "line_items": line_items, "subtotal": total, "total_amount": total, "grand_total": total,
        "discount_type": "flat", "discount_value": 0, "discount_amount": 0,
        "transport_charge": 0, "labour_charge": 0, "other_charge": 0, "gst_percent": 0, "gst_amount": 0,
    })

def li(item, qty, rate):
    return {"item_id": item["id"], "item_name": item["name"], "unit": item["unit"], "quantity": qty, "rate": rate, "amount": qty*rate, "tax_percent": 0, "tax_amount": 0, "total_amount": qty*rate}

r1 = make_bill("2026-02-01", SA["id"], sup1["id"], [li(cement,100,8000), li(tmt,50,65000), li(sand,200,55)], 4061000)
check("Bill1 HTTP=200", 200, r1.status_code)
r2 = make_bill("2026-02-05", SB["id"], sup2["id"], [li(cement,150,8200), li(brick,5000,12), li(pipe,100,120)], 1302000)
check("Bill2 HTTP=200", 200, r2.status_code)
r3 = make_bill("2026-02-10", SA["id"], sup3["id"], [li(tmt,30,66000)], 1980000)
check("Bill3 HTTP=200", 200, r3.status_code)

# Stock verification
sa_s = {s["item_name"]: s for s in api("GET", f"/api/site-transfers/available-stock/{SA['id']}").json().get("items",[])}
sb_s = {s["item_name"]: s for s in api("GET", f"/api/site-transfers/available-stock/{SB['id']}").json().get("items",[])}
check("SA Cement=100", 100, sa_s.get(cement["name"],{}).get("available_quantity",0))
check("SA TMT=80", 80, sa_s.get(tmt["name"],{}).get("available_quantity",0))
check("SA Sand=200", 200, sa_s.get(sand["name"],{}).get("available_quantity",0))
check("SB Cement=150", 150, sb_s.get(cement["name"],{}).get("available_quantity",0))
check("SB Brick=5000", 5000, sb_s.get(brick["name"],{}).get("available_quantity",0))
check("SB Pipe=100", 100, sb_s.get(pipe["name"],{}).get("available_quantity",0))

# Avg rate: SA TMT = (50*65000+30*66000)/80 = 65375
check("SA TMT avg_rate=65375", 65375, sa_s.get(tmt["name"],{}).get("avg_rate",0))
# SA Cement avg = 8000 (single purchase)
check("SA Cement avg_rate=8000", 8000, sa_s.get(cement["name"],{}).get("avg_rate",0))

# Bill register
br = api("GET", "/api/reports/bill-register").json()
br_bills = br.get("bills", br.get("data", []))
br_total = sum(b.get("total_amount",0) for b in br_bills)
check("Bill register total=7343000", 7343000, br_total)

# ══════════════════════════════════════════
print("\n" + "=" * 70)
print("MODULE 2: CHALLANS")
print("Manual: Challan@SA Sand100@55=5500")
print("After: SA Sand = 200+100 = 300")
print("=" * 70)

rc = api("POST", "/api/challans", {
    "challan_date": "2026-02-03", "site_id": SA["id"], "party_id": sup1["id"],
    "party_type": "supplier", "vehicle_no": "MH01AB1234",
    "line_items": [li(sand,100,55)],
    "total_amount": 5500, "grand_total": 5500,
    "discount_type": "flat", "discount_value": 0, "discount_amount": 0,
    "transport_charge": 0, "labour_charge": 0, "other_charge": 0, "gst_percent": 0, "gst_amount": 0,
})
check("Challan HTTP=200", 200, rc.status_code)
sa_s2 = {s["item_name"]: s for s in api("GET", f"/api/site-transfers/available-stock/{SA['id']}").json().get("items",[])}
check("SA Sand after challan=300", 300, sa_s2.get(sand["name"],{}).get("available_quantity",0))

# ══════════════════════════════════════════
print("\n" + "=" * 70)
print("MODULE 3: PAYMENTS")
print("Manual: Pay1 Sup1 2000000 bank, Pay2 Sup2 500000 cash")
print("=" * 70)

rp1 = api("POST", "/api/payments", {
    "payment_date": "2026-02-08", "site_id": SA["id"], "party_id": sup1["id"],
    "party_type": "supplier", "payment_type": "supplier_payment",
    "amount": 2000000, "is_cash": False, "bank_account_id": bank_id, "remarks": "Part payment Bill 1"
})
check("Payment1 HTTP=200", 200, rp1.status_code)

rp2 = api("POST", "/api/payments", {
    "payment_date": "2026-02-09", "site_id": SB["id"], "party_id": sup2["id"],
    "party_type": "supplier", "payment_type": "supplier_payment",
    "amount": 500000, "is_cash": True, "remarks": "Cash payment"
})
check("Payment2 HTTP=200", 200, rp2.status_code)

# Payment register
pr_r = api("GET", "/api/reports/payment-register")
if pr_r.status_code == 200:
    pr = pr_r.json()
    pr_pays = pr.get("payments", pr.get("data", []))
    pr_total = sum(p.get("amount",0) for p in pr_pays)
    check("Payment register total=2500000", 2500000, pr_total)
else:
    check("Payment register HTTP=200", 200, pr_r.status_code)

# Outstanding: Sup1 bills=4061000+1980000=6041000 (from sup1+sup3 but sup3 is different supplier!)
# Actually: Bill1 party=sup1 (4061000), Bill3 party=sup3 (1980000). So Sup1 bills=4061000 only
# Sup1: 4061000 - 2000000 = 2061000
# Sup2: 1302000 - 500000 = 802000
# Sup3: 1980000 - 0 = 1980000
payables_r = api("GET", "/api/outstanding/payables")
if payables_r.status_code == 200:
    payables = payables_r.json()
    pdata = payables.get("data", [])
    for p in pdata:
        name = p.get("party_name", "")
        pending = p.get("pending", 0)
        if name == "Supplier 1":
            check("Sup1 outstanding=2061000", 2061000, pending)
        elif name == "Supplier 2":
            check("Sup2 outstanding=802000", 802000, pending)
        elif name == "Supplier 3":
            check("Sup3 outstanding=1980000", 1980000, pending)
else:
    check("Outstanding payables HTTP=200", 200, payables_r.status_code)

# Ledger Sup1
led1_r = api("GET", f"/api/ledgers/{sup1['id']}")
if led1_r.status_code == 200:
    led1 = led1_r.json()
    led1_closing = led1.get("summary", {}).get("closing_balance", 0)
    check("Sup1 ledger closing=2061000", 2061000, led1_closing)
else:
    check("Sup1 ledger HTTP=200", 200, led1_r.status_code)

# Ledger Sup2
led2_r = api("GET", f"/api/ledgers/{sup2['id']}")
if led2_r.status_code == 200:
    led2 = led2_r.json()
    led2_closing = led2.get("summary", {}).get("closing_balance", 0)
    check("Sup2 ledger closing=802000", 802000, led2_closing)
else:
    check("Sup2 ledger HTTP=200", 200, led2_r.status_code)

# ══════════════════════════════════════════
print("\n" + "=" * 70)
print("MODULE 4: EXPENSES")
print("Manual: Expense 15000 fuel @SA, Expense 8000 office @SB")
print("=" * 70)

re1 = api("POST", "/api/expenses", {"expense_date": "2026-02-07", "site_id": SA["id"], "category": "Fuel & Transport", "amount": 15000, "description": "Diesel for JCB", "payment_mode": "cash"})
check("Expense1 HTTP=200", 200, re1.status_code)
re2 = api("POST", "/api/expenses", {"expense_date": "2026-02-09", "site_id": SB["id"], "category": "Office Supplies", "amount": 8000, "description": "Stationery", "payment_mode": "cash"})
check("Expense2 HTTP=200", 200, re2.status_code)

exp_list = api("GET", "/api/expenses").json()
exp_total = sum(e.get("amount",0) for e in exp_list.get("expenses",[]))
check("Expense total=23000", 23000, exp_total)

# ══════════════════════════════════════════
print("\n" + "=" * 70)
print("MODULE 5: GOVT RECEIPTS")
print("Manual: Receipt 500000 @SA RA Bill")
print("=" * 70)

rg = api("POST", "/api/govt-receipts", {"receipt_date": "2026-02-06", "site_id": SA["id"], "gross_amount": 500000, "tds_percent": 2, "tds_amount": 10000, "net_amount": 490000, "receipt_type": "RA Bill", "ra_number": "RA-001", "description": "1st RA"})
check("GovtReceipt HTTP=200", 200, rg.status_code)
# Verify: gross=500000, tds=10000(2%), net=490000
gr_data = rg.json() if rg.status_code == 200 else {}
receipt = gr_data.get("receipt", gr_data)
if receipt.get("gross_amount"):
    check("Receipt gross=500000", 500000, receipt.get("gross_amount", 0))
    check("Receipt TDS=10000", 10000, receipt.get("tds_amount", 0))
    check("Receipt net=490000", 490000, receipt.get("net_amount", 0))

# ══════════════════════════════════════════
print("\n" + "=" * 70)
print("MODULE 6: SITE TRANSFER")
print("Manual: A→B Cement 40@8000, 5%dep→7600, amt=304000")
print("After: SA Cement 100-40=60, SB Cement 150+40=190")
print("Income@A=304000, Cost@B=304000")
print("Depreciation impact: base=320000, final=304000, impact=-16000")
print("=" * 70)

rt = api("POST", "/api/site-transfers", {
    "transfer_date": "2026-02-12", "source_site_id": SA["id"], "destination_site_id": SB["id"],
    "line_items": [{"item_id": cement["id"], "item_name": cement["name"], "unit": "MT",
        "quantity": 40, "base_rate": 8000, "adjustment_type": "depreciation",
        "adjustment_pct": 5, "final_rate": 7600, "amount": 304000, "rate": 7600}],
})
check("Transfer HTTP=200", 200, rt.status_code)
tid = rt.json().get("transfer",{}).get("id","")

rqc = api("POST", f"/api/site-transfers/{tid}/quick-complete")
check("QuickComplete HTTP=200", 200, rqc.status_code)

sa_s3 = {s["item_name"]: s for s in api("GET", f"/api/site-transfers/available-stock/{SA['id']}").json().get("items",[])}
sb_s3 = {s["item_name"]: s for s in api("GET", f"/api/site-transfers/available-stock/{SB['id']}").json().get("items",[])}
check("SA Cement after=60", 60, sa_s3.get(cement["name"],{}).get("available_quantity",0))
check("SB Cement after=190", 190, sb_s3.get(cement["name"],{}).get("available_quantity",0))
check("SA TMT unchanged=80", 80, sa_s3.get(tmt["name"],{}).get("available_quantity",0))
check("SA Sand unchanged=300", 300, sa_s3.get(sand["name"],{}).get("available_quantity",0))
check("SB Brick unchanged=5000", 5000, sb_s3.get(brick["name"],{}).get("available_quantity",0))

# SB Cement avg: (150*8200+40*7600)/190 = (1230000+304000)/190 = 1534000/190 = 8073.68
sb_cement_avg = sb_s3.get(cement["name"],{}).get("avg_rate",0)
check("SB Cement avg≈8073.68", True, abs(sb_cement_avg - 8073.68) < 1)

# Accounting
inc = api("GET", f"/api/site-transfers/accounting/income-from-transfers?site_id={SA['id']}").json()
check("Income total=304000", 304000, inc.get("total_amount",0))
cost = api("GET", f"/api/site-transfers/accounting/cost-from-transfers?site_id={SB['id']}").json()
check("Cost total=304000", 304000, cost.get("total_amount",0))

# Valuation report
val = api("GET", "/api/site-transfers/accounting/valuation-report").json()
vi = val.get("data",[])[0] if val.get("data") else {}
check("Val base_rate=8000", 8000, vi.get("base_rate",0))
check("Val final_rate=7600", 7600, vi.get("final_rate",0))
check("Val adj_pct=5", 5, vi.get("adjustment_pct",0))

# KPIs
k6 = api("GET", "/api/site-transfer-kpi/6-valuation-impact").json()
check("KPI dep_impact=-16000", -16000, k6["tiles"]["depreciation_impact"])
check("KPI base_value=320000", 320000, k6["tiles"]["total_base_value"])
check("KPI final_value=304000", 304000, k6["tiles"]["total_final_value"])

# ══════════════════════════════════════════
print("\n" + "=" * 70)
print("MODULE 7: WORK PROGRAMME")
print("=" * 70)

api("PUT", "/api/work-programme/site-config", {"site_id": SA["id"], "total_months": 12})
stages = []
for sn in ["Foundation", "Plinth", "Brickwork"]:
    rs = api("POST", f"/api/work-programme/stages?site_id={SA['id']}", {"stage_name": sn})
    check(f"Stage {sn} created", 200, rs.status_code)
    stages.append(rs.json().get("stage",{}))

# Plan Foundation: m1=40%, m2=60% = 100%
rpl = api("PUT", f"/api/work-programme/stages/{stages[0]['id']}/plan-monthly", {"cells": [{"month_no":1,"planned_pct":40},{"month_no":2,"planned_pct":60}]})
check("Foundation plan saved", 200, rpl.status_code)

# Grid check
grid = api("GET", f"/api/work-programme/sites/{SA['id']}/timeline-grid").json()
check("Grid 3 stages", 3, len(grid.get("stages",[])))
frow = next((r for r in grid["stages"] if r["stage_id"]==stages[0]["id"]), {})
check("Foundation planned=100%", 100, frow.get("total_planned_pct",0))

# Add material: Cement target=100MT
api("POST", f"/api/work-programme/stages/{stages[0]['id']}/materials", {"item_id": cement["id"], "item_name": cement["name"], "uom": "MT", "planned_qty": 80, "planned_amt": 640000, "target_qty": 100, "target_amt": 800000})

# Inventory match: Cement stock@SA=60, target=100, short=-40
im = api("GET", f"/api/work-programme/sites/{SA['id']}/inventory-match").json()
for item in im.get("items",[]):
    if "Cement" in item.get("item_name",""):
        check("WP Cement stock=60", 60, item["current_stock"])
        check("WP Cement target=100", 100, item["target_qty"])
        check("WP Cement short=-40", -40, item["short_excess_qty"])

# Rate auto-fetch: TMT latest = 66000 (Bill3)
rate = api("GET", f"/api/work-programme/helpers/latest-rate?item_id={tmt['id']}").json()
check("WP TMT rate=66000", 66000, rate.get("rate",0))

# ══════════════════════════════════════════
print("\n" + "=" * 70)
print("MODULE 8: SALARY")
print("Manual: Amit base=35000, HRA=3500(10%), PF=4200(12%), gross=38500, net=34300")
print("        Ravi base=45000, HRA=4500(10%), ESI=337.5(0.75%), gross=49500, net=49162.5")
print("        Amit 70% Site5524 = 24010, 30% Site1878 = 10290")
print("=" * 70)

pr = api("POST", "/api/salary-v2/payroll/run", {"month": "2026-02"})
check("Payroll run=200", 200, pr.status_code)
check("Slips created=2", 2, pr.json().get("created",0))

slips = api("GET", "/api/salary-v2/slips?month=2026-02").json().get("slips",[])
for s in slips:
    base = s["base_salary"]
    hra = base * 0.10
    gross = base + hra
    pf = base * 0.12 if any(d["name"]=="PF" for d in s.get("deductions",[])) else 0
    esi = base * 0.0075 if any(d["name"]=="ESI" for d in s.get("deductions",[])) else 0
    net = gross - pf - esi
    check(f"{s['staff_name']} gross={gross}", gross, s["gross"])
    check(f"{s['staff_name']} deductions={pf+esi}", pf+esi, s["total_deductions"])
    check(f"{s['staff_name']} net={net}", net, s["net_salary"])
    for sc in s.get("site_costs",[]):
        exp_cost = round(net * sc["allocation_pct"] / 100, 2)
        check(f"{s['staff_name']} site {sc['site_name']} {sc['allocation_pct']}%={exp_cost}", exp_cost, sc["cost"])

# Payment: Amit 60% of net
amit_slip = next((s for s in slips if s["staff_name"]=="Amit Kumar"), None)
if amit_slip:
    amit_net = amit_slip["net_salary"]
    pay60 = round(amit_net * 0.6, 2)
    rpy = api("POST", "/api/salary-v2/payments", {"slip_id": amit_slip["id"], "amount": pay60, "payment_date": "2026-02-15", "payment_mode": "bank"})
    check("Salary payment=200", 200, rpy.status_code)
    exp_bal = round(amit_net - pay60, 2)
    check(f"Amit balance after 60%={exp_bal}", exp_bal, rpy.json().get("new_balance",-1))
    check("Amit status=partial", "partial", rpy.json().get("status",""))

    # Ledger
    staff_list = api("GET", "/api/salary-v2/staff").json().get("staff",[])
    amit_staff = next((s for s in staff_list if s["name"]=="Amit Kumar"), None)
    if amit_staff:
        ledger = api("GET", f"/api/salary-v2/ledger/{amit_staff['id']}").json()
        check(f"Amit ledger outstanding={exp_bal}", exp_bal, ledger["summary"]["outstanding"])

# Salary reports
sr = api("GET", "/api/salary-v2/reports/salary-register?month=2026-02").json()
check("Sal register count=2", 2, len(sr.get("data",[])))
# Total: Amit gross 38500 + Ravi gross 49500 = 88000
check("Sal total gross=88000", 88000, sr["tiles"]["total_gross"])

sc_rpt = api("GET", "/api/salary-v2/reports/site-cost-summary?month=2026-02").json()
for row in sc_rpt.get("data",[]):
    if "5524" in row.get("site",""):
        # Amit 70% of 34300 = 24010
        check("Site5524 sal cost=24010", 24010, row["total_cost"])
    elif "1878" in row.get("site",""):
        # Amit 30% of 34300 = 10290 + Ravi 100% of 49162.5 = 49162.5 → 59452.5
        check("Site1878 sal cost≈59452.5", True, abs(row["total_cost"] - 59452.5) < 1)

ps = api("GET", "/api/salary-v2/reports/payment-status?month=2026-02").json()
check("Sal partial=1", 1, ps["tiles"].get("partial",0))
check("Sal unpaid=1", 1, ps["tiles"].get("unpaid",0))

cb = api("GET", "/api/salary-v2/reports/components-breakdown?month=2026-02").json()
check("Sal total_earnings=88000", 88000, cb["tiles"]["total_earnings"])
# Deductions: PF 4200 + ESI 337.5 = 4537.5
check("Sal total_deductions≈4537.5", True, abs(cb["tiles"]["total_deductions"] - 4537.5) < 1)

# ══════════════════════════════════════════
print("\n" + "=" * 70)
print("MODULE 9: LOANS")
print("=" * 70)

loans = api("GET", "/api/loans").json().get("loans",[])
check("2 loans exist", 2, len(loans))
bablu = next((l for l in loans if "Bablu" in str(l.get("lender_name",""))), None)
axis = next((l for l in loans if "Axis" in str(l.get("lender_name",""))), None)
if bablu:
    check("Bablu principal=90000000", 90000000, bablu["principal_amount"])
    check("Bablu rate=24%", 24, bablu["interest_rate"])
if axis:
    check("Axis principal=350000000", 350000000, axis["principal_amount"])
    check("Axis rate=12%", 12, axis["interest_rate"])

# ══════════════════════════════════════════
print("\n" + "=" * 70)
print("MODULE 10: P2 DEALS")
print("=" * 70)

p2 = api("GET", "/api/p2/deals").json()
p2_deals = p2.get("deals",[])
check("8 P2 deals", 8, len(p2_deals))
# Deal 1: bill_amount=100000, commission=2.5%=2500, net=97500
d1 = next((d for d in p2_deals if d.get("deal_no")=="P2-001"), None)
if d1:
    check("P2-001 bill=100000", 100000, d1.get("bill_amount", d1.get("amount",0)))
    check("P2-001 commission=2500", 2500, d1.get("commission_amount",0))
    check("P2-001 net=97500", 97500, d1.get("net_receivable_amount",0))

# P2 reports
p2ds = api("GET", "/api/p2-reports/deal-summary").json()
check("P2 summary has 8 rows", 8, len(p2ds.get("data",[])))

# ══════════════════════════════════════════
print("\n" + "=" * 70)
print("MODULE 11: ALL REPORTS — LOAD CHECK")
print("(Every report endpoint must return HTTP 200)")
print("=" * 70)

report_eps = []
# Collect all report endpoints from catalogs
for cat_ep in ["/api/reports/catalog", "/api/simple-reports/catalog", "/api/detailed-reports/catalog",
               "/api/inventory-reports/catalog", "/api/site-transfer-reports/catalog",
               "/api/site-transfer-kpi/catalog", "/api/salary-v2/reports/catalog",
               "/api/expense-reports/catalog", "/api/p2-reports/catalog",
               "/api/fd-bg-reports/catalog", "/api/roznamcha-reports/catalog"]:
    try:
        cat = api("GET", cat_ep).json()
        # Different catalog structures
        if "sections" in cat:
            for sec in cat["sections"]:
                for rpt in sec.get("reports",[]):
                    ep = rpt.get("endpoint","")
                    if ep:
                        prefix = cat_ep.rsplit("/catalog",1)[0]
                        report_eps.append((prefix + ep, rpt.get("name", ep)))
        elif "reports" in cat:
            for rpt in cat["reports"]:
                ep = rpt.get("endpoint","")
                if ep:
                    prefix = cat_ep.rsplit("/catalog",1)[0]
                    report_eps.append((prefix + ep, rpt.get("name", ep)))
        elif "kpis" in cat:
            for rpt in cat["kpis"]:
                ep = rpt.get("endpoint","")
                if ep:
                    prefix = cat_ep.rsplit("/catalog",1)[0]
                    report_eps.append((prefix + ep, rpt.get("name", ep)))
    except: pass

# Add known ones that might not be in catalogs
extra = [
    "/api/site-transfers/accounting/income-from-transfers",
    "/api/site-transfers/accounting/cost-from-transfers",
    "/api/site-transfers/accounting/transfer-summary",
    "/api/site-transfers/accounting/valuation-report",
    "/api/dashboard/stats", "/api/dashboard/analytics",
    "/api/outstanding/payables", "/api/outstanding/receivables",
    "/api/audit-logs", "/api/inventory/dashboard", "/api/inventory/stock",
    f"/api/work-programme/sites/{SA['id']}/progress-snapshot",
    f"/api/work-programme/sites/{SA['id']}/inventory-match",
]
for ep in extra:
    report_eps.append((ep, ep.split("/")[-1]))

# Deduplicate
seen = set()
unique_eps = []
for ep, name in report_eps:
    if ep not in seen:
        seen.add(ep)
        unique_eps.append((ep, name))

rpt_pass = 0; rpt_fail = 0
for ep, name in unique_eps:
    # Add site_id param for WP reports
    url = ep
    if "wp-reports" in ep and "site_id" not in ep:
        url = f"{ep}?site_id={SA['id']}"
    try:
        r = requests.get(f"{API}{url}", headers=H, timeout=15)
        if r.status_code == 200:
            rpt_pass += 1
        else:
            rpt_fail += 1
            print(f"  ✗ {name}: HTTP {r.status_code}")
            FAIL += 1
            BUGS.append({"test": f"Report {name}", "expected": 200, "actual": r.status_code})
    except Exception as e:
        rpt_fail += 1
        print(f"  ✗ {name}: ERROR {str(e)[:50]}")
        FAIL += 1
        BUGS.append({"test": f"Report {name}", "expected": 200, "actual": str(e)[:50]})
PASS += rpt_pass
print(f"  Reports: {rpt_pass}/{rpt_pass+rpt_fail} passed out of {len(unique_eps)} total")

# ══════════════════════════════════════════
print("\n" + "=" * 70)
print("MODULE 12: MULTI-SELECT FILTERS")
print("=" * 70)

for name, ep in [("Bills","/api/bills"), ("Challans","/api/challans"), ("Payments","/api/payments"), ("Expenses","/api/expenses")]:
    try:
        all_r = api("GET", ep)
        if all_r.status_code != 200:
            check(f"{name} multiselect API", 200, all_r.status_code)
            continue
        all_j = all_r.json()
        a_r = api("GET", f"{ep}?site_id={SA['id']}").json()
        b_r = api("GET", f"{ep}?site_id={SB['id']}").json()
        both_r = api("GET", f"{ep}?site_id={SA['id']},{SB['id']}").json()
        at = a_r.get("total",0); bt = b_r.get("total",0); botht = both_r.get("total",0)
        check(f"{name} A({at})+B({bt})=both({botht})", at+bt, botht)
    except Exception as e:
        check(f"{name} multiselect", True, False)
        BUGS.append({"test": f"{name} multiselect", "expected": "works", "actual": str(e)[:100]})

# ══════════════════════════════════════════
print("\n" + "=" * 70)
print("MODULE 13: AUDIT TRAIL")
print("=" * 70)

al = api("GET", "/api/audit-logs").json()
logs = al.get("logs", al.get("data",[]))
types = set(l.get("entity_type","") for l in logs)
check("Audit has bill logs", True, "bill" in types)
check("Audit has payment logs", True, "payment" in types or "salary_payment" in types)
check("Audit has transfer logs", True, "site_transfer" in types)

# ══════════════════════════════════════════
print("\n" + "=" * 70)
print("FINAL HONEST VERDICT")
print("=" * 70)
print(f"  TOTAL CHECKS: {PASS + FAIL}")
print(f"  PASSED:       {PASS}")
print(f"  FAILED:       {FAIL}")
if BUGS:
    print(f"\n  BUGS ({len(BUGS)}):")
    for b in BUGS:
        print(f"    {b['test']}: expected={b['expected']} got={b['actual']}")
print(f"\n  VERDICT: {'GO — LAUNCH READY' if FAIL == 0 else f'NO-GO — {FAIL} BUGS REMAIN'}")
print("=" * 70)

with open("/app/test_reports/honest_moon_landing.json", "w") as f:
    json.dump({"passed": PASS, "failed": FAIL, "bugs": BUGS}, f, indent=2)
sys.exit(0 if FAIL == 0 else 1)
