"""Batch10 Registers — GET-only tie (milan) of Q22 Q23 Q24 Q25 Q26 F02 F03 I15 D01 D02 D04 V42 L03 L04 L09 O49 O59.

Independent oracle = raw bills / payments / challans / stock documents replayed here (never copied from a response) + the B10 journey
inputs (hard-coded paise). For 8 windows × 4 site scopes every register is compared with the replay and with each other
(Q22 = F03 = L04 = D02 = V42 net; F02 = L03 = D01; O49 = L09 = D04; O59 pairs = O49 billed; I15 = raw receipts), plus
per-bill paid/outstanding as of the period end, part-billed challans, filters, exports, site viewers / read-only / cross-company
and "probes wrote nothing". Writes nothing.
"""
import io
import json
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session  # noqa: E402

LOCAL = 'http://localhost:8001'
CID = 'ba520f66-00a8-4cb7-be9f-2a16f3841947'
A, B = '784cea58-f95f-4a1a-9ecb-b02c01269803', '773bec4c-ef2f-417a-a70d-353efdfb07d7'
J = json.loads(Path('/app/test_reports/batch10/register_journey.json').read_text())
CLEANED = Path('/app/test_reports/batch10/cleanup_applied.json').exists()
IDS = J['ids']
B10 = [IDS['sand'], IDS['paint'], IDS['gang']]
TODAY = date.today().isoformat()
WINDOWS = {'all': (None, TODAY), 'fy': ('2026-04-01', TODAY), 'sep': ('2026-09-01', '2026-09-30'), 'oct': ('2026-10-01', '2026-10-31'),
           'oct31': ('2026-10-31', '2026-10-31'), 'nov01': ('2026-11-01', '2026-11-01'), 'nov1_5': ('2026-11-01', '2026-11-05'), 'b10': ('2026-10-20', TODAY)}
SCOPES = {'all': None, 'A': {A}, 'B': {B}, 'AB': {A, B}}
CHECKS, FAILS = [0], []
env = dotenv_values('/app/backend/.env')
DB = MongoClient(env['MONGO_URL'])[env['DB_NAME']]
RAW = {c: list(DB[c].find({'company_id': CID}, {'_id': 0})) for c in ('bills', 'payments', 'challans', 'stock_transactions')}
BY_ID = {c: {d['id']: d for d in RAW[c]} for c in RAW}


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


def face(d):
    return d.get('grand_total') if d.get('grand_total') is not None else d.get('total_amount')


def inside(day, start, end):
    return bool(day) and (not start or day >= start) and day <= end


def seen(d, sites):
    return sites is None or d.get('site_id') in sites


# ── raw replay oracle ──────────────────────────────────────────────────────
def kind(pay):
    if 'reversal' in (pay.get('source_module') or '') or pay.get('reverses_payment_id') or pay.get('reversal_of'):
        return 'reversal'
    return 'refund' if (pay.get('amount') or 0) < 0 else 'payment'


def o_payments(sites, start, end, **f):
    rows = [x for x in RAW['payments'] if seen(x, sites) and inside(x.get('payment_date'), start, end)]
    for key, field in (('party_ids', 'party_id'), ('party_types', 'party_type'), ('payment_types', 'payment_type'), ('bank_ids', 'bank_account_id')):
        if f.get(key):
            rows = [x for x in rows if x.get(field) in f[key]]
    if f.get('checked') == 'checked':
        rows = [x for x in rows if x.get('checked_status') == 'checked']
    if f.get('mode'):
        rows = [x for x in rows if bool(x.get('is_cash')) == (f['mode'] == 'cash')]
    return rows


def pay_sum(rows):
    pays = [x for x in rows if kind(x) == 'payment']
    return {'net': sum(p(x['amount']) for x in rows), 'gross': sum(p(x['amount']) for x in pays), 'count': len(pays),
            'rev': sum(p(x['amount']) for x in rows if kind(x) == 'reversal'), 'rev_n': sum(kind(x) == 'reversal' for x in rows),
            'ref': sum(p(x['amount']) for x in rows if kind(x) == 'refund'),
            'cash': sum(p(x['amount']) for x in rows if x.get('is_cash')), 'bank': sum(p(x['amount']) for x in rows if not x.get('is_cash')),
            'unchecked': sum(p(x['amount']) for x in rows if x.get('checked_status') != 'checked'), 'ids': sorted(x['id'] for x in rows)}


