"""Batch11 — GET-only tie (milan) of F04 Govt Receipts Analysis, D03 Govt Receipts, F09 Tax Summary, F12 Outstanding Receivables, D08 Other Income.

Independent oracle = raw govt_receipts / govt_receipt_events / other_income / bills replayed here (never copied from a response) + the B11 journey
inputs (hard-coded paise). For 8 windows × 4 site scopes: every receipt position (cash, revenue, expense, TDS/GST/other recoverable, earned /
deferred retention, status) is replayed from source + dated events; F04 = D03; F09 receipt keys = F04 and purchase GST = raw bills; F12 receipt
recoverables / deferred claims = replay and supplier advances = dues summary; D08 = raw other income (cash + bank, by source / site, filters).
Plus journey checks, exports, site viewers / read-only / cross-company, delete audit log and "probes wrote nothing". Writes nothing.
"""
import io
import json
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session  # noqa: E402

LOCAL = 'http://localhost:8001'
CID = 'ba520f66-00a8-4cb7-be9f-2a16f3841947'
A, B = '784cea58-f95f-4a1a-9ecb-b02c01269803', '773bec4c-ef2f-417a-a70d-353efdfb07d7'
J = json.loads(Path('/app/test_reports/batch11/income_journey.json').read_text())
CLEANED = Path('/app/test_reports/batch11/cleanup_applied.json').exists()
IDS = J['ids']
TODAY = date.today().isoformat()
WINDOWS = {'all': (None, TODAY), 'fy': ('2026-04-01', TODAY), 'sep': ('2026-09-01', '2026-09-30'), 'oct': ('2026-10-01', '2026-10-31'),
           'oct31': ('2026-10-31', '2026-10-31'), 'nov01': ('2026-11-01', '2026-11-01'), 'nov1_5': ('2026-11-01', '2026-11-05'), 'b11': ('2026-10-20', TODAY)}
SCOPES = {'all': None, 'A': {A}, 'B': {B}, 'AB': {A, B}}
CHECKS, FAILS = [0], []
env = dotenv_values('/app/backend/.env')
DB = MongoClient(env['MONGO_URL'])[env['DB_NAME']]
RAW = {c: list(DB[c].find({'company_id': CID}, {'_id': 0})) for c in ('govt_receipts', 'govt_receipt_events', 'other_income', 'bills', 'opening_balances')}
COMP = ('tds', 'gst', 'retention', 'other')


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


def seen(d, sites):
    return sites is None or d.get('site_id') in sites


# ── receipt replay oracle ───────────────────────────────────────────────────
def originals(sites, end):
    rows = [r for r in RAW['govt_receipts'] if not r.get('source_receipt_id') and r['receipt_date'] <= end and seen(r, sites)]
    for o in RAW['opening_balances']:
        if o.get('kind') == 'government' and o.get('status') == 'posted' and o['effective_date'] <= end and seen(o, sites):
            rows.append({'id': o['id'], 'site_id': o['site_id'], 'receipt_date': o['effective_date'], 'receipt_contract_version': 2, 'record_type': 'original',
                         'gross_amount': 0, 'net_amount': 0, 'retention_basis': o['retention_basis'], 'opening': True,
                         **{f'{k}_deduction': o['amount'] if k == o['component'] else 0 for k in COMP}, **{f'{k}_treatment': 'recoverable' for k in ('tds', 'gst', 'other')}})
    return rows


