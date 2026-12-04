"""Iter 364 UI prep: log in the ST7301/WA2606 people once (paced), save tokens, make 2 TEST Rs1 challans as S1 Site Supervisor."""
import json, sys, time
from datetime import datetime, timedelta, timezone
sys.path.insert(0, "/app/backend/tests")
import requests
from auth_session_helper import BASE_URL, preview_pin

PEOPLE = [("ST7301", "9111107302"), ("ST7301", "9111107303"), ("ST7301", "9111107304"), ("ST7301", "9111107301"), ("WA2606", "9111102607")]
TODAY = (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).date().isoformat()
SITE, PARTY, ITEM = "4784f552-7518-428b-9b16-f7ef423f3cf7", "101cb9b7-5fcb-400c-b10c-8235692b0de5", "7d4d4673-4456-48fe-b346-6f8f71e133a4"
out = {"tokens": {}, "made": []}
for code, phone in PEOPLE:
    for _ in range(5):
        r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": code, "phone": phone, "pin": preview_pin()})
        if r.status_code == 429:
            time.sleep(10); continue
        break
    print(code, phone, r.status_code)
    tok = r.json().get("token") or r.json().get("access_token")
    out["tokens"][phone] = tok
    time.sleep(9.5)
tag = f"ui{int(time.time()) % 100000}"
h = {"Authorization": f"Bearer {out['tokens']['9111107302']}"}
for n in (1, 2):
    body = {"challan_date": TODAY, "site_id": SITE, "party_id": PARTY, "company_challan_no": f"TEST {tag}-{n}", "remarks": f"TEST second opinion {tag}",
            "line_items": [{"item_id": ITEM, "item_name": "S1 Cement 53 230741", "unit": "bag230741", "quantity": 1, "rate": 1, "amount": 1}],
            "total_amount": 1, "grand_total": 1}
    r = requests.post(f"{BASE_URL}/api/challans", json=body, headers=h)
    print("challan", r.status_code, r.text[:200])
    c = r.json().get("challan") or r.json()
    out["made"].append({"id": c.get("id"), "no": body["company_challan_no"], "num": c.get("challan_number")})
json.dump(out, open("/tmp/so_prep.json", "w"))
print(json.dumps(out["made"]))
