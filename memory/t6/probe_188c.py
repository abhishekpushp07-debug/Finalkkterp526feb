import json, sys
sys.path.append("/app/backend/tests")
from auth_session_helper import BASE_URL, login_session

m = json.load(open("/app/test_reports/full175/manifest.json"))
a = m["masters"]["F175A"]["id"]
s = login_session("FU1750", "9017532522")
R = f"{BASE_URL}/api/simple-reports"
for p in ({}, {"site_ids": a}):
    j = s.get(f"{R}/company/money-summary", params={"date_from": "2026-01-01", "date_to": "2026-12-31", **p}, timeout=180).json()
    sm, sec = j["sections"]["summary"], j["sections"]
    print(p, j["report_contract"], "summary", sm)
    by = {}
    for r in sec["accounts"]:
        by.setdefault(r["account_type"], 0)
        by[r["account_type"]] += r["closing"]
    print("  account closing by type", by, "disabled", [(w.get("account"), w.get("closing")) for w in sec["disabled_wallets"]])
    fam = {}
    for r in sec["payables"]:
        fam[r["family"]] = fam.get(r["family"], 0) + r["amount"]
    print("  payable families", fam, "sum", round(sum(fam.values()), 2))
    print("  receivables", sum(r["amount"] for r in sec["receivables"]))
    print("  blocks", [(b["key"], b["amount"]) for b in sec["blocks"]])
    print("  account keys", sorted(sec["accounts"][0]))
