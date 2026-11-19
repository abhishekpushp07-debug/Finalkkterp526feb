import json, sys
sys.path.insert(0, '/app/backend/tests')
sys.path.insert(0, '/app/tests/batch15')
from auth_session_helper import BASE_URL, login_session
from smoke import REPORTS

s = login_session('FU1750', '9017532522')
for code, path, params in REPORTS:
    r = s.get(f'{BASE_URL}/api{path}', params=params, timeout=180)
    body = r.json()
    json.dump(body, open(f'/tmp/b15_{code}.json', 'w'), indent=1, default=str)
    secs = body.get('sections') or {}
    print('====', code, r.status_code, body.get('report_name'), body.get('period'))
    for k, v in secs.items():
        if k == 'summary':
            print('  summary:', json.dumps(v)[:600])
        elif isinstance(v, list):
            print(f'  {k} [{len(v)}]:', json.dumps(v[0])[:500] if v else '-')
        else:
            print(f'  {k}:', json.dumps(v)[:300])
