# Startup repair helper (iter242): make a pending NI0901 sign-up, print its id and phone.
import random, requests
from dotenv import dotenv_values
BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
phone = "98" + "".join(random.choice("0123456789") for _ in range(8))
r = requests.post(f"{BASE}/api/auth/signup/employee", json={"company_code": "NI0901", "phone": phone, "name": "TEST_repair_pending"}, timeout=60)
print(r.status_code, r.json().get("user_id"), phone)
