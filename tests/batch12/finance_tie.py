"""Batch12 — GET-only tie (milan) of L07 / R02 Bank Book, F10 Bank Reconciliation, Q15 / D11 Loans, R01 Loan Interest, D12 FD/BG, G01–G06.

Independent oracle = raw bank / loan / FD / BG source collections replayed here (never copied from a response) + the B12 journey inputs (hard-coded).
Bank: every posted bank-cash source family re-implemented (mirrors once, negative = opposite side), opening events by date, for every bank × 8 windows;
L07 = R02 = F10 = oracle, running balance ends at closing. Loans: B12 loans' principal / value-dated interest / pools replayed (ACTUAL/365, monthly
periods rounded); every loan: Q15 = D11 = Σ rows, R01 rows = Q15 positions. FD/BG: every FD / BG position, lien, charge and movement replayed per
window × site scope; G01–G06 and D12 = oracle. Plus journey checks, exports, viewers / read-only / cross-company and "probes wrote nothing". Writes nothing.
"""
import io
import json
import sys
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from dateutil.relativedelta import relativedelta
from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session  # noqa: E402

LOCAL = 'http://localhost:8001'
CID = 'ba520f66-00a8-4cb7-be9f-2a16f3841947'
A, B = '784cea58-f95f-4a1a-9ecb-b02c01269803', '773bec4c-ef2f-417a-a70d-353efdfb07d7'
J = json.loads(Path('/app/test_reports/batch12/finance_journey.json').read_text())
CLEANED = Path('/app/test_reports/batch12/cleanup_applied.json').exists()
IDS = J['ids']
TODAY = date.today().isoformat()
WINDOWS = {'all': (None, TODAY), 'fy': ('2026-04-01', TODAY), 'oct': ('2026-10-01', '2026-10-31'), 'nov1_10': ('2026-11-01', '2026-11-10'),
           'nov': ('2026-11-01', '2026-11-16'), 'b12': ('2026-10-20', TODAY), 'd1107': ('2026-11-07', '2026-11-07'), 'today': (TODAY, TODAY)}
SCOPES = {'all': None, 'A': {A}, 'B': {B}, 'AB': {A, B}}
CHECKS, FAILS = [0], []
env = dotenv_values('/app/backend/.env')
DB = MongoClient(env['MONGO_URL'])[env['DB_NAME']]
COLS = ('bank_accounts', 'payments', 'govt_receipts', 'loan_disbursements_v2', 'loan_payments_v2', 'fd_master', 'fd_cash_movements', 'bill_withholding_remittances',
        'bg_charges', 'bg_master', 'bg_lien_events', 'p2_receipts', 'other_income', 'expenses', 'salary_payments', 'loans_v2')
RAW = {c: list(DB[c].find({'company_id': CID}, {'_id': 0})) for c in COLS}


def check(label, got, want, tol=0.005):
    CHECKS[0] += 1
    if isinstance(want, (int, float)) and not isinstance(want, bool):
        ok = isinstance(got, (int, float)) and not isinstance(got, bool) and abs(float(got) - float(want)) <= tol
    else:
        ok = got == want
    if not ok:
        FAILS.append(f'{label}: expected {want!r} got {got!r}')


def p(v):
    return int(round(float(v or 0) * 100))


def rs(x):
    return round(x / 100, 2)


def inside(day, start, end):
    return bool(day) and (not start or day >= start) and day <= end


def prev_day(start):
    return (date.fromisoformat(start) - timedelta(days=1)).isoformat() if start else None


