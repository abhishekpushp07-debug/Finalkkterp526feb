"""B1 Staff + Lender ledgers: read-only reconciliation against hand-computed native journey figures."""
import io
import json
import sys
from pathlib import Path

import openpyxl
import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session  # noqa: E402

FIX = json.loads(Path('/app/test_reports/full175/manifest.json').read_text())
J = json.loads(Path('/app/test_reports/batch1/staff_lender_journey.json').read_text())
IDS = J['ids']
A, B = FIX['masters']['F175A']['id'], FIX['masters']['F175B']['id']
CID = FIX['company']['company_id']
ENV = dotenv_values('/app/backend/.env')
DB = MongoClient(ENV['MONGO_URL'])[ENV['DB_NAME']]
STAFF, LENDER = IDS['staff_party_id'], IDS['lender_party_id']
L1, L2 = IDS['loan1'], IDS['loan2']
KEYS = ('opening_balance', 'total_debit', 'total_credit', 'closing_balance')

# Hand-computed from the journey inputs (not from production helpers).
STAFF_CUTS = {
    (None, '2026-07-31'): ((0, 1430.07, 400, 1030.07), 1130.07, 100),
    (None, '2026-08-31'): ((0, 2450.14, 1060, 1390.14), 1490.14, 100),
    ('2026-08-01', '2026-08-31'): ((1030.07, 1020.07, 660, 1390.14), 1490.14, 100),
    (None, '2026-09-05'): ((0, 3530.21, 2570.14, 960.07), 1160.07, 200),
    ('2026-09-01', None): ((1390.14, 1480.07, 2310.14, 560.07), 760.07, 200),
    (None, None): ((0, 3930.21, 3370.14, 560.07), 760.07, 200),
}
STAFF_SITES = {A: ((0, 2504.12, 2176.08, 328.04), 528.04, 200), B: ((0, 1426.09, 1194.06, 232.03), 232.03, 0)}
LENDER_CUTS = {
    (None, '2026-08-31'): 100677.00, (None, '2026-09-15'): 80442.75, (None, '2026-10-31'): 74870.70,
    ('2026-09-01', '2026-09-30'): (100677.00, 882.19, 20800.00, 80759.19),
}
# Interest: L1 Jul 621.37 Aug 696.99 Sep 460.27 Oct 382.19 Nov1-12 147.95; L2 229.32/229.32/221.92/229.32/88.77.
LOANS = {L1: (45000, 0, 491.23, 44508.77, A), L2: (30000, 598.65, 0, 30598.65, B)}


def money(v):
    return round(float(v) + 0.0, 2)


@pytest.fixture(scope='module')
def owner():
    return login_session(FIX['company']['company_code'], FIX['company']['owner_phone'])


def get(s, path, params=None, ok=200):
    r = s.get(BASE_URL + path, params=params or {}, timeout=90)
    assert r.status_code == ok, (path, params, r.status_code, r.text[:300])
    return r.json() if 'json' in r.headers.get('content-type', '') else r.content


EVIDENCE_DATE = '2026-11-12'  # lender interest accrues daily; expected all-time numbers were fixed on this date


def ledger(s, pid, frm=None, to=None, site=None, ok=200):
    params = {k: v for k, v in (('from_date', frm), ('to_date', to or EVIDENCE_DATE), ('site_ids', site)) if v}
    return get(s, f'/api/ledgers/{pid}', params, ok)


def check_statement(d, totals):
    assert tuple(money(d['summary'][k]) for k in KEYS) == tuple(money(v) for v in totals)
    running = d['summary']['opening_balance']
    for e in d['entries']:
        running = money(running + e['debit'] - e['credit'])
        assert e['balance'] == running
    assert d['reconciliation']['status'] == 'matched' and d['missing_history'] == [] and d['entries_complete']


