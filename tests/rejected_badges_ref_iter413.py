# Reads GET /api/rejected-counts for ST7301 Owner and S1 Site Supervisor (read-only); tokens go to /tmp only, never printed.
import json, os, sys, time
sys.path.insert(0, '/app/backend/tests')
os.environ.setdefault('REACT_APP_BACKEND_URL', open('/app/frontend/.env').read().split('REACT_APP_BACKEND_URL=')[1].split()[0])
from auth_session_helper import login_session, BASE_URL

out = {}
for name, phone in [('owner', '9111107301'), ('sup', '9111107302')]:
    s = login_session('ST7301', phone)
    tok = s.headers.get('Authorization', '').replace('Bearer ', '')
    r = s.get(f"{BASE_URL}/api/rejected-counts", timeout=30)
    d = r.json()
    out[name] = {'token': tok, 'counts': d}
    print(name, r.status_code, d.get('from'), d.get('to'), d.get('days'))
    for m in d.get('modules', []):
        print('  ', m['key'], m['count'], m['label'])
json.dump(out, open('/tmp/rj413.json', 'w'))
