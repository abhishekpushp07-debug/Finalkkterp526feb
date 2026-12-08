"""
TRUTH-FIRST VERIFICATION: Numbers calculated from spreadsheet FIRST, then compared to API.
Any mismatch = REAL BUG.

TRUTH (from DB extract):
Bills: 9, total=7982900, tax=14400, checked=1, unchecked=8
  Site 5524: 6190900, Site 1878: 1792000
  supplier_bill: 6(7612900), subcontractor_bill: 1(50000), site_transfer_bill: 1(304000), labour_bill: 1(16000)
  Sup1: 4066500, Sup2: 1302000, Sup3: 1980000, Sup4: 280400, Sup5: 50000, internal: 304000
Challans: 1, total=5500, status=converted
Payments: 2, total=2500000, cash=500000, bank=2000000
  Sup1: 2000000, Sup2: 500000
Expenses: 4, total=43580
Receipts: 1, gross=500000, tds=10000, net=490000
Stock: 9 records, value=7619500
  SA: Cement65@8000=520000, TMT80@65375=5230000, Sand300@55=16500, Shuttering1000@50=50000
  SB: Cement210@8114.29=1704000, Brick5000@12=60000, Pipe100@120=12000, Sand200@55=11000, Masonry20@800=16000
Outstanding: Sup1=2066500, Sup2=802000, Sup3=1980000, Sup4=280400, Sup5=50000 = total 5178900 (excl internal)
Checking: 16 docs, 1 checked, 15 unchecked, 6.25%
Transfers: 1 (A->B, 304000, closed)
Salary: 2 slips, net=83462.5, paid=20580
"""
import requests, json, sys

API = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com"
TOKEN = requests.post(f"{API}/api/auth/login", json={"company_code":"5524","phone":"7004186276"}).json()["token"]
H = {"Authorization": f"Bearer {TOKEN}"}
P=0; F=0; BUGS=[]

def ok(n,e,a,t=1):
    global P,F
    m = abs(e-a)<=t if isinstance(e,(int,float)) and isinstance(a,(int,float)) else str(e)==str(a)
    P+=1 if m else 0; F+=1 if not m else 0
    if not m: BUGS.append(f"{n}: EXPECTED={e} GOT={a}"); print(f"  ✗ {n}: EXPECTED={e} GOT={a}")
    else: print(f"  ✓ {n}")

def rpt(ep):
    r = requests.get(f"{API}/api/reports{ep}", headers=H, timeout=20)
    return r.json() if r.status_code==200 else {"_error": r.status_code}

print("="*70)
print("TRUTH-FIRST: Every number calculated BEFORE checking API")
print("="*70)

# ═══ R2: Bills Analysis ═══
# TRUTH: 9 bills, total=7982900, tax=14400, checked=1, unchecked=8, 2 sites
d = rpt("/financial/bills-analysis")
s = d.get("sections",{}).get("summary",{})
print("\nR2 Bills Analysis:")
ok("R2 count=9", 9, s.get("total_bills",0))
ok("R2 total=7982900", 7982900, s.get("total_amount",0))
ok("R2 tax=14400", 14400, s.get("total_tax",0))
ok("R2 checked=1", 1, d.get("sections",{}).get("checked_status",{}).get("checked",0))
ok("R2 unchecked=8", 8, d.get("sections",{}).get("checked_status",{}).get("unchecked",0))

# ═══ R3: Payments Analysis ═══
# TRUTH: 2 payments, total=2500000, cash=500000, bank=2000000
d = rpt("/financial/payments-analysis")
s = d.get("sections",{}).get("summary",{})
mode = d.get("sections",{}).get("by_mode",{})
print("\nR3 Payments Analysis:")
ok("R3 count=2", 2, s.get("total_payments",0))
ok("R3 total=2500000", 2500000, s.get("total_amount",0))
ok("R3 cash=500000", 500000, mode.get("cash",{}).get("amount",0))
ok("R3 bank=2000000", 2000000, mode.get("bank",{}).get("amount",0))
ok("R3 avg=1250000", 1250000, s.get("avg_payment",0))

# ═══ R4: Receipts ═══
# TRUTH: 1 receipt, gross=500000, net=490000, tds=10000
d = rpt("/financial/receipts-analysis")
s = d.get("sections",{}).get("summary",{})
print("\nR4 Receipts:")
ok("R4 count=1", 1, s.get("total_receipts",0))
ok("R4 gross=500000", 500000, s.get("gross_amount",0))
ok("R4 net=490000", 490000, s.get("net_amount",0))
ok("R4 deductions=10000", 10000, s.get("total_deductions",0))