def replay(src, as_of):
    """Balances (paise) from the source's own deductions/treatments, then every dated event up to as_of."""
    if src['receipt_date'] > as_of:
        return {'bal': {k: 0 for k in COMP}, 'cash': 0, 'rev': 0, 'exp': 0, 'status': 'not_yet_effective'}
    bal = {k: p(src.get(f'{k}_deduction')) if k == 'retention' or src.get(f'{k}_treatment') == 'recoverable' else 0 for k in COMP}
    deferred = p(src.get('retention_deduction')) if src.get('retention_basis') == 'deferred' else 0
    cash, rev = p(src.get('net_amount')), p(src.get('gross_amount')) - deferred
    exp = sum(p(src.get(f'{k}_deduction')) for k in ('tds', 'gst', 'other') if src.get(f'{k}_treatment') == 'expense')
    cancelled = False
    for e in sorted((e for e in RAW['govt_receipt_events'] if e['receipt_id'] == src['id'] and e['date'] <= as_of), key=lambda e: (e['date'], e.get('created_at', ''))):
        cash, rev, exp = cash + p(e['cash_amount']), rev + p(e['revenue_amount']), exp + p(e['expense_amount'])
        if e.get('component'):
            bal[e['component']] -= p(e['amount'])
        if e['kind'] == 'receipt_reversal':
            bal, cancelled = {k: 0 for k in COMP}, True
    return {'bal': bal, 'cash': cash, 'rev': rev, 'exp': exp, 'status': 'reversed' if cancelled else 'open' if any(bal.values()) else 'settled'}


def o_receipts(sites, start, end):
    prev = (date.fromisoformat(start) - timedelta(days=1)).isoformat() if start else '0001-01-01'
    out = {}
    for src in originals(sites, end):
        close, before = replay(src, end), replay(src, prev)
        events_in = [e for e in RAW['govt_receipt_events'] if e['receipt_id'] == src['id'] and inside(e['date'], start, end)]
        earned = close['bal']['retention'] if src.get('retention_basis') == 'earned' else 0
        out[src['id']] = {'status': close['status'], 'cash_to_date': close['cash'], 'period_cash': close['cash'] - before['cash'],
            'period_rev': close['rev'] - before['rev'], 'period_exp': close['exp'] - before['exp'], 'opening_rec': sum(before['bal'].values()),
            'tds': close['bal']['tds'], 'gst': close['bal']['gst'], 'other': close['bal']['other'], 'earned_ret': earned,
            'deferred_ret': close['bal']['retention'] if src.get('retention_basis') == 'deferred' else 0,
            'earned_rec': close['bal']['tds'] + close['bal']['gst'] + close['bal']['other'] + earned,
            'gross_net': p(src.get('gross_amount')) * (int(inside(src['receipt_date'], start, end)) - sum(e['kind'] == 'receipt_reversal' for e in events_in)),
            'moves': int(inside(src['receipt_date'], start, end)) + len(events_in), 'inside': inside(src['receipt_date'], start, end)}
    return out


SUM_KEYS = {'verified_period_cash_received': 'period_cash', 'verified_period_revenue_recognized': 'period_rev', 'verified_period_deduction_expense': 'period_exp',
            'verified_earned_receivable': 'earned_rec', 'verified_recoverable_tds': 'tds', 'verified_recoverable_gst': 'gst', 'verified_recoverable_other': 'other',
            'verified_earned_retention': 'earned_ret', 'verified_deferred_retention': 'deferred_ret', 'verified_opening_recoverables': 'opening_rec',
            'verified_period_gross_net': 'gross_net'}
ROW_KEYS = {'period_cash_received': 'period_cash', 'cash_received_to_date': 'cash_to_date', 'period_revenue_recognized': 'period_rev',
            'period_deduction_expense': 'period_exp', 'opening_recoverables': 'opening_rec', 'recoverable_tds': 'tds', 'recoverable_gst': 'gst',
            'recoverable_other': 'other', 'earned_retention': 'earned_ret', 'deferred_retention': 'deferred_ret', 'earned_receivable': 'earned_rec', 'period_gross_net': 'gross_net'}