def external(b):
    return b.get('bill_type') != 'site_transfer_bill' and b.get('document_type') != 'site_to_site' and b.get('status') != 'cancelled'


def o_bills(sites, start, end, **f):
    rows = [b for b in RAW['bills'] if external(b) and seen(b, sites) and inside(b.get('bill_date'), start, end)]
    for key, field in (('party_ids', 'party_id'), ('bill_types', 'bill_type'), ('party_types', 'party_type')):
        if f.get(key):
            rows = [b for b in rows if b.get(field) in f[key]]
    return rows


def paid_asof(bill, end):
    total = 0
    for pay in RAW['payments']:
        if (pay.get('amount') or 0) <= 0 or pay.get('payment_date') > end or pay.get('site_id') != bill['site_id'] or pay.get('party_id') != bill['party_id']:
            continue
        rev = BY_ID['payments'].get(pay.get('reversal_id') or '')
        if rev and rev['payment_date'] <= end:
            continue
        total += sum(p(a['amount']) for a in pay.get('allocations') or [] if a.get('bill_id') == bill['id'] and (a.get('allocation_date') or '') <= end)
    return total


def bill_position(b, end):
    paid = paid_asof(b, end)
    out = p(face(b)) - p(b.get('withholding_amount')) - paid
    return {'paid': paid, 'outstanding': out, 'status': 'paid' if out <= 0 else 'partial' if paid > 0 else 'unpaid'}


def supplier_challan(c):
    return c.get('document_type') != 'site_to_site' and c.get('party_type') != 'internal' and not c.get('transfer_id') and c.get('status') != 'cancelled'


def o_challans(sites, start, end):
    out = []
    for c in RAW['challans']:
        if not (supplier_challan(c) and seen(c, sites) and inside(c.get('challan_date'), start, end)):
            continue
        bills = [b for b in RAW['bills'] if b.get('source_challan_id') == c['id'] and b['bill_date'] <= end and b.get('status') != 'cancelled']
        used = defaultdict(float)
        legacy = any(not b.get('source_challan_lines') for b in bills)
        for b in bills:
            for ref in b.get('source_challan_lines') or []:
                used[ref['line_index']] += ref['quantity']
        full = legacy or all(round(li['quantity'] - used[i], 4) <= 0 for i, li in enumerate(c.get('line_items') or []))
        state = 'billed' if bills and full else 'part_billed' if bills else 'unbilled'
        billed = sum(p(face(b)) for b in bills)
        out.append({'id': c['id'], 'amount': p(face(c)), 'state': state, 'billed': billed, 'remaining': 0 if state == 'billed' else p(face(c)) - billed,
                    'age': None if state == 'billed' else (date.fromisoformat(end) - date.fromisoformat(c['challan_date'])).days, 'site': c['site_id']})
    return out


def transfer_parent(d):
    parent = BY_ID['bills'].get(d.get('source_bill_id') or '') or BY_ID['challans'].get(d.get('source_challan_id') or '') or {}
    return parent.get('transfer_id') or parent.get('document_type') == 'site_to_site' or parent.get('bill_type') == 'site_transfer_bill'


def o_grn(sites, start, end):
    docs = {}
    for d in RAW['stock_transactions']:
        if d['txn_type'] in ('grn_receive', 'bill_receive') and seen(d, sites) and inside(d['txn_date'], start, end) and not transfer_parent(d):
            docs[d['id']] = sum(p(li['amount'] if li.get('amount') is not None else li['quantity'] * (li.get('rate') or 0)) for li in d.get('items') or [])
    return docs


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

    def cards(self, label, path, params):
        out, page = [], 1
        while True:
            body = self.ok(f'{label} p{page}', path, {**params, 'page': page, 'limit': 200})
            if not body:
                return None, None
            out += body['cards']
            if page >= body['pages']:
                return out, body
            page += 1


def site_str(sites):
    return ','.join(sorted(sites)) if sites else None


def sec(body, name):
    return (body or {}).get('sections', {}).get(name, [])


def rows_by(rows, key, amount='amount'):
    return {r[key]: p(r[amount]) for r in rows}