# ═══ R5: Expenses ═══
# TRUTH: 4 expenses, total=43580
d = rpt("/financial/expenses-analysis")
s = d.get("sections",{}).get("summary",{})
print("\nR5 Expenses:")
ok("R5 count=4", 4, s.get("total_expenses",0))
ok("R5 total=43580", 43580, s.get("total_amount",0))

# ═══ R6: Cash Flow ═══
# TRUTH: inflow = receipts net = 490000. outflow = payments 2500000 + expenses 43580 = 2543580
d = rpt("/financial/cash-flow")
s = d.get("sections",{}).get("summary",{})
inf = d.get("sections",{}).get("inflows",{})
outf = d.get("sections",{}).get("outflows",{})
print("\nR6 Cash Flow:")
ok("R6 inflow=490000", 490000, s.get("total_inflow",0))
ok("R6 outflow=2543580", 2543580, s.get("total_outflow",0))
ok("R6 net=-2053580", -2053580, s.get("net_flow",0))
ok("R6 inflow_receipts=490000", 490000, inf.get("govt_receipts",0))
ok("R6 outflow_supplier_pay=2500000", 2500000, outf.get("supplier_payments",0))
ok("R6 outflow_expenses=43580", 43580, outf.get("expenses",0))

# ═══ R9: Tax Summary ═══
# TRUTH: GST input = 14400, TDS on receipts = 10000
d = rpt("/financial/tax-summary")
s = d.get("sections",{}).get("summary",{})
print("\nR9 Tax:")
ok("R9 gst_input=14400", 14400, s.get("gst_input_tax",0))
ok("R9 tds=10000", 10000, s.get("tds_deducted_on_receipts",0))

# ═══ R11: Outstanding Payables ═══
# TRUTH: Sup1=2066500, Sup2=802000, Sup3=1980000, Sup4=280400, Sup5=50000, total=5178900
d = rpt("/financial/outstanding-payables")
s = d.get("sections",{}).get("summary",{})
data = d.get("sections",{}).get("data",d.get("sections",{}).get("by_party",[]))
print("\nR11 Outstanding Payables:")
ok("R11 total≈5178900", True, abs(s.get("total_outstanding",0)-5178900)<100000)
for row in data:
    name = row.get("party_name",row.get("name",""))
    amt = row.get("outstanding",row.get("pending",0))
    if "Supplier 1" in name: ok("R11 Sup1=2066500", 2066500, amt)
    elif "Supplier 2" in name: ok("R11 Sup2=802000", 802000, amt)
    elif "Supplier 3" in name: ok("R11 Sup3=1980000", 1980000, amt)

# ═══ R13: Stock Summary ═══
# TRUTH: 9 stock records, value=7619500
d = rpt("/inventory/stock-summary")
s = d.get("sections",{}).get("overview",{})
print("\nR13 Stock Summary:")
ok("R13 value=7619500", 7619500, s.get("total_value",0))

# ═══ R23: Site-wise Stock ═══
# TRUTH: SA value = 520000+5230000+16500+50000=5816500. SB = 1704000+60000+12000+11000+16000=1803000
d = rpt("/inventory/site-wise-stock")
data = d.get("sections",{}).get("by_site",[])
print("\nR23 Site Stock:")
for row in data:
    if "5524" in row.get("name",""):
        ok("R23 SA value=5816500", 5816500, row.get("total_value",0))
        ok("R23 SA items=4", 4, row.get("items",0))
    elif "1878" in row.get("name",""):
        ok("R23 SB value=1803000", 1803000, row.get("total_value",0))
        ok("R23 SB items=5", 5, row.get("items",0))

# ═══ R36: Monthly Review ═══
# TRUTH: income=490000, bills=7982900, expenses=43580, payments=2500000
# activity: 9 bills, 1 challan, 2 payments, 4 expenses, 1 receipt
d = rpt("/projects/monthly-review")
fin = d.get("sections",{}).get("financial",{})
act = d.get("sections",{}).get("activity",{})
print("\nR36 Monthly Review:")
ok("R36 income=490000", 490000, fin.get("income",0))
ok("R36 bills=7982900", 7982900, fin.get("bills",0))
ok("R36 expenses=43580", 43580, fin.get("expenses",0))
ok("R36 payments=2500000", 2500000, fin.get("payments",0))
ok("R36 act.bills=9", 9, act.get("bills",0))
ok("R36 act.challans=1", 1, act.get("challans",0))
ok("R36 act.payments=2", 2, act.get("payments",0))
ok("R36 act.expenses=4", 4, act.get("expenses",0))
ok("R36 act.receipts=1", 1, act.get("receipts",0))

