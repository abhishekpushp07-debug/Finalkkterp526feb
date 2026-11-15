"""Government + Bank party ledgers — GET-only tie (milan) for the FU1750 B7 journeys.

User rule (2026-11-15): Government/Bank parties settle like suppliers; cost = bill only, payments settle.
Each party ledger is tied for many cutoffs/periods × site scopes to an independent raw-Mongo oracle, then every
sibling surface must show the same numbers: Q12 party transactions, V38 party source ledger, V48 transaction
summary, Q01 due summary, C1 native positions, Current Status concurrent parties, bill positions, bank book,
Factory Cash Wallet legs, ledger Excel/PDF exports, cost classification and site/role scope.
Paise tolerance 0.01. Writes nothing.
"""
import asyncio
import io
import json
import re
import sys
from collections import defaultdict
from datetime import date, timedelta

sys.path.insert(0, '/app/backend/tests')
sys.path.insert(0, '/app/tests/batch2')
from auth_session_helper import login_session, BASE_URL  # noqa: E402
from dbq import db  # noqa: E402

CID = 'ba520f66-00a8-4cb7-be9f-2a16f3841947'
A, B = '784cea58-f95f-4a1a-9ecb-b02c01269803', '773bec4c-ef2f-417a-a70d-353efdfb07d7'
FACTORY_W = 'c2db6549-6af2-494c-b327-79293f78bbab'
J = json.load(open('/app/test_reports/govtbank/govt_bank_journey.json'))
IDS = J['ids']
PARTIES = {'govt': IDS['govt'], 'bankp': IDS['bankp']}
TODAY = date.today().isoformat()
CUTS = ['2026-09-13', '2026-09-14', '2026-09-15', '2026-09-16', '2026-09-17', '2026-09-18', '2026-09-19', '2026-09-20',
        '2026-09-21', '2026-09-22', '2026-09-23', '2026-09-24', '2026-09-25', TODAY]
WINDOWS = [(None, c) for c in CUTS] + [('2026-09-01', '2026-09-15'), ('2026-09-16', '2026-09-30'), ('2026-09-18', '2026-09-21'),
                                       ('2026-09-22', '2026-09-22'), ('2026-04-01', TODAY), ('2026-10-01', TODAY)]
SCOPES = [None, A, B, f'{A},{B}']
CHECKS, FAILS = [0], []


def check(label, got, want, tol=0.011):
    CHECKS[0] += 1
    ok = abs((got or 0) - (want or 0)) <= tol if isinstance(want, (int, float)) and not isinstance(want, bool) else got == want
    if not ok:
        FAILS.append(f'{label}: expected {want!r} got {got!r}')


def prev(d):
    return (date.fromisoformat(d) - timedelta(days=1)).isoformat()


async def raw():
    ids = list(PARTIES.values())
    bills = await db.bills.find({'company_id': CID, 'party_id': {'$in': ids}, 'status': {'$ne': 'cancelled'}}, {'_id': 0}).to_list(None)
    pays = await db.payments.find({'company_id': CID, 'party_id': {'$in': ids}}, {'_id': 0}).to_list(None)
    opens = await db.opening_balances.find({'company_id': CID, 'kind': 'party', 'status': 'posted', 'entity_id': {'$in': ids}}, {'_id': 0}).to_list(None)
    legs = await db.roznamcha_entries.find({'company_id': CID, 'source_payment_id': {'$in': [p['id'] for p in pays]}}, {'_id': 0}).to_list(None)
    bank_pays = await db.payments.find({'company_id': CID, 'bank_account_id': IDS['bank']}, {'_id': 0}).to_list(None)
    return {'bills': bills, 'pays': pays, 'opens': opens, 'legs': legs, 'bank_pays': bank_pays}


def effects(src, pid, scope):
    """Signed effects: + raises what we owe the party. Returns [(date, signed, kind)]."""
    sites = set(scope.split(',')) if scope else None
    rows = [(o['effective_date'], o['amount'], 'opening') for o in src['opens'] if o['entity_id'] == pid and (not sites or o['site_id'] in sites)]
    rows += [(b['bill_date'], b['grand_total'] - (b.get('withholding_amount') or 0), 'bill') for b in src['bills']
             if b['party_id'] == pid and (not sites or b['site_id'] in sites)]
    rows += [(p['payment_date'], -p['amount'], 'payment' if p['amount'] > 0 else 'payment_reversal') for p in src['pays']
             if p['party_id'] == pid and (not sites or p['site_id'] in sites)]
    return rows


