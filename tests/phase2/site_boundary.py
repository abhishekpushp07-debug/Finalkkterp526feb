"""Phase 2 Step 13: site boundary sweep. Site-A viewer asks for site B on every GET route (path or ?site_id=).
A route leaks when the viewer gets 200 and the same non-trivial body the owner gets. Read-only.
Writes /app/test_reports/phase2/site_boundary.json"""
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from dotenv import dotenv_values
from pymongo import MongoClient

BASE = dotenv_values('/app/frontend/.env')['REACT_APP_BACKEND_URL'].rstrip('/')
env = dotenv_values('/app/backend/.env')
mdb = MongoClient(env['MONGO_URL'])[env['DB_NAME']]
POL = json.loads(Path('/app/backend/access_control/route_policies.json').read_text())
FU = mdb.companies.find_one({'code': 'FU1750'})['id']
viewer = mdb.users.find_one({'company_id': FU, 'phone': '9017532602'})
site_a = set(viewer.get('assigned_site_ids') or [])
site_b = next(s['id'] for s in mdb.sites.find({'company_id': FU, 'is_office': {'$ne': True}}) if s['id'] not in site_a)
stage_b = (mdb.wp_stage.find_one({'company_id': FU, 'site_id': site_b}) or {}).get('id', 'none')
SKIP = re.compile(r'^/api/(ceo|cron|ci/|seed|admin/|backup|auth/|business-commands|access-control|global-audit)')


def login(code, phone):
    for _ in range(6):
        r = requests.post(BASE + '/api/auth/login', json={'company_code': code, 'phone': phone}, timeout=60)
        if r.status_code == 200:
            return {'Authorization': 'Bearer ' + r.json()['token']}
        time.sleep(15)
    raise SystemExit(f'login {code}/{phone} failed {r.status_code}')


def get(h, path):
    for _ in range(3):
        r = requests.get(BASE + path, headers=h, params={'site_id': site_b, 'from_date': '2026-04-01', 'to_date': '2026-11-30'}, timeout=90)
        if r.status_code != 423:
            return r.status_code, r.text
        time.sleep(1)
    return r.status_code, r.text


routes = sorted(k.split(' ', 1)[1] for k in POL if k.startswith('GET ') and not SKIP.match(k.split(' ', 1)[1]))
paths = [re.sub(r'\{site_id\}', site_b, re.sub(r'\{stage_id\}', stage_b, p)) for p in routes]
paths = [p for p in paths if '{' not in p]
owner = login('FU1750', '9017532522')
time.sleep(10)
view = login('FU1750', '9017532602')
with ThreadPoolExecutor(4) as pool:
    o = list(pool.map(lambda p: get(owner, p), paths))
    v = list(pool.map(lambda p: get(view, p), paths))
leaks = []
for p, (os_, ob), (vs, vb) in zip(paths, o, v):
    if vs == 200 and os_ == 200 and ob == vb and site_b in ob and len(ob) > 200:
        leaks.append(p)
out = {'site_b': site_b, 'checked': len(paths), 'viewer_status': {s: sum(1 for x in v if x[0] == s) for s in {x[0] for x in v}}, 'leaks': leaks}
Path('/app/test_reports/phase2/site_boundary.json').write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
