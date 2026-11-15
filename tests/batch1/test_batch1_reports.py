"""Batch1 report IDs Q02, V38, Q12, S03 against the existing native journeys (GET-only, no writes)."""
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

R = Path('/app/test_reports/batch1')
FIX = json.loads(Path('/app/test_reports/full175/manifest.json').read_text())
S = json.loads((R / 'supplier_ledger_journey.json').read_text())
T = json.loads((R / 'trade_journey.json').read_text())
U = json.loads((R / 'trade_ui_journey.json').read_text())
SL = json.loads((R / 'staff_lender_journey.json').read_text())
CID, A, B = FIX['company']['company_id'], FIX['masters']['F175A']['id'], FIX['masters']['F175B']['id']
ENV = dotenv_values('/app/backend/.env')
DB = MongoClient(ENV['MONGO_URL'])[ENV['DB_NAME']]
TRADE = {'supplier': S['supplier_id'], 'ret_supplier': S['retention_supplier_id'], 'labour': T['parties']['labour_contractor'],
         'sub': T['parties']['subcontractor'], 'ui_labour': U['parties']['labour_contractor'], 'ui_sub': U['parties']['subcontractor']}
PEOPLE = {**TRADE, 'staff': SL['ids']['staff_party_id'], 'lender': SL['ids']['lender_party_id']}
# Final positions proven in the earlier Batch1 journeys: (supplier liability, held, tax due, unapplied advance).
TRADE_FINAL = {'supplier': (100, 0, 0, 100), 'ret_supplier': (0, 0, 0, 0), 'labour': (70, 0, 0, 70), 'sub': (90, 0, 0, 90),
               'ui_labour': (0, 0, 0, 0), 'ui_sub': (0, 0, 0, 0)}
CLOSING = {'staff': 560.07, 'lender': 75107.42}
EVIDENCE_DATE = '2026-11-12'  # lender interest accrues daily; expected closings were fixed on this date
CUTS = ['2026-01-15', '2026-01-28', '2026-02-02', '2026-04-11', '2026-04-14', '2026-08-31', '2026-10-31']
LEDGER_KEYS = ('opening_balance', 'total_debit', 'total_credit', 'closing_balance')


@pytest.fixture(scope='module')
def owner():
    return login_session(FIX['company']['company_code'], FIX['company']['owner_phone'])


def get(s, path, params=None, ok=200):
    r = s.get(BASE_URL + path, params=params or {}, timeout=120)
    assert r.status_code == ok, (path, params, r.status_code, r.text[:300])
    return r.json()


def ledger(s, pid, frm=None, to=None, site=None):
    return get(s, f'/api/ledgers/{pid}', {k: v for k, v in (('from_date', frm), ('to_date', to), ('site_ids', site)) if v})


def q02(s, pid, frm=None, to=None, site=None):
    params = {k: v for k, v in (('supplier_ids', pid), ('date_from', frm), ('date_to', to), ('site_ids', site)) if v}
    return get(s, '/api/simple-reports/suppliers/transactions', params)['sections']


def positions(q):
    s = q['summary']
    return tuple(s[f'closing_{k}'] for k in ('supplier_liability', 'held_retention', 'tax_due', 'unapplied_advance'))


def ledger_positions(led):
    s = led['summary']
    return (round(s['payable_now'] + s['held_retention'], 2), s['held_retention'], s['withholding_due'], s['unapplied_advance'])