def tie_payments(api, tag, sites, start, end):
    o = pay_sum(o_payments(sites, start, end))
    s, cs = site_str(sites), site_str(sites)
    simple = {'date_from': start, 'date_to': end, 'site_ids': s}
    comp = {'from_date': start or '2000-01-01', 'to_date': end, 'site_id': cs}
    bodies = {'Q22': api.ok(f'Q22 {tag}', '/api/simple-reports/payments/summary', simple),
              'Q23': api.ok(f'Q23 {tag}', '/api/simple-reports/payments/by-bank', simple),
              'Q24': api.ok(f'Q24 {tag}', '/api/simple-reports/payments/by-party-type', simple),
              'F03': api.ok(f'F03 {tag}', '/api/reports/financial/payments-analysis', comp),
              'V42': api.ok(f'V42 {tag}', '/api/reports/parties/payment-history', comp),
              'L04': api.ok(f'L04 {tag}', '/api/reports/payment-register', {'from_date': start, 'to_date': end, 'site_id': cs})}
    for code, body in bodies.items():
        if not body:
            continue
        sm = body['sections']['summary']
        for k, key in (('net', 'net_paid_amount'), ('gross', 'gross_paid_amount'), ('rev', 'reversed_amount'), ('ref', 'refund_amount'),
                       ('cash', 'cash_amount'), ('bank', 'bank_amount'), ('unchecked', 'unchecked_amount')):
            check(f'{code} {tag} {key}', sm[key], rs(o[k]))
        check(f'{code} {tag} payment_count', sm['payment_count'], o['count'])
        check(f'{code} {tag} reversal_count', sm['reversal_count'], o['rev_n'])
        rows = sec(body, 'payments')
        check(f'{code} {tag} rows = raw', sorted(r['source_id'] for r in rows), o['ids'])
        check(f'{code} {tag} Σ rows = net', rs(sum(p(r['amount']) for r in rows)), rs(o['net']))
        for name in ('by_mode', 'by_bank_account', 'by_party_type', 'by_payment_type', 'by_party', 'by_site', 'monthly_trend'):
            check(f'{code} {tag} Σ {name} = net', rs(sum(p(r['amount']) for r in sec(body, name))), rs(o['net']))
        check(f'{code} {tag} Σ by_mode entries', sum(r['count'] for r in sec(body, 'by_mode')), len(o['ids']))
        if code == 'L04':
            check(f'L04 {tag} legacy total', body.get('total'), rs(o['net']))
            check(f'L04 {tag} legacy cash_total', body.get('cash_total'), rs(o['cash']))
            check(f'L04 {tag} reversal rows name their original', [r['payment_no'] for r in rows if r['entry'] == 'reversal' and not r['reversal_link'].startswith('Reverses ')], [])
    raw = o_payments(sites, start, end)
    if bodies['Q24']:
        want = defaultdict(int)
        for x in raw:
            want[x.get('party_type') or 'other'] += p(x['amount'])
        check(f'Q24 {tag} per party type', rows_by(sec(bodies['Q24'], 'by_party_type'), 'party_type'), dict(want))
    if bodies['Q23']:
        want = defaultdict(int)
        for x in raw:
            want['cash' if x.get('is_cash') else x.get('bank_account_id')] += p(x['amount'])
        got = defaultdict(int)
        for r in sec(bodies['Q23'], 'payments'):
            got['cash' if r['mode'] == 'cash' else r['bank_account_id']] += p(r['amount'])
        check(f'Q23 {tag} per bank account', dict(got), dict(want))
    if bodies['F03']:
        want = defaultdict(int)
        for x in raw:
            want[x['site_id']] += p(x['amount'])
        check(f'F03 {tag} per site', rows_by(sec(bodies['F03'], 'by_site'), 'site_id'), dict(want))
    cards, d = api.cards(f'D02 {tag}', '/api/detailed-reports/payments', {'date_from': start, 'date_to': end, 'sites': s})
    if cards is not None:
        check(f'D02 {tag} cards = raw', sorted(c['id'] for c in cards), o['ids'])
        check(f'D02 {tag} total = net', d['summary']['total_amount'], rs(o['net']))
        check(f'D02 {tag} cash', d['summary']['cash_amount'], rs(o['cash']))
        loan_mirror = {x['source_loan_payment_id']: x for x in RAW['payments'] if x.get('source_loan_payment_id') and x.get('event_type') != 'payment_reversal'}
        link = lambda c: c.get('reverses_payment_id') or c.get('reversal_of') or c.get('source_payment_id') or ''  # noqa: E731
        origin = lambda c: BY_ID['payments'].get(link(c)) or loan_mirror.get(link(c), {})  # noqa: E731
        check(f'D02 {tag} reversal row = minus its original', [c['payment_no'] for c in cards if c.get('entry') == 'reversal' and p(c['amount']) != -p(origin(c).get('amount'))], [])
        check(f'D02 {tag} refund rows are minus', all(c['amount'] < 0 for c in cards if c.get('entry') == 'refund'), True)
    return o


