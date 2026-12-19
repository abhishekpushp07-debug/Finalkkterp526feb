"""Read-only self-check for R-BUG-637/638/647: expense.summary opens keep ISO days and the chosen site."""
import sys

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session

B = [line.split("=", 1)[1].strip() for line in open("/app/frontend/.env") if line.startswith("REACT_APP_BACKEND_URL")][0]
V = f"{B}/api/owner-app/v1"
s = login_session("ST7301", "9111107301")


def opens(j):
    bl = [*j.get("blocks", []), *(x for e in j.get("entities", []) for x in e.get("blocks", []))]
    return [(i["label"], i.get("open")) for x in bl if x and x.get("type") == "tiles" for i in x["items"] if "open" in i and i["label"] in ("Daily kharch", "Loan interest", "P2 commission")]


j = s.get(f"{V}/reports/expense.summary", timeout=120).json()
print("all history", opens(j))
for label, link in opens(j):
    if link:
        r = s.get(f"{V}/reports/{link['report']}", params=link["params"], timeout=120)
        print("  open", link["report"], r.status_code)
cs = s.get(f"{V}/reports/current-status", timeout=120).json()
site = next(e.get("id") or e.get("key") for e in cs.get("entities", []) if (e.get("id") or e.get("key")) not in (None, "company"))
print("site", site)
j = s.get(f"{V}/reports/expense.summary", params={"sites": site, "date_from": "2026-04-01", "date_to": "2026-12-19"}, timeout=120).json()
print("one site", opens(j))
for label, link in opens(j):
    if link:
        r = s.get(f"{V}/reports/{link['report']}", params=link["params"], timeout=120)
        print("  open", link["report"], r.status_code, (r.json().get("applied") or {}).get("filters", [])[:2])