# ── other income / bills oracle ──────────────────────────────────────────────
def o_income(sites, start, end, sources=None, keyword=None, lo=None, hi=None):
    rows = [d for d in RAW['other_income'] if d.get('status') == 'approved' and seen(d, sites) and inside(d.get('income_date'), start, end)]
    if sources:
        rows = [d for d in rows if d.get('income_source') in sources]
    if keyword:
        rows = [d for d in rows if keyword.casefold() in ' '.join(str(d.get(k) or '') for k in ('entry_no', 'income_source', 'received_from', 'reference_no', 'remarks')).casefold()]
    amt = lambda d: p(d.get('cash_amount')) + p(d.get('bank_amount'))  # noqa: E731
    rows = [d for d in rows if (lo is None or amt(d) >= p(lo)) and (hi is None or amt(d) <= p(hi))]
    by_source, by_site = defaultdict(int), defaultdict(int)
    for d in rows:
        by_source[d.get('income_source') or 'Other'] += amt(d)
        by_site[d.get('site_id')] += amt(d)
    return {'ids': sorted(d['id'] for d in rows), 'total': sum(amt(d) for d in rows), 'cash': sum(p(d.get('cash_amount')) for d in rows),
            'bank': sum(p(d.get('bank_amount')) for d in rows), 'by_source': dict(by_source), 'by_site': dict(by_site)}


def o_purchase_tax(sites, start, end):
    total, docs = 0, 0
    for b in RAW['bills']:
        if b.get('bill_type') == 'site_transfer_bill' or b.get('document_type') == 'site_to_site' or b.get('status') == 'cancelled':
            continue
        if not (seen(b, sites) and inside(b.get('bill_date'), start, end)):
            continue
        docs += 1
        gst, tax = p(b.get('gst_amount')), p(b.get('tax_amount'))
        if not (gst and tax and gst != tax):
            total += gst or tax
    return total, docs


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


def tie_receipts(api, tag, sites, start, end):
    o = o_receipts(sites, start, end)
    s = site_str(sites)
    f04 = api.ok(f'F04 {tag}', '/api/reports/financial/receipts-analysis', {'from_date': start or '2000-01-01', 'to_date': end, 'site_id': s})
    if not start:  # F04 always has a start; the open window is checked through D03 below
        f04 = None
    d03, d03_body = api.cards(f'D03 {tag}', '/api/detailed-reports/receipts', {'date_from': start, 'date_to': end, 'sites': s})
    for code, body in (('F04', f04), ('D03', d03_body)):
        if not body:
            continue
        sm, rows = body['sections']['summary'], sec(body, 'positions')
        check(f'{code} {tag} positions = raw', sorted(r['source_id'] for r in rows), sorted(o))
        for key, k in SUM_KEYS.items():
            check(f'{code} {tag} {key}', sm[key], rs(sum(x[k] for x in o.values())))
        check(f'{code} {tag} receipt_count', sm['receipt_count'], len(o))
        check(f'{code} {tag} reversed_count', sm['reversed_count'], sum(x['status'] == 'reversed' for x in o.values()))
        for r in rows:
            x = o.get(r['source_id'])
            if not x:
                continue
            check(f"{code} {tag} {r['receipt_no']} status", r['status'], x['status'])
            for key, k in ROW_KEYS.items():
                check(f"{code} {tag} {r['receipt_no']} {key}", r[key], rs(x[k]))
        moves = sec(body, 'period_movements')
        check(f'{code} {tag} movement rows', len(moves), sum(x['moves'] for x in o.values()))
        check(f'{code} {tag} Σ movement cash = period cash', rs(sum(p(m['cash']) for m in moves)), sm['verified_period_cash_received'])
        check(f'{code} {tag} reversal movements are minus', all(p(m['cash']) <= 0 for m in moves if m.get('entry') == 'reversal'), True)
    if d03 is not None:
        check(f'D03 {tag} cards = positions', sorted(c['source_id'] for c in d03), sorted(o))
    if f04 and d03_body:
        check(f'X {tag} D03 summary = F04', {k: d03_body['summary'][k] for k in SUM_KEYS}, {k: f04['sections']['summary'][k] for k in SUM_KEYS})
    return o, f04


