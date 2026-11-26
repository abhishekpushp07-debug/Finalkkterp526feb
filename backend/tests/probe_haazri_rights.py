"""Helper probe: what non-LR-right users can read from haazri endpoints."""
from auth_session_helper import BASE_URL, login_session

LR = f"{BASE_URL}/api/labour-register"
for phone in ("9111107303", "9111107302"):
    s = login_session("ST7301", phone)
    print(phone, "entries:", s.get(f"{LR}/entries").status_code, "report:", s.get(f"{LR}/contractor-report", params={"month": "2026-11"}).status_code)
    c = s.get(f"{LR}/haazri/contacts")
    print("  contacts:", c.status_code, (c.text[:300] if c.status_code == 200 else c.text[:120]))
    t = s.get(f"{LR}/haazri/today")
    print("  today:", t.status_code, t.text[:300])
    print("  alert:", s.get(f"{LR}/haazri-alert").status_code)
