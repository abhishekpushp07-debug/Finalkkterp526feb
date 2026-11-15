"""Batch6 tie: Z01 Wallet Balances, Z02 Transfers Summary, wallet ledgers, Wallet Setup and the Factory Cash rule
against an independent raw-Mongo oracle (GET-only, no writes).

Oracle: closing = dated opening + credits − debits per wallet; a transfer moves custody (debit = credit, company
change 0, never expense); every cash outflow (payments/expenses) has exactly one CASH_PAYMENT debit in the Factory
Cash Wallet, every cancellation one CASH_PAYMENT_REVERSAL credit, cash coming in none.
Run: python3 tests/batch6/wallet_tie.py → test_reports/batch6/wallet_tie.json
"""
import asyncio
import io
import json
import re
import sys
from collections import defaultdict
from datetime import date, timedelta

import openpyxl

sys.path.insert(0, '/app/backend/tests')
sys.path.insert(0, '/app/tests/batch2')
sys.path.insert(0, '/app/tests/batch3')
from auth_session_helper import login_session, BASE_URL  # noqa: E402
from dbq import db  # noqa: E402
from exports_tie import tables  # noqa: E402

CID = 'ba520f66-00a8-4cb7-be9f-2a16f3841947'
OFFICE, SITE_A, SITE_B = '6d725437-a17e-4b13-b815-eecf8ae6efb2', '784cea58-f95f-4a1a-9ecb-b02c01269803', '773bec4c-ef2f-417a-a70d-353efdfb07d7'
TODAY = date.today().isoformat()
WINDOWS = [(None, TODAY), ('2026-05-01', '2026-05-31'), ('2026-06-01', '2026-06-30'), ('2026-07-01', '2026-07-31'),
           ('2026-08-01', '2026-08-31'), ('2026-09-01', '2026-09-30'), ('2026-10-01', '2026-10-31'), ('2026-11-01', TODAY),
           ('2026-09-02', '2026-09-09'), ('2026-09-10', '2026-09-13'), (None, '2026-06-30'), (None, '2026-09-08'),
           ('2026-06-15', '2026-09-05'), ('2026-09-12', '2026-09-12'), ('2026-06-30', '2026-06-30')]
ACTORS = {'owner': '9017532522', 'site_a_viewer': '9017532602', 'site_b_viewer': '9017532603', 'read_only': '9017532604'}
EXPECTED = {'Factory Cash Wallet': 786.75, 'F175 SiteA Wallet': 20.0, 'F175 SiteB Wallet': 5.25, 'F175 Staff Wallet': 55.0, 'F175 Staff2 Wallet': 0.0}  # Factory 996.00 after Batch6, then B7 govt cess 150.25 + bank charges 59.00 paid in cash
OUTSIDE = {'staff_advance_refund', 'staff_advance_refund_reversal'}


def r2(x):
    return round((x or 0) + 0.0, 2)


class Run:
    def __init__(self):
        self.checks, self.failures, self.notes = 0, [], []

    def eq(self, name, want, got, tol=0.005):
        self.checks += 1
        same = (want is None and got is None) or (isinstance(want, (int, float)) and isinstance(got, (int, float)) and abs(want - got) <= tol) or want == got
        if not same:
            self.failures.append({'check': name, 'expected': want, 'actual': got})

    def true(self, name, cond, info=''):
        self.eq(name, True, bool(cond)) if cond else (self.failures.append({'check': name, 'info': info}), setattr(self, 'checks', self.checks + 1))


def signed(e):
    return e['amount'] if e['entry_type'] == 'CREDIT' else -e['amount']