# ── bank oracle ──────────────────────────────────────────────────────────────
def bank_lines():
    """(bank_id, date, signed paise) for every posted bank-cash source, mirrors once."""
    pay = RAW['payments']
    mirrored = lambda field, doc: any(x.get(field) == doc['id'] for x in pay) or any(x['id'] == doc.get('source_payment_id') for x in pay)  # noqa: E731
    bgs = {b['id']: b for b in RAW['bg_master']}
    fam = [('payments', 'payment_date', 'amount', -1, lambda d: d.get('is_cash') is not True),
           ('govt_receipts', 'receipt_date', 'net_amount', 1, None), ('loan_disbursements_v2', 'date', 'amount', 1, None),
           ('fd_master', 'start_date', 'principal_amount', -1, lambda d: d.get('funding_basis') not in ('record_only', 'opening_balance')),
           ('fd_cash_movements', 'movement_date', 'amount', 1, None), ('bill_withholding_remittances', 'remittance_date', 'amount', -1, None),
           ('bg_charges', 'charge_date', 'total_amount', -1, lambda d: d['bg_id'] in bgs), ('p2_receipts', 'receipt_date', 'amount_received', 1, lambda d: d.get('mode') != 'cash'),
           ('other_income', 'income_date', 'bank_amount', 1, lambda d: d.get('auto_source') != 'fd_interest'),
           ('expenses', 'expense_date', 'amount', -1, lambda d: d.get('is_cash') is not True and 'salary_payment_id' not in d and not mirrored('source_expense_id', d)),
           ('salary_payments', 'payment_date', 'amount', -1, lambda d: d.get('payment_mode') != 'cash' and not mirrored('source_salary_payment_id', d)),
           ('loan_payments_v2', 'date', 'amount_total', -1, lambda d: not mirrored('source_loan_payment_id', d))]
    out = []
    for col, field, amount, sign, keep in fam:
        for d in RAW[col]:
            if d.get('is_deleted') is True or (keep and not keep(d)):
                continue
            bank = d.get('bank_account_id') or (bgs[d['bg_id']].get('bank_account_id') if col == 'bg_charges' else None)
            if bank and d.get(field):
                out.append((bank, d[field], sign * p(d.get(amount)), col))
    return out


LINES = bank_lines()


def opening(bank, cutoff):
    events = bank.get('opening_events')
    if events is not None:
        return sum(p(e['amount']) for e in events if not cutoff or e['effective_date'] <= cutoff)
    eff = str(bank.get('opening_date') or bank.get('opening_balance_date') or '')[:10]
    if eff and cutoff and eff > cutoff:
        return 0
    v = p(bank.get('opening_balance'))
    return -v if bank.get('opening_balance_type') in ('dr', 'debit') else v


def o_bank(start, end):
    out = {}
    for bank in RAW['bank_accounts']:
        mine = [x for x in LINES if x[0] == bank['id'] and x[1] <= end]
        before = [x for x in mine if start and x[1] < start]
        during = [x for x in mine if not start or x[1] >= start]
        initial = opening(bank, prev_day(start) if start else end)
        introduced = opening(bank, end) - initial
        op_ = initial + sum(x[2] for x in before)
        credit, debit = sum(x[2] for x in during if x[2] > 0), -sum(x[2] for x in during if x[2] < 0)
        out[bank['id']] = {'opening': op_, 'introduced': introduced, 'credit': credit, 'debit': debit, 'closing': op_ + introduced + credit - debit,
                           'count': len(during), 'opening_lines': sum(1 for e in bank.get('opening_events') or [] if start and inside(e['effective_date'], start, end))}
    return out


# ── loan oracle (B12 loans: drawdowns basis, ACTUAL/365, monthly, untargeted pools, no rate change) ─────────────
def r2(x):
    return Decimal(x).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def loan_events(lid):
    draws = [d for d in RAW['loan_disbursements_v2'] if d['loan_id'] == lid]
    pays = [x for x in RAW['loan_payments_v2'] if x['loan_id'] == lid]
    return draws, pays


def principal_on(draws, pays, day):
    return sum(Decimal(str(d['amount'])) for d in draws if d['date'] <= day) - sum(Decimal(str(x.get('allocation_principal') or 0)) for x in pays if x['date'] <= day)


def accrual(loan, as_of):
    """Σ rounded per monthly period of balance × rate × days / 365, up to as_of. Returns (accrued, matured)."""
    draws, pays = loan_events(loan['id'])
    ps, total, matured = date.fromisoformat(loan['start_date']), Decimal(0), Decimal(0)
    cutoff = date.fromisoformat(as_of)
    while ps <= cutoff:
        pe = ps.replace(day=1) + relativedelta(months=1) - timedelta(days=1)
        acc, day = Decimal(0), ps
        while day <= min(pe, cutoff):
            acc += principal_on(draws, pays, day.isoformat()) * Decimal(str(loan['interest_rate'])) / 100 / Decimal(365)
            day += timedelta(days=1)
        total += r2(acc)
        if pe <= cutoff:
            matured += r2(acc)
        ps = pe + timedelta(days=1)
    return total, matured


