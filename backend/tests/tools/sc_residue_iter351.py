"""iter350: residue check + S1 supervisor (non-boss) view of subcontracts."""
import requests

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].rstrip("/")


def login(phone):
    r = requests.post(f"{BASE}/api/auth/login", json={"company_code": "ST7301", "phone": phone, "pin": "4643"}, timeout=60)
    print("login", phone, r.status_code, r.text[:200] if r.status_code != 200 else "")
    s = requests.Session()
    if r.status_code == 200:
        s.headers["Authorization"] = f"Bearer {r.json()['token']}"
        print("user", {k: r.json()["user"].get(k) for k in ("name", "is_owner", "is_super_admin")})
    return s


o = login("9111107301")
site = next(s for s in o.get(f"{BASE}/api/masters/site-works/sites", timeout=60).json()["sites"] if s["name"] == "TEST P13 Photo Site")
works = o.get(f"{BASE}/api/masters/site-works", params={"site_id": site["id"]}, timeout=60).json()["works"]
print("residue works", [w["name"] for w in works if "i351" in w["name"]])
st = o.get(f"{BASE}/api/work-programme/sites/{site['id']}/stages", timeout=60).json()
st = st if isinstance(st, list) else st.get("stages", [])
print("residue stages", [s["stage_name"] for s in st if "i351" in s["stage_name"]])
print("all works", [(w["name"], w.get("wp_state")) for w in works])
th = o.get(f"{BASE}/api/labour-register/subcontracts/site/{site['id']}", timeout=60).json()["thekas"]
print("live thekas on site", [(t["party_name"], t["work_name"]) for t in th])

sup = login("9111107302")
ss = sup.get(f"{BASE}/api/masters/site-works/sites", timeout=60)
print("sup sites", ss.status_code, [(s["name"], s["id"]) for s in ss.json().get("sites", [])] if ss.status_code == 200 else ss.text[:200])
for s in (ss.json().get("sites", []) if ss.status_code == 200 else []):
    r = sup.get(f"{BASE}/api/labour-register/subcontracts/site/{s['id']}", timeout=60)
    print("sup view", s["name"], r.status_code, r.text[:300])
r = sup.get(f"{BASE}/api/labour-register/subcontracts/site/{site['id']}", timeout=60)
print("sup other site", r.status_code, r.text[:200])
