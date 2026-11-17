# Batch 12 finance reports (bank book / loans / FD-BG) — GET-only regression via public URL.
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session  # noqa: E402

BANK = '84d96f41-bb07-438b-bf70-3ea7c8984eb5'
TODAY = date.today().isoformat()
B12_CLEANED = Path('/app/test_reports/batch12/cleanup_applied.json').exists()
needs_b12 = pytest.mark.skipif(B12_CLEANED, reason='B12 TEST journey removed after testing (user: Delete kar do)')


@pytest.fixture(scope='module')
def owner():
    return login_session('FU1750', '9017532522')


@pytest.fixture(scope='module')
def site_a():
    return login_session('FU1750', '9017532602')


@pytest.fixture(scope='module')
def site_b():
    return login_session('FU1750', '9017532603')


@pytest.fixture(scope='module')
def cross():
    return login_session('JO2026', '9000000201')


def get(s, path, **params):
    return s.get(f'{BASE_URL}{path}', params=params, timeout=180)


def summary(d):
    return (d.get('sections') or {}).get('summary') or d.get('summary') or {}


def rows(d, name):
    return (d.get('sections') or {}).get(name) or []


# R02 company bank book for B12 TEST Bank
@needs_b12
def test_r02_bank_book_numbers(owner):
    r = get(owner, '/api/source-reports/bank-book', bank_account_id=BANK, from_date='2026-10-20', to_date=TODAY)
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    s = summary(d)
    assert round(s['opening_introduced'], 2) == 200000
    assert round(s['total_credit'], 2) == 168420
    assert round(s['total_debit'], 2) == 94724
    assert round(s['closing_balance'], 2) == 273696
    assert s['reversal_count'] == 4
    ent = rows(d, 'entries')
    assert round(ent[-1]['balance'], 2) == 273696


# L07 bank book by_bank row for B12
@needs_b12
def test_l07_by_bank_b12(owner):
    r = get(owner, '/api/reports/bank-book', from_date='2026-10-20', to_date=TODAY)
    assert r.status_code == 200
    b = [x for x in rows(r.json(), 'by_bank') if x.get('bank') == 'B12 TEST Bank']
    assert b and round(b[0]['closing'], 2) == 273696


# F10 reconciliation contains B12 bank closing
@needs_b12
def test_f10_reconciliation(owner):
    r = get(owner, '/api/reports/financial/bank-reconciliation', period='custom', from_date='2026-10-20', to_date=TODAY)
    assert r.status_code == 200
    b = [x for x in rows(r.json(), 'by_bank') if x.get('bank_name') == 'B12 TEST Bank']
    assert b and round(b[0]['balance'], 2) == 273696


# Q15 lender & interest positions
@needs_b12
def test_q15_loans(owner):
    r = get(owner, '/api/simple-reports/people/lender-interest', date_from='2026-10-20', date_to=TODAY)
    assert r.status_code == 200
    p = {x['loan_name']: x for x in rows(r.json(), 'positions')}
    assert round(p['B12 TEST L1']['principal_outstanding'], 2) == 55000
    assert round(p['B12 TEST L1']['period_draws'], 2) == 60000
    assert round(p['B12 TEST L1']['period_principal_paid'], 2) == 5000
    assert round(p['B12 TEST L2']['principal_outstanding'], 2) == 50000
    assert round(p['B12 TEST L2']['period_interest_paid'], 2) == 300


# Q15 October interest earned
@needs_b12
def test_q15_october_interest(owner):
    r = get(owner, '/api/simple-reports/people/lender-interest', date_from='2026-10-01', date_to='2026-10-31')
    p = {x['loan_name']: x for x in rows(r.json(), 'positions')}
    assert round(p['B12 TEST L1']['period_interest_accrued'], 2) == 230.14
    assert round(p['B12 TEST L2']['period_interest_accrued'], 2) == 86.30


