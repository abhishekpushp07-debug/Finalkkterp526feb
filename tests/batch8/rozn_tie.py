"""Batch8 Roznamcha reports — GET-only tie (milan) of Z01–Z05 + D06 for the B8 0→end cash journey.

Independent oracle: every expected B8 figure comes from the journey INPUTS below (never copied from a response).
For 8 windows × 4 site scopes:  after − before == B8 expected delta (old entries untouched, journey counted once),
plus cross-report agreement (Z03 = D06, Z04 ⊂ Z03 staff wallets, Z05 = Z03 unchecked, groups = summary,
spent + reversed = net = checked + pending + rejected, A + B = A,B = All, Z01 wallet expense cash = Z03 by wallet),
wallet ledgers / Factory cash, filters, readable Excel/PDF, site-viewer / read-only / cross-company access and the
checking audit trail. Writes nothing.
"""
import asyncio
import io
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, '/app/backend/tests')
sys.path.insert(0, '/app/tests/batch8')
sys.path.insert(0, '/app/tests/batch2')
from auth_session_helper import BASE_URL, login_session  # noqa: E402
from report_matrix import A, B, FACTORY, SITE_A_W, REPORTS, SCOPES, WINDOWS, capture  # noqa: E402

J = json.loads(Path('/app/test_reports/batch8/rozn_journey.json').read_text())
IDS = J['ids']
BEFORE = json.loads(Path('/app/test_reports/batch8/matrix_before.json').read_text())
STAFF_W = IDS['staff_wallet']
CHECKS, FAILS = [0], []
SITE_NAME = {A: 'Full175 Site A', B: 'Full175 Site B'}
WALLET_NAME = {'staff': 'B8 Staff Wallet', 'site_a': 'F175 SiteA Wallet'}
WALLET_ID = {'staff': STAFF_W, 'site_a': SITE_A_W}

# ── journey inputs (the oracle) ─────────────────────────────────────────────
EXP = [  # key, date, site, wallet, category, paid_to, paise, final checking status, reverses
    ('e1', '2026-10-03', A, 'staff', 'Transport', 'B8 Tempo Wala', 12050, 'checked', None),
    ('e2', '2026-10-04', B, 'staff', 'Food', 'B8 Dhaba', 7525, 'rejected', None),
    ('e3', '2026-10-05', A, 'site_a', 'Fuel', 'B8 Diesel Pump', 15000, 'checked', None),
    ('r3', '2026-10-06', A, 'site_a', 'Fuel', 'B8 Diesel Pump', -15000, 'checked', 'e3'),
    ('e6', '2026-10-15', B, 'staff', 'Miscellaneous', 'B8 Paise Test', 35, 'checked', None),
    ('r2', '2026-10-20', B, 'staff', 'Food', 'B8 Dhaba', -7525, 'unchecked', 'e2'),
    ('e4', '2026-10-31', A, 'site_a', 'Tools', 'B8 Hardware', 4010, 'unchecked', None),
    ('e5', '2026-11-01', A, 'staff', 'Repair', 'B8 Mistri', 6000, 'unchecked', None),
    ('r5', '2026-11-02', A, 'staff', 'Repair', 'B8 Mistri', -6000, 'unchecked', 'e5'),
]
CASH = {  # wallet → (date, +credit/−debit paise); transfers + expense debits + reversal credits
    'staff': [('2026-10-02', 30000), ('2026-10-03', -12050), ('2026-10-04', -7525), ('2026-10-15', -35), ('2026-10-20', 7525),
              ('2026-11-01', -6000), ('2026-11-02', 6000), ('2026-11-03', -17915)],
    'site_a': [('2026-10-02', 20000), ('2026-10-05', -15000), ('2026-10-06', 15000), ('2026-10-31', -4010), ('2026-11-03', -15990)],
    'factory': [('2026-10-02', -30000), ('2026-10-02', -20000), ('2026-11-03', 17915), ('2026-11-03', 15990)],
}
TRANSFERS = [('2026-10-02', 30000, 'factory', 'staff'), ('2026-10-02', 20000, 'factory', 'site_a'),
             ('2026-11-03', 17915, 'staff', 'factory'), ('2026-11-03', 15990, 'site_a', 'factory')]