def o_loan(loan, start, end):
    draws, pays = loan_events(loan['id'])
    def at(day):
        if not day or day < loan['start_date']:
            return {'principal': Decimal(0), 'accrued': Decimal(0), 'unpaid': Decimal(0), 'prepaid': Decimal(0), 'due': Decimal(0)}
        accrued, matured = accrual(loan, day)
        free = sum(Decimal(str(x.get('allocation_interest') or 0)) for x in pays if x['date'] <= day)
        covered = min(free, accrued)
        return {'principal': principal_on(draws, pays, day), 'accrued': accrued, 'unpaid': accrued - covered, 'prepaid': free - covered,
                'due': matured - min(free, matured)}
    close, before = at(end), at(prev_day(start))
    win = [x for x in pays if inside(x['date'], start, end)]
    return {'principal_outstanding': close['principal'], 'opening_principal': before['principal'], 'period_interest_accrued': close['accrued'] - before['accrued'],
            'interest_accrued_unpaid': close['unpaid'], 'prepaid_interest': close['prepaid'], 'interest_due_unpaid': close['due'],
            'accrued_not_due': close['unpaid'] - close['due'], 'period_draws': sum(Decimal(str(d['amount'])) for d in draws if inside(d['date'], start, end)),
            'period_principal_paid': sum(Decimal(str(x.get('allocation_principal') or 0)) for x in win),
            'period_interest_paid': sum(Decimal(str(x.get('allocation_interest') or 0)) for x in win), 'period_cash_paid': sum(Decimal(str(x['amount_total'])) for x in win)}


# ── FD / BG oracle ───────────────────────────────────────────────────────────
def bg_state(bg, cutoff):
    closed = bg.get('closed_date') or bg.get('close_date') or (bg.get('closed_at') or '')[:10]
    if bg['issue_date'] > cutoff:
        return 'NOT_ISSUED'
    if closed and closed <= cutoff:
        return 'CLOSED'
    return 'ACTIVE' if bg.get('status') in ('ACTIVE', None) or closed else 'MISSING_CLOSE_DATE'


def lien_at(bg, cutoff):
    if bg_state(bg, cutoff) != 'ACTIVE':
        return 0
    events = sorted((e for e in RAW['bg_lien_events'] if e['bg_id'] == bg['id']), key=lambda e: (e['date'], e.get('created_at', ''), e['id']))
    value = events[0].get('previous_lien') if events else bg.get('lien_amount')
    for e in events:
        if e['date'] <= cutoff:
            value = e['lien_amount']
    return p(value)


def o_fd_bg(sites, start, end):
    seen = lambda d: sites is None or d.get('site_id') in sites  # noqa: E731
    fds = [f for f in RAW['fd_master'] if f['start_date'] <= end and seen(f)]
    bgs = [b for b in RAW['bg_master'] if b['issue_date'] <= end and seen(b)]
    fd_rows, bg_rows = {}, {}
    for f in fds:
        moves = [m for m in RAW['fd_cash_movements'] if m['fd_id'] == f['id'] and m['movement_date'] <= end]
        win = [m for m in moves if inside(m['movement_date'], start, end)]
        basis = f.get('funding_basis')
        funded = 0 if basis == 'record_only' else p(f['principal_amount'])
        remaining = funded - sum(p(m.get('principal_returned')) for m in moves)
        held = sum(lien_at(b, end) for b in RAW['bg_master'] if b.get('linked_fd_id') == f['id'])
        first = prev_day(start)
        opening_ = (funded - sum(p(m.get('principal_returned')) for m in moves if m['movement_date'] <= first)) if first and f['start_date'] <= first else 0
        fd_rows[f['id']] = {'remaining': remaining, 'held': held, 'free': max(0, remaining - held), 'opening': opening_,
            'funding': funded if inside(f['start_date'], start, end) else 0, 'released': sum(p(m.get('principal_returned')) for m in win),
            'cash': sum(p(m.get('amount')) for m in win), 'interest': sum(p(m.get('interest_received')) for m in win), 'loss': sum(p(m.get('principal_loss')) for m in win),
            'status': 'CLOSED' if f.get('close_date') and f['close_date'] <= end else 'OPEN', 'moves': len(win)}
    for b in bgs:
        st = bg_state(b, end)
        bg_rows[b['id']] = {'status': st, 'exposure': p(b['bg_amount']) if st == 'ACTIVE' else 0, 'held': lien_at(b, end) if b.get('linked_fd_id') else 0}
    charges = [c for c in RAW['bg_charges'] if c['bg_id'] in bg_rows and inside(c['charge_date'], start, end)]
    return fd_rows, bg_rows, charges


# ── API ─────────────────────────────────────────────────────────────────────
class Api:
    def __init__(self, s):
        self.s = s

    def get(self, path, params=None):
        r = self.s.get(LOCAL + path, params={k: v for k, v in (params or {}).items() if v is not None}, timeout=180)
        return r.status_code, (r.json() if r.headers.get('content-type', '').startswith('application/json') else r.content)

    def ok(self, label, path, params=None):
        code, body = self.get(path, params)
        check(f'{label} HTTP', code, 200)
        return body if code == 200 else None


