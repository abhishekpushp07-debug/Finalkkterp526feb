"""GET-only capture of every Batch7 salary surface for a fixed scope × window matrix (FU1750 owner).

python report_matrix.py NAME -> /app/test_reports/batch7/matrix_NAME.json
Used for: before-journey baseline, after-journey delta checks and the post-cleanup "back to exactly before" proof.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session  # noqa: E402

A, B = '784cea58-f95f-4a1a-9ecb-b02c01269803', '773bec4c-ef2f-417a-a70d-353efdfb07d7'
BANK = 'a0cfd978-ab7b-4975-8c00-fbd4081c01ca'
R, C = '/api/salary-v2/reports/', '/api/salary-v2/ctc-reports/'
REPORTS = {'S01': R + 'salary-register', 'S02': R + 'site-cost-summary', 'S03': R + 'staff-ledger-summary',
           'S04': R + 'payment-status', 'S05': R + 'components-breakdown', 'S06': R + 'designation-summary',
           'S07': R + 'total-report', 'CTC01': C + 'site-wise', 'CTC02': C + 'month-wise', 'CTC03': C + 'period-wise'}
SCOPES = {'all': None, 'A': A, 'B': B, 'AB': f'{A},{B}'}
WINDOWS = {'all': {}, 'm09': {'month': '2026-09'}, 'm10': {'month': '2026-10'}, 'to0930': {'date_to': '2026-09-30'},
           'to1009': {'date_to': '2026-10-09'}, 'to1031': {'date_to': '2026-10-31'},
           'q3': {'date_from': '2026-07-01', 'date_to': '2026-09-30'}, 'oct_now': {'date_from': '2026-10-01'}}


def d07_all(s, params):
    rows, page = [], 1
    while True:
        r = s.get(BASE_URL + '/api/detailed-reports/salary-payments', params={**params, 'page': page, 'limit': 200}, timeout=120)
        r.raise_for_status()
        body = r.json()
        rows += body['cards']
        if page >= body['pages']:
            return {'summary': body['summary'], 'cards': rows}
        page += 1


def capture(s):
    out = {}
    for wk, window in WINDOWS.items():
        for sk, scope in SCOPES.items():
            params = {**window, **({'site_id': scope} if scope else {})}
            for code, path in REPORTS.items():
                r = s.get(BASE_URL + path, params=params, timeout=120)
                out[f'{code}|{wk}|{sk}'] = {'status': r.status_code, 'body': r.json()}
            d07 = {k: v for k, v in {'month': window.get('month'), 'date_from': window.get('date_from'),
                                       'date_to': window.get('date_to'), 'sites': scope}.items() if v}
            out[f'D07|{wk}|{sk}'] = {'status': 200, 'body': d07_all(s, d07)}
    for cut in ('2026-09-30', '2026-10-09', '2026-10-31', '2026-11-30'):
        r = s.get(BASE_URL + '/api/reports/bank-book', params={'bank_account_id': BANK, 'to_date': cut}, timeout=120)
        out[f'BANK|{cut}'] = {'status': r.status_code, 'body': r.json()}
    r = s.get(BASE_URL + '/api/roznamcha/factory-cash', timeout=120)
    out['FACTORY'] = {'status': r.status_code, 'body': r.json()}
    return out


if __name__ == '__main__':
    session = login_session('FU1750', '9017532522')
    data = capture(session)
    path = Path(f'/app/test_reports/batch7/matrix_{sys.argv[1]}.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, sort_keys=True))
    bad = [k for k, v in data.items() if v['status'] != 200]
    print('saved', path, len(data), 'surfaces; non-200:', bad)