def oracle(src, pid, start, end, scope):
    rows = effects(src, pid, scope)
    before = sum(v for d, v, _ in rows if start and d < start)
    inside = [(d, v, k) for d, v, k in rows if (not start or d >= start) and d <= end]
    return {'opening': round(before, 2), 'debit': round(sum(v for _, v, _ in inside if v > 0), 2),
            'credit': round(sum(-v for _, v, _ in inside if v < 0), 2), 'closing': round(before + sum(v for _, v, _ in inside), 2),
            'rows': len(inside), 'bill_value': round(sum(v for _, v, k in inside if k == 'bill'), 2),
            'opening_value': round(sum(v for _, v, k in inside if k == 'opening'), 2),
            'paid_value': round(sum(-v for _, v, k in inside if k.startswith('payment')), 2)}


def params(start, end, scope, f='from_date', t='to_date', sk='site_ids'):
    p = {t: end}
    if start:
        p[f] = start
    if scope:
        p[sk] = scope
    return p


def get(s, path, p=None, status=200):
    r = s.get(f'{BASE_URL}{path}', params=p, timeout=180)
    check(f'HTTP {path} {p}', r.status_code, status)
    return r.json() if r.status_code == 200 else None


def tie_ledgers(s, src):
    for key, pid in PARTIES.items():
        for start, end in WINDOWS:
            for scope in SCOPES:
                tag = f'{key} {start}..{end} scope={scope and scope[:4]}'
                want = oracle(src, pid, start, end, scope)
                led = get(s, f'/api/ledgers/{pid}', params(start, end, scope))
                if not led:
                    continue
                sm = led['summary']
                for f, w in (('opening_balance', 'opening'), ('total_debit', 'debit'), ('total_credit', 'credit'), ('closing_balance', 'closing')):
                    check(f'{tag} ledger {f}', sm[f], want[w])
                check(f'{tag} ledger rows', len(led['entries']), want['rows'])
                check(f'{tag} ledger complete', led.get('entries_complete'), True)
                check(f'{tag} retention/tax zero', (sm.get('held_retention') or 0) + (sm.get('withholding_due') or 0), 0)
                check(f'{tag} payable-advance = closing', round((sm.get('payable_now') or 0) - (sm.get('unapplied_advance') or 0), 2), want['closing'])
                run = sm['opening_balance']
                for e in led['entries']:
                    run = round(run + e['debit'] - e['credit'], 2)
                    check(f'{tag} running {e["row_id"]}', e['balance'], run)
                    if scope:
                        check(f'{tag} row in scope', e['site_id'] in scope.split(','), True)
                q12 = get(s, '/api/simple-reports/people/transactions', {**params(start, end, scope, 'date_from', 'date_to'), 'party_ids': pid})
                if q12:
                    row = next((p for p in q12['sections']['parties'] if p['party_id'] == pid), None)
                    if want['rows'] or want['opening']:
                        check(f'{tag} Q12 present', bool(row), True)
                    for f, w in (('opening_balance', 'opening'), ('total_debit', 'debit'), ('total_credit', 'credit'), ('closing_balance', 'closing')):
                        check(f'{tag} Q12 {f}', (row or {}).get(f, 0), want[w])
                    check(f'{tag} Q12 rows', len([t for t in q12['sections']['transactions'] if t['party_id'] == pid]), want['rows'])
                v38 = get(s, f'/api/reports/parties/ledger/{pid}', params(start, end, scope))
                if v38:
                    ls = v38['sections'].get('ledger_summary') or {}
                    for f, w in (('opening_balance', 'opening'), ('closing_balance', 'closing')):
                        check(f'{tag} V38 {f}', ls.get(f), want[w])
                q01 = get(s, '/api/simple-reports/suppliers/due-summary', params(start, end, scope, 'date_from', 'date_to'))
                if q01:
                    rows = [r for r in q01['table'] if r['supplier_id'] == pid]
                    check(f'{tag} Q01 net', round(sum(r['net_position'] for r in rows), 2), want['closing'])
                    check(f'{tag} Q01 payable-advance', round(sum(r['payable_now'] - r['unapplied_advance'] for r in rows), 2), want['closing'])
                if start:
                    cs = get(s, '/api/simple-reports/company/concurrent-parties', params(start, end, scope, 'date_from', 'date_to'))
                    if cs:
                        row = next((p for p in cs['parties'] if p['party_id'] == pid), None) or {}
                        change = round(want['closing'] - want['opening'], 2)
                        check(f'{tag} CS balance = -closing', row.get('balance', 0), -want['closing'])
                        check(f'{tag} CS before = -opening', row.get('before_balance', 0), -want['opening'])
                        check(f'{tag} CS status = -period change', row.get('status', 0), -change)
                        check(f'{tag} CS bill-paid = period change', round(row.get('bill_total', 0) - row.get('pay_total', 0), 2), change)
                        moved = want['opening'] or want['bill_value'] or want['opening_value'] or want['paid_value']
                        check(f'{tag} CS party listed', bool(row), bool(moved))
            v48 = get(s, '/api/reports/parties/transaction-summary', {'party_id': pid, **({'from_date': start} if start else {'from_date': '2000-01-01'}), 'to_date': end})
            if v48:
                sm, w = v48['sections']['summary'], oracle(src, pid, start or '2000-01-01', end, None)
                check(f'{key} {start}..{end} V48 before', sm['balance_before_period'], w['opening'])
                check(f'{key} {start}..{end} V48 till end', sm['balance_till_end'], w['closing'])
                check(f'{key} {start}..{end} V48 bill value', sm['bill_value'], w['bill_value'])
                check(f'{key} {start}..{end} V48 opening due', sm['opening_due_value'], w['opening_value'])
                check(f'{key} {start}..{end} V48 paid', sm['payment_value'], w['paid_value'])
        for cut in CUTS:
            c1 = get(s, '/api/simple-reports/people/party-summary', {'date_to': cut, 'party_ids': pid})
            if c1:
                sec = c1['sections']
                pay = sum(r['amount'] for r in sec['payables'] if r.get('party_id') == pid)
                rec = sum(r['amount'] for r in sec['receivables'] if r.get('party_id') == pid)
                check(f'{key} C1 {cut} payable-receivable', round(pay - rec, 2), oracle(src, pid, None, cut, None)['closing'])


