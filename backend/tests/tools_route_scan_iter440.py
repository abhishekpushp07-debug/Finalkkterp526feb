# Read-only scan (iter440): every static '/api/...' literal used by the frontend must exist on the server (no 404 "Not Found" route-miss, no 500) — GET only
import re
import subprocess
import sys

sys.path.insert(0, "/app/backend")
from tests.auth_session_helper import BASE_URL, login_session  # noqa: E402

out = subprocess.run(["grep", "-rhoE", r"['\"`]/api/[A-Za-z0-9_/\-]+['\"`?]", "/app/frontend/src"], capture_output=True, text=True).stdout
paths = sorted({re.sub(r"['\"`?]", "", p).rstrip("/") for p in out.split()})
s = login_session("ST7301", "9111107301")
miss, err = [], []
for p in paths:
    if any(w in p for w in ("logout", "delete", "reset", "create", "approve", "reject", "export", "excel", "pdf", "upload", "send", "cancel", "backup")):
        continue
    try:
        r = s.get(f"{BASE_URL}{p}", timeout=120)
    except Exception as e:  # noqa: BLE001
        err.append((p, str(e)[:60])); continue
    if r.status_code == 404 and r.text.strip() == '{"detail":"Not Found"}':
        miss.append(p)
    elif r.status_code >= 500:
        err.append((p, r.status_code))
print("scanned", len(paths))
print("ROUTE MISSING (404 Not Found):", miss)
print("5xx:", err)