# ── Q02 Supplier Transactions ──
@pytest.mark.parametrize('name', list(TRADE))
def test_q02_final_positions_and_cash(owner, name):
    pid = TRADE[name]
    q = q02(owner, pid)
    assert positions(q) == TRADE_FINAL[name] == ledger_positions(ledger(owner, pid))
    cash = round(sum(p['amount'] for p in DB.payments.find({'company_id': CID, 'party_id': pid})), 2)
    parents = [b['id'] for b in DB.bills.find({'company_id': CID, 'party_id': pid}, {'id': 1})]
    parents += [o['id'] for o in DB.opening_balances.find({'company_id': CID, 'entity_id': pid}, {'id': 1})]
    tax = round(sum(r['amount'] for r in DB.bill_withholding_remittances.find({'company_id': CID, 'bill_id': {'$in': parents}})), 2)
    assert (q['summary']['period_supplier_cash_net'], q['summary']['period_tax_remitted']) == (cash, tax)
    assert q['summary']['period_cash_out'] == round(cash + tax, 2) and q['summary']['missing_history_count'] == 0
    rows = q['transactions']
    # Every native payment and bill appears exactly once; contras never drive a running position below zero.
    assert sorted(r['source_id'] for r in rows if r['source_type'] == 'payment') == \
        sorted(p['id'] for p in DB.payments.find({'company_id': CID, 'party_id': pid}, {'id': 1}))
    real = {b['id'] for b in DB.bills.find({'company_id': CID, 'party_id': pid}, {'id': 1})}
    assert sorted(r['source_id'] for r in rows if r['type'] == 'invoice' and r['source_id'] in real) == sorted(real)
    assert all(min(r['unapplied_advance'], r['held_retention'], r['tax_due']) >= 0 for r in rows)
    assert all(r['site_name'] and r['label'].startswith(r['supplier']) for r in rows)


@pytest.mark.parametrize('cut', CUTS)
def test_q02_cutoffs_match_ledgers(owner, cut):
    for name, pid in TRADE.items():
        assert positions(q02(owner, pid, to=cut)) == ledger_positions(ledger(owner, pid, to=cut)), (name, cut)


@pytest.mark.parametrize('cut', ['2026-01-20', '2026-01-29', '2026-04-12'])
def test_q02_window_opening_is_previous_close(owner, cut):
    from datetime import date, timedelta
    before = (date.fromisoformat(cut) - timedelta(days=1)).isoformat()
    for pid in TRADE.values():
        window, prior = q02(owner, pid, frm=cut)['summary'], q02(owner, pid, to=before)['summary']
        assert tuple(window[f'opening_{k}'] for k in ('supplier_liability', 'held_retention', 'tax_due', 'unapplied_advance')) == positions({'summary': prior})


def test_q02_site_split_adds_up(owner):
    for name, pid in TRADE.items():
        whole, a, b = positions(q02(owner, pid)), positions(q02(owner, pid, site=A)), positions(q02(owner, pid, site=B))
        assert tuple(round(x + y, 2) for x, y in zip(a, b)) == whole, name
        assert positions(q02(owner, pid, site=A)) == ledger_positions(ledger(owner, pid, site=A)), name


def test_q02_rejects_checked_subset(owner):
    r = owner.get(BASE_URL + '/api/simple-reports/suppliers/transactions', params={'checked': 'checked'}, timeout=60)
    assert r.status_code == 400


# ── V38 Party Ledger (Full Reports) equals the Ledgers screen ──
SECTION = {'staff': ('staff_ledger_summary', 'staff_ledger'), 'lender': ('lender_ledger_summary', 'lender_ledger')}


@pytest.mark.parametrize('name', list(PEOPLE))
@pytest.mark.parametrize('window', [('2026-01-01', None, None), ('2026-07-01', '2026-09-30', None), ('2026-01-01', None, 'A'), ('2026-01-01', None, 'B')])
def test_v38_equals_ledgers(owner, name, window):
    frm, to, site = window
    site = {'A': A, 'B': B}.get(site)
    pid = PEOPLE[name]
    params = {k: v for k, v in (('from_date', frm), ('to_date', to), ('site_id', site)) if v}
    v = get(owner, f'/api/reports/parties/ledger/{pid}', params)
    summary_key, rows_key = SECTION.get(name, ('ledger_summary', 'ledger'))
    led = ledger(owner, pid, frm, to or v['period']['to'], site)
    sec = v['sections']
    assert {k: sec[summary_key][k] for k in LEDGER_KEYS} == {k: led['summary'][k] for k in LEDGER_KEYS}
    assert [r['row_id'] for r in sec[rows_key]] == [e['row_id'] for e in led['entries']]
    assert all(r['source_type'] == e.get('entity_type') and r['source_id'] == e.get('entity_id') for r, e in zip(sec[rows_key], led['entries']))
    if name == 'lender':
        assert {p['loan_id']: p['ledger_balance'] for p in sec['loans']} == {p['loan_id']: p['ledger_balance'] for p in led['summary']['loan_positions']}