def oracle_row(w, entries, start, end):
    od, ob = w.get('opening_date'), r2(w.get('opening_balance'))
    init = ob if start and od and od < start else 0
    intro = r2((ob if od and od <= end else 0) - init)
    # Ledger screen without a from-date shows the wallet's own opening cash as its opening (same closing).
    ledger_init = init if start else (ob if od and od <= end else 0)
    prior = r2(sum(signed(e) for e in entries if start and e['entry_date'] < start))
    period = [e for e in entries if (not start or e['entry_date'] >= start) and e['entry_date'] <= end]
    credits = r2(sum(e['amount'] for e in period if e['entry_type'] == 'CREDIT'))
    debits = r2(sum(e['amount'] for e in period if e['entry_type'] == 'DEBIT'))
    opening = r2(init + prior)
    return {'opening_balance': opening, 'opening_introduced': intro, 'credits': credits, 'debits': debits,
            'current_balance': r2(opening + intro + credits - debits), 'ledger_opening': r2(ledger_init + prior)}


def visible(w, sites):
    return sites is None or w.get('site_id') in sites or (w['wallet_type'] == 'SITE' and w.get('owner_id') in sites)


async def load():
    wallets = await db.roznamcha_wallets.find({'company_id': CID}, {'_id': 0}).to_list(None)
    entries = await db.roznamcha_entries.find({'company_id': CID}, {'_id': 0}).to_list(None)
    payments = await db.payments.find({'company_id': CID, 'is_cash': True}, {'_id': 0}).to_list(None)
    expenses = await db.expenses.find({'company_id': CID, 'is_cash': True}, {'_id': 0}).to_list(None)
    rz_exp = await db.roznamcha_expenses.find({'company_id': CID}, {'_id': 0}).to_list(None)
    users = {u['phone']: u for u in await db.users.find({'company_id': CID}, {'_id': 0}).to_list(None)}
    return wallets, entries, payments, expenses, rz_exp, users


def scope_sites(user):
    if user.get('is_admin'):
        return None
    ids = user.get('site_ids') or user.get('assigned_site_ids') or user.get('allowed_site_ids')
    return set(ids) if ids else None


def tie_balances(run, s, tag, wallets, by_wallet, sites, start, end, params_extra=None):
    params = {k: v for k, v in (('date_from', start), ('date_to', end)) if v}
    params.update(params_extra or {})
    r = s.get(f'{BASE_URL}/api/roznamcha-reports/wallet-balances', params=params, timeout=120)
    if r.status_code == 403:
        run.notes.append(f'{tag} Z01 denied (403) by permission'); return None
    run.eq(f'{tag} Z01 http', 200, r.status_code)
    body = r.json()
    want = {w['id']: w for w in wallets if visible(w, sites)}
    got = {row['source_id']: row for row in body['data']}
    run.eq(f'{tag} Z01 wallet set', sorted(want), sorted(got))
    total = 0
    for wid, w in want.items():
        o, g = oracle_row(w, by_wallet[wid], start, end), got.get(wid, {})
        total += o['current_balance']
        for k in ('opening_balance', 'opening_introduced', 'credits', 'debits', 'current_balance'):
            run.eq(f"{tag} Z01 {w['name']} {k}", o[k], g.get(k))
        run.eq(f"{tag} Z01 {w['name']} name", w['name'], g.get('wallet_name'))
    run.eq(f'{tag} Z01 total_balance', r2(total), body['tiles'].get('total_balance'))
    run.eq(f'{tag} Z01 sources = period entries', sum(1 for wid in want for e in by_wallet[wid] if (not start or e['entry_date'] >= start) and e['entry_date'] <= end), len(body['sections'].get('sources', [])))
    return body


