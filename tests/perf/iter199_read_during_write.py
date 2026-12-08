import requests, uuid, threading, time, collections
B = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/api"
h = {"Authorization": "Bearer " + requests.post(f"{B}/auth/login", json={"company_code": "PE9301", "phone": "9093010001"}).json()["token"]}
SITE, PARTY = "a7dea39b-f68a-48a4-9c75-ddb32e70d5c5", "a641eaf2-3b39-4525-b14d-b94f3dc5140f"
pay = {"payment_date": "2026-11-10", "payment_type": "supplier", "party_id": PARTY, "party_type": "supplier", "site_id": SITE,
       "is_cash": True, "amount": 1, "reference_no": "TEST_iter199_mix", "remarks": "TEST_iter199 mix"}
stats = collections.Counter(); stop = time.time() + 6
def reader(p):
    while time.time() < stop:
        r = requests.get(B + p, headers=h, timeout=60); stats[(p, r.status_code)] += 1
def writer():
    for _ in range(4):
        r = requests.post(B + "/payments", headers={**h, "Idempotency-Key": str(uuid.uuid4())}, json=pay, timeout=60); stats[("POST", r.status_code)] += 1
        time.sleep(0.5)
ts = [threading.Thread(target=reader, args=(p,)) for p in ["/dashboard/stats", "/dashboard/company-report/current_status_v1", "/bills"]] + [threading.Thread(target=writer)]
[t.start() for t in ts]; [t.join() for t in ts]
for k, v in sorted(stats.items()): print(k, v)