WALLET_SCOPE = {'staff': {A}, 'site_a': {A}, 'factory': set()}  # wallet site (factory = office site)
B8_IDS = {k: IDS[k] for k, *_ in EXP}
ID_KEY = {v: k for k, v in B8_IDS.items()}


def check(label, got, want, tol=0.005):
    CHECKS[0] += 1
    if isinstance(want, (int, float)) and not isinstance(want, bool):
        ok = isinstance(got, (int, float)) and abs(float(got) - float(want)) <= tol
    else:
        ok = got == want
    if not ok:
        FAILS.append(f'{label}: expected {want!r} got {got!r}')


def rs(paise):
    return round(paise / 100, 2)


def in_window(day, wk):
    w = WINDOWS[wk]
    return (not w.get('date_from') or day >= w['date_from']) and day <= w.get('date_to', '9999-12-31')


def scope_sites(sk):
    return {'all': None, 'A': {A}, 'B': {B}, 'AB': {A, B}}[sk]


def expected_rows(wk, sk, view):
    sites = scope_sites(sk)
    rows = [e for e in EXP if in_window(e[1], wk) and (sites is None or e[2] in sites)]
    if view == 'Z04':
        rows = [e for e in rows if e[3] == 'staff']
    if view == 'Z05':
        rows = [e for e in rows if e[7] == 'unchecked']
    return rows


def totals(rows):
    out = {'expense_count': len(rows), 'gross_spent': rs(sum(e[6] for e in rows if e[6] > 0)),
           'reversed': rs(sum(e[6] for e in rows if e[6] < 0)), 'net_spent': rs(sum(e[6] for e in rows))}
    for st in ('checked', 'unchecked', 'rejected'):
        chosen = [e for e in rows if e[7] == st]
        out[f'{st}_count'], out[f'{st}_amount'] = len(chosen), rs(sum(e[6] for e in chosen))
    return out


def body(m, key):
    return m[key]['body']


def b8(rows, field='expense_id'):
    return [r for r in rows if r.get(field) in ID_KEY]


def old(rows, field='expense_id'):
    return sorted((r.get(field), r.get('amount'), r.get('checked_status'), r.get('date') or r.get('expense_date')) for r in rows if r.get(field) not in ID_KEY)