def tie_tax(api, tag, sites, start, end, f04):
    s = site_str(sites)
    body = api.ok(f'F09 {tag}', '/api/reports/financial/tax-summary', {'from_date': start or '2000-01-01', 'to_date': end, 'site_id': s})
    if not body:
        return
    sm = body['sections']['summary']
    tax, docs = o_purchase_tax(sites, start or '2000-01-01', end)
    check(f'F09 {tag} purchase GST = raw bills', sm['recorded_purchase_tax'], rs(tax))
    check(f'F09 {tag} purchase bill count', sm['purchase_document_count'], docs)
    check(f'F09 {tag} Σ document GST', rs(sum(p(d['document_tax']) for d in sec(body, 'purchase_documents') if d['document_tax'] is not None)), rs(tax))
    if f04:
        for key in ('verified_recoverable_tds', 'verified_recoverable_gst', 'verified_recoverable_other', 'verified_period_deduction_expense'):
            check(f'X {tag} F09 {key} = F04', sm[key], f04['sections']['summary'][key])
    dues = api.ok(f'dues {tag}', '/api/reports/dues-summary', {'from_date': start or '2000-01-01', 'to_date': end, 'site_id': s})
    if dues:
        for key in ('opening_tax_due', 'period_withholding', 'period_tax_remitted', 'tax_due'):
            check(f'X {tag} F09 {key} = dues summary', sm[key], dues['tiles'].get(key, 0))
        check(f'X {tag} F09 TDS due = opening + withheld − remitted', rs(p(sm['opening_tax_due']) + p(sm['period_withholding']) - p(sm['period_tax_remitted'])), sm['tax_due'])


def tie_receivables(api, tag, sites, end, o):
    body = api.ok(f'F12 {tag}', '/api/reports/financial/outstanding-receivables', {'to_date': end, 'site_id': site_str(sites)})
    if not body:
        return
    sm, rec = body['sections']['summary'], sec(body, 'receivables')
    check(f'F12 {tag} gross = Σ rows', sm['verified_gross_receivables'], rs(sum(p(r['amount']) for r in rec if r['amount'] is not None)))
    check(f'F12 {tag} Σ by_family = gross', rs(sum(p(r['amount']) for r in sec(body, 'by_family'))), sm['verified_gross_receivables'])
    got = {r['source_id']: p(r['amount']) for r in rec if r['family'] == 'earned_receipt_recoverables'}
    check(f'F12 {tag} receipt recoverables = replay', got, {k: x['earned_rec'] for k, x in o.items() if x['earned_rec']})
    check(f'F12 {tag} deferred claims = replay', {r['source_id']: p(r['amount']) for r in sec(body, 'deferred_claims')},
          {k: x['deferred_ret'] for k, x in o.items() if x['deferred_ret']})
    dues = api.ok(f'dues12 {tag}', '/api/reports/dues-summary', {'to_date': end, 'site_id': site_str(sites)})
    if dues:
        want = {(r['supplier_id'], r['site_id']): p(r['unapplied_advance']) for r in dues['table'] if r['unapplied_advance']}
        check(f'F12 {tag} party advances = dues summary', {(r['party_id'], r['site_id']): p(r['amount']) for r in rec if r['family'] == 'supplier_unapplied_advance'}, want)
    if sites:
        check(f'F12 {tag} only scoped sites', {r['site_id'] for r in rec + sec(body, 'deferred_claims')} <= sites, True)