def tie_transfers(run, s, tag, wallets, entries, sites, start, end):
    params = {k: v for k, v in (('date_from', start), ('date_to', end)) if v}
    r = s.get(f'{BASE_URL}/api/roznamcha-reports/transfers-summary', params=params, timeout=120)
    if r.status_code == 403:
        run.notes.append(f'{tag} Z02 denied (403) by permission'); return None
    body = r.json()
    names = {w['id']: w['name'] for w in wallets}
    seen = {w['id'] for w in wallets if visible(w, sites)}
    legs = defaultdict(list)
    for e in entries:
        if e.get('transfer_id') and e['wallet_id'] in seen and (not start or e['entry_date'] >= start) and e['entry_date'] <= end:
            legs[e['transfer_id']].append(e)
    got = {row['transfer_id']: row for row in body['data']}
    run.eq(f'{tag} Z02 transfer set', sorted(legs), sorted(got))
    for tid, ls in legs.items():
        g, first = got.get(tid, {}), next((e for e in ls if e['entry_type'] == 'DEBIT'), ls[0])
        debit = r2(sum(e['amount'] for e in ls if e['entry_type'] == 'DEBIT'))
        credit = r2(sum(e['amount'] for e in ls if e['entry_type'] == 'CREDIT'))
        run.eq(f'{tag} Z02 {tid[:8]} amount', first['amount'], g.get('transfer_amount'))
        run.eq(f'{tag} Z02 {tid[:8]} scoped change', r2(credit - debit), g.get('scoped_cash_change'))
        run.eq(f'{tag} Z02 {tid[:8]} wallet', names[first['wallet_id']], g.get('wallet'))
        other = first.get('counterparty_wallet_id')
        run.eq(f'{tag} Z02 {tid[:8]} counterparty', names[other] if other in seen else 'Outside report scope', g.get('counterparty'))
        run.eq(f'{tag} Z02 {tid[:8]} never expense', 0, g.get('company_expense'))
        if sites is None:
            run.eq(f'{tag} Z02 {tid[:8]} two equal sides', debit, credit)
    run.eq(f'{tag} Z02 count', len(legs), body['tiles'].get('transfer_count'))
    run.eq(f'{tag} Z02 total', r2(sum(next((e for e in ls if e['entry_type'] == 'DEBIT'), ls[0])['amount'] for ls in legs.values())), body['tiles'].get('total_transferred'))
    if sites is None:
        run.eq(f'{tag} Z02 company cash change', 0, body['tiles'].get('scoped_cash_change'))
    return body


def tie_ledger(run, s, w, by_wallet, start, end):
    params = {k: v for k, v in (('date_from', start), ('date_to', end)) if v}
    params['limit'] = 200
    body = s.get(f"{BASE_URL}/api/roznamcha/ledger/{w['id']}", params=params, timeout=120).json()
    o = oracle_row(w, by_wallet[w['id']], start, end or TODAY)
    sm = body['summary']
    tag = f"ledger {w['name']} {start}..{end}"
    run.eq(f'{tag} opening', o['ledger_opening'], sm['opening_balance'])
    run.eq(f'{tag} credit', o['credits'], sm['total_credit'])
    run.eq(f'{tag} debit', o['debits'], sm['total_debit'])
    run.eq(f'{tag} closing', o['current_balance'], sm['closing_balance'])
    rows = body['entries']
    if rows:
        run.eq(f'{tag} last running = closing', o['current_balance'], rows[-1]['running_balance'])


