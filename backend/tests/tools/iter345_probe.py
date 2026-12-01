"""Iteration 345 probe: service-category history latest event values; other checking kinds detail shape."""
import os
import requests

B = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")


def login(phone):
    r = requests.post(f"{B}/api/auth/login", json={"company_code": "ST7301", "phone": phone, "pin": "4643"}, timeout=60)
    s = requests.Session(); s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


o = login("9111107301")
r = o.get(f"{B}/api/global-audit/record", params={"module": "item_categories", "record_id": "5c525736-70e5-44d3-8f9d-2ca3078be13e"}, timeout=60).json()
for e in r["events"][:3]:
    print("event", e["action"], sorted((e.get("new_values") or e.get("old_values") or {}).keys())[:12])
c = login("9111107303")
allp = c.get(f"{B}/api/checking/pending", timeout=60).json()
mods = {}
for e in allp.get("entries", []):
    m = e.get("module") or e.get("entity_type") or e.get("type")
    mods.setdefault(m, e)
print("modules pending:", list(mods)[:30])
for m, e in mods.items():
    if m in ("challans", "bills", "payments", None):
        continue
    d = c.get(f"{B}/api/checking/{m}/{e['id']}/detail", timeout=60)
    if d.status_code != 200:
        print(m, d.status_code, d.text[:150]); continue
    j = d.json()
    print(m, "fields:", [f["label"] for f in j.get("fields", [])][:6], "more:", len(j.get("more", [])))