def tie_income(api, tag, sites, start, end):
    o = o_income(sites, start, end)
    cards, body = api.cards(f'D08 {tag}', '/api/detailed-reports/other-income', {'date_from': start, 'date_to': end, 'sites': site_str(sites)})
    if body is None:
        return o
    sm = body['sections']['summary']
    check(f'D08 {tag} ids = raw', sorted(c['source_id'] for c in cards), o['ids'])
    check(f'D08 {tag} total', sm['total_amount'], rs(o['total']))
    check(f'D08 {tag} cash', sm['cash_amount'], rs(o['cash']))
    check(f'D08 {tag} bank', sm['bank_amount'], rs(o['bank']))
    check(f'D08 {tag} count', sm['entry_count'], len(o['ids']))
    check(f'D08 {tag} cash + bank = total', rs(p(sm['cash_amount']) + p(sm['bank_amount'])), sm['total_amount'])
    check(f'D08 {tag} by source', {r['income_source']: p(r['amount']) for r in sec(body, 'by_source')}, o['by_source'])
    check(f'D08 {tag} by site', {r['site_id']: p(r['amount']) for r in sec(body, 'by_site')}, o['by_site'])
    for name in ('by_mode', 'monthly_trend', 'entries'):
        check(f'D08 {tag} Σ {name} = total', rs(sum(p(r['amount']) for r in sec(body, name))), rs(o['total']))
    check(f'D08 {tag} paging total', body['total'], len(o['ids']))
    for path in ('source-wise', 'all-source', 'ledger'):  # Other Income page's own reports = the same scoped register
        old = api.ok(f'OI {path} {tag}', f'/api/other-income/reports/{path}', {'date_from': start, 'date_to': end, 'site_id': site_str(sites)})
        if old:
            check(f'OI {path} {tag} summary = D08', old['sections']['summary'], sm)
            check(f'OI {path} {tag} entries = raw', sorted(r['source_id'] for r in old['sections']['entries']), o['ids'])
    return o


