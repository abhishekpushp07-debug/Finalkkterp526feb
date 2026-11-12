import json, sys
sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session
FIX = json.load(open('/app/test_reports/full175/manifest.json'))
A, B = FIX['masters']['F175A']['id'], FIX['masters']['F175B']['id']
SL = json.load(open('/app/test_reports/batch1/staff_lender_journey.json'))
S = json.load(open('/app/test_reports/batch1/supplier_ledger_journey.json'))
staff, lender, sup = SL['ids']['staff_party_id'], SL['ids']['lender_party_id'], S['supplier_id']
for code, phone in [('FU1750', '9017532602'), ('FU1750', '9017532603'), ('FU1750', '9017532604'), ('XX0000', '9000000126'), ('XX0000', '1')]:
    s = login_session(code, phone)
    me = s.get(BASE_URL + '/api/auth/me', timeout=30).json()['user']
    perms = me.get('permissions', [])
    print('==', phone, me.get('assigned_site_ids'), [p for p in perms if 'report' in p or 'ledger' in p or 'salary' in p][:20])
    for name, path, params in [('Q02', '/api/simple-reports/suppliers/transactions', {}), ('Q02-B', '/api/simple-reports/suppliers/transactions', {'site_ids': B}),
                               ('Q12', '/api/simple-reports/people/transactions', {}), ('Q12-B', '/api/simple-reports/people/transactions', {'site_ids': B}),
                               ('V38-staff', f'/api/reports/parties/ledger/{staff}', {'from_date': '2026-01-01'}), ('V38-lender', f'/api/reports/parties/ledger/{lender}', {'from_date': '2026-01-01'}),
                               ('V38-sup', f'/api/reports/parties/ledger/{sup}', {'from_date': '2026-01-01'}), ('V38-B', f'/api/reports/parties/ledger/{sup}', {'from_date': '2026-01-01', 'site_id': B}),
                               ('S03', '/api/salary-v2/reports/staff-ledger-summary', {}), ('S03-B', '/api/salary-v2/reports/staff-ledger-summary', {'site_id': B})]:
        r = s.get(BASE_URL + path, params=params, timeout=60)
        d = r.json() if 'json' in r.headers.get('content-type', '') else {}
        sec = d.get('sections', {})
        info = sec.get('summary') if r.status_code == 200 else d.get('detail')
        print(f'   {name:<11} {r.status_code}', json.dumps(info, default=str)[:230])
