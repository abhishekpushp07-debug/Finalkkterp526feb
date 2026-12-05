"""Phase 3 site transfer fixture (ST7301 S1 Site -> S1 Site 230741, TEST data, kept Rejected for the rejected-vs-absent twin).
Run from /app/backend: python tests/tools/transfer_fixture.py   (~75 s: one transfer dispatched 2 / received 1 / returned 1, then
first Reject by 9111107303 and final Reject by 9111107304). Ids -> /app/test_reports/salrj/transfer.json."""
import json
import os
import sys
import time
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

API, TODAY = f"{BASE_URL}/api", datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()


def ok(r):
    assert r.status_code == 200, (r.status_code, r.text[:300])
    return r.json()


owner, first, second = (login_session("ST7301", p) for p in ("9111107301", "9111107303", "9111107304"))
sites = ok(owner.get(f"{API}/sites"))
sites = {s["name"]: s["id"] for s in (sites.get("sites", sites) if isinstance(sites, dict) else sites)}
src, dst = sites["S1 Site"], sites["S1 Site 230741"]
item = max((r for r in ok(owner.get(f"{API}/site-transfers/available-stock/{src}"))["items"] if not r["source_wp_stage_id"]),
           key=lambda r: r["available_quantity"])
line = {k: item[k] for k in ("item_id", "item_name", "unit")}
tid = ok(owner.post(f"{API}/site-transfers", json={"transfer_date": TODAY, "source_site_id": src, "destination_site_id": dst,
                                                   "remarks": "TEST twin fixture", "line_items": [{**line, "quantity": 2}]}))["transfer"]["id"]
for action, body in (("approve", {}), ("dispatch", {}), ("receive", {"receipt_date": TODAY, "items": [{"line_index": 0, "quantity": 1}]}),
                     ("return", {"receipt_date": TODAY, "items": [{"line_index": 0, "quantity": 1}], "reason": "TEST twin fixture back"})):
    ok(owner.post(f"{API}/site-transfers/{tid}/{action}", json=body))
for person, word in ((first, "first reject"), (second, "second opinion, final")):
    ok(person.post(f"{API}/checking/site_transfers_v2/{tid}/open", json={"page_session_id": str(uuid.uuid4())}))
    time.sleep(31)
    print(word, ok(person.post(f"{API}/checking/site_transfers_v2/{tid}/verify",
                               json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": f"TEST twin fixture {word}"}))["checked_status"])
os.makedirs("/app/test_reports/salrj", exist_ok=True)
json.dump({"transfer": tid, "item": line, "src": src, "dst": dst}, open("/app/test_reports/salrj/transfer.json", "w"), indent=1)
print("saved", tid)