def test_v38_all_history_closings(owner):
    for name, closing in CLOSING.items():
        summary_key = SECTION[name][0]
        assert get(owner, f"/api/reports/parties/ledger/{PEOPLE[name]}", {'from_date': '2026-01-01', 'to_date': EVIDENCE_DATE})['sections'][summary_key]['closing_balance'] == closing


# ── Q12 Party Transactions = every party's own ledger ──
def check_register(s, params, site=None, frm=None, to=None):
    d = get(s, '/api/simple-reports/people/transactions', params)['sections']
    rows = {r['party_id']: r for r in d['parties']}
    assert sum(r['transaction_count'] for r in d['parties']) == len(d['transactions']) == d['summary']['transaction_count']
    for key in LEDGER_KEYS:
        assert round(sum(r[key] for r in d['parties']), 2) == d['summary'][key]
    for pid, row in rows.items():
        led = ledger(s, pid, frm, to, site)
        assert {k: row[k] for k in LEDGER_KEYS} == {k: led['summary'][k] for k in LEDGER_KEYS}, row['party']
        assert [t['row_id'] for t in d['transactions'] if t['party_id'] == pid] == [e['row_id'] for e in led['entries']]
    days = [t['date'] for t in d['transactions']]
    assert days == sorted(days)
    return d


def test_q12_company_register(owner):
    d = check_register(owner, {'date_to': EVIDENCE_DATE}, to=EVIDENCE_DATE)
    rows = {r['party_id']: r for r in d['parties']}
    assert {n: rows[p]['closing_balance'] for n, p in PEOPLE.items()} == {**{n: 0.0 for n in TRADE}, **CLOSING}
    all_parties = {p['id'] for p in DB.parties.find({'company_id': CID}, {'id': 1})}
    assert set(rows) <= all_parties


@pytest.mark.parametrize('params', [{'party_type': 'staff'}, {'party_type': 'lender,staff'}, {'site_ids': A}, {'site_ids': B},
                                    {'date_from': '2026-07-01', 'date_to': '2026-09-30'}, {'party_ids': f"{PEOPLE['staff']},{PEOPLE['supplier']}"}])
def test_q12_filters(owner, params):
    d = check_register(owner, params, params.get('site_ids'), params.get('date_from'), params.get('date_to'))
    if 'party_type' in params:
        assert {r['party_type'] for r in d['parties']} <= set(params['party_type'].split(','))
    if 'party_ids' in params:
        assert {r['party_id'] for r in d['parties']} <= set(params['party_ids'].split(','))
    if 'site_ids' in params:
        names = {s['id']: s['name'] for s in DB.sites.find({'company_id': CID}, {'id': 1, 'name': 1})}
        assert {t['site_name'] for t in d['transactions']} <= {names[params['site_ids']]}


def test_q12_rejects_checked_subset(owner):
    assert owner.get(BASE_URL + '/api/simple-reports/people/transactions', params={'checked': 'unchecked'}, timeout=60).status_code == 400


# ── S03 Staff Salary Ledger (Salary → Reports) ──
S03 = {(None, None, None): (2210.14, 1450.07, 760.07, 200, 560.07), (None, None, A): (1446.08, 918.04, 528.04, 200, 328.04),
       (None, None, B): (764.06, 532.03, 232.03, 0, 232.03), (None, '2026-07-31', None): (1130.07, 0, 1130.07, 100, 1030.07),
       (None, '2026-08-31', None): (2110.14, 620, 1490.14, 100, 1390.14), (None, '2026-09-05', None): (2210.14, 1050.07, 1160.07, 200, 960.07)}


@pytest.mark.parametrize('cut', list(S03))
def test_s03_staff_positions(owner, cut):
    frm, to, site = cut
    params = {k: v for k, v in (('date_from', frm), ('date_to', to), ('site_id', site)) if v}
    d = get(owner, '/api/salary-v2/reports/staff-ledger-summary', params)
    row = next(r for r in d['data'] if r['staff_id'] == SL['ids']['staff_id'])
    assert (row['total_salary_due'], row['total_salary_paid'], row['salary_payable'], row['advance_outstanding'], row['combined_balance']) == S03[cut]
    led = ledger(owner, PEOPLE['staff'], frm, to, site)['summary']
    assert (row['salary_payable'], row['advance_outstanding'], row['combined_balance']) == (led['salary_payable'], led['advance_outstanding'], led['closing_balance'])