def test_journey_complete_and_guards_refused():
    assert J.get('complete') and all(op.get('status') == 200 for op in J['operations'].values())
    for key, probe in J['rejections'].items():
        assert probe['status'] == probe['expected'], (key, probe)
    assert J['rejections']['reverse-retry']['response']['reversal']['id'] == IDS['pay_aug_reversal']
    # Refused probes wrote nothing: exact native event counts.
    q = lambda coll, loan: DB[coll].count_documents({'company_id': CID, 'loan_id': loan})
    assert (q('loan_disbursements_v2', L1), q('loan_payments_v2', L1), q('loan_rate_events', L1)) == (3, 6, 1)
    assert (q('loan_disbursements_v2', L2), q('loan_payments_v2', L2)) == (0, 2)
    assert DB.salary_payments.count_documents({'company_id': CID, 'staff_id': IDS['staff_id']}) == 8
    assert DB.payments.count_documents({'company_id': CID, 'source_module': 'salary_payout_reversal', 'source_payment_id': {'$exists': True},
                                        'party_id': STAFF}) == 2
    assert DB.loans.count_documents({'company_id': CID}) == 0, 'legacy loan residue must stay removed'


@pytest.mark.parametrize('cut', list(STAFF_CUTS))
def test_staff_dated_positions(owner, cut):
    totals, payable, advance = STAFF_CUTS[cut]
    d = ledger(owner, STAFF, *cut)
    check_statement(d, totals)
    assert (d['summary']['salary_payable'], d['summary']['advance_outstanding']) == (payable, advance)
    assert money(d['summary']['salary_payable'] - d['summary']['advance_outstanding'] + d['summary']['other_balance']) == totals[3]


def test_staff_period_flows(owner):
    s = ledger(owner, STAFF)['summary']
    assert (s['salary_entitled'], s['salary_recovered_net'], s['salary_paid_net']) == (2260.14, 50, 1450.07)
    assert money(s['salary_entitled'] - s['salary_recovered_net'] - s['salary_paid_net']) == s['salary_payable']
    assert (s['advance_paid'], s['advance_recovered_net'], s['advance_refunded_net']) == (250, 50, 0)
    assert money(s['advance_paid'] - s['advance_recovered_net'] - s['advance_refunded_net']) == s['advance_outstanding']
    p = ledger(owner, STAFF, '2026-09-01')['summary']
    assert (p['salary_entitled'], p['salary_recovered_net'], p['salary_paid_net'], p['advance_recovered_net']) == (0, -100, 830.07, -100)


@pytest.mark.parametrize('site', [A, B])
def test_staff_site_split(owner, site):
    totals, payable, advance = STAFF_SITES[site]
    d = ledger(owner, STAFF, site=site)
    check_statement(d, totals)
    assert {e['site_id'] for e in d['entries']} == {site}
    assert (d['summary']['salary_payable'], d['summary']['advance_outstanding']) == (payable, advance)


def test_staff_reports_agree(owner):
    sid = IDS['staff_id']
    sal = get(owner, f'/api/salary-v2/ledger/{sid}')['summary']
    assert (sal['salary_payable'], sal['advance_outstanding'], sal['closing_balance']) == (760.07, 200, 560.07)
    row = next(r for r in get(owner, '/api/salary-v2/reports/total-report', {'staff_id': sid})['sections']['staff'] if r['staff_id'] == sid)
    assert (row['total_salary_due'], row['total_salary_paid'], row['salary_payable'], row['advance_outstanding'], row['combined_balance']) == \
        (2210.14, 1450.07, 760.07, 200, 560.07)
    c3 = {r['site_id']: r for r in get(owner, '/api/simple-reports/people/staff-advance', {'party_ids': STAFF})['table']}
    assert {k: (r['salary_due'], r['advance_pending'], r['combined_net']) for k, r in c3.items()} == {A: (528.04, 200, 328.04), B: (232.03, 0, 232.03)}
    c1 = get(owner, '/api/simple-reports/people/party-summary', {'party_ids': STAFF})['sections']
    assert money(sum(r['amount'] for r in c1['payables'] if r['party_id'] == STAFF)) == 760.07
    assert money(sum(r['amount'] for r in c1['receivables'] if r['party_id'] == STAFF)) == 200