# ── 1. after − before == journey, every window × scope ─────────────────────
def tie_deltas(after, entry_no):
    for wk in WINDOWS:
        for sk in SCOPES:
            for view in ('Z03', 'Z04', 'Z05'):
                key = f'{view}|{wk}|{sk}'
                a, b = body(after, key)['sections'], body(BEFORE, key)['sections']
                want = expected_rows(wk, sk, view)
                got = b8(a['expenses'])
                check(f'{key} B8 rows', sorted(ID_KEY[r['expense_id']] for r in got), sorted(e[0] for e in want))
                check(f'{key} old rows unchanged', old(a['expenses']), old(b['expenses']))
                exp_tot = totals(want)
                for f, v in exp_tot.items():
                    check(f'{key} delta {f}', a['summary'][f] - b['summary'][f], v)
                check(f'{key} total_spent = net', a['summary']['total_spent'], a['summary']['net_spent'])
                by = {ID_KEY[r['expense_id']]: r for r in got}
                for k, day, site, wallet, cat, paid, paise, status, rev in want:
                    r = by.get(k, {})
                    visible = sk == 'all' or A in scope_sites(sk)
                    check(f'{key} {k} fields', (r.get('date'), r.get('site'), r.get('category'), r.get('paid_to'), r.get('amount'), r.get('checked_status'), r.get('kind')),
                          (day, SITE_NAME[site], cat, paid, rs(paise), status, 'Reversal' if rev else 'Expense'))
                    check(f'{key} {k} wallet', r.get('wallet'), WALLET_NAME[wallet] if visible else 'Outside custody scope')
                    check(f'{key} {k} staff', r.get('staff'), 'B8 Cash Staff' if wallet == 'staff' else None)
                    check(f'{key} {k} entry no', r.get('entry_no'), entry_no[k])
                    check(f'{key} {k} reverses', r.get('reverses'), entry_no[rev] if rev else None)
                if view == 'Z04':
                    group = next((g for g in a['staff'] if g['staff'] == 'B8 Cash Staff'), None)
                    if want:
                        check(f'{key} B8 staff group', {f: (group or {}).get(f) for f in exp_tot}, exp_tot)
                    else:
                        check(f'{key} no B8 staff group', group, None)
            key = f'D06|{wk}|{sk}'
            a, b = body(after, key), body(BEFORE, key)
            want = expected_rows(wk, sk, 'Z03')
            check(f'{key} delta count', a['summary']['count'] - b['summary']['count'], len(want))
            check(f'{key} delta total', round(a['summary']['total_amount'] - b['summary']['total_amount'], 2), rs(sum(e[6] for e in want)))
            got = {ID_KEY[c['id']]: c for c in a['cards'] if c['id'] in ID_KEY}
            check(f'{key} B8 cards', sorted(got), sorted(e[0] for e in want))
            for e in want:
                c = got.get(e[0], {})
                check(f'{key} {e[0]} card', (c.get('entry_no'), c.get('amount'), c.get('checked_status'), c.get('kind'), c.get('site_name'), c.get('paid_to')),
                      (entry_no[e[0]], rs(e[6]), e[7], 'reversal' if e[8] else 'expense', SITE_NAME[e[2]], e[5]))
            check(f'{key} old cards unchanged', old(a['cards'], 'id'), old(b['cards'], 'id'))
            tie_wallets(after, wk, sk)


def window_cash(events, wk):
    w = WINDOWS[wk]
    start, end = w.get('date_from'), w.get('date_to', '9999-12-31')
    prior = sum(p for d, p in events if start and d < start)
    inside = [p for d, p in events if (not start or d >= start) and d <= end]
    return prior, sum(p for p in inside if p > 0), -sum(p for p in inside if p < 0)


def tie_wallets(after, wk, sk):
    key = f'Z01|{wk}|{sk}'
    a = {r['source_id']: r for r in body(after, key)['data']}
    b = {r['source_id']: r for r in body(BEFORE, key)['data']}
    sites = scope_sites(sk)
    for name, wid in (('staff', STAFF_W), ('site_a', SITE_A_W), ('factory', FACTORY)):
        visible = sites is None or bool(WALLET_SCOPE[name] & sites)
        check(f'{key} {name} visible', wid in a, visible)
        if not visible:
            continue
        prior, cr, dr = window_cash(CASH[name], wk)
        base = b.get(wid, {'opening_balance': 0, 'credits': 0, 'debits': 0, 'current_balance': 0})
        got = a[wid]
        check(f'{key} {name} opening delta', got['opening_balance'] - base['opening_balance'], rs(prior))
        check(f'{key} {name} credits delta', got['credits'] - base['credits'], rs(cr))
        check(f'{key} {name} debits delta', got['debits'] - base['debits'], rs(dr))
        check(f'{key} {name} closing delta', got['current_balance'] - base['current_balance'], rs(prior + cr - dr))
    check(f'{key} B8 wallet inactive', a.get(STAFF_W, {}).get('active', False), False)
    key = f'Z02|{wk}|{sk}'
    sa, sb = body(after, key)['tiles'], body(BEFORE, key)['tiles']
    moves = [t for t in TRANSFERS if in_window(t[0], wk) and (sites is None or WALLET_SCOPE[t[2]] & sites or WALLET_SCOPE[t[3]] & sites)]
    change = 0
    for _, p, src, dst in moves:
        if sites is not None:
            change += (p if WALLET_SCOPE[dst] & sites else 0) - (p if WALLET_SCOPE[src] & sites else 0)
    check(f'{key} delta transfers', sa['transfer_count'] - sb['transfer_count'], len(moves))
    check(f'{key} delta transferred', round(sa['total_transferred'] - sb['total_transferred'], 2), rs(sum(t[1] for t in moves)))
    check(f'{key} delta scoped cash change', round(sa['scoped_cash_change'] - sb['scoped_cash_change'], 2), rs(change))


