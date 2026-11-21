"""Phase 2 Step 13: every write route with an empty/bad body must answer 4xx, never 5xx (NI0901, preview only).
Path ids are fake, so nothing real is touched; routes that act without a body are skipped. Writes
/app/test_reports/phase2/write_validation.json"""
import json
import re
import time
from pathlib import Path

import requests
from dotenv import dotenv_values

BASE = dotenv_values('/app/frontend/.env')['REACT_APP_BACKEND_URL'].rstrip('/')
POL = json.loads(Path('/app/backend/access_control/route_policies.json').read_text())
SKIP = re.compile(r'^/api/(ceo|cron|ci/|seed|admin/|backup|auth/|business-commands|cache/|client-errors|lender-statements|'
                  r'payment-types/seed|budget/recalculate|work-programme/materials/recalc|work-programme/sites/\{site_id\}/(auto-progress|run-alerts|cascade-check)|'
                  r'party-types/compact-sort|export|async-export|kpi-schema|summary-admin|support|employee-tracking/heartbeat|user/widget-settings|saved-filters)')
r = requests.post(BASE + '/api/auth/login', json={'company_code': 'NI0901', 'phone': '9111100901'}, timeout=60)
H = {'Authorization': 'Bearer ' + r.json()['token'], 'Content-Type': 'application/json'}
out = {}
for key in sorted(POL):
    method, path = key.split(' ', 1)
    if method not in ('POST', 'PUT', 'PATCH', 'DELETE') or SKIP.match(path):
        continue
    url = BASE + re.sub(r'\{\w+(?::\w+)?\}', 'audit-missing-id', path)
    for body in ({}, {'amount': 'abc', 'site_id': 123}):
        for _ in range(4):
            resp = requests.request(method, url, headers=H, data=json.dumps(body), timeout=60)
            if resp.status_code != 423:
                break
            time.sleep(1)
        out.setdefault(key, []).append(resp.status_code)
        if method == 'DELETE':
            break
bad = {k: v for k, v in out.items() if any(s >= 500 or s in (200, 201) for s in v)}
counts = {}
for v in out.values():
    for s in v:
        counts[s] = counts.get(s, 0) + 1
res = {'checked': len(out), 'status_counts': counts, 'server_error_or_accepted': bad}
Path('/app/test_reports/phase2/write_validation.json').write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