def tie_factory(run, s, wallets, entries, payments, expenses, rz_exp):
    factory = [w for w in wallets if w.get('is_factory_cash')]
    run.eq('exactly one Factory Cash Wallet', 1, len(factory))
    fw = factory[0]
    run.eq('Factory wallet is the renamed Office wallet', ('OFFICE', 'Factory Cash Wallet', OFFICE), (fw['wallet_type'], fw['name'], fw['site_id']))
    legs = {}
    for e in entries:
        if e.get('sub_type') in ('CASH_PAYMENT', 'CASH_PAYMENT_REVERSAL'):
            key = e.get('source_payment_id') or e.get('source_expense_id')
            run.true(f"leg {e['entry_no']} unique source", key not in legs, key)
            legs[key] = e
            run.eq(f"leg {e['entry_no']} never expense", False, e.get('is_expense'))
    used = set()
    for p in payments:
        tag = f"payment {p.get('payment_no')}"
        contra = p.get('source_module') == 'payment_reversal' or p.get('source_module') == 'salary_payout_reversal'
        if p.get('source_module') in OUTSIDE or (p['amount'] <= 0 and not contra):
            run.true(f'{tag} cash coming in stays outside wallets', p['id'] not in legs and not p.get('cash_wallet_entry_id'))
            continue
        leg = legs.get(p['id'])
        used.add(p['id'])
        run.true(f'{tag} has its wallet leg', leg, 'missing')
        if not leg:
            continue
        run.eq(f'{tag} leg amount', r2(abs(p['amount'])), leg['amount'])
        run.eq(f'{tag} leg date', p['payment_date'], leg['entry_date'])
        run.eq(f'{tag} leg side', 'CREDIT' if contra else 'DEBIT', leg['entry_type'])
        run.eq(f'{tag} leg wallet', fw['id'], leg['wallet_id'])
        run.eq(f'{tag} payment links leg', leg['id'], p.get('cash_wallet_entry_id'))
        if contra:
            original = legs.get(p.get('source_payment_id'))
            run.eq(f'{tag} restores original leg', (original or {}).get('id'), leg.get('reverses_entry_id'))
    for x in expenses:
        leg = legs.get(x['id'])
        used.add(x['id'])
        run.true(f"expense {x.get('expense_no')} has wallet leg", leg, 'missing')
        if leg:
            run.eq(f"expense {x.get('expense_no')} leg amount/date", (x['amount'], x['expense_date'], 'DEBIT'), (leg['amount'], leg['entry_date'], leg['entry_type']))
    run.eq('no orphan cash legs', sorted(legs), sorted(used))
    run.eq('cash legs never create roznamcha expenses', set(), {e['id'] for e in rz_exp if e.get('roznamcha_entry_id') in {lg['id'] for lg in legs.values()}})
    status = s.get(f'{BASE_URL}/api/roznamcha/factory-cash', timeout=60).json()
    run.eq('factory-cash status wallet', fw['id'], (status.get('wallet') or {}).get('id'))
    run.eq('factory-cash status balance', EXPECTED['Factory Cash Wallet'], status.get('balance'))
    run.eq('factory-cash nothing left to link', [], status.get('unlinked'))
    for p in payments:
        if p['id'] in legs and not p.get('source_module'):
            d = s.get(f"{BASE_URL}/api/payments/{p['id']}", timeout=60).json()['payment']
            run.eq(f"payment {p['payment_no']} detail wallet name", 'Factory Cash Wallet', d.get('cash_wallet_name'))
    for x in expenses:
        d = s.get(f"{BASE_URL}/api/expenses/{x['id']}", timeout=60).json()['expense']
        run.eq(f"expense {x['expense_no']} detail wallet name", 'Factory Cash Wallet', d.get('cash_wallet_name'))


def tie_vendor(run, s):
    vendor = json.load(open('/app/test_reports/batch6/wallet_journey.json'))['ids']['vendor']
    for start, end in ((None, TODAY), ('2026-09-11', '2026-09-11'), ('2026-09-12', '2026-09-12'), ('2026-09-13', TODAY)):
        lp = {'to_date': end, 'page_size': 10000, **({'from_date': start} if start else {})}
        sm = s.get(f'{BASE_URL}/api/ledgers/{vendor}', params=lp, timeout=120).json()['summary']
        want = {(None, TODAY): 0, ('2026-09-11', '2026-09-11'): 12.5, ('2026-09-12', '2026-09-12'): -5.0, ('2026-09-13', TODAY): 0}[(start, end)]
        run.eq(f'B6 Cash Vendor ledger closing {start}..{end}', want, sm.get('closing_balance'))


