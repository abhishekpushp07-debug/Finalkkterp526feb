import requests
from dotenv import dotenv_values

base = dotenv_values('/app/frontend/.env')['REACT_APP_BACKEND_URL'].rstrip('/')
payload = {"company_code": "ZZ9999", "phone": "9999999999"}
statuses = []
for _ in range(6):
    r = requests.post(f"{base}/api/auth/login", json=payload, timeout=20)
    statuses.append(r.status_code)
print(statuses)