def tie_bills(api, tag, sites, start, end):
    raw = o_bills(sites, start, end)
    pos = {b['id']: bill_position(b, end) for b in raw}
    want = {'invoice': sum(p(face(b)) for b in raw), 'taxable': sum(p(b.get('subtotal') if b.get('subtotal') is not None else b.get('total_amount')) for b in raw),
            'paid': sum(x['paid'] for x in pos.values()), 'out': sum(x['outstanding'] for x in pos.values()), 'ids': sorted(pos)}
    s = site_str(sites)
    comp = {'from_date': start or '2000-01-01', 'to_date': end, 'site_id': s}
    for code, path, params in (('F02', '/api/reports/financial/bills-analysis', comp),
                               ('L03', '/api/reports/bill-register', {'from_date': start, 'to_date': end, 'site_id': s})):
        body = api.ok(f'{code} {tag}', path, params)
        if not body:
            continue
        sm = body['sections']['summary']
        check(f'{code} {tag} invoice', sm['invoice_amount'], rs(want['invoice']))
        check(f'{code} {tag} taxable', sm['taxable_amount'], rs(want['taxable']))
        check(f'{code} {tag} paid as of end', sm['paid_amount'], rs(want['paid']))
        check(f'{code} {tag} outstanding as of end', sm['outstanding_amount'], rs(want['out']))
        check(f'{code} {tag} count', sm['bill_count'], len(raw))
        rows = sec(body, 'bills')
        check(f'{code} {tag} rows = raw', sorted(r['source_id'] for r in rows), want['ids'])
        for r in rows:
            o = pos.get(r['source_id'])
            if o:
                check(f"{code} {tag} {r['bill_no']} paid", r['paid_amount'], rs(o['paid']))
                check(f"{code} {tag} {r['bill_no']} outstanding", r['outstanding_amount'], rs(o['outstanding']))
                check(f"{code} {tag} {r['bill_no']} status", r['payment_status'], o['status'])
        for name in ('by_type', 'by_party', 'by_site', 'by_payment_status', 'monthly_trend'):
            check(f'{code} {tag} Σ {name}', rs(sum(p(r['amount']) for r in sec(body, name))), rs(want['invoice']))
        check(f'{code} {tag} taxable − discount + charges + tax = invoice',
              rs(p(sm['taxable_amount']) - p(sm['discount_amount']) + p(sm['charges_amount']) + p(sm['tax_amount'])), sm['invoice_amount'])
    cards, d = api.cards(f'D01 {tag}', '/api/detailed-reports/bills', {'date_from': start, 'date_to': end, 'sites': s})
    if cards is not None:
        check(f'D01 {tag} total = register', d['summary']['total_amount'], rs(want['invoice']))
        check(f'D01 {tag} register cards = raw', sorted(c['id'] for c in cards if c['in_register_total']), want['ids'])
    return want


