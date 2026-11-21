"""Phase 2 Step 14: before/after proof for the profit-engine speed change. Same numbers, less time.
usage: python3 profit_parity.py before|after   -> /app/test_reports/phase2/profit_parity_<phase>.json"""
import json
import sys
import time
from pathlib import Path

import requests
from dotenv import dotenv_values

BASE = dotenv_values('/app/frontend/.env')['REACT_APP_BACKEND_URL'].rstrip('/')
phase = sys.argv[1]
OUT = Path('/app/test_reports/phase2')
paths = ['/api/reports/site-profit', '/api/reports/projects/site-performance', '/api/reports/projects/site-performance?period=all']
res = {}
for code, phone in (('FU1750', '9017532522'), ('NI0901', '9111100901')):
    tok = requests.post(BASE + '/api/auth/login', json={'company_code': code, 'phone': phone}, timeout=60).json()['token']
    for p in paths:
        for _ in range(5):
            t = time.perf_counter()
            r = requests.get(BASE + p, headers={'Authorization': 'Bearer ' + tok}, timeout=120)
            if r.status_code != 423:
                break
            time.sleep(1)
        body = r.json()
        res[f'{code} {p}'] = {'status': r.status_code, 'ms': round((time.perf_counter() - t) * 1000),
                              'server_ms': r.headers.get('server-timing'), 'body': body}
    time.sleep(10)
(OUT / f'profit_parity_{phase}.json').write_text(json.dumps(res, indent=1, sort_keys=True))
if phase == 'after':
    before = json.loads((OUT / 'profit_parity_before.json').read_text())
    for k, v in res.items():
        same = json.dumps(before[k]['body'], sort_keys=True) == json.dumps(v['body'], sort_keys=True)
        print('SAME' if same else 'DIFF', k, before[k]['server_ms'], '->', v['server_ms'])
else:
    for k, v in res.items():
        print(k, v['status'], v['server_ms'])
