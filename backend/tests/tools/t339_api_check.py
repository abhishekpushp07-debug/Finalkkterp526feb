# Read-only API cross-check for iteration 339 (Total Party Dues bill TDS) via public URL
import os, sys
sys.path.insert(0, "/app/backend")
from tests.auth_session_helper import login_session

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].rstrip("/") + "/api"


def run(code, phone):
    s = login_session(code, phone)
    print("=====", code)
    k = s.get(f"{BASE}/simple-reports/company/detailed-analysis", timeout=90).json()["kpis"]
    for x in k:
        if x.get("group") == "Dues":
            print(x["no"], x["label"], x["value"], "|", x.get("details", {}).get("formula"))
    d = s.get(f"{BASE}/simple-reports/company/total-party-dues", timeout=90).json()
    print("GRAND", d["grand_total"])
    for t in d["party_types"]:
        print(" TYPE", t["party_type"], t["subtotal"])
        for ind in t["individuals"]:
            if ind["subtotal"]["tds_total"]:
                print("   TDS party", ind["party_id"], ind.get("party_name") or ind.get("name"), ind["subtotal"])
    book = s.get(f"{BASE}/dues-advance-book", timeout=90).json()
    for t in book["types"]:
        for p in t["parties"]:
            if "P10" in p.get("name", "") or "ld73" in p.get("name", "") or "hz88250" in p.get("name", ""):
                print("  BOOK", p.get("type"), p.get("name"), p.get("balance"))
    dd = s.get(f"{BASE}/simple-reports/kpi-drilldown", params={"type": "dues_by_type", "party_type": "supplier"}, timeout=90).json()
    print(" supplier drill cols", [c["key"] for c in dd["columns"]], "grand", dd["grand_totals"])
    print(" formula", dd.get("formula"))
    for g in dd["groups"]:
        if "P10" in str(g.get("label", "")) or "P10" in str(g.get("title", "")):
            print("  P10 group", {kk: v for kk, v in g.items() if kk != "rows"}, g["rows"][0])


run("ST7301", "9111107301")
run("WA2606", "9111102606")