# ── 2. cross-report agreement on the whole (old + new) data ────────────────
def paise(rows, f='amount'):
    return sum(round(r[f] * 100) for r in rows)


def tie_cross(after):
    for wk in WINDOWS:
        for view in ('Z03', 'Z04', 'Z05'):
            per = {sk: body(after, f'{view}|{wk}|{sk}')['sections'] for sk in SCOPES}
            for sk, sec in per.items():
                s, rows = sec['summary'], sec['expenses']
                tag = f'X {view}|{wk}|{sk}'
                check(f'{tag} rows = count', len(rows), s['expense_count'])
                check(f'{tag} rows = net', rs(paise(rows)), s['net_spent'])
                check(f'{tag} spent + reversed = net', round(s['gross_spent'] + s['reversed'], 2), s['net_spent'])
                check(f'{tag} checked + pending + rejected = net', round(s['checked_amount'] + s['unchecked_amount'] + s['rejected_amount'], 2), s['net_spent'])
                groups = sec['staff' if view == 'Z04' else 'sites']
                for f in ('expense_count', 'gross_spent', 'reversed', 'net_spent', 'checked_amount', 'unchecked_amount', 'rejected_amount'):
                    check(f'{tag} groups {f}', round(sum(g[f] for g in groups), 2), s[f])
                check(f'{tag} dates sorted', [r['date'] for r in rows], sorted(r['date'] for r in rows))
            for f in ('expense_count', 'net_spent', 'gross_spent', 'unchecked_amount'):
                check(f'X {view}|{wk} A + B = AB', round(per['A']['summary'][f] + per['B']['summary'][f], 2), per['AB']['summary'][f])
                check(f'X {view}|{wk} AB = all', per['AB']['summary'][f], per['all']['summary'][f])
        for sk in SCOPES:
            z3 = body(after, f'Z03|{wk}|{sk}')['sections']['expenses']
            z4 = body(after, f'Z04|{wk}|{sk}')['sections']['expenses']
            z5 = body(after, f'Z05|{wk}|{sk}')['sections']['expenses']
            d6 = body(after, f'D06|{wk}|{sk}')
            ids3 = {r['expense_id'] for r in z3}
            check(f'X {wk}|{sk} Z04 = Z03 staff wallets', sorted(r['expense_id'] for r in z4), sorted(r['expense_id'] for r in z3 if r['wallet_type'] == 'STAFF'))
            check(f'X {wk}|{sk} Z05 = Z03 unchecked', sorted(r['expense_id'] for r in z5), sorted(r['expense_id'] for r in z3 if r['checked_status'] == 'unchecked'))
            check(f'X {wk}|{sk} D06 = Z03 rows', sorted(c['id'] for c in d6['cards']), sorted(ids3))
            check(f'X {wk}|{sk} D06 = Z03 total', d6['summary']['total_amount'], body(after, f'Z03|{wk}|{sk}')['sections']['summary']['net_spent'])
        # Wallet cash out for expenses (Z01 entries) = Z03 by wallet
        z1 = body(after, f'Z01|{wk}|all')['sections']['sources']
        cash = defaultdict(int)
        for e in z1:
            if e['kind'] in ('EXPENSE', 'EXPENSE_REVERSAL'):
                cash[e['source_id']] += round(e['amount'] * 100) * (-1 if e['direction'] == 'CREDIT' else 1)
        cost = defaultdict(int)
        for r in body(after, f'Z03|{wk}|all')['sections']['expenses']:
            cost[r['source_id']] += round(r['amount'] * 100)
        check(f'X {wk} Z01 wallet expense cash = Z03 by wallet', dict(cash), {k: v for k, v in cost.items()})


