"""Batch15 smoke: every audit / checking / approval / admin-control report answers for the owner and a site viewer.
python smoke.py  -> prints status, report_name and key summary per report (GET only)"""
import json
import sys

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session  # noqa: E402

REPORTS = [('Q05', '/simple-reports/suppliers/unchecked', {}), ('L08', '/reports/checking-summary', {}),
           ('V43', '/reports/parties/credit-analysis', {}), ('V44', '/reports/parties/new-parties', {'period': 'fy'}),
           ('V45', '/reports/parties/inactive-parties', {}), ('V47', '/reports/parties/compliance-status', {'period': 'fy'})] + [
    (f'O{n}', f'/reports/operations/{slug}', {'period': 'fy'}) for n, slug in (
        (50, 'checking-status'), (51, 'approval-workflow'), (52, 'audit-trail'), (53, 'user-activity'), (54, 'data-quality'), (55, 'document-aging'),
        (56, 'exception-report'), (57, 'compliance-checklist'), (58, 'kpi-dashboard'), (60, 'summary-dashboard'))]


def run(session, who):
    bad = []
    for code, path, params in REPORTS:
        r = session.get(f'{BASE_URL}/api{path}', params=params, timeout=180)
        body = r.json() if r.headers.get('content-type', '').startswith('application/json') else {}
        summary = (body.get('sections') or {}).get('summary', {})
        print(f"{who} {code} {r.status_code} {body.get('report_name') or body.get('detail')} {json.dumps(summary)[:260]}")
        if r.status_code != 200:
            bad.append((code, r.status_code))
    return bad


if __name__ == '__main__':
    bad = run(login_session('FU1750', '9017532522'), 'owner')
    bad += run(login_session('FU1750', '9017532602'), 'siteA')
    print('FAILED:', bad or 'none')