def tie_challans(api, tag, sites, start, end):
    raw = o_challans(sites, start, end)
    st = lambda x: [r for r in raw if r['state'] == x]  # noqa: E731
    want = {'amount': sum(r['amount'] for r in raw), 'billed': sum(r['billed'] for r in raw), 'remaining': sum(r['remaining'] for r in raw)}
    s = site_str(sites)
    comp = {'from_date': start or '2000-01-01', 'to_date': end, 'site_id': s}
    regs = {'O49': api.ok(f'O49 {tag}', '/api/reports/operations/challan-register', comp),
            'L09': api.ok(f'L09 {tag}', '/api/reports/challan-register', {'from_date': start, 'to_date': end, 'site_id': s})}
    for code, body in regs.items():
        if not body:
            continue
        sm = body['sections']['summary']
        check(f'{code} {tag} amount', sm['challan_amount'], rs(want['amount']))
        check(f'{code} {tag} billed', sm['billed_amount'], rs(want['billed']))
        check(f'{code} {tag} remaining', sm['remaining_amount'], rs(want['remaining']))
        for state in ('billed', 'part_billed', 'unbilled'):
            check(f'{code} {tag} {state}_count', sm[f'{state}_count'], len(st(state)))
        got = {r['source_id']: (r['billing'], p(r['billed_amount']), p(r['remaining_amount']), r['age_days']) for r in sec(body, 'challans')}
        check(f'{code} {tag} per challan', got, {r['id']: (r['state'], r['billed'], r['remaining'], r['age']) for r in raw})
        check(f'{code} {tag} amount = billed(billed) + billed(part) + remaining', rs(sum(r['amount'] for r in st('billed')) + sum(r['billed'] + r['remaining'] for r in st('part_billed') + st('unbilled'))),
              rs(want['amount']))
    mm = api.ok(f'O59 {tag}', '/api/reports/operations/mismatch-report', comp)
    if mm:
        sm = mm['sections']['summary']
        check(f'O59 {tag} pairs = billed', sm['billed_pair_count'], len(st('billed')))
        check(f'O59 {tag} matched + mismatched = pairs', sm['matched_pair_count'] + sm['mismatch_count'], sm['billed_pair_count'])
        want_mis = [r for r in st('billed') if r['billed'] != r['amount']]
        check(f'O59 {tag} value mismatches', sorted(m['source_id'] for m in sec(mm, 'mismatches') if m['difference_amount']), sorted(r['id'] for r in want_mis))
        check(f'O59 {tag} part billed', sm['part_billed_count'], len(st('part_billed')))
        check(f'O59 {tag} unbilled amount', sm['unbilled_amount'], rs(sum(r['remaining'] for r in st('unbilled'))))
        check(f'O59 {tag} to bill = register remaining', sm['to_bill_amount'], rs(want['remaining']))
    cards, d = api.cards(f'D04 {tag}', '/api/detailed-reports/challans', {'date_from': start, 'date_to': end, 'sites': s})
    if cards is not None:
        check(f'D04 {tag} total = register', d['summary']['total_amount'], rs(want['amount']))
        check(f'D04 {tag} register cards', sorted(c['id'] for c in cards if c['in_register_total']), sorted(r['id'] for r in raw))
        every = sorted(c['id'] for c in RAW['challans'] if seen(c, sites) and inside(c.get('challan_date'), start, end))
        check(f'D04 {tag} every challan once (internal flagged)', sorted(c['id'] for c in cards), every)
    return want


def tie_grn(api, tag, sites, start, end):
    want = o_grn(sites, start, end)
    body = api.ok(f'I15 {tag}', '/api/reports/inventory/grn-register', {'from_date': start or '2000-01-01', 'to_date': end, 'site_id': site_str(sites)})
    if body:
        check(f'I15 {tag} receipts', {r['source_id']: p(r['value']) for r in sec(body, 'register')}, want)
        check(f'I15 {tag} value', body['sections']['summary']['receipt_value'], rs(sum(want.values())))
        check(f'I15 {tag} Σ by_supplier', rs(sum(p(r['value']) for r in sec(body, 'by_supplier'))), rs(sum(want.values())))