def sec(body, name):
    return (body or {}).get('sections', {}).get(name, [])


def site_str(sites):
    return ','.join(sorted(sites)) if sites else None


def tie_bank(api, tag, start, end):
    o = o_bank(start, end)
    l07 = api.ok(f'L07 {tag}', '/api/reports/bank-book', {'from_date': start, 'to_date': end})
    if not l07:
        return
    rows = {r['bank_id']: r for r in sec(l07, 'by_bank')}
    check(f'L07 {tag} banks = raw', sorted(rows), sorted(o))
    for bid, x in o.items():
        r = rows.get(bid, {})
        for key, k in (('opening', 'opening'), ('opening_introduced', 'introduced'), ('credit', 'credit'), ('debit', 'debit'), ('closing', 'closing')):
            check(f'L07 {tag} {bid[:8]} {key}', r.get(key), rs(x[k]))
        lines = [e for e in sec(l07, 'entries') if e['bank_id'] == bid]
        check(f'L07 {tag} {bid[:8]} entry count', len(lines), x['count'] + x['opening_lines'])
        check(f'L07 {tag} {bid[:8]} running balance ends at closing', lines[-1]['balance'] if lines else rs(x['opening'] + x['introduced']), rs(x['closing']))
        check(f'L07 {tag} {bid[:8]} Σ lines = in − out', rs(sum(p(e['credit']) - p(e['debit']) for e in lines)), rs(x['introduced'] + x['credit'] - x['debit']))
    sm = sec(l07, 'summary')
    check(f'L07 {tag} closing = Σ banks', sm['closing_balance'], rs(sum(x['closing'] for x in o.values())))
    check(f'L07 {tag} Σ by_source = Σ lines', rs(sum(p(r['credit']) - p(r['debit']) for r in sec(l07, 'by_source'))),
          rs(sum(p(e['credit']) - p(e['debit']) for e in sec(l07, 'entries'))))
    f10 = api.ok(f'F10 {tag}', '/api/reports/financial/bank-reconciliation', {'period': 'custom', 'from_date': start or '2000-01-01', 'to_date': end})
    if f10 and start:
        fr = {r['bank_id']: r for r in sec(f10, 'by_bank')}
        for bid, x in o.items():
            check(f'F10 {tag} {bid[:8]} (opening, in, out, closing)', tuple(fr.get(bid, {}).get(k) for k in ('opening', 'credits', 'debits', 'balance')),
                  (rs(x['opening']), rs(x['credit']), rs(x['debit']), rs(x['closing'])))
        check(f'F10 {tag} total balance', sec(f10, 'summary')['total_balance'], rs(sum(x['closing'] for x in o.values())))
    if start and tag.startswith(('b12', 'nov', 'oct')) and not CLEANED:
        r02 = api.ok(f'R02 {tag}', '/api/source-reports/bank-book', {'bank_account_id': IDS['bank'], 'from_date': start, 'to_date': end})
        if r02:
            x = o[IDS['bank']]
            check(f'R02 {tag} B12 bank summary', tuple(sec(r02, 'summary')[k] for k in ('opening_balance', 'opening_introduced', 'total_credit', 'total_debit', 'closing_balance')),
                  (rs(x['opening']), rs(x['introduced']), rs(x['credit']), rs(x['debit']), rs(x['closing'])))
            check(f'R02 {tag} lines = L07 lines', [e['event_id'] for e in sec(r02, 'entries')], [e['event_id'] for e in sec(l07, 'entries') if e['bank_id'] == IDS['bank']])


LOAN_KEYS = ('principal_outstanding', 'opening_principal', 'period_interest_accrued', 'interest_accrued_unpaid', 'prepaid_interest', 'interest_due_unpaid',
             'accrued_not_due', 'period_draws', 'period_principal_paid', 'period_interest_paid', 'period_cash_paid')


