"""GET-only capture of every Batch8 roznamcha surface for a fixed scope × window matrix (FU1750 owner).

python report_matrix.py NAME -> /app/test_reports/batch8/matrix_NAME.json  (before / after journey)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session  # noqa: E402

A, B = '784cea58-f95f-4a1a-9ecb-b02c01269803', '773bec4c-ef2f-417a-a70d-353efdfb07d7'
FACTORY, SITE_A_W, SITE_B_W = 'c2db6549-6af2-494c-b327-79293f78bbab', 'c523e452-169f-4341-be5e-d384575cc449', 'bd710544-7c1c-437d-92a7-3291d901c51d'
Z = '/api/roznamcha-reports/'
REPORTS = {'Z01': Z + 'wallet-balances', 'Z02': Z + 'transfers-summary', 'Z03': Z + 'site-expenses',
           'Z04': Z + 'staff-expenses', 'Z05': Z + 'pending-expenses'}
SCOPES = {'all': None, 'A': A, 'B': B, 'AB': f'{A},{B}'}
WINDOWS = {'all': {}, 'to1002': {'date_to': '2026-10-02'}, 'to1005': {'date_to': '2026-10-05'},
           'm10': {'date_from': '2026-10-01', 'date_to': '2026-10-31'}, 'w1006_1031': {'date_from': '2026-10-06', 'date_to': '2026-10-31'},
           'nov_now': {'date_from': '2026-11-01'}, 'q3': {'date_from': '2026-07-01', 'date_to': '2026-09-30'}, 'oct_now': {'date_from': '2026-10-01'}}


def d06_all(s, params):
    rows, page = [], 1
    while True:
        r = s.get(BASE_URL + '/api/detailed-reports/roznamcha', params={**params, 'page': page, 'limit': 200}, timeout=120)
        r.raise_for_status()
        body = r.json()
        rows += body['cards']
        if page >= body['pages']:
            return {'summary': body['summary'], 'total': body['total'], 'cards': rows}
        page += 1


def capture(s):
    out = {}
    for wk, window in WINDOWS.items():
        for sk, scope in SCOPES.items():
            for code, path in REPORTS.items():
                r = s.get(BASE_URL + path, params={**window, **({'site_ids': scope} if scope else {})}, timeout=120)
                out[f'{code}|{wk}|{sk}'] = {'status': r.status_code, 'body': r.json()}
            out[f'D06|{wk}|{sk}'] = {'status': 200, 'body': d06_all(s, {**window, **({'sites': scope} if scope else {})})}
    wallets = s.get(BASE_URL + '/api/roznamcha/wallets', params={'include_inactive': 'true'}, timeout=60).json()['wallets']
    for w in wallets:
        r = s.get(BASE_URL + f"/api/roznamcha/ledger/{w['id']}", params={'limit': 200}, timeout=120)
        out[f"LEDGER|{w['id']}"] = {'status': r.status_code, 'body': r.json()}
    r = s.get(BASE_URL + '/api/roznamcha/factory-cash', timeout=60)
    out['FACTORY'] = {'status': r.status_code, 'body': r.json()}
    return out


if __name__ == '__main__':
    data = capture(login_session('FU1750', '9017532522'))
    path = Path(f'/app/test_reports/batch8/matrix_{sys.argv[1]}.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, sort_keys=True))
    print('saved', path, len(data), 'surfaces; non-200:', [k for k, v in data.items() if v['status'] != 200])