def journey_checks(api):
    """B10 inputs (hard-coded expectations): bills 46,271.72 · challans 26,750.00 · payments net 27,900.65."""
    q = {'date_from': '2026-10-20', 'date_to': TODAY, 'party_ids': ','.join(B10)}
    sm = api.ok('J Q22 B10 parties', '/api/simple-reports/payments/summary', q)['sections']['summary']
    for key, want in (('gross_paid_amount', 29900.65), ('reversed_amount', -2000), ('net_paid_amount', 27900.65), ('cash_amount', 200.65),
                      ('bank_amount', 27700), ('payment_count', 7), ('reversal_count', 1), ('allocated_amount', 27775.25), ('advance_amount', 2125.4)):
        check(f'J payments {key}', sm[key], want)
    for site, net in ((A, 17825.40), (B, 10075.25)):
        check(f'J payments net {site[:4]}', api.ok('J Q22 site', '/api/simple-reports/payments/summary', {**q, 'site_ids': site})['sections']['summary']['net_paid_amount'], net)
    _, d = api.cards('J D01', '/api/detailed-reports/bills', {'date_from': '2026-10-20', 'date_to': TODAY, 'party_ids': ','.join(B10)})
    check('J bills total', d['summary']['total_amount'], 46271.72)
    bills = {r['bill_no']: r for r in sec(api.ok('J L03', '/api/reports/bill-register', {'from_date': '2026-10-20', 'to_date': TODAY}), 'bills')
             if r['party_id'] in B10}
    want = {IDS['b1']: (5820, 5820, 0, 'paid'), IDS['b3']: (14750, 10000, 4750, 'partial'), IDS['b4']: (3821.72, 75.25, 3746.47, 'partial'),
            IDS['b2']: (3880, 3880, 0, 'paid'), IDS['b5']: (18000, 8000, 9820, 'partial')}
    got = {r['source_id']: (r['amount'], r['paid_amount'], r['outstanding_amount'], r['payment_status']) for r in bills.values()}
    check('J per bill (amount, paid, outstanding, status)', got, want)
    b5 = next(r for r in bills.values() if r['source_id'] == IDS['b5'])
    check('J labour bill retention held', b5['retention_held_amount'], 900)
    check('J labour bill payable now', b5['payable_now_amount'], 8920)
    oct_rows = {r['source_id']: r for r in sec(api.ok('J L03 oct', '/api/reports/bill-register', {'from_date': '2026-10-01', 'to_date': '2026-10-31'}), 'bills')}
    check('J B1 unpaid as of 31-Oct', oct_rows.get(IDS['b1'], {}).get('payment_status'), 'unpaid')
    for end, want in (('2026-10-31', {IDS['c1']: ('part_billed', 5820, 3880), IDS['c2']: ('unbilled', 0, 14750)}),
                      ('2026-11-01', {IDS['c1']: ('part_billed', 5820, 3880), IDS['c2']: ('billed', 14750, 0)}),
                      (TODAY, {IDS['c1']: ('billed', 9700, 0), IDS['c2']: ('billed', 14750, 0), IDS['c3']: ('unbilled', 0, 2300)})):
        rows = sec(api.ok(f'J O49 {end}', '/api/reports/operations/challan-register', {'from_date': '2026-10-20', 'to_date': end}), 'challans')
        check(f'J challan billing as of {end}', {r['source_id']: (r['billing'], r['billed_amount'], r['remaining_amount']) for r in rows if r['party_id'] in B10}, want)
    mm = api.ok('J O59', '/api/reports/operations/mismatch-report', {'from_date': '2026-10-20', 'to_date': TODAY})
    check('J O59 B10 pairs all matched', sorted(r['source_id'] for r in sec(mm, 'matched') if r['party_id'] in B10), sorted([IDS['c1'], IDS['c2']]))
    check('J O59 C3 unbilled age', [r['age_days'] for r in sec(mm, 'unbilled') if r['source_id'] == IDS['c3']], [(date.fromisoformat(TODAY) - date(2026, 11, 10)).days])
    grn = api.ok('J I15', '/api/reports/inventory/grn-register', {'from_date': '2026-10-20', 'to_date': TODAY})
    check('J GRN B10 value', round(sum(r['value'] for r in sec(grn, 'register') if r['party_id'] in B10), 2), 28614)
    factory = api.ok('J factory', '/api/roznamcha/factory-cash')
    check('J Factory Cash = before − 200.65', factory['balance'], round(J['factory_before'] - 200.65, 2))
    book = api.ok('J bank book', '/api/reports/bank-book')
    check('J B10 bank closing', next((b['closing_balance'] for b in book.get('banks', []) if b.get('bank_id') == IDS['bank']), None), 32300)
    counts = {c: DB[c].count_documents({'company_id': CID, 'party_id': {'$in': B10}}) for c in ('bills', 'challans', 'payments')}
    check('J probes wrote nothing (B10 docs)', counts, {'bills': 5, 'challans': 3, 'payments': 8})
    check('J probes wrote nothing (journal)', sorted(k for k, v in J['operations'].items() if v['status'] == 'expected_rejection'),
          sorted(k for k in J['operations'] if k.startswith('x_')))