def tie_sources(s, src):
    for p in src['pays']:
        check(f'payment {p["payment_no"]} settles (not a second cost)', p.get('cost_basis'), 'liability_settlement')
    check('probe rejections wrote nothing', len([p for p in src['pays'] if 'probe' in (p.get('remarks') or '')]), 0)
    for key in ('g-bill-royalty', 'g-bill-cess', 'g-bill-inspection', 'k-bill-bg', 'k-bill-processing'):
        pos = get(s, f'/api/supplier-settlements/bills/{IDS[key]}/position')
        if pos:
            check(f'{key} payable_now 0', pos['position']['payable_now'], 0)
            check(f'{key} closed', pos['position']['closed'], True)
    royalty = next(b for b in src['bills'] if b['id'] == IDS['g-bill-royalty'])
    check('royalty bill checked', royalty.get('checked_status'), 'checked')
    cash = [p for p in src['pays'] if p.get('is_cash')]
    check('two cash payments', sorted(p['amount'] for p in cash), [59.0, 150.25])
    for p in cash:
        leg = [x for x in src['legs'] if x['source_payment_id'] == p['id']]
        check(f'{p["payment_no"]} one Factory cash leg', len(leg), 1)
        if leg:
            check(f'{p["payment_no"]} leg wallet', leg[0]['wallet_id'], FACTORY_W)
            check(f'{p["payment_no"]} leg debit', (leg[0]['entry_type'], leg[0]['amount'], leg[0]['entry_date']), ('DEBIT', p['amount'], p['payment_date']))
    fc = get(s, '/api/roznamcha/factory-cash')
    check('Factory Cash Wallet balance', fc and fc['balance'], round(J['factory_before'] - 209.25, 2))
    for cut in CUTS:
        book = get(s, '/api/reports/bank-book', {'bank_account_id': IDS['bank'], 'to_date': cut})
        want = (5000 if cut >= '2026-09-14' else 0) - sum(p['amount'] for p in src['bank_pays'] if p['payment_date'] <= cut)
        if book:
            check(f'bank book {cut}', book['banks'][0]['closing_balance'], round(want, 2))