def test_s03_month_cutoff_and_period(owner):
    sid = SL['ids']['staff_id']
    row = next(r for r in get(owner, '/api/salary-v2/reports/staff-ledger-summary', {'month': '2026-08'})['data'] if r['staff_id'] == sid)
    assert (row['salary_payable'], row['combined_balance']) == (1490.14, 1390.14)
    row = next(r for r in get(owner, '/api/salary-v2/reports/staff-ledger-summary', {'date_from': '2026-09-01'})['data'] if r['staff_id'] == sid)
    assert (row['opening_salary_balance'], row['period_salary_entitlement_change'], row['period_salary_paid']) == (1490.14, 100, 830.07)


# ── Access, exports ──
ACTORS = [('FU1750', '9017532602', A, B), ('FU1750', '9017532603', B, A), ('FU1750', '9017532604', A, B), ('JO2026', '9000000209', None, None)]


@pytest.mark.parametrize('actor', ACTORS, ids=['siteA', 'siteB', 'readonlyA', 'nogrant'])
def test_scoped_actors(actor):
    code, phone, allowed, denied = actor
    s = login_session(code, phone)
    paths = [('/api/simple-reports/suppliers/transactions', 'site_ids'), ('/api/simple-reports/people/transactions', 'site_ids'),
             (f"/api/reports/parties/ledger/{PEOPLE['supplier']}", 'site_id'), ('/api/salary-v2/reports/staff-ledger-summary', 'site_id')]
    if not allowed:
        for path, _ in paths:
            assert s.get(BASE_URL + path, timeout=60).status_code == 403
        return
    names = {x['id']: x['name'] for x in DB.sites.find({'company_id': CID}, {'id': 1, 'name': 1})}
    for path, key in paths:
        assert s.get(BASE_URL + path, params={key: denied}, timeout=60).status_code == 403
    q = get(s, '/api/simple-reports/suppliers/transactions')['sections']
    assert {r['site_id'] for r in q['transactions']} <= {allowed}
    d = check_register(s, {}, None)
    assert {t['site_name'] for t in d['transactions']} <= {names[allowed]}
    v = get(s, f"/api/reports/parties/ledger/{PEOPLE['staff']}", {'from_date': '2026-01-01'})['sections']
    assert v['staff_ledger_summary']['closing_balance'] == (-20.0 if allowed == A else 0.0)
    s03 = get(s, '/api/salary-v2/reports/staff-ledger-summary')['data']
    mine = [r for r in s03 if r['staff_id'] == SL['ids']['staff_id']]
    assert [(r['salary_payable'], r['advance_outstanding']) for r in mine] == ([(180, 200)] if allowed == A else [])


def test_cross_company_cannot_open_party():
    s = login_session('JO2026', '9000000201')
    assert s.get(BASE_URL + f"/api/reports/parties/ledger/{PEOPLE['staff']}", timeout=60).status_code == 404
    d = get(s, '/api/simple-reports/people/transactions')['sections']
    assert not {r['party_id'] for r in d['parties']} & set(PEOPLE.values())


@pytest.mark.parametrize('report', ['q12', 'q02', 'v38'])
def test_export_contains_every_row(owner, report):
    path, rows_key = {'q12': ('/api/simple-reports/people/transactions', 'transactions'),
                      'q02': ('/api/simple-reports/suppliers/transactions', 'transactions'),
                      'v38': (f"/api/reports/parties/ledger/{PEOPLE['lender']}?from_date=2026-01-01", 'lender_ledger')}[report]
    payload = get(owner, path)
    r = owner.post(BASE_URL + '/api/export/report', json={'report_name': payload['report_name'], 'data': payload, 'format': 'excel'}, timeout=120)
    assert r.status_code == 200
    book = openpyxl.load_workbook(io.BytesIO(r.content), read_only=True)
    cells = {c for ws in book.worksheets for row in ws.iter_rows(values_only=True) for c in row if c is not None}
    key = 'source_id' if report == 'q02' else 'row_id'
    assert all(row[key] in cells for row in payload['sections'][rows_key])
    if report == 'q12':
        assert payload['sections']['summary']['closing_balance'] in cells