def test_salary_reversal_sources():
    for original_id, amount, when in ((IDS['pay_aug_full'], 980.07, '2026-09-05'), (IDS['pay_aug_400'], 400, '2026-09-07')):
        orig = DB.salary_payments.find_one({'company_id': CID, 'id': original_id}, {'_id': 0})
        contra = DB.salary_payments.find_one({'company_id': CID, 'reverses_salary_payment_id': original_id}, {'_id': 0})
        assert orig['status'] == 'reversed' and contra['amount'] == -amount and contra['payment_date'] == when
        assert contra['site_costs'] == orig['site_costs']
        cash = DB.payments.find_one({'company_id': CID, 'id': contra['source_payment_id']}, {'_id': 0})
        assert (cash['amount'], cash['bank_account_id'], cash['reversal_of']) == (-amount, orig['bank_account_id'], orig['source_payment_id'])
    aug = DB.salary_slips.find_one({'company_id': CID, 'id': IDS['aug_slip']}, {'_id': 0})
    july = DB.salary_slips.find_one({'company_id': CID, 'id': IDS['july_slip']}, {'_id': 0})
    assert (aug['paid_amount'], aug['balance'], aug['payment_status']) == (400, 580.07, 'partial')
    assert (july['net_salary'], july['paid_amount'], july['balance']) == (930.07, 930.07, 0)
    assert aug['gross'] == july['gross'] == 1100.08, 'payout reversal must not touch payroll cost'


@pytest.mark.parametrize('cut', list(LENDER_CUTS))
def test_lender_dated_positions(owner, cut):
    d = ledger(owner, LENDER, *cut)
    expected = LENDER_CUTS[cut]
    if isinstance(expected, tuple):
        check_statement(d, expected)
    else:
        check_statement(d, (0, d['summary']['total_debit'], d['summary']['total_credit'], expected))
    assert all(p['difference'] == 0 for p in d['summary']['loan_positions'])


def test_lender_all_time(owner):
    d = ledger(owner, LENDER)
    s = d['summary']
    check_statement(d, (0, 113957.42, 38850.00, 75107.42))
    assert (s['principal_outstanding'], s['interest_accrued_unpaid'], s['prepaid_interest'], s['interest_payable_net']) == (75000, 598.65, 491.23, 107.42)
    assert (s['principal_received'], s['principal_repaid_net'], s['interest_accrued'], s['interest_paid_net']) == (80000, 5000, 3307.42, 3550)
    for p in s['loan_positions']:
        assert (p['principal_outstanding'], p['interest_accrued_unpaid'], p['prepaid_interest'], p['ledger_balance']) == LOANS[p['loan_id']][:4]
    kinds = [e['type'] for e in d['entries']]
    assert kinds.count('loan_drawdown') == 2 and kinds.count('loan_drawdown_reversal') == 1 and kinds.count('loan_interest_refund') == 1
    assert kinds.count('opening_loan_principal') == 1 and kinds.count('opening_loan_interest_due') == 1 and kinds.count('opening_loan_interest_credit') == 1


@pytest.mark.parametrize('loan', [L1, L2])
def test_lender_site_split(owner, loan):
    principal, unpaid, prepaid, balance, site = LOANS[loan]
    d = ledger(owner, LENDER, site=site)
    check_statement(d, (0, d['summary']['total_debit'], d['summary']['total_credit'], balance))
    assert {e['site_id'] for e in d['entries']} == {site} and {e.get('loan_id') for e in d['entries']} == {loan}


def test_lender_reports_agree(owner):
    c5 = {p['source_id']: p for p in get(owner, '/api/simple-reports/people/lender-interest', {'date_to': EVIDENCE_DATE})['sections']['positions']}
    for loan, (principal, unpaid, prepaid, _, site) in LOANS.items():
        assert (c5[loan]['principal_outstanding'], c5[loan]['interest_accrued_unpaid'], c5[loan]['prepaid_interest'], c5[loan]['site_id']) == (principal, unpaid, prepaid, site)
    rows = {r['id']: r for r in get(owner, '/api/source-reports/loan-interest', {'from_date': '2026-07-01', 'to_date': '2026-10-31'})['rows']}
    assert (rows[L1]['period_interest_cost'], rows[L1]['period_interest_cash'], rows[L1]['closing_prepaid']) == (2160.82, 2800, 639.18)
    assert (rows[L2]['period_interest_cost'], rows[L2]['period_interest_cash'], rows[L2]['closing_accrued_unpaid']) == (909.88, 750, 509.88)
    c1 = get(owner, '/api/simple-reports/people/party-summary', {'party_ids': LENDER, 'date_to': EVIDENCE_DATE})['sections']
    pay = money(sum(r['amount'] for r in c1['payables'] if r['party_id'] == LENDER))
    rec = money(sum(r['amount'] for r in c1['receivables'] if r['party_id'] == LENDER))
    assert (pay, rec, money(pay - rec)) == (75598.65, 491.23, 75107.42)