def tie_ledgers(after):
    led = body(after, f'LEDGER|{STAFF_W}')
    check('LEDGER B8 entries', led['total'], len(CASH['staff']))
    check('LEDGER B8 closing', led['summary'].get('closing_balance', led['summary'].get('closing')), 0)
    check('LEDGER B8 net expenses (reversals subtract)', led['summary']['total_expenses'], rs(sum(e[6] for e in EXP if e[3] == 'staff')))
    check('LEDGER SiteA journey expenses delta', round(body(after, f'LEDGER|{SITE_A_W}')['summary']['total_expenses'] - body(BEFORE, f'LEDGER|{SITE_A_W}')['summary']['total_expenses'], 2),
          rs(sum(e[6] for e in EXP if e[3] == 'site_a')))
    for wid in [k.split('|')[1] for k in after if k.startswith('LEDGER|')]:
        z3 = [r for r in body(after, 'Z03|all|all')['sections']['expenses'] if r['source_id'] == wid]
        check(f'LEDGER {wid[:8]} expenses = Z03 wallet net', body(after, f'LEDGER|{wid}')['summary']['total_expenses'], rs(paise(z3)))
    site_a = body(after, f'LEDGER|{SITE_A_W}')
    check('LEDGER SiteA closing', site_a['summary'].get('closing_balance', site_a['summary'].get('closing')), 20.0)
    fac = body(after, f'LEDGER|{FACTORY}')
    check('LEDGER Factory closing', fac['summary'].get('closing_balance', fac['summary'].get('closing')), 625.80)
    check('FACTORY card balance', body(after, 'FACTORY')['balance'], 625.80)
    w = {r['source_id']: r for r in body(after, 'Z01|all|all')['data']}
    check('Z01 Factory closing', w[FACTORY]['current_balance'], 625.80)
    check('Z01 B8 closing', w[STAFF_W]['current_balance'], 0)
    check('Z01 SiteA closing', w[SITE_A_W]['current_balance'], 20.0)


def tie_filters(s):
    def z(view, **params):
        return s.get(BASE_URL + REPORTS[view], params=params, timeout=60).json()['sections']

    def keys(rows, field='expense_id'):
        return sorted(ID_KEY[r[field]] for r in rows if r[field] in ID_KEY)
    check('FILTER keyword paid_to', keys(z('Z03', keyword='b8 diesel')['expenses']), ['e3', 'r3'])
    check('FILTER keyword only B8', len(z('Z03', keyword='B8 Diesel')['expenses']), 2)
    check('FILTER category Fuel', keys(z('Z03', categories='Fuel')['expenses']), ['e3', 'r3'])
    check('FILTER amount min 100', keys(z('Z03', amount_min=100)['expenses']), ['e1', 'e3'])
    check('FILTER amount max -100', keys(z('Z03', amount_max=-100)['expenses']), ['r3'])
    check('FILTER Z04 staff', keys(z('Z04', staff_ids=IDS['party'])['expenses']), ['e1', 'e2', 'e5', 'e6', 'r2', 'r5'])
    check('FILTER Z04 staff + Site A', keys(z('Z04', staff_ids=IDS['party'], site_ids=A)['expenses']), ['e1', 'e5', 'r5'])
    only = z('Z04', staff_ids=IDS['party'])
    check('FILTER Z04 staff only B8 rows', len(only['expenses']), 6)
    check('FILTER Z04 staff net', only['summary']['net_spent'], 120.85)
    check('FILTER Z05 category Repair', keys(z('Z05', categories='Repair')['expenses']), ['e5', 'r5'])
    check('FILTER Z03 wallet_type SITE B8', keys(z('Z03', wallet_type='SITE')['expenses']), ['e3', 'e4', 'r3'])
    d = s.get(BASE_URL + '/api/detailed-reports/roznamcha', params={'keyword': 'B8 Mistri', 'limit': 200}, timeout=60).json()
    check('FILTER D06 keyword', keys(d['cards'], 'id'), ['e5', 'r5'])
    d = s.get(BASE_URL + '/api/detailed-reports/roznamcha', params={'categories': 'Tools', 'limit': 200}, timeout=60).json()
    check('FILTER D06 category', keys(d['cards'], 'id'), ['e4'])
    d = s.get(BASE_URL + '/api/detailed-reports/roznamcha', params={'keyword': 'Binding wire', 'limit': 200}, timeout=60).json()
    check('FILTER D06 purpose keyword', keys(d['cards'], 'id'), ['e4'])


