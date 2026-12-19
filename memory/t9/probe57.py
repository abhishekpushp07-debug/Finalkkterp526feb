"""5.7 read-only probe on ST7301 (Owner): marks, as_of, changed labels, website = phone checks for the changed reports."""
import json
import sys

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session

B = [line.split("=", 1)[1].strip() for line in open("/app/frontend/.env") if line.startswith("REACT_APP_BACKEND_URL")][0]
V = f"{B}/api/owner-app/v1"
s = login_session("ST7301", "9111107301")
IDS = ["expense.summary", "register.loans", "register.fd-bg", "salary.staff-ledger-summary", "salary.site-cost-summary", "subcontract.report", "stock-ledger",
       "full.projects.site-performance", "quick.suppliers.due-summary", "full.operations.approval-workflow", "full.operations.exception-report", "loan-interest",
       "company-insights", "total-party-dues", "current-status", "quick.people.party-summary"]


def blocks(j):
    return [*j.get("blocks", []), *(x for e in j.get("entities", []) for x in e.get("blocks", []))]


for rid in IDS:
    j = s.get(f"{V}/reports/{rid}", timeout=180).json()
    bl = [x for x in blocks(j) if x]
    heroes = [c["key"] for x in bl if x.get("type") == "table" for c in x["columns"] if c.get("hero")]
    hero_tiles = [i["label"] for x in bl if x.get("type") == "tiles" for i in x["items"] if i.get("hero")]
    opens = [(i["label"], (i.get("open") or {}).get("report")) for x in bl if x.get("type") == "tiles" for i in x["items"] if i.get("open")]
    topens = [(x["title"], x["open"]["report"]) for x in bl if x.get("type") == "table" and x.get("open")]
    chk = s.get(f"{V}/check/{rid}", timeout=240).json()
    print(rid, "| as_of", j.get("as_of"), "| hero", heroes[:4], hero_tiles[:3], "| open", len(opens), topens[:2], "| check", chk.get("ok", chk.get("pass")), str(chk)[:120] if not chk.get("ok") else "")
    if rid in ("expense.summary", "salary.site-cost-summary", "salary.staff-ledger-summary", "loan-interest", "subcontract.report", "stock-ledger", "full.operations.approval-workflow"):
        print("   tiles", [(i["label"], i.get("value")) for x in bl if x.get("type") == "tiles" for i in x["items"]][:16])
    if rid in ("register.loans", "register.fd-bg"):
        print("   cols", [[c["label"] for c in x["columns"]][:9] for x in bl if x.get("type") == "table"][:1])
    if rid == "full.projects.site-performance":
        print("   margins", [[r.get("margin") for r in x.get("rows", [])][:8] for x in bl if x.get("type") == "table"][:2])
    if rid == "quick.suppliers.due-summary":
        print("   counts", [(i["label"], i.get("kind"), i.get("value")) for x in bl if x.get("type") == "tiles" for i in x["items"] if "count" in i["label"].lower()][:4])
print(json.dumps(s.get(f"{V}/reports/expense.summary", timeout=120).json().get("as_of")))
