"""Batch9 export probe (GET + stateless export POSTs only): raw and readable Excel/PDF for every stock report."""
import sys
sys.path.insert(0, '/app/backend/tests'); sys.path.insert(0, '/app/tests/batch9')
from auth_session_helper import login_session, BASE_URL  # noqa: E402
from probe import PATHS  # noqa: E402

s = login_session('FU1750', '9017532522')
bad = 0
for code, path in PATHS.items():
    if code == 'D13':
        continue
    data = s.get(BASE_URL + path, params={'period': 'fy', 'date_to': '2026-11-17'}, timeout=120).json()
    for readable in (False, True):
        for fmt in ('excel', 'pdf'):
            r = s.post(BASE_URL + '/api/export/report', json={'data': data, 'report_name': data['report_name'], 'format': fmt, 'readable': readable}, timeout=120)
            ok = r.status_code == 200 and (r.content[:4] == b'%PDF' if fmt == 'pdf' else r.content[:2] == b'PK')
            bad += not ok
            if not ok:
                print('FAIL', code, fmt, readable, r.status_code, r.text[:200])
print('EXPORT PROBE failures', bad)