def tie_exports(s):
    import openpyxl
    data = s.get(BASE_URL + REPORTS['Z03'], params={'date_from': '2026-10-01', 'date_to': '2026-10-31', 'site_ids': A}, timeout=60).json()
    for fmt in ('excel', 'pdf'):
        r = s.post(BASE_URL + '/api/export/report', json={'data': data, 'report_name': 'Site Cash Spent', 'format': fmt, 'readable': True}, timeout=120)
        check(f'EXPORT {fmt} status', r.status_code, 200)
        if fmt == 'excel' and r.status_code == 200:
            book = openpyxl.load_workbook(io.BytesIO(r.content))
            rows = [[c for c in row if c is not None] for ws in book.worksheets for row in ws.iter_rows(values_only=True)]
            text = json.dumps(rows, default=str)
            check('EXPORT excel no raw expense ids', IDS['e1'] in text, False)
            for paid, amount in (('B8 Tempo Wala', 120.5), ('B8 Diesel Pump', -150.0), ('B8 Hardware', 40.1)):
                row = next((x for x in rows if paid in x and amount in x), None)
                check(f'EXPORT excel row {paid} {amount}', bool(row), True)
            check('EXPORT excel net spent', data['sections']['summary']['net_spent'] in [v for row in rows for v in row if isinstance(v, (int, float))], True)
        if fmt == 'pdf' and r.status_code == 200:
            check('EXPORT pdf bytes', r.content[:4], b'%PDF')


def tie_access():
    viewers = {'site_a_viewer': ('9017532602', A, B), 'site_b_viewer': ('9017532603', B, A), 'read_only': ('9017532604', A, B)}
    for who, (phone, own, other) in viewers.items():
        s = login_session('FU1750', phone)
        for view in ('Z03', 'Z04', 'Z05'):
            r = s.get(BASE_URL + REPORTS[view], timeout=60)
            if r.status_code == 403:
                check(f'ACCESS {who} {view} denied consistently', s.get(BASE_URL + REPORTS[view], params={'site_ids': own}, timeout=60).status_code, 403)
                continue
            rows = r.json()['sections']['expenses']
            check(f'ACCESS {who} {view} own site only', {x['site_id'] for x in rows} <= {own}, True)
            want = sorted(e[0] for e in expected_rows('all', 'A' if own == A else 'B', view))
            check(f'ACCESS {who} {view} B8 rows', sorted(ID_KEY[x['expense_id']] for x in rows if x['expense_id'] in ID_KEY), want)
            if own == B:
                check(f'ACCESS {who} {view} staff wallet hidden', {x['wallet'] for x in rows if x['expense_id'] in ID_KEY} <= {'Outside custody scope'}, True)
            check(f'ACCESS {who} {view} other site', s.get(BASE_URL + REPORTS[view], params={'site_ids': other}, timeout=60).status_code, 403)
        r = s.get(BASE_URL + REPORTS['Z01'], timeout=60)
        if r.status_code == 200:
            check(f'ACCESS {who} Z01 B8 wallet visibility', STAFF_W in {x['source_id'] for x in r.json()['data']}, own == A)
            check(f'ACCESS {who} Z01 factory hidden', FACTORY in {x['source_id'] for x in r.json()['data']}, False)
        r = s.get(BASE_URL + '/api/detailed-reports/roznamcha', params={'limit': 200}, timeout=60)
        if r.status_code == 200:
            check(f'ACCESS {who} D06 own site only', {c['site_id'] for c in r.json()['cards']} <= {own}, True)
            check(f'ACCESS {who} D06 other site', s.get(BASE_URL + '/api/detailed-reports/roznamcha', params={'sites': other}, timeout=60).status_code, 403)
    other = login_session('JO2026', '9000000201')
    for view, path in REPORTS.items():
        r = other.get(BASE_URL + path, timeout=60)
        check(f'ACCESS cross-company {view} no leak', 'B8 ' in r.text or STAFF_W in r.text, False)
    r = other.get(BASE_URL + '/api/detailed-reports/roznamcha', params={'limit': 200}, timeout=60)
    check('ACCESS cross-company D06 no leak', 'B8 ' in r.text, False)
    check('ACCESS cross-company wallet ledger', other.get(BASE_URL + f'/api/roznamcha/ledger/{STAFF_W}', timeout=60).status_code, 404)
    none = login_session('JO2026', '9000000209')
    check('ACCESS no-grant employee Z03', none.get(BASE_URL + REPORTS['Z03'], timeout=60).status_code, 403)


