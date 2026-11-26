"""Helper: ST7301 open (unbilled active) register entries + enabled haazri contacts."""
from auth_session_helper import BASE_URL, login_session

s = login_session("ST7301", "9111107301")
LR = f"{BASE_URL}/api/labour-register"
open_ = s.get(f"{LR}/entries", params={"status": "active", "billed": "false"}).json()["entries"]
print("open entries:", [(e["entry_no"], e["party_name"], e["entry_date"]) for e in open_])
c = s.get(f"{LR}/haazri/contacts").json()
print("enabled:", [(x["site_name"], x["contact"].get("enabled")) for x in c["sites"]])
print("employees:", [(p["name"], p["phone"], p["site_ids"]) for p in c["employees"]])
print("alert:", s.get(f"{LR}/haazri-alert").json())
