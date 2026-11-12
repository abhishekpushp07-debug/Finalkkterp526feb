import json, sys, time
sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session
s = login_session('FU1750', '9017532522')
def get(path, **params):
    t = time.time(); r = s.get(BASE_URL + path, params=params, timeout=120)
    return r.status_code, (r.json() if 'json' in r.headers.get('content-type', '') else r.text[:300]), round(time.time() - t, 2)
st, d, t = get('/api/simple-reports/people/transactions')
print('Q12 all', st, t, d['sections']['summary'] if st == 200 else d)
if st == 200:
    for r in d['sections']['parties']: print('  ', r)
SL = json.load(open('/app/test_reports/batch1/staff_lender_journey.json'))
for pid in (SL['ids']['staff_party_id'], SL['ids']['lender_party_id'], json.load(open('/app/test_reports/batch1/supplier_ledger_journey.json'))['supplier_id']):
    st, v, t = get(f'/api/reports/parties/ledger/{pid}', from_date='2026-01-01')
    print('V38', st, t, v['period'] if st == 200 else v, {k: (len(x) if isinstance(x, list) else x) for k, x in v['sections'].items()} if st == 200 else '')
