import sys, json
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session
s = login_session("FU1750", "9017532522")
for k in ["expense-register", "bank-book", "checking-summary"]:
    d = s.get(f"{BASE_URL}/api/reports/{k}", timeout=120).json()
    print(k, json.dumps({kk: (vv if not isinstance(vv, (list, dict)) else f"{type(vv).__name__}[{len(vv)}]") for kk, vv in d.items()})[:600])