# G01 FD summary
@needs_b12
def test_g01_fd_summary(owner):
    r = get(owner, '/api/fd-bg-reports/fd-summary', date_from='2026-10-20')
    assert r.status_code == 200
    p = {x['fd_no']: x for x in rows(r.json(), 'positions')}
    f1, f2, f3 = p['B12-FD-01'], p['B12-FD-02'], p['B12-FD-03']
    assert (f1['funded_principal_remaining'], f1['held_lien'], f1['withdrawable_principal']) == (30000, 20000, 10000)
    assert round(f1['period_interest_received'], 2) == 150 and round(f1['period_cash_received'], 2) == 10150
    assert f2['period_funding'] == 0
    assert f3['period_principal_released'] == 8000 and f3['period_principal_loss'] == 10 and f3['period_cash_received'] == 8050


# G04 BG summary charges
@needs_b12
def test_g04_bg_summary(owner):
    r = get(owner, '/api/fd-bg-reports/bg-summary', date_from='2026-10-20', date_to='2026-11-16')
    s = summary(r.json())
    assert (round(s['period_commission'], 2), round(s['period_other_charges'], 2), round(s['period_gst'], 2), round(s['period_total_charges'], 2)) == (450, 100, 54, 604)
    r2 = get(owner, '/api/fd-bg-reports/bg-summary', date_from='2026-10-20', date_to=TODAY)
    p = {x['bg_no']: x for x in rows(r2.json(), 'positions')}
    assert p['B12-BG-01']['active_exposure'] == 30000 and p['B12-BG-01']['held_lien'] == 20000
    assert p['B12-BG-02']['active_exposure'] == 0
    assert round(summary(r2.json())['verified_active_exposure'], 2) == 30060


# G06 FD linked to BG
@needs_b12
def test_g06_link(owner):
    r = get(owner, '/api/fd-bg-reports/fd-bg-linked', date_from='2026-10-20')
    assert r.status_code == 200
    p = [x for x in rows(r.json(), 'positions') if x.get('bg_no') == 'B12-BG-01']
    assert p and p[0]['fd_no'] == 'B12-FD-01'


# Site A scoping
@needs_b12
def test_site_a_scoping(site_a):
    fd = [x['fd_no'] for x in rows(get(site_a, '/api/fd-bg-reports/fd-summary', date_from='2026-10-20').json(), 'positions')]
    assert 'B12-FD-01' in fd and 'B12-FD-03' not in fd
    ln = [x['loan_name'] for x in rows(get(site_a, '/api/simple-reports/people/lender-interest', date_from='2026-10-20').json(), 'positions')]
    assert 'B12 TEST L1' in ln and 'B12 TEST L2' not in ln
    bb = summary(get(site_a, '/api/reports/bank-book', from_date='2026-10-20').json())
    assert bb.get('opening_introduced', 0) == 0


# Site B scoping is the mirror
def test_site_b_scoping(site_b):
    fd = [x['fd_no'] for x in rows(get(site_b, '/api/fd-bg-reports/fd-summary', date_from='2026-10-20').json(), 'positions')]
    assert 'B12-FD-01' not in fd
    ln = [x['loan_name'] for x in rows(get(site_b, '/api/simple-reports/people/lender-interest', date_from='2026-10-20').json(), 'positions')]
    assert 'B12 TEST L1' not in ln


# Cross-company isolation
def test_cross_company(cross):
    r = get(cross, '/api/source-reports/bank-book', bank_account_id=BANK, from_date='2026-10-20', to_date=TODAY)
    assert r.status_code in (403, 404)
    fd = [x.get('fd_no') for x in rows(get(cross, '/api/fd-bg-reports/fd-summary').json(), 'positions')]
    assert not any(str(f).startswith('B12') for f in fd)


# Unauthenticated
def test_unauth():
    import requests
    assert requests.get(f'{BASE_URL}/api/fd-bg-reports/fd-summary', timeout=60).status_code in (401, 403)
