"""The Step Checker of ST7301 passes the entries named on the command line (module:id ...). Each one is opened and really waited 30 seconds.
Used after a pocket-10 screen test: python tests/tools/st7301_checker_pass.py bills:<id> challans:<id>"""
import datetime
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

TAG = datetime.datetime.now().strftime("%H%M%S")
checker = login_session("ST7301", "9111107303")
for pair in sys.argv[1:]:
    module, entry = pair.split(":")
    opened = checker.post(f"{BASE_URL}/api/checking/{module}/{entry}/open", json={"page_session_id": f"st7301 pass {TAG} {entry}"}, timeout=110).json()
    time.sleep((opened.get("remaining_seconds") or 0) + 1)
    r = checker.post(f"{BASE_URL}/api/checking/{module}/{entry}/verify", json={"checked_status": "checked", "checkbox_confirmed": True, "comment": "TEST checker pass",
                     "request_id": f"st7301 pass {TAG} {entry}"}, timeout=110)
    print(("PASS " if r.status_code == 200 else "FAIL ") + f"{module} {entry} {r.status_code} {r.text[:160]}", flush=True)
print("DONE", flush=True)