def tie_loans(api, tag, sites, start, end):
    q15 = api.ok(f'Q15 {tag}', '/api/simple-reports/people/lender-interest', {'date_from': start, 'date_to': end, 'site_ids': site_str(sites)})
    if not q15:
        return
    pos = {r['source_id']: r for r in sec(q15, 'positions')}
    want = sorted(x['id'] for x in RAW['loans_v2'] if x['start_date'] <= end and (sites is None or x.get('site_id') in sites))
    check(f'Q15 {tag} loans = raw', sorted(pos), want)
    if not CLEANED:
        for key in ('l1', 'l2'):
            loan = next(x for x in RAW['loans_v2'] if x['id'] == IDS[key])
            if loan['id'] not in pos:
                continue
            o = o_loan(loan, start, end)
            for k in LOAN_KEYS:
                check(f'Q15 {tag} {key} {k}', pos[loan['id']][k], float(o[k]))
    sm = sec(q15, 'summary')
    for k in LOAN_KEYS:
        check(f'Q15 {tag} Σ {k}', sm[f'verified_{k}'], rs(sum(p(r[k]) for r in pos.values() if r[k] is not None)))
    check(f'Q15 {tag} Σ payment rows = period cash', rs(sum(p(r['amount_total']) for r in sec(q15, 'period_payments'))), sm['verified_period_cash_paid'])
    check(f'Q15 {tag} Σ draw rows = period draws', rs(sum(p(r['amount']) for r in sec(q15, 'period_draws'))), sm['verified_period_draws'])
    check(f'Q15 {tag} minus rows are reversals/refunds', all((r['entry'] in ('reversal', 'refund')) == (r['amount_total'] < 0) for r in sec(q15, 'period_payments')), True)
    d11 = api.ok(f'D11 {tag}', '/api/detailed-reports/loans', {'date_from': start, 'date_to': end, 'sites': site_str(sites), 'limit': 200})
    if d11:
        check(f'D11 {tag} summary = Q15', d11['summary'], sm)
        check(f'D11 {tag} cards = positions', sorted(c['source_id'] for c in d11['cards']), sorted(pos))
    if not sites:
        r01 = api.ok(f'R01 {tag}', '/api/source-reports/loan-interest', {'from_date': start or '2000-01-01', 'to_date': end, 'limit': 50})
        if r01:
            for row in r01['rows']:
                q = pos.get(row['id'])
                if q and q['history_status'] == 'verified_source':
                    check(f"R01 {tag} {row['loan_name']} = Q15 (principal, interest cost, interest cash)",
                          (row['closing_principal'], row['period_interest_cost'], row['period_interest_cash']),
                          (q['principal_outstanding'], q['period_interest_accrued'], q['period_interest_paid']))


FD_KEYS = {'funded_principal_remaining': 'remaining', 'held_lien': 'held', 'withdrawable_principal': 'free', 'opening_funded_principal': 'opening',
           'period_funding': 'funding', 'period_principal_released': 'released', 'period_cash_received': 'cash', 'period_interest_received': 'interest',
           'period_principal_loss': 'loss'}