def journey_checks(api):
    w = {'date_from': '2026-10-20', 'date_to': TODAY}
    pos = {r['source_id']: r for r in sec(api.ok('J D03', '/api/detailed-reports/receipts', w), 'positions')}
    want = {IDS['r1']: ('open', 97700, 0, 1800, 0, 0, 0, 1800, 100000, 500, 100000),
            IDS['r2']: ('open', 47500, 0, 0, 0, 1500, 0, 1500, 50000, 1000, 50000), IDS['r3']: ('reversed', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)}
    keys = ('status', 'cash_received_to_date', 'recoverable_tds', 'recoverable_gst', 'recoverable_other', 'earned_retention', 'deferred_retention',
            'earned_receivable', 'period_revenue_recognized', 'period_deduction_expense', 'period_gross_net')
    check('J receipts R1/R2/R3 positions', {k: tuple(pos.get(k, {}).get(x) for x in keys) for k in want}, want)
    octb = {r['source_id']: r for r in sec(api.ok('J F04 oct', '/api/reports/financial/receipts-analysis', {'from_date': '2026-10-01', 'to_date': '2026-10-31'}), 'positions')}
    check('J R1 as of 31-Oct (TDS+GST recoverable, retention deferred)', tuple(octb[IDS['r1']][k] for k in ('recoverable_tds', 'recoverable_gst', 'deferred_retention', 'earned_receivable')),
          (2000, 1800, 5000, 3800))
    check('J R2 as of 31-Oct earned retention', octb[IDS['r2']]['earned_retention'], 2500)
    check('J R3 not yet in October', IDS['r3'] in octb, False)
    n15 = {r['source_id']: r for r in sec(api.ok('J F04 nov1-5', '/api/reports/financial/receipts-analysis', {'from_date': '2026-11-01', 'to_date': '2026-11-05'}), 'positions')}
    check('J R1 1-5 Nov (opening 8,800, TDS cash 2,000, GST write-off 800)', tuple(n15[IDS['r1']][k] for k in ('opening_recoverables', 'period_cash_received', 'period_deduction_expense', 'recoverable_gst')),
          (8800, 2000, 800, 1000))
    check('J R3 received and reversed inside 1-5 Nov', (n15[IDS['r3']]['period_cash_received'], n15[IDS['r3']]['period_gross_net'], n15[IDS['r3']]['status']), (0, 0, 'reversed'))
    cards, d = api.cards('J D08', '/api/detailed-reports/other-income', {**w, 'keyword': 'B11 TEST'})
    check('J other income B11 entries', sorted(c['source_id'] for c in cards), sorted(IDS[k] for k in ('oi1', 'oi2', 'oi3', 'oi4')))
    sm = d['sections']['summary']
    check('J other income totals (total, cash, bank)', (sm['total_amount'], sm['cash_amount'], sm['bank_amount']), (5451.0, 2250.75, 3200.25))
    check('J OI4 edited to 450.25', next(c['amount'] for c in cards if c['source_id'] == IDS['oi4']), 450.25)
    check('J OI5 deleted (gone from DB)', DB.other_income.count_documents({'id': IDS['oi5']}), 0)
    logs = {a['action'] for a in DB.audit_logs.find({'entity_type': 'other_income', 'entity_id': IDS['oi5']}, {'_id': 0, 'action': 1})}
    check('J OI5 delete written in audit log', {'create', 'delete'} <= logs, True)
    gone = DB.audit_logs.find_one({'entity_type': 'other_income', 'entity_id': IDS['oi5'], 'action': 'delete'}, {'_id': 0})
    check('J OI5 delete log keeps the deleted entry', ((gone or {}).get('before_data') or {}).get('total_amount'), 999)
    check('J OI4 edit written in audit log', DB.audit_logs.count_documents({'entity_type': 'other_income', 'entity_id': IDS['oi4'], 'action': 'update'}) >= 1, True)
    tax = api.ok('J F09', '/api/reports/financial/tax-summary', {'from_date': '2026-10-20', 'to_date': TODAY})
    docs = {d['source_id']: d['document_tax'] for d in sec(tax, 'purchase_documents')}
    check('J F09 BT1 line GST 1,800 and BT3 header GST 900 counted once', (docs.get(IDS['bt1']), docs.get(IDS['bt3'])), (1800, 900))
    dues = {(r['supplier_id'], r['site_id']): r for r in api.ok('J dues', '/api/reports/dues-summary', {'from_date': '2026-10-20', 'to_date': TODAY})['table']}
    gang, gst = dues[(IDS['gang'], B)], dues[(IDS['gst'], A)]
    check('J gang TDS withheld 400, remitted 400, due 0', (gang['period_withholding'], gang['period_tax_remitted'], gang['tax_due'], gang['payable_now']), (400, 400, 0, 0))
    check('J GST supplier payable 5,900 and advance 3,200 kept gross', (gst['payable_now'], gst['unapplied_advance']), (5900, 3200))
    rec = api.ok('J F12', '/api/reports/financial/outstanding-receivables', {'to_date': TODAY})
    adv = [r['amount'] for r in sec(rec, 'receivables') if r['family'] == 'supplier_unapplied_advance' and r['party_id'] == IDS['gst']]
    check('J F12 GST supplier advance', adv, [3200])
    check('J F12 R1/R2 recoverables', {r['source_id']: r['amount'] for r in sec(rec, 'receivables') if r['source_id'] in (IDS['r1'], IDS['r2'])}, {IDS['r1']: 1800, IDS['r2']: 1500})
    check('J F12 R1/R2 rows name the receipt', {r['source_id']: r['name'] for r in sec(rec, 'receivables') if r['source_id'] in (IDS['r1'], IDS['r2'])},
          {IDS['r1']: 'REC00005/2026-27 · RA-B11-01', IDS['r2']: 'REC00006/2026-27 · RA-B11-02'})
    check('J D08 cash mode label', 'Cash' in {r['mode'] for r in sec(d, 'by_mode')}, True)
    book = api.ok('J bank book', '/api/reports/bank-book')
    check('J B11 bank closing', next((b['closing_balance'] for b in book.get('banks', []) if b.get('bank_id') == IDS['bank']), None), 123400.25)
    check('J Factory Cash unchanged (other income cash has no wallet)', J['factory_after'], J['factory_before'])
    counts = {'receipts': DB.govt_receipts.count_documents({'company_id': CID, 'ra_bill_no': {'$regex': '^RA-B11'}, 'source_receipt_id': {'$in': [None, '']}}),
              'income': DB.other_income.count_documents({'company_id': CID, 'remarks': {'$regex': 'B11 TEST'}}),
              'bills': DB.bills.count_documents({'company_id': CID, 'party_id': {'$in': [IDS['gst'], IDS['gang']]}}),
              'payments': DB.payments.count_documents({'company_id': CID, 'party_id': {'$in': [IDS['gst'], IDS['gang']]}})}
    check('J probes wrote nothing (B11 docs)', counts, {'receipts': 3, 'income': 4, 'bills': 3, 'payments': 2})
    check('J probes rejected (journal)', sorted(k for k, v in J['operations'].items() if v['status'] == 'expected_rejection'), sorted(k for k in J['operations'] if k.startswith('x_')))


