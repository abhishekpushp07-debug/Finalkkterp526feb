import sys, json
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY
API = f"{BASE_URL}/api"
LOAN = "5486805c-fd8c-46f2-9789-f9874e6a9669"
o = login_session("ST7301", "9111107301")
loan = o.get(f"{API}/loans-v2/{LOAN}").json()
print(json.dumps(loan.get("stats"), indent=0)[:800])
l = loan.get("loan") or loan
print({k: l.get(k) for k in ("loan_no", "party_id", "lender_party_id", "lender_id", "interest_contract_version", "bank_account_id", "site_id")})
banks = o.get(f"{API}/bank-accounts", params={"limit": 200}).json()["accounts"]
print([(b["id"], b.get("bank_name")) for b in banks][:3])
bb = o.get(f"{API}/source-reports/bank-book", params={"bank_account_id": banks[0]["id"], "from_date": TODAY, "to_date": TODAY})
print(bb.status_code, list(bb.json().keys()))
lines = bb.json().get("lines") or bb.json().get("rows") or []
print(len(lines), lines[-1] if lines else None)
pid = l.get("party_id") or l.get("lender_party_id")
led = o.get(f"{API}/ledgers/{pid}", params={"from_date": TODAY, "to_date": TODAY})
print(led.status_code, list(led.json().keys()))
ents = led.json().get("entries") or led.json().get("rows") or []
print(len(ents), ents[-1] if ents else None)
rz = o.get(f"{API}/reports/roznamcha", params={"from_date": TODAY, "to_date": TODAY})
print(rz.status_code, str(rz.json())[:600])
w = o.get(f"{API}/roznamcha/wallets/6a1cab7b-4948-4cc7-8121-d01a2a8f6c70")
print(w.status_code, str(w.json())[:400])
