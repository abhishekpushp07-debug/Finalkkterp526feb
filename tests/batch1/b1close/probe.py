import json, sys
sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session
s = login_session('FU1750', '9017532522')
S = json.load(open('/app/test_reports/batch1/supplier_ledger_journey.json'))
T = json.load(open('/app/test_reports/batch1/trade_journey.json'))
U = json.load(open('/app/test_reports/batch1/trade_ui_journey.json'))
SL = json.load(open('/app/test_reports/batch1/staff_lender_journey.json'))
P = {'supplier': S['supplier_id'], 'ret_supplier': S['retention_supplier_id'], 'labour': T['parties']['labour_contractor'], 'sub': T['parties']['subcontractor'],
     'ui_labour': U['parties']['labour_contractor'], 'ui_sub': U['parties']['subcontractor'], 'staff': SL['ids']['staff_party_id'], 'lender': SL['ids']['lender_party_id']}
def get(path, **params):
    r = s.get(BASE_URL + path, params=params, timeout=90)
    return r.status_code, (r.json() if 'json' in r.headers.get('content-type', '') else r.text[:200])
for name, pid in P.items():
    st, led = get(f'/api/ledgers/{pid}')
    ls = led['summary']
    print(f'== {name} ledger closing', ls['closing_balance'], {k: ls.get(k) for k in ('payable_now', 'held_retention', 'tax_due', 'unapplied_advance', 'supplier_liability', 'salary_payable', 'advance_outstanding', 'principal_outstanding')if k in ls}, 'entries', len(led['entries']))
    if name not in ('staff', 'lender'):
        st, q = get('/api/simple-reports/suppliers/transactions', supplier_ids=pid)
        print('   Q02', st, q['sections']['summary'] if st == 200 else q, 'rows', len(q['sections'].get('transactions', [])) if st == 200 else '')
    st, v = get(f'/api/reports/parties/ledger/{pid}', period='all')
    if st == 200:
        sec = v['sections']; print('   V38', st, v['period'], {k: (sec[k] if 'summary' in k else len(sec[k])) for k in sec if k != 'summary'}, sec['summary'])
    else: print('   V38', st, v)