def filter_checks(api):
    w = ('2026-10-20', TODAY)
    base = {'date_from': w[0], 'date_to': w[1]}
    for label, params, kw in (('source', {'income_sources': 'Rental Income,Scrap Sale'}, {'sources': ['Rental Income', 'Scrap Sale']}),
                              ('keyword', {'keyword': 'b11 oi3'}, {'keyword': 'b11 oi3'}), ('amount', {'amount_min': 500, 'amount_max': 2000}, {'lo': 500, 'hi': 2000})):
        o = o_income(None, *w, **kw)
        cards, d = api.cards(f'F D08 {label}', '/api/detailed-reports/other-income', {**base, **params})
        check(f'F D08 {label} ids', sorted(c['source_id'] for c in cards), o['ids'])
        check(f'F D08 {label} total', d['sections']['summary']['total_amount'], rs(o['total']))
    cards, _ = api.cards('F D03 checked', '/api/detailed-reports/receipts', {**base, 'checked': 'checked'})
    check('F D03 checked only', all(c['checked'] == 'checked' for c in cards) and {IDS['r1'], IDS['r2'], IDS['r3']} <= {c['source_id'] for c in cards}, True)
    cards, _ = api.cards('F D03 keyword', '/api/detailed-reports/receipts', {**base, 'keyword': 'RA-B11-02'})
    check('F D03 keyword RA bill', [c['source_id'] for c in cards], [IDS['r2']])


def export_checks(api, s):
    import openpyxl
    w = {'from_date': '2026-10-20', 'to_date': TODAY}
    payloads = {'F04': ('/api/reports/financial/receipts-analysis', w, 'verified_period_cash_received'),
                'F09': ('/api/reports/financial/tax-summary', w, 'recorded_purchase_tax'),
                'F12': ('/api/reports/financial/outstanding-receivables', {'to_date': TODAY}, 'verified_gross_receivables'),
                'D08': ('/api/detailed-reports/other-income', {'date_from': w['from_date'], 'date_to': TODAY}, 'total_amount')}
    for code, (path, params, lead) in payloads.items():
        data = api.ok(f'E {code}', path, params)
        for fmt in ('excel', 'pdf'):
            r = s.post(LOCAL + '/api/export/report', json={'data': data, 'report_name': data['report_name'], 'format': fmt, 'readable': True}, timeout=180)
            check(f'E {code} {fmt} HTTP', r.status_code, 200)
            check(f'E {code} {fmt} bytes', len(r.content) > 800, True)
            if fmt == 'excel' and r.status_code == 200:
                book = openpyxl.load_workbook(io.BytesIO(r.content))
                values = {c.value for ws in book.worksheets for row in ws.iter_rows() for c in row if isinstance(c.value, (int, float))}
                check(f'E {code} excel carries the total', any(abs(v - data['sections']['summary'][lead]) < 0.005 for v in values), True)