def filter_checks(api):
    w = ('2026-10-20', TODAY)
    base = {'date_from': w[0], 'date_to': w[1]}
    for label, params, f in (('payment type', {'payment_types': 'supplier'}, {'payment_types': ['supplier']}),
                             ('party type', {'party_types': 'labour_contractor'}, {'party_types': ['labour_contractor']}),
                             ('bank', {'bank_ids': IDS['bank']}, {'bank_ids': [IDS['bank']]}),
                             ('checked', {'checked': 'checked'}, {'checked': 'checked'})):
        o = pay_sum(o_payments(None, *w, **f))
        sm = api.ok(f'F Q22 {label}', '/api/simple-reports/payments/summary', {**base, **params})['sections']['summary']
        check(f'F Q22 {label} net', sm['net_paid_amount'], rs(o['net']))
    for mode in ('cash', 'bank'):
        o = pay_sum(o_payments(None, *w, mode=mode))
        _, d = api.cards(f'F D02 {mode}', '/api/detailed-reports/payments', {**base, 'payment_modes': mode})
        check(f'F D02 mode {mode}', d['summary']['total_amount'], rs(o['net']))
    raw = o_bills(None, *w, bill_types=['labour_bill'])
    _, d = api.cards('F D01 labour', '/api/detailed-reports/bills', {**base, 'bill_types': 'labour_bill'})
    check('F D01 bill type labour', d['summary']['total_amount'], rs(sum(p(face(b)) for b in raw)))
    cards, d = api.cards('F D01 keyword', '/api/detailed-reports/bills', {**base, 'keyword': 'B10 TEST'})
    check('F D01 keyword B10 TEST', sorted(c['id'] for c in cards), sorted([IDS[k] for k in ('b1', 'b2', 'b3', 'b4', 'b5')]))
    cards, _ = api.cards('F D04 submitted', '/api/detailed-reports/challans', {**base, 'challan_status': 'submitted'})
    check('F D04 status submitted', all(c['status'] == 'submitted' for c in cards) and IDS['c3'] in {c['id'] for c in cards}, True)
    h = api.ok('F V42 party', '/api/reports/parties/payment-history', {'from_date': w[0], 'to_date': w[1], 'party_id': IDS['paint']})
    check('F V42 paint supplier net', h['sections']['summary']['net_paid_amount'], 10075.25)
    rec = api.ok('F Q26 all', '/api/simple-reports/payments/recent', {'limit': 500})
    o = pay_sum(o_payments(None, None, TODAY))
    check('F Q26 available = all payments', rec['sections']['summary']['available_count'], len(o['ids']))
    check('F Q26 newest first', [r['date'] for r in sec(rec, 'payments')] == sorted([r['date'] for r in sec(rec, 'payments')], reverse=True), True)
    q25 = api.ok('F Q25', '/api/simple-reports/payments/due-vs-paid', {'date_from': w[0], 'date_to': w[1], 'party_ids': IDS['paint']})
    check('F Q25 paint supplier rows', len(q25.get('table') or []) >= 1, True)


def export_checks(api, s):
    import openpyxl
    w = {'from_date': '2026-10-20', 'to_date': TODAY}
    payloads = {'Q22': ('/api/simple-reports/payments/summary', {'date_from': w['from_date'], 'date_to': TODAY}),
                'F02': ('/api/reports/financial/bills-analysis', w), 'O59': ('/api/reports/operations/mismatch-report', w),
                'I15': ('/api/reports/inventory/grn-register', w), 'L09': ('/api/reports/challan-register', w)}
    for code, (path, params) in payloads.items():
        data = api.ok(f'E {code}', path, params)
        for fmt in ('excel', 'pdf'):
            r = s.post(LOCAL + '/api/export/report', json={'data': data, 'report_name': data['report_name'], 'format': fmt, 'readable': True}, timeout=180)
            check(f'E {code} {fmt} HTTP', r.status_code, 200)
            check(f'E {code} {fmt} bytes', len(r.content) > 800, True)
            if fmt == 'excel' and r.status_code == 200:
                sheet = openpyxl.load_workbook(io.BytesIO(r.content)).active
                values = {c.value for row in sheet.iter_rows() for c in row if isinstance(c.value, (int, float))}
                lead = {'Q22': 'net_paid_amount', 'F02': 'invoice_amount', 'O59': 'to_bill_amount', 'I15': 'receipt_value', 'L09': 'challan_amount'}[code]
                check(f'E {code} excel carries the total', any(abs(v - data['sections']['summary'][lead]) < 0.005 for v in values), True)
    for rt in ('bill-register', 'payment-register', 'challan-register'):
        for fmt in ('excel', 'pdf'):
            code, body = api.get(f'/api/reports/export/{fmt}', {'report_type': rt, **w})
            check(f'E legacy {rt} {fmt}', code, 200)
            check(f'E legacy {rt} {fmt} bytes', len(body) > 800 if isinstance(body, bytes) else False, True)


