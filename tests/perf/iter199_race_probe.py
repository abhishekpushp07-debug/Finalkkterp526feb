import requests, uuid, concurrent.futures as cf
B = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/api"
h = {"Authorization": "Bearer " + requests.post(f"{B}/auth/login", json={"company_code": "PE9301", "phone": "9093010001"}).json()["token"]}
SITE, PARTY = "a7dea39b-f68a-48a4-9c75-ddb32e70d5c5", "a641eaf2-3b39-4525-b14d-b94f3dc5140f"
def body(a):
    return {"bill_date": "2026-11-10", "bill_type": "supplier_bill", "party_id": PARTY, "party_type": "supplier", "site_id": SITE,
            "line_items": [{"item_name": "TEST_iter199 race", "track_inventory": False, "quantity": 1, "rate": a, "amount": a, "total_amount": a}],
            "subtotal": a, "grand_total": a, "remarks": "TEST_iter199 race"}
def cnt():
    return requests.get(f"{B}/bills", headers=h, params={"limit": 1}).json()["total"]
def go(key, a):
    r = requests.post(f"{B}/bills", headers={**h, "Idempotency-Key": key}, json=body(a), timeout=120)
    j = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    return r.status_code, (j.get("bill") or {}).get("id") or (j.get("bill") or {}).get("bill_no") or str(j)[:120], (j.get("bill") or {}).get("bill_no")
c0 = cnt()
k = str(uuid.uuid4())
with cf.ThreadPoolExecutor(4) as ex:
    res = list(ex.map(lambda _: go(k, 2), range(4)))
print("same-key race", res, "delta", cnt() - c0)
c1 = cnt()
with cf.ThreadPoolExecutor(5) as ex:
    res = list(ex.map(lambda i: go(str(uuid.uuid4()), 1), range(5)))
print("diff-key concurrent", [(r[0], r[2]) for r in res], "delta", cnt() - c1, "unique nos", len({r[2] for r in res if r[2]}))