def tie_fd_bg(api, tag, sites, start, end):
    fd_o, bg_o, charges = o_fd_bg(sites, start, end)
    params = {'date_from': start, 'date_to': end, 'site_ids': site_str(sites)}
    g01 = api.ok(f'G01 {tag}', '/api/fd-bg-reports/fd-summary', params)
    if g01:
        rows = {r['source_id']: r for r in sec(g01, 'positions')}
        check(f'G01 {tag} FDs = raw', sorted(rows), sorted(fd_o))
        for fid, x in fd_o.items():
            for key, k in FD_KEYS.items():
                check(f'G01 {tag} {rows.get(fid, {}).get("fd_no")} {key}', rows.get(fid, {}).get(key), rs(x[k]))
            check(f'G01 {tag} {fid[:8]} status', rows.get(fid, {}).get('status_as_of'), x['status'])
        for key, k in FD_KEYS.items():
            check(f'G01 {tag} Σ {key}', sec(g01, 'summary')[f'verified_{key}'], rs(sum(x[k] for x in fd_o.values())))
        moves = sec(g01, 'period_cash_movements')
        check(f'G01 {tag} movement rows', len(moves), sum(x['moves'] for x in fd_o.values()))
        check(f'G01 {tag} Σ movement cash', rs(sum(p(m['cash_received']) for m in moves)), rs(sum(x['cash'] for x in fd_o.values())))
        for path, code in (('/api/fd-bg-reports/fd-maturity', 'G02'), ('/api/fd-bg-reports/fd-ledger', 'G03')):
            other = api.ok(f'{code} {tag}', path, params)
            if other:
                check(f'{code} {tag} summary = G01', sec(other, 'summary'), sec(g01, 'summary'))
        g02 = api.ok(f'G02r {tag}', '/api/fd-bg-reports/fd-maturity', params)
        if g02:
            check(f'G02 {tag} open FDs by maturity', [r['source_id'] for r in sec(g02, 'positions')],
                  [r['source_id'] for r in sorted((r for r in rows.values() if r['status_as_of'] != 'CLOSED'), key=lambda r: r['maturity_date'] or '9999-12-31')])
    g04 = api.ok(f'G04 {tag}', '/api/fd-bg-reports/bg-summary', params)
    if g04:
        rows = {r['source_id']: r for r in sec(g04, 'positions')}
        check(f'G04 {tag} BGs = raw', sorted(rows), sorted(bg_o))
        for bid, x in bg_o.items():
            check(f'G04 {tag} {rows.get(bid, {}).get("bg_no")} (status, exposure, lien)', tuple(rows.get(bid, {}).get(k) for k in ('status_as_of', 'active_exposure', 'held_lien')),
                  (x['status'], rs(x['exposure']), rs(x['held'])))
        sm = sec(g04, 'summary')
        check(f'G04 {tag} exposure', sm['verified_active_exposure'], rs(sum(x['exposure'] for x in bg_o.values())))
        check(f'G04 {tag} charges (commission, other, GST, total)', (sm['period_commission'], sm['period_other_charges'], sm['period_gst'], sm['period_total_charges']),
              (rs(sum(p(c['amount']) for c in charges if c['charge_type'].casefold() == 'commission')), rs(sum(p(c['amount']) for c in charges if c['charge_type'].casefold() != 'commission')),
               rs(sum(p(c.get('gst_amount')) for c in charges)), rs(sum(p(c.get('total_amount')) for c in charges))))
        check(f'G04 {tag} charge rows', sorted(c['event_id'] for c in sec(g04, 'period_charges')), sorted(c['id'] for c in charges))
        g05 = api.ok(f'G05 {tag}', '/api/fd-bg-reports/bg-charges', params)
        if g05:
            check(f'G05 {tag} = G04', sec(g05, 'summary'), sm)
        g06 = api.ok(f'G06 {tag}', '/api/fd-bg-reports/fd-bg-linked', params)
        if g06:
            linked = {b['id'] for b in RAW['bg_master'] if b['id'] in bg_o and b.get('linked_fd_id')}
            check(f'G06 {tag} linked BGs', sorted(r['source_id'] for r in sec(g06, 'positions')), sorted(linked))
            fds = {b['linked_fd_id'] for b in RAW['bg_master'] if b['id'] in linked}
            check(f'G06 {tag} unique FD principal backing BGs', sec(g06, 'summary')['verified_unique_linked_fd_principal'], rs(sum(fd_o[f]['remaining'] for f in fds if f in fd_o)))
    d12 = api.ok(f'D12 {tag}', '/api/detailed-reports/fd-bg', {'date_from': start, 'date_to': end, 'sites': site_str(sites), 'limit': 200})
    if d12 and g01 and g04:
        check(f'D12 {tag} FD summary = G01', {k[3:]: v for k, v in d12['summary'].items() if k.startswith('fd_')}, sec(g01, 'summary'))
        check(f'D12 {tag} BG exposure = G04', d12['summary']['bg_verified_active_exposure'], sec(g04, 'summary')['verified_active_exposure'])
        check(f'D12 {tag} fd/bg tables = G01/G04', (len(sec(d12, 'fd_positions')), len(sec(d12, 'bg_positions'))), (len(fd_o), len(bg_o)))