def tie_export(run, s, name, body, key_col, money_cols):
    for fmt in ('excel', 'pdf'):
        r = s.post(f'{BASE_URL}/api/export/report', json={'report_name': name, 'data': body, 'format': fmt}, timeout=180)
        run.eq(f'{name} {fmt} export http', 200, r.status_code)
        if fmt == 'pdf':
            run.true(f'{name} PDF opens', r.content.startswith(b'%PDF'))
            continue
        book = tables(openpyxl.load_workbook(io.BytesIO(r.content), data_only=True))
        rows = book.get('Breakdown', [])
        run.eq(f'{name} excel row count', len(body['data']), len(rows))
        run.notes.append(f'{name} excel Breakdown columns: {list(rows[0]) if rows else []}')
        norm = [{re.sub(r'[^a-z0-9]+', '_', str(k).lower()).strip('_'): v for k, v in g.items()} for g in rows]
        for row, got in zip(body['data'], norm):
            for col in money_cols:
                label = next((k for k in got if k == col or k.replace('_', '') == col.replace('_', '')), None)
                run.true(f"{name} excel {row.get(key_col)} has {col}", label, list(got))
                if label:
                    run.eq(f"{name} excel {row.get(key_col)} {col}", row[col], float(str(got[label]).replace(',', '').replace('₹', '')) if got[label] not in (None, '—') else None)


def main():
    wallets, entries, payments, expenses, rz_exp, users = asyncio.run(load())
    by_wallet = defaultdict(list)
    for e in entries:
        by_wallet[e['wallet_id']].append(e)
    run = Run()
    owner = login_session('FU1750', ACTORS['owner'])
    for w in wallets:
        run.eq(f"{w['name']} expected final", EXPECTED.get(w['name']), oracle_row(w, by_wallet[w['id']], None, TODAY)['current_balance'])
    listed = {w['id']: w for w in owner.get(f'{BASE_URL}/api/roznamcha/wallets', params={'include_inactive': True}, timeout=60).json()['wallets']}
    for w in wallets:
        run.eq(f"Wallet Setup {w['name']} balance", oracle_row(w, by_wallet[w['id']], None, TODAY)['current_balance'], listed[w['id']].get('current_balance'))
        run.eq(f"Wallet Setup {w['name']} active", w.get('active', True), listed[w['id']].get('active'))
    exports = {}
    for name, phone in ACTORS.items():
        s = owner if name == 'owner' else login_session('FU1750', phone)
        sites = None if name == 'owner' else scope_sites(users[phone])
        for start, end in WINDOWS:
            tag = f'{name} {start}..{end}'
            z1 = tie_balances(run, s, tag, wallets, by_wallet, sites, start, end)
            z2 = tie_transfers(run, s, tag, wallets, entries, sites, start, end)
            if name == 'owner' and (start, end) in ((None, TODAY), ('2026-09-01', '2026-09-30')):
                exports[(start, end)] = (z1, z2)
    for site in (OFFICE, SITE_A, SITE_B):
        for start, end in ((None, TODAY), ('2026-09-01', '2026-09-30')):
            tie_balances(run, owner, f'owner site {site[:8]} {start}..{end}', wallets, by_wallet, {site}, start, end, {'site_ids': site})
    for w in wallets:
        for start, end in WINDOWS:
            tie_ledger(run, owner, w, by_wallet, start, end)
    tie_factory(run, owner, wallets, entries, payments, expenses, rz_exp)
    tie_vendor(run, owner)
    for (start, end), (z1, z2) in exports.items():
        tie_export(run, owner, f'Wallet Balances {start}..{end}', z1, 'wallet_name', ('opening_balance', 'credits', 'debits', 'current_balance'))
        tie_export(run, owner, f'Transfers Summary {start}..{end}', z2, 'wallet', ('transfer_amount', 'scoped_cash_change'))
    out = {'checks': run.checks, 'failures': run.failures, 'notes': run.notes, 'today': TODAY}
    open('/app/test_reports/batch6/wallet_tie.json', 'w').write(json.dumps(out, indent=1, default=str))
    print('checks', run.checks, 'failures', len(run.failures))
    for f in run.failures[:40]:
        print(' ', f)
    for n in run.notes[:20]:
        print('  note:', n)


if __name__ == '__main__':
    main()
