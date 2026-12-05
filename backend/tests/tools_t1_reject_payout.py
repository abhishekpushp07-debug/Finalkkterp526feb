"""T1 helper (iter390): make one TEST bank payout on slip G and final-Reject it (for UI check). Not a pytest file."""
import time
import uuid

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY

API = f"{BASE_URL}/api"
owner = login_session("ST7301", "9111107301")
bank = owner.get(f"{API}/bank-accounts", params={"limit": 200}).json()["accounts"][0]["id"]
p = owner.post(f"{API}/salary-v2/payments", json={"slip_id": "b51d1ef4-0add-47f9-b113-41ec9b29dc05", "amount": 12, "payment_date": TODAY,
                                                  "payment_mode": "bank", "bank_account_id": bank, "remarks": "TEST T1 iter390 UI"}).json()["payment"]
print("PZ", p["id"], p.get("pay_no"))
for phone in ("9111107303", "9111107304"):
    s = login_session("ST7301", phone)
    print(s.post(f"{API}/checking/salary_payments/{p['id']}/open", json={"page_session_id": str(uuid.uuid4())}).status_code)
    time.sleep(31)
    r = s.post(f"{API}/checking/salary_payments/{p['id']}/verify", json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": "TEST T1 UI"})
    print(phone, r.status_code, r.text[:150])