def journey_checks(api):
    book = api.ok('J bank', '/api/source-reports/bank-book', {'bank_account_id': IDS['bank'], 'from_date': '2026-10-20', 'to_date': TODAY})
    sm = sec(book, 'summary')
    check('J B12 bank (opening added, in, out, closing)', (sm['opening_introduced'], sm['total_credit'], sm['total_debit'], sm['closing_balance']), (200000, 168420, 94724, 273696))
    check('J B12 bank minus rows (draw reversal, refund, FD reversal, payment reversal)', sm['reversal_count'], 4)
    oct_end = {r['source_id']: r for r in sec(api.ok('J Q15 oct', '/api/simple-reports/people/lender-interest', {'date_from': '2026-10-01', 'date_to': '2026-10-31'}), 'positions')}
    check('J L1 Oct interest 230.14 (60k 7d + 80k 2d + 60k 2d @12%)', oct_end[IDS['l1']]['period_interest_accrued'], 230.14)
    check('J L2 Oct interest 86.30 (50k 7d @9%)', oct_end[IDS['l2']]['period_interest_accrued'], 86.30)
    now = {r['source_id']: r for r in sec(api.ok('J Q15', '/api/simple-reports/people/lender-interest', {'date_from': '2026-10-20', 'date_to': TODAY}), 'positions')}
    check('J L1 / L2 principal', (now[IDS['l1']]['principal_outstanding'], now[IDS['l2']]['principal_outstanding']), (55000, 50000))
    check('J L1 drawn 80,000 − 20,000 reversal; principal paid 10,000 − 10,000 + 5,000', (now[IDS['l1']]['period_draws'], now[IDS['l1']]['period_principal_paid']), (60000, 5000))
    check('J L2 interest paid 400 − refund 100', now[IDS['l2']]['period_interest_paid'], 300)
    fd = {r['source_id']: r for r in sec(api.ok('J G01', '/api/fd-bg-reports/fd-summary', {'date_from': '2026-10-20'}), 'positions')}
    check('J FD1 remaining 30,000 · lien 20,000 · free 10,000 · interest 150 · cash 10,150', tuple(fd[IDS['fd1']][k] for k in ('funded_principal_remaining', 'held_lien',
          'withdrawable_principal', 'period_interest_received', 'period_cash_received')), (30000, 20000, 10000, 150, 10150))
    check('J FD2 record-only = no asset, no bank', (fd[IDS['fd2']]['funding_basis'], fd[IDS['fd2']]['funded_principal_remaining']), ('record_only', 0))
    check('J FD3 closed 8,050 = 8,000 + 60 − 10', tuple(fd[IDS['fd3']][k] for k in ('status_as_of', 'period_principal_released', 'period_interest_received',
          'period_principal_loss', 'period_cash_received', 'funded_principal_remaining')), ('CLOSED', 8000, 60, 10, 8050, 0))
    lien = {r['source_id']: r['held_lien'] for r in sec(api.ok('J G04 1106', '/api/fd-bg-reports/bg-summary', {'date_from': '2026-11-06', 'date_to': '2026-11-06'}), 'positions')}
    check('J BG1 lien 30,000 before the 07-Nov change', lien.get(IDS['bg1']), 30000)
    gb = api.ok('J G04 1116', '/api/fd-bg-reports/bg-summary', {'date_from': '2026-10-20', 'date_to': '2026-11-16'})
    g = sec(gb, 'summary')
    b12 = lambda body: rs(sum(p(r['active_exposure']) for r in sec(body, 'positions') if r['bg_no'].startswith('B12-')))  # noqa: E731
    check('J B12 BG exposure 40,000 on 16-Nov; charges 550 + GST 54 = 604', (b12(gb), g['period_commission'], g['period_other_charges'], g['period_gst'], g['period_total_charges']),
          (40000, 450, 100, 54, 604))
    check('J BG2 closed today (B12 exposure = BG1 30,000)', b12(api.ok('J G04 today', '/api/fd-bg-reports/bg-summary', {'date_to': TODAY})), 30000)
    counts = {c: DB[c].count_documents(q) for c, q in (('loans_v2', {'lender_party_id': IDS['lender']}), ('loan_disbursements_v2', {'loan_id': {'$in': [IDS['l1'], IDS['l2']]}}),
              ('loan_payments_v2', {'loan_id': {'$in': [IDS['l1'], IDS['l2']]}}), ('fd_master', {'fd_number': {'$regex': '^B12-'}}), ('fd_cash_movements', {'fd_number': {'$regex': '^B12-'}}),
              ('bg_master', {'bg_number': {'$regex': '^B12-'}}), ('bg_charges', {'bg_number': {'$regex': '^B12-'}}), ('payments', {'bank_account_id': IDS['bank']}))}
    check('J probes wrote nothing (B12 docs)', counts, {'loans_v2': 2, 'loan_disbursements_v2': 4, 'loan_payments_v2': 6, 'fd_master': 3, 'fd_cash_movements': 4,
                                                        'bg_master': 2, 'bg_charges': 3, 'payments': 6})
    check('J probes rejected (journal)', sorted(k for k, v in J['operations'].items() if v['status'] == 'expected_rejection'), sorted(k for k in J['operations'] if k.startswith('x_')))
    check('J Factory Cash unchanged (all bank)', J['factory_after'], J['factory_before'])


def export_checks(api):
    import openpyxl
    payloads = {'L07': ('/api/reports/bank-book', {'from_date': '2026-10-20'}, 'closing_balance'),
                'Q15': ('/api/simple-reports/people/lender-interest', {'date_from': '2026-10-20'}, 'verified_principal_outstanding'),
                'G01': ('/api/fd-bg-reports/fd-summary', {'date_from': '2026-10-20'}, 'verified_funded_principal_remaining'),
                'G04': ('/api/fd-bg-reports/bg-summary', {'date_from': '2026-10-20'}, 'verified_active_exposure'),
                'F10': ('/api/reports/financial/bank-reconciliation', {'period': 'custom', 'from_date': '2026-10-20', 'to_date': TODAY}, 'total_balance')}
    for code, (path, params, lead) in payloads.items():
        data = api.ok(f'E {code}', path, params)
        for fmt in ('excel', 'pdf'):
            r = api.s.post(LOCAL + '/api/export/report', json={'data': data, 'report_name': data['report_name'], 'format': fmt, 'readable': True}, timeout=180)
            check(f'E {code} {fmt} HTTP', r.status_code, 200)
            check(f'E {code} {fmt} bytes', len(r.content) > 800, True)
            if fmt == 'excel' and r.status_code == 200:
                book = openpyxl.load_workbook(io.BytesIO(r.content))
                values = {c.value for ws in book.worksheets for row in ws.iter_rows() for c in row if isinstance(c.value, (int, float))}
                check(f'E {code} excel carries the lead total', any(abs(v - data['sections']['summary'][lead]) < 0.005 for v in values), True)