def access_checks():
    va, ro, other = Api(login_session('FU1750', '9017532602')), Api(login_session('FU1750', '9017532604')), Api(login_session('JO2026', '9000000201'))
    w = {'date_from': '2026-10-20', 'date_to': TODAY}
    for label, api in (('viewer A', va), ('read-only', ro)):
        body = api.ok(f'R {label} Q22', '/api/simple-reports/payments/summary', w)
        if body:
            check(f'R {label} Q22 only Site A rows', {r['site_id'] for r in sec(body, 'payments')} <= {A}, True)
            check(f'R {label} Q22 = Site A oracle', body['sections']['summary']['net_paid_amount'], rs(pay_sum(o_payments({A}, *w.values()))['net']))
        cards, _ = api.cards(f'R {label} D01', '/api/detailed-reports/bills', w)
        check(f'R {label} D01 only Site A', {c['site_id'] for c in cards or []} <= {A}, True)
    for path, params in (('/api/simple-reports/payments/summary', {**w, 'site_ids': B}), ('/api/detailed-reports/payments', {**w, 'sites': B}),
                         ('/api/reports/bill-register', {'from_date': w['date_from'], 'site_id': B}),
                         ('/api/reports/operations/challan-register', {'from_date': w['date_from'], 'site_id': B})):
        check(f'R viewer A asks Site B {path}', va.get(path, params)[0], 403)
    code, body = other.get('/api/simple-reports/payments/summary', w)
    check('R cross-company sees no FU1750 payment', code == 200 and not ({r['source_id'] for r in sec(body, 'payments')} & {x['id'] for x in RAW['payments']}), True)
    code, body = other.get('/api/detailed-reports/bills', {**w, 'sites': A})
    check('R cross-company FU1750 site gives nothing', code in (403, 404) or (code == 200 and not body['cards']), True)


def main():
    api = Api(login_session('FU1750', '9017532522'))
    for wname, (start, end) in WINDOWS.items():
        for sname, sites in SCOPES.items():
            tag = f'{wname}/{sname}'
            pays = tie_payments(api, tag, sites, start, end)
            bills = tie_bills(api, tag, sites, start, end)
            ch = tie_challans(api, tag, sites, start, end)
            tie_grn(api, tag, sites, start, end)
            if sname == 'AB':
                parts = [pay_sum(o_payments({x}, start, end))['net'] for x in (A, B)]
                check(f'X {tag} payments A + B = AB', rs(sum(parts)), rs(pays['net']))
                check(f'X {tag} bills A + B = AB', rs(sum(sum(p(face(b)) for b in o_bills({x}, start, end)) for x in (A, B))), rs(bills['invoice']))
                check(f'X {tag} challans A + B = AB', rs(sum(sum(r['amount'] for r in o_challans({x}, start, end)) for x in (A, B))), rs(ch['amount']))
        print(wname, 'checks', CHECKS[0], 'fails', len(FAILS), flush=True)
    if CLEANED:  # B10 TEST journey removed after testing (user: "Test ke baad hata do"); oracle windows above still replay every doc
        check('C no doc keeps a B10 journey id', [c for c in ('bills', 'challans', 'payments', 'parties', 'items', 'bank_accounts')
                                                 if DB[c].count_documents({'id': {'$in': list(IDS.values())}})], [])
    else:
        journey_checks(api)
        filter_checks(api)
    export_checks(api, api.s)
    access_checks()
    out = {'checks': CHECKS[0], 'failures': len(FAILS), 'failure_list': FAILS[:300]}
    Path('/app/test_reports/batch10/register_tie.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != 'failure_list'}))
    for f in FAILS[:60]:
        print('FAIL', f)


if __name__ == '__main__':
    main()
