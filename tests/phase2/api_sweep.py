"""Phase 2 Step 13/14: sweep every GET route. Read-only.
- owner of NI0901 with real own ids  -> no 5xx, timing (twice: cold then warm)
- owner of JO2026 with FU1750 ids    -> must never get FU1750 data (cross-company)
Writes /app/test_reports/phase2/api_sweep.json"""
import json
import re
import sys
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
COMP = {c['code']: c['id'] for c in mdb.companies.find({}, {'code': 1, 'id': 1})}
PARAM_COLL = {'bill_id': 'bills', 'challan_id': 'challans', 'payment_id': 'payments', 'expense_id': 'expenses', 'site_id': 'sites',
              'party_id': 'parties', 'item_id': 'items', 'account_id': 'bank_accounts', 'bank_account_id': 'bank_accounts', 'bank_id': 'bank_accounts',
              'project_id': 'projects', 'loan_id': 'loans_v2', 'deal_id': 'p2_deals', 'staff_id': 'salary_staff', 'slip_id': 'salary_slips',
              'transfer_id': 'site_transfers_v2', 'receipt_id': 'govt_receipts', 'fd_id': 'fd_master', 'bg_id': 'bg_master',
              'wallet_id': 'roznamcha_wallets', 'stage_id': 'wp_stage', 'user_id': 'users', 'advance_id': 'staff_advances', 'unit_id': 'units',
              'category_id': 'item_categories', 'lender_id': 'parties', 'supplier_id': 'parties', 'entity_id': 'bills', 'record_id': 'bills',
              'consumption_id': 'stock_transactions', 'txn_id': 'stock_transactions', 'role_id': 'roles', 'designation_id': 'designations',
              'type_id': 'party_types', 'income_id': 'other_income', 'opening_id': 'opening_balances', 'entry_id': 'opening_balances'}
SKIP = re.compile(r'^/api/(ceo|cron|ci/|seed|admin/backups|backup|auth/login|business-commands)')
FIXED = {'module': 'bills', 'month': '2026-11', 'date': '2026-11-20', 'report_type': 'bill_register', 'kind': 'bank-book',
         'report_id': 'Q01', 'format': 'xlsx', 'filename': 'none.pdf', 'section': 'finance', 'widget_id': 'x', 'code': 'Q01'}


def login(code, phone):
    for _ in range(5):
        r = requests.post(BASE + '/api/auth/login', json={'company_code': code, 'phone': phone}, timeout=60)
        if r.status_code == 200:
            return {'Authorization': 'Bearer ' + r.json()['token']}
        time.sleep(15)
    sys.exit(f'login {code} failed {r.status_code}')


def ids_for(company_id):
    out = {}
    for p, coll in PARAM_COLL.items():
        d = mdb[coll].find_one({'company_id': company_id, 'id': {'$exists': True}}, {'id': 1}, sort=[('_id', -1)])
        if d:
            out[p] = d['id']
    return out


def fill(path, ids):
    def sub(m):
        name = m.group(1)
        return str(ids.get(name) or FIXED.get(name) or 'audit-missing-id')
    return re.sub(r'\{(\w+)(?::\w+)?\}', sub, path)


def hit(headers, path, params=None):
    t = time.perf_counter()
    try:
        r = requests.get(BASE + path, headers=headers, params=params, timeout=90)
        return r.status_code, round((time.perf_counter() - t) * 1000), len(r.content), r.text[:4000]
    except requests.RequestException as e:
        return 0, round((time.perf_counter() - t) * 1000), 0, str(e)[:200]


routes = sorted(k.split(' ', 1)[1] for k in POL if k.startswith('GET ') and not SKIP.match(k.split(' ', 1)[1]))
own = login('NI0901', '9111100901')
time.sleep(10)
other = login('JO2026', '9000000201')
own_ids, fu_ids = ids_for(COMP['NI0901']), ids_for(COMP['FU1750'])
FU = COMP['FU1750']
q = {'from_date': '2026-04-01', 'to_date': '2026-11-30'}
result = {'routes': len(routes), 'own': {}, 'warm': {}, 'cross': {}}
with ThreadPoolExecutor(4) as pool:
    for label, headers, ids in (('own', own, own_ids), ('warm', own, own_ids)):
        paths = [fill(p, ids) for p in routes]
        for p, res in zip(routes, pool.map(lambda x: hit(headers, x, q), paths)):
            result[label][p] = res[:3] + ((res[3][:300],) if res[0] >= 500 or res[0] == 0 else ())
    paths = [fill(p, fu_ids) for p in routes if '{' in p]
    for p, res in zip([p for p in routes if '{' in p], pool.map(lambda x: hit(other, x, q), paths)):
        leaked = res[0] == 200 and (FU in res[3] or any(v in res[3] for k, v in fu_ids.items() if k in p))
        result['cross'][p] = {'status': res[0], 'leak': leaked}
five = {p: v for p, v in result['own'].items() if v[0] >= 500 or v[0] == 0}
leaks = [p for p, v in result['cross'].items() if v['leak']]
slow = sorted(((v[1], p, v[0]) for p, v in result['warm'].items()), reverse=True)[:25]
result['summary'] = {'server_errors': five, 'cross_company_leaks': leaks, 'slowest_warm': slow,
                     'status_counts': {s: sum(1 for v in result['own'].values() if v[0] == s) for s in sorted({v[0] for v in result['own'].values()})}}
Path('/app/test_reports/phase2').mkdir(parents=True, exist_ok=True)
Path('/app/test_reports/phase2/api_sweep.json').write_text(json.dumps(result, indent=1))
print(json.dumps(result['summary'], indent=1)[:6000])
