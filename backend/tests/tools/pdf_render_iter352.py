"""iter352: render the Foundation theka sheet + a big synthetic theka (in-process) to PNG for a visual check."""
import asyncio
import io
import sys

import fitz
import requests

sys.path.insert(0, "/app/backend")
from subcontract_pdf import theka_pdf  # noqa: E402

BASE = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0]
r = requests.post(f"{BASE}/api/auth/login", json={"company_code": "ST7301", "phone": "9111107301", "pin": "4643"}, timeout=60)
s = requests.Session()
s.headers["Authorization"] = f"Bearer {r.json()['token']}"
site = next(x for x in s.get(f"{BASE}/api/masters/site-works/sites").json()["sites"] if x["name"] == "TEST P13 Photo Site")
t = next(t for t in s.get(f"{BASE}/api/labour-register/subcontracts/site/{site['id']}").json()["thekas"] if t["work_name"] == "TEST WP 7F2B Foundation")
pdf = s.get(f"{BASE}/api/labour-register/subcontracts/{t['id']}/pdf").content
fitz.open(stream=pdf, filetype="pdf")[0].get_pixmap(dpi=70).save("/tmp/theka_found.png")

lines = [{"kind": "work" if i % 2 else "attendance", "item_name": f"TEST Service {i}", "unit": "sqft", "status": "active",
          "versions": [{"rate": 100 + j, "from_date": f"2026-{j + 1:02d}-01"} for j in range(4)]} for i in range(24)]
big = {"status": "active", "start_date": "2026-01-01", "note": "TEST long note " * 15, "lines": lines,
       "fixed": {"amount": 12345678.5, "milestones": [{"name": f"TEST stage {i}", "percent": 10} for i in range(10)]}}
data = theka_pdf({"name": "Step One Test Co"}, None, big, {"name": "TEST big work", "planned_qty": 1000, "unit_symbol": "sqft"},
                 {"name": "TEST Party", "phone": "9000000000"}, {"name": "TEST site"})
d = fitz.open(stream=data, filetype="pdf")
print("big pages", d.page_count, "has sign", "CONTRACTOR" in d[0].get_text(), "last svc", "TEST Service 23" in d[0].get_text())
d[0].get_pixmap(dpi=70).save("/tmp/theka_big.png")
