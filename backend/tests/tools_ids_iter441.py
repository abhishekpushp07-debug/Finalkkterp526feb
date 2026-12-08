# iter441 helper (not collected): READ-ONLY GETs to find one id per detail page for UI smoke
import sys
sys.path.insert(0, "/app/backend")
from tests.auth_session_helper import BASE_URL, login_session

s = login_session("ST7301", "9111107301")


def first(path, keys=("items", "data", "results", "bills", "challans", "payments", "deals", "wallets", "stages", "rows")):
    r = s.get(f"{BASE_URL}/api/{path}", timeout=60)
    if r.status_code != 200:
        return f"HTTP{r.status_code}"
    d = r.json()
    if isinstance(d, dict):
        for k in keys:
            if isinstance(d.get(k), list) and d[k]:
                d = d[k]
                break
    if isinstance(d, list) and d:
        x = d[0]
        return x.get("id") or x.get("deal_id") or x.get("wallet_id") or str(list(x.keys())[:8])
    return f"empty {str(d)[:120]}"


for p in ["bills?limit=1", "challans?limit=1", "payments?limit=1", "sites", "p2/deals", "roznamcha/wallets",
          "work-programme/stages?limit=1", "items?limit=1", "expenses?limit=1"]:
    print(p, "->", first(p))