def tie_audit():
    from dbq import db

    async def run():
        cid = 'ba520f66-00a8-4cb7-be9f-2a16f3841947'
        for k, status in (('e1', 'checked'), ('e2', 'rejected'), ('e3', 'checked'), ('e6', 'checked'), ('r3', 'checked')):
            row = await db.audit_logs.find_one({'company_id': cid, 'entity_id': IDS[k], 'action': status})
            check(f'AUDIT {k} {status} logged', bool(row), True)
        for k in ('e2', 'e3', 'e5'):
            check(f'AUDIT {k} reversal logged', bool(await db.audit_logs.find_one({'company_id': cid, 'entity_id': IDS[k], 'action': 'reverse'})), True)
        for k, *_, status, _ in EXP:
            x = await db.roznamcha_expenses.find_one({'company_id': cid, 'id': IDS[k]}, {'_id': 0})
            e = await db.roznamcha_entries.find_one({'company_id': cid, 'id': x['roznamcha_entry_id']}, {'_id': 0})
            check(f'AUDIT {k} cash entry status = expense status', (e['checked_status'], x['checked_status']), (status, status))
            check(f'AUDIT {k} cash entry amount = |expense|', e['amount'], abs(x['amount']))
        entry_no = {}
        for k, *_ in EXP:
            x = await db.roznamcha_expenses.find_one({'company_id': cid, 'id': IDS[k]}, {'_id': 0, 'roznamcha_entry_id': 1})
            entry_no[k] = (await db.roznamcha_entries.find_one({'company_id': cid, 'id': x['roznamcha_entry_id']}, {'_id': 0, 'entry_no': 1}))['entry_no']
        return entry_no
    return asyncio.run(run())


def main():
    entry_no = tie_audit()
    owner = login_session('FU1750', '9017532522')
    after = capture(owner)
    Path('/app/test_reports/batch8/matrix_after.json').write_text(json.dumps(after, indent=1, sort_keys=True))
    check('all surfaces 200', [k for k, v in after.items() if v['status'] != 200], [])
    tie_deltas(after, entry_no)
    tie_cross(after)
    tie_ledgers(after)
    tie_filters(owner)
    tie_exports(owner)
    tie_access()
    result = {'checks': CHECKS[0], 'failures': len(FAILS), 'failed': FAILS[:300], 'entry_no': entry_no}
    Path('/app/test_reports/batch8/rozn_tie.json').write_text(json.dumps(result, indent=1))
    print('CHECKS', CHECKS[0], 'FAILURES', len(FAILS))
    for f in FAILS[:60]:
        print('  FAIL', f)


if __name__ == '__main__':
    main()
