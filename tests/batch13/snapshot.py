"""Batch13 GET-only snapshot of the 20 profit / kharcha / cash reports (+E02) for fixed windows × site scopes.

python snapshot.py <name>  -> /app/test_reports/batch13/snap_<name>.json (summaries + grouped sections in full, row sections as count/sum)
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session  # noqa: E402

LOCAL = 'http://localhost:8001'
A, B = '784cea58-f95f-4a1a-9ecb-b02c01269803', '773bec4c-ef2f-417a-a70d-353efdfb07d7'
END = '2026-11-18'
WINDOWS = {'fy': ('2026-04-01', END), 'pre': ('2026-04-01', '2026-10-19'), 'oct': ('2026-10-01', '2026-10-31'), 'nov': ('2026-11-01', END),
           'b13': ('2026-10-20', END), 'd1031': ('2026-10-31', '2026-10-31'), 'mid': ('2026-10-25', '2026-11-06')}
SCOPES = {'all': None, 'A': f'{A}', 'B': f'{B}', 'AB': f'{A},{B}'}


def q(start, end, sites, view=None):
    return {'date_from': start, 'date_to': end, **({'site_ids': sites} if sites else {}), **({'view': view} if view else {})}


def e(start, end, sites):
    return {'date_from': start, 'date_to': end, **({'sites': sites} if sites else {})}


def f(start, end, sites):
    return {'period': 'custom', 'from_date': start, 'to_date': end, **({'site_id': sites} if sites else {})}


SR = '/api/simple-reports/company/'
ER = '/api/expense-reports/'
FR = '/api/reports/financial/'
REPORTS = {'Q16': (SR + 'money-summary', q), 'Q17': (SR + 'gross-profit', q), 'Q18': (SR + 'net-profit', q), 'Q19': (SR + 'where-money-went', q),
           'Q20': (SR + 'cashflow', q), 'Q21': (SR + 'detailed-analysis', lambda a, b, c: q(a, b, c, 'report')),
           'F01': (FR + 'summary', f), 'F05': (FR + 'expenses-analysis', f), 'F06': (FR + 'cash-flow', f), 'F07': (FR + 'profitability', f),
           'D05': ('/api/detailed-reports/total-expense', e), 'E01': (ER + 'summary', e), 'E02': (ER + 'by-site', e), 'E03': (ER + 'by-category', e),
           'E04': (ER + 'monthly-trend', e), 'E05': (ER + 'cash-vs-accrual', e), 'E06': (ER + 'top-expenses', e), 'E07': (ER + 'by-party', e),
           'E08': (ER + 'checking-status', e), 'E09': (ER + 'daily', e),
           'L05': ('/api/reports/expense-register', lambda a, b, c: {'from_date': a, 'to_date': b, **({'site_id': c} if c else {})})}
ROWS = {'sources', 'lines', 'cash_lines', 'transfers', 'top_expenses', 'fd_positions', 'bg_positions', 'payables', 'receivables', 'deferred_claims',
        'missing_history', 'filters_applied'}


def reduce(body):
    out = {}
    for name, value in (body.get('sections') or {}).items():
        if name in ROWS and isinstance(value, list):
            out[name] = {'count': len(value), 'sum': round(sum(r.get('amount') or 0 for r in value if isinstance(r.get('amount'), (int, float))), 2)}
        else:
            out[name] = value
    return {'report_name': body.get('report_name'), 'period': body.get('period'), 'sections': out}


def fetch(s, code, start, end, sites):
    path, params = REPORTS[code]
    r = s.get(LOCAL + path, params=params(start, end, sites), timeout=180)
    if r.status_code != 200:
        return {'status': r.status_code, 'error': r.text[:300]}
    return {'status': 200, **reduce(r.json())}


def take(s, raw=False):
    jobs = [(c, w, sc) for w in WINDOWS for sc in SCOPES for c in REPORTS]
    with ThreadPoolExecutor(6) as pool:
        results = pool.map(lambda j: (j, fetch(s, j[0], *WINDOWS[j[1]], SCOPES[j[2]])), jobs)
        return {f'{c}|{w}|{sc}': v for (c, w, sc), v in results}


if __name__ == '__main__':
    name = sys.argv[1]
    snap = take(login_session('FU1750', '9017532522'))
    bad = {k: v for k, v in snap.items() if v['status'] != 200}
    Path(f'/app/test_reports/batch13/snap_{name}.json').write_text(json.dumps(snap, indent=0, default=str))
    print('calls', len(snap), 'non-200', len(bad), json.dumps(bad)[:800])
