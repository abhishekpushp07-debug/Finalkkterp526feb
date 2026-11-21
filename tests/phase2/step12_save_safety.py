"""Phase 2 Step 12: save safety on throwaway company NI0901 (preview only). Re-runnable; every run uses its own site.
Writes /app/test_reports/phase2/step12_save_safety.json. Nothing is deleted."""
import json
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import requests
from dotenv import dotenv_values

BASE = dotenv_values('/app/frontend/.env')['REACT_APP_BACKEND_URL'].rstrip('/')
OUT = Path('/app/test_reports/phase2')
OUT.mkdir(parents=True, exist_ok=True)
RESULTS = []
TAG = datetime.now().strftime('%H%M%S')


def check(label, ok, detail=''):
    RESULTS.append({'check': label, 'pass': bool(ok), 'detail': str(detail)[:300]})
    print('PASS' if ok else 'FAIL', label, '' if ok else detail)


r = requests.post(BASE + '/api/auth/login', json={'company_code': 'NI0901', 'phone': '9111100901'}, timeout=60)
if r.status_code != 200:
    sys.exit(f'login failed {r.status_code} {r.text[:200]}')
H = {'Authorization': 'Bearer ' + r.json()['token'], 'Content-Type': 'application/json'}


def call(method, path, key=None, **kw):
    headers = dict(H, **({'Idempotency-Key': key} if key else {}))
    return requests.request(method, BASE + path, headers=headers, timeout=120, **kw)


def until_saved(method, path, key, body, tries=20):
    import time
    for _ in range(tries):
        r = call(method, path, key, json=body)
        if r.status_code != 423:
            return r
        time.sleep(0.6)
    return r


project = until_saved('POST', '/api/projects', str(uuid.uuid4()), {'name': f'P2S12 Project {TAG}', 'code': f'Q{TAG}'}).json()
project = project.get('project', project)
site = until_saved('POST', '/api/sites', str(uuid.uuid4()), {'project_id': project['id'], 'name': f'P2S12 Site {TAG}', 'code': f'T{TAG}'}).json()
site = site.get('site', site)
SITE = site['id']
bank = until_saved('POST', '/api/bank-accounts', str(uuid.uuid4()), {'bank_name': f'P2S12 Bank {TAG}', 'account_name': 'Nine Final Co',
                                                                       'account_no': f'900{TAG}111', 'ifsc_code': 'TEST0000001'}).json()
if 'account' not in bank:
    sys.exit(f'bank create failed {bank}')
BANK = bank['account']['id']


def expense(desc, amount):
    return {'expense_date': '2026-11-20', 'site_id': SITE, 'category': 'misc', 'description': desc, 'amount': amount,
            'is_cash': False, 'bank_account_id': BANK}


def rows(desc=None):
    import time
    for _ in range(10):
        r = call('GET', '/api/expenses', params={'site_id': SITE, 'limit': 200})
        if r.status_code == 200:
            data = r.json().get('expenses', [])
            return [x for x in data if desc is None or x.get('description') == desc]
        time.sleep(0.5)
    raise RuntimeError(r.text)


# A. double click: same key, same body, sent together
key = str(uuid.uuid4())
body = expense(f'double-click {TAG}', 111)
with ThreadPoolExecutor(2) as pool:
    codes = sorted(f.result().status_code for f in [pool.submit(call, 'POST', '/api/expenses', key, json=body) for _ in range(2)])
check('A double click with one key makes exactly one expense', len(rows(body['description'])) == 1, codes)
check('A second click is refused as pending (423) or replayed (200), never a new save', all(c in (200, 423) for c in codes), codes)

# B. retry after success replays the first answer
first = until_saved('POST', '/api/expenses', key, body)
check('B retry with same key returns the saved entry, still one row', first.status_code == 200 and len(rows(body['description'])) == 1, first.status_code)

# C. same key, different values
r = call('POST', '/api/expenses', key, json=expense(f'double-click {TAG}', 999))
check('C same key with different values is refused (409)', r.status_code == 409, r.status_code)

# D. five different saves at once: each lands exactly once, none half-saved
keys = [str(uuid.uuid4()) for _ in range(5)]
bodies = [expense(f'burst {TAG} #{i}', 10 + i) for i in range(5)]
with ThreadPoolExecutor(5) as pool:
    first_codes = [f.result().status_code for f in [pool.submit(call, 'POST', '/api/expenses', k, json=b) for k, b in zip(keys, bodies)]]
final = [until_saved('POST', '/api/expenses', k, b).status_code for k, b in zip(keys, bodies)]
burst = [x for x in rows() if x.get('description', '').startswith(f'burst {TAG}')]
check('D five parallel saves: busy ones get 423, never 500', all(c in (200, 423) for c in first_codes), first_codes)
check('D after retry with the same keys exactly five entries exist', len(burst) == 5 and all(c == 200 for c in final), (len(burst), final))
check('D amounts are exact (10+11+12+13+14 = 60)', round(sum(x['amount'] for x in burst), 2) == 60, sum(x['amount'] for x in burst))

# E. refused input saves nothing
before = len(rows())
r = call('POST', '/api/expenses', str(uuid.uuid4()), json=expense(f'bad {TAG}', -5))
check('E negative amount refused (422) and nothing saved', r.status_code == 422 and len(rows()) == before, r.status_code)
r = call('POST', '/api/expenses', str(uuid.uuid4()), json={**expense(f'bad {TAG}', 5), 'site_id': 'no-such-site'})
check('E unknown site refused (4xx) and nothing saved', 400 <= r.status_code < 500 and len(rows()) == before, r.status_code)

# F. a save that fails after it started is rolled back completely
r = call('POST', '/api/bills', str(uuid.uuid4()), json={
    'bill_date': '2026-11-20', 'bill_type': 'supplier_bill', 'site_id': SITE, 'party_id': 'no-such-party', 'party_type': 'supplier',
    'line_items': [{'item_name': 'x', 'unit': 'bag', 'quantity': 1, 'rate': 1, 'amount': 1, 'tax_percent': 0, 'tax_amount': 0, 'total_amount': 1}],
    'subtotal': 1, 'total_amount': 1, 'grand_total': 1})
bills = call('GET', '/api/bills', params={'site_id': SITE}).json().get('total')
check('F bill for an unknown party refused and no bill left behind', 400 <= r.status_code < 500 and bills == 0, (r.status_code, bills))

# G. money truth for this run: list total = sum of the saved entries = site expense report
total = round(sum(x['amount'] for x in rows()), 2)
check('G site expense total = 111 + 60 = 171', total == 171, total)
from pymongo import MongoClient
env = dotenv_values('/app/backend/.env')
mdb = MongoClient(env['MONGO_URL'])[env['DB_NAME']]
cid = mdb.sites.find_one({'id': SITE}, {'company_id': 1})['company_id']
stuck = mdb.business_commands.count_documents({'company_id': cid, 'state': {'$in': ['running', 'recovery_required']}})
check('G no company lock or half-finished save left behind', mdb.business_locks.count_documents({'_id': cid}) == 0 and stuck == 0, stuck)

passed = sum(1 for x in RESULTS if x['pass'])
(OUT / 'step12_save_safety.json').write_text(json.dumps({'run': TAG, 'site_id': SITE, 'passed': passed, 'total': len(RESULTS), 'results': RESULTS}, indent=1))
print(f'{passed}/{len(RESULTS)} passed')
