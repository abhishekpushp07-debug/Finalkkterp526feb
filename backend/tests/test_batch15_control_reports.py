# Batch15 Control & Audit reports: cross-report consistency behind the Reports-home Control desk (READ-ONLY, GET only).
import sys

import pytest

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session  # noqa: E402

ACTORS = {'owner': ('FU1750', '9017532522'), 'siteA': ('FU1750', '9017532602')}


def get(s, path, **params):
    r = s.get(f'{BASE_URL}/api{path}', params=params, timeout=180)
    assert r.status_code == 200, (path, r.status_code, r.text[:200])
    return r.json()


@pytest.fixture(scope='module', params=list(ACTORS))
def ctx(request):
    s = login_session(*ACTORS[request.param])
    return request.param, s, get(s, '/reports/operations/summary-dashboard', period='fy')


# Desk cards must agree with the report each card opens
def test_desk_waiting_matches_approval_workflow(ctx):
    _, s, o60 = ctx
    o51 = get(s, '/reports/operations/approval-workflow', period='fy')['sections']
    assert o60['sections']['summary']['waiting_count'] == o51['summary']['waiting_count'] == len(o51['waiting'])
    assert o60['sections']['summary']['rejected_count'] == o51['summary']['rejected_count']


def test_desk_pending_matches_document_aging(ctx):
    _, s, o60 = ctx
    o55 = get(s, '/reports/operations/document-aging', period='fy')['sections']
    assert o60['sections']['summary']['pending_count'] == o55['summary']['pending_count'] == len(o55['pending'])
    assert o60['sections']['summary']['over_30_count'] == o55['summary']['over_30_count']


def test_desk_exceptions_and_checked_pct(ctx):
    _, s, o60 = ctx
    o56 = get(s, '/reports/operations/exception-report', period='fy')['sections']
    o50 = get(s, '/reports/operations/checking-status', period='fy')['sections']
    assert o60['sections']['summary']['exception_count'] == o56['summary']['exception_count'] == len(o56['exceptions'])
    assert o60['sections']['summary']['checked_pct'] == o50['summary']['checked_pct']


def test_site_viewer_sees_no_site_b(ctx):
    who, s, o60 = ctx
    if who != 'siteA':
        pytest.skip('site-scope check only for Site A viewer')
    for path in ('/reports/operations/approval-workflow', '/reports/operations/exception-report', '/reports/operations/audit-trail'):
        assert 'Site B' not in str(get(s, path, period='fy')['sections']), path


# Known issue (iteration_223): special audit rows (Data exported / Backup restored) are counted in action_count but not in by_user
def test_audit_trail_by_user_adds_up(ctx):
    _, s, _ = ctx
    o52 = get(s, '/reports/operations/audit-trail', period='fy')['sections']
    assert sum(u['actions'] for u in o52['by_user']) == o52['summary']['action_count']