def tie_exports(s, src):
    from openpyxl import load_workbook
    from pypdf import PdfReader
    for key, pid in PARTIES.items():
        for start, end in ((None, TODAY), (None, '2026-09-19'), ('2026-09-16', '2026-09-30')):
            want = oracle(src, pid, start, end, None)
            for fmt in ('excel', 'pdf'):
                r = s.get(f'{BASE_URL}/api/ledgers/{pid}/export/{fmt}', params=params(start, end, None), timeout=180)
                check(f'{key} export {fmt} {start}..{end} HTTP', r.status_code, 200)
                if r.status_code != 200:
                    continue
                if fmt == 'excel':
                    wb = load_workbook(io.BytesIO(r.content), data_only=True)
                    cells = [c for ws in wb.worksheets for row in ws.iter_rows(values_only=True) for c in row if isinstance(c, (int, float))]
                    check(f'{key} export excel {start}..{end} has closing', any(abs(c - want['closing']) < 0.011 for c in cells), True)
                    check(f'{key} export excel {start}..{end} has debit total', any(abs(c - want['debit']) < 0.011 for c in cells), True)
                else:
                    text = re.sub(r'[\s,₹]', '', '\n'.join(p.extract_text() or '' for p in PdfReader(io.BytesIO(r.content)).pages))
                    check(f'{key} export pdf {start}..{end} has debit total', str(float(want['debit'])) in text, True)
                    check(f'{key} export pdf {start}..{end} matched', 'matched' in text, True)


def tie_scope(src):
    for phone, site, label in (('9017532602', A, 'site A viewer'), ('9017532603', B, 'site B viewer'), ('9017532604', A, 'read-only')):
        s = login_session('FU1750', phone)
        for key, pid in PARTIES.items():
            r = s.get(f'{BASE_URL}/api/ledgers/{pid}', timeout=120)
            if r.status_code == 403:
                check(f'{label} {key} ledger permission', label, 'site B viewer')  # B viewer may lack ledger_view
                continue
            check(f'{label} {key} ledger HTTP', r.status_code, 200)
            if r.status_code == 200:
                led = r.json()
                check(f'{label} {key} only own-site rows', {e['site_id'] for e in led['entries']} <= {site}, True)
                check(f'{label} {key} scoped closing', led['summary']['closing_balance'], oracle(src, pid, None, TODAY, site)['closing'])
                check(f'{label} {key} scoped rows', len(led['entries']), oracle(src, pid, None, TODAY, site)['rows'])
        if label == 'read-only':
            r = s.post(f'{BASE_URL}/api/payments', json={'payment_date': TODAY, 'payment_type': 'govt_fee', 'party_id': PARTIES['govt'],
                       'party_type': 'government', 'site_id': A, 'bank_account_id': IDS['bank'], 'is_cash': False, 'amount': 1}, timeout=60)
            check('read-only cannot pay', r.status_code, 403)
    other = login_session('JO2026', '9000000201')
    for key, pid in PARTIES.items():
        check(f'cross-company {key} ledger hidden', other.get(f'{BASE_URL}/api/ledgers/{pid}', timeout=60).status_code, 404)


def main():
    src = asyncio.run(raw())
    s = login_session('FU1750', '9017532522')
    tie_ledgers(s, src)
    tie_sources(s, src)
    tie_exports(s, src)
    tie_scope(src)
    report = {'checks': CHECKS[0], 'failures': FAILS, 'today': TODAY}
    open('/app/test_reports/govtbank/govt_bank_tie.json', 'w').write(json.dumps(report, indent=1))
    print('checks', CHECKS[0], 'failures', len(FAILS))
    for f in FAILS[:60]:
        print('  ', f)


if __name__ == '__main__':
    main()