def access_checks():
    va, ro, other = Api(login_session('FU1750', '9017532602')), Api(login_session('FU1750', '9017532604')), Api(login_session('JO2026', '9000000201'))
    w = {'date_from': '2026-10-20', 'date_to': TODAY}
    for label, api in (('viewer A', va), ('read-only', ro)):
        g01 = api.ok(f'R {label} G01', '/api/fd-bg-reports/fd-summary', w)
        check(f'R {label} G01 only Site A', {r['site_id'] for r in sec(g01, 'positions')} <= {A}, True)
        fd_o, _, _ = o_fd_bg({A}, *w.values())
        check(f'R {label} G01 = Site A oracle', sec(g01, 'summary').get('verified_funded_principal_remaining'), rs(sum(x['remaining'] for x in fd_o.values())))
        q15 = api.ok(f'R {label} Q15', '/api/simple-reports/people/lender-interest', w)
        check(f'R {label} Q15 only Site A loans', {r['site_id'] for r in sec(q15, 'positions')} <= {A}, True)
        book = api.ok(f'R {label} L07', '/api/reports/bank-book', {'from_date': w['date_from']})
        check(f'R {label} L07 is site-allocated (no company opening)', ((book or {}).get('bank_basis'), sec(book, 'summary').get('opening_introduced')), ('site_allocated_movements_not_bank_balance', 0))
        if not CLEANED:
            refs = {e['reference'] for e in sec(book, 'entries')}
            check(f'R {label} L07 has Site A FD1, not Site B FD3', ('B12-FD-01' in refs, 'B12-FD-03' in refs), (True, False))
    for path, params in (('/api/fd-bg-reports/fd-summary', {**w, 'site_ids': B}), ('/api/simple-reports/people/lender-interest', {**w, 'site_ids': B}),
                         ('/api/detailed-reports/fd-bg', {**w, 'sites': B}), ('/api/detailed-reports/loans', {**w, 'sites': B})):
        check(f'R viewer A asks Site B {path}', va.get(path, params)[0], 403)
    code, body = other.get('/api/reports/bank-book', {'from_date': w['date_from']})
    check('R cross-company sees no FU1750 bank', code == 200 and not ({b['bank_id'] for b in body.get('banks', [])} & {b['id'] for b in RAW['bank_accounts']}), True)
    code, body = other.get('/api/fd-bg-reports/fd-summary', w)
    check('R cross-company sees no FU1750 FD', code in (403, 404) or not ({r['source_id'] for r in sec(body, 'positions')} & {f['id'] for f in RAW['fd_master']}), True)


def main():
    api = Api(login_session('FU1750', '9017532522'))
    for wname, (start, end) in WINDOWS.items():
        tie_bank(api, wname, start, end)
        for sname, sites in SCOPES.items():
            tag = f'{wname}/{sname}'
            tie_loans(api, tag, sites, start, end)
            tie_fd_bg(api, tag, sites, start, end)
        print(wname, 'checks', CHECKS[0], 'fails', len(FAILS), flush=True)
    if CLEANED:
        check('C R02 for the removed B12 bank = 404', api.get('/api/source-reports/bank-book', {'bank_account_id': IDS['bank'], 'from_date': '2026-10-20', 'to_date': TODAY})[0], 404)
        check('C no doc keeps a B12 journey id', [c for c in COLS if DB[c].count_documents({'id': {'$in': list(IDS.values())}})], [])
    else:
        journey_checks(api)
    export_checks(api)
    access_checks()
    out = {'checks': CHECKS[0], 'failures': len(FAILS), 'failure_list': FAILS[:300]}
    Path('/app/test_reports/batch12/finance_tie.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != 'failure_list'}))
    for f in FAILS[:60]:
        print('FAIL', f)


if __name__ == '__main__':
    main()
