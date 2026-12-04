"""T1 cleanup: second checker approves the TEST source receipt row left in 2nd Opinion by the iter375 probe (so it never sits hidden in the banner)."""
import sys, time, uuid
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session

ROW = "3522da96-e633-446d-8630-f264247df898"
b = login_session("ST7301", "9111107304")
print(b.post(f"{BASE_URL}/api/checking/stock_transactions/{ROW}/open", json={"page_session_id": str(uuid.uuid4())}).status_code)
time.sleep(31)
r = b.post(f"{BASE_URL}/api/checking/stock_transactions/{ROW}/verify", json={"checked_status": "checked", "checkbox_confirmed": True, "comment": "TEST T1 cleanup approve"})
print(r.status_code, r.text[:200])