def access_checks():
    va, ro, other = Api(login_session('FU1750', '9017532602')), Api(login_session('FU1750', '9017532604')), Api(login_session('JO2026', '9000000201'))
    w = {'date_from': '2026-10-20', 'date_to': TODAY}
    for label, api in (('viewer A', va), ('read-only', ro)):
        cards, d = api.cards(f'R {label} D08', '/api/detailed-reports/other-income', w)
        check(f'R {label} D08 only Site A', {c['site_id'] for c in cards or []} <= {A}, True)
        check(f'R {label} D08 = Site A oracle', (d or {}).get('sections', {}).get('summary', {}).get('total_amount'), rs(o_income({A}, *w.values())['total']))
        body = api.ok(f'R {label} F04', '/api/reports/financial/receipts-analysis', {'from_date': w['date_from'], 'to_date': TODAY})
        check(f'R {label} F04 only Site A', {r['site_id'] for r in sec(body, 'positions')} <= {A}, True)
    for path, params in (('/api/detailed-reports/other-income', {**w, 'sites': B}), ('/api/detailed-reports/receipts', {**w, 'sites': B}),
                         ('/api/reports/financial/receipts-analysis', {'from_date': w['date_from'], 'site_id': B}),
                         ('/api/other-income/reports/ledger', {'date_from': w['date_from'], 'site_id': B})):
        check(f'R viewer A asks Site B {path}', va.get(path, params)[0], 403)
    body = va.ok('R viewer A OI ledger', '/api/other-income/reports/source-wise', {'date_from': w['date_from']})
    check('R viewer A OI source-wise = Site A oracle', (body or {}).get('sections', {}).get('summary', {}).get('total_amount'), rs(o_income({A}, *w.values())['total']))
    code, body = other.get('/api/detailed-reports/other-income', w)
    check('R cross-company sees no FU1750 income', code == 200 and not ({c['source_id'] for c in body['cards']} & {d['id'] for d in RAW['other_income']}), True)
    code, body = other.get('/api/detailed-reports/receipts', {**w, 'sites': A})
    check('R cross-company FU1750 site gives nothing', code in (403, 404) or (code == 200 and not body['cards']), True)


def main():
    api = Api(login_session('FU1750', '9017532522'))
    for wname, (start, end) in WINDOWS.items():
        for sname, sites in SCOPES.items():
            tag = f'{wname}/{sname}'
            o, f04 = tie_receipts(api, tag, sites, start, end)
            tie_tax(api, tag, sites, start, end, f04)
            if not start or wname == 'b11':
                tie_receivables(api, tag, sites, end, o)
            inc = tie_income(api, tag, sites, start, end)
            if sname == 'AB':
                check(f'X {tag} income A + B = AB', rs(sum(o_income({x}, start, end)['total'] for x in (A, B))), rs(inc['total']))
                check(f'X {tag} receipt cash A + B = AB', rs(sum(sum(x['period_cash'] for x in o_receipts({s}, start, end).values()) for s in (A, B))),
                      rs(sum(x['period_cash'] for x in o.values())))
        print(wname, 'checks', CHECKS[0], 'fails', len(FAILS), flush=True)
    if CLEANED:  # B11 TEST journey removed after testing (user: "Test ke baad hata do"); oracle windows above still replay every doc
        check('C no doc keeps a B11 journey id', [c for c in ('govt_receipts', 'govt_receipt_events', 'other_income', 'bills', 'payments', 'parties', 'bank_accounts')
                                                 if DB[c].count_documents({'id': {'$in': list(IDS.values())}})], [])
    else:
        journey_checks(api)
        filter_checks(api)
    export_checks(api, api.s)
    access_checks()
    out = {'checks': CHECKS[0], 'failures': len(FAILS), 'failure_list': FAILS[:300]}
    Path('/app/test_reports/batch11/income_tie.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != 'failure_list'}))
    for f in FAILS[:60]:
        print('FAIL', f)


if __name__ == '__main__':
    main()