def test_bank_book_once(owner):
    bank = get(owner, '/api/source-reports/bank-book', {'bank_account_id': IDS['bank_id'], 'from_date': '2026-06-01', 'to_date': '2026-12-31'})['banks'][0]
    # UI reversal +400 and native repay −400 net to zero. 300000 − staff 1650.07 net cash + lender (70000 − 20000 − 7800 − 750).
    assert (bank['opening_introduced'], bank['total_debit'], bank['total_credit'], bank['closing_balance'], bank['transactions']) == \
        (300000, 41820.14, 81620.07, 339799.93, 22)


@pytest.mark.parametrize('pid', [STAFF, LENDER])
def test_exports_match_screen(owner, pid):
    d = ledger(owner, pid)
    book = openpyxl.load_workbook(io.BytesIO(get(owner, f'/api/ledgers/{pid}/export/excel', {'to_date': EVIDENCE_DATE})), read_only=True)
    cells = [c for row in book.active.iter_rows(values_only=True) for c in row if c is not None]
    for e in d['entries']:
        assert e['row_id'] in cells
    assert d['summary']['closing_balance'] in cells
    pdf = get(owner, f'/api/ledgers/{pid}/export/pdf', {'to_date': EVIDENCE_DATE})
    from pypdf import PdfReader
    text = ''.join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages)
    assert f"{d['summary']['closing_balance']}" in text.replace(',', '')


def test_source_details_open(owner):
    assert get(owner, f'/api/loans-v2/{L1}')['id'] == L1
    assert get(owner, f"/api/salary-v2/slips/{IDS['july_slip']}")['slip']['id'] == IDS['july_slip']
    assert get(owner, f"/api/staff-advances/{IDS['advance_id']}")['advance']['id'] == IDS['advance_id']
    assert get(owner, f"/api/opening-balances/{IDS['arrears-300']}")['entry']['id'] == IDS['arrears-300']


ACTORS = [('FU1750', '9017532602', A, B), ('FU1750', '9017532603', B, A), ('FU1750', '9017532604', A, B),
          ('JO2026', '9000000209', None, None), ('JO2026', '9000000201', None, None)]


@pytest.mark.parametrize('actor', ACTORS, ids=['siteA', 'siteB', 'readonlyA', 'nogrant', 'crosscompany'])
def test_scoped_actors(owner, actor):
    code, phone, allowed, denied = actor
    s = login_session(code, phone)
    me = get(s, '/api/auth/me')['user']
    grant = 'ledger_view' in me.get('permissions', []) or 'operations.ledgers.view' in me.get('permission_keys', [])
    if code != FIX['company']['company_code']:
        for pid in (STAFF, LENDER):
            r = s.get(BASE_URL + f'/api/ledgers/{pid}', timeout=60)
            assert r.status_code == (404 if grant else 403), (phone, r.status_code)
        return
    assert grant, 'fixture actor lost its existing ledger grant'
    staff = ledger(s, STAFF)
    assert {e['site_id'] for e in staff['entries']} <= {allowed}
    # The 60/40 payroll slips span both sites, so single-site actors see only their own advances/arrears.
    rows = sorted((e['type'], e['debit'], e['credit']) for e in staff['entries'])
    if allowed == A:
        assert rows == sorted([('opening_salary_arrears', 300, 0), ('advance', 0, 200), ('advance_recovery', 100, 0), ('salary_payment', 0, 120),
                               ('advance_refund', 40, 0), ('advance_refund_reversal', 0, 40), ('advance_recovery_reversal', 0, 100)])
    else:
        assert rows == sorted([('opening_staff_advance', 0, 50), ('advance_recovery', 50, 0)])
    assert staff['summary']['closing_balance'] == (-20.0 if allowed == A else 0.0)
    lender = ledger(s, LENDER)
    assert {e.get('loan_id') for e in lender['entries']} == {L1 if allowed == A else L2}
    assert lender['summary']['closing_balance'] == LOANS[L1 if allowed == A else L2][3]
    for pid in (STAFF, LENDER):
        assert s.get(BASE_URL + f'/api/ledgers/{pid}', params={'site_ids': denied}, timeout=60).status_code == 403
    assert s.get(BASE_URL + f'/api/loans-v2/{L2 if allowed == A else L1}', timeout=60).status_code == 403