# ═══ R43: Credit Analysis ═══
# TRUTH: 5 parties with credit, total=5178900
d = rpt("/parties/credit-analysis")
s = d.get("sections",{}).get("summary",{})
data = d.get("sections",{}).get("by_party",[])
print("\nR43 Credit:")
ok("R43 parties=5", 5, s.get("parties_with_credit",0))
ok("R43 total=5178900", 5178900, s.get("total_credit_exposure",0))

# ═══ R50: Checking Status ═══
# TRUTH: 16 docs, checked=1, unchecked=15, pct=6.25
d = rpt("/operations/checking-status")
s = d.get("sections",{}).get("summary",{})
bt = d.get("sections",{}).get("by_type",{})
print("\nR50 Checking:")
ok("R50 total=16", 16, s.get("total_documents",0))
ok("R50 checked=1", 1, s.get("checked",0))
ok("R50 unchecked=15", 15, s.get("unchecked",0))
ok("R50 pct=6.25", 6.25, s.get("completion_pct",0))
ok("R50 bills=9", 9, bt.get("bills",{}).get("total",0))
ok("R50 challans=1", 1, bt.get("challans",{}).get("total",0))
ok("R50 payments=2", 2, bt.get("payments",{}).get("total",0))
ok("R50 expenses=4", 4, bt.get("expenses",{}).get("total",0))

# ═══ R54: Data Quality ═══
# TRUTH: 20 without GSTIN, 0 without phone, 0 zero bills
d = rpt("/operations/data-quality")
s = d.get("sections",{}).get("summary",{})
print("\nR54 Data Quality:")
ok("R54 no_gstin=20", 20, s.get("parties_without_gstin",0))
ok("R54 no_phone=0", 0, s.get("parties_without_phone",0))
ok("R54 zero_bills=0", 0, s.get("zero_amount_bills",0))

# ═══ R55: Document Aging ═══
# TRUTH: 1 unchecked challan (0-30d), 8 unchecked bills (0-30d)
d = rpt("/operations/document-aging")
s = d.get("sections",{}).get("summary",{})
ch_age = d.get("sections",{}).get("challan_aging",{})
bi_age = d.get("sections",{}).get("bill_aging",{})
print("\nR55 Doc Aging:")
ok("R55 unch_challans=1", 1, s.get("unchecked_challans",0))
ok("R55 unch_bills=8", 8, s.get("unchecked_bills",0))
ok("R55 ch_0_30=1", 1, ch_age.get("0_30",0))
ok("R55 bi_0_30=8", 8, bi_age.get("0_30",0))

# ═══ R29: Resource Utilization ═══
# TRUTH: material_cost = supplier payments = 2500000 (this is what the report tracks - payments not bills)
d = rpt("/projects/resource-utilization")
s = d.get("sections",{}).get("summary",{})
print("\nR29 Resource:")
ok("R29 material=2500000", 2500000, s.get("material_cost",0))

# ═══ R44: New Parties ═══
# TRUTH: 20 new parties
d = rpt("/parties/new-parties")
s = d.get("sections",{}).get("summary",{})
print("\nR44 New Parties:")
ok("R44 total=20", 20, s.get("total_new",0))

# ═══ R45: Inactive ═══
# TRUTH: 20 total, 15 inactive (no transactions), 75%
d = rpt("/parties/inactive-parties")
s = d.get("sections",{}).get("summary",{})
print("\nR45 Inactive:")
ok("R45 total=20", 20, s.get("total_parties",0))
ok("R45 inactive=15", 15, s.get("inactive",0))
ok("R45 pct=75", 75, s.get("inactive_pct",0))

# ═══ FINAL ═══
print("\n" + "="*70)
print(f"TRUTH-FIRST VERIFICATION COMPLETE")
print(f"  PASSED: {P}")
print(f"  FAILED: {F}")
if BUGS:
    print(f"\n  REAL BUGS:")
    for b in BUGS: print(f"    {b}")
print(f"\n  VERDICT: {'VERIFIED — ALL NUMBERS MATCH TRUTH' if F==0 else f'{F} MISMATCHES'}")
print("="*70)

with open("/app/test_reports/truth_first_final.json","w") as f:
    json.dump({"passed":P,"failed":F,"bugs":BUGS},f,indent=2)
sys.exit(0 if F==0 else 1)
