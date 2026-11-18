"""Batch13 — GET-only tie (milan) of Q16–Q21, F01 F05 F06 F07, D05, E01–E09, L05 on FU1750.

Independent oracle = the B13 journey inputs (hard-coded below, never copied from a response) + an ACTUAL/365 monthly-rounded interest replay.
Delta method: every report × 7 windows × 4 site scopes is compared with the pre-journey snapshot (snap_before.json); after − before must equal
the journey's own cost / income / cash / position facts. Plus cross-report equalities, B13 source rows, filters, Q21 bridge, exports,
viewers / read-only / no-access / cross-company and "probes wrote nothing". Mode `clean`: after cleanup every report equals the pre-journey snapshot.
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
sys.path.insert(0, '/app/tests/batch13')
from auth_session_helper import login_session  # noqa: E402
from snapshot import LOCAL, REPORTS, SCOPES, WINDOWS, take, A, B  # noqa: E402

CID = 'ba520f66-00a8-4cb7-be9f-2a16f3841947'
OFFICE = '6d725437-a17e-4b13-b815-eecf8ae6efb2'
J = json.loads(Path('/app/test_reports/batch13/money_journey.json').read_text())
IDS = J['ids']
BEFORE = json.loads(Path('/app/test_reports/batch13/snap_before.json').read_text())
OUT = Path('/app/test_reports/batch13')
CHECKS, FAILS = [0], []
env = dotenv_values('/app/backend/.env')
DB = MongoClient(env['MONGO_URL'])[env['DB_NAME']]
FAMILIES = ('supplier_bills', 'payments', 'daily_kharch', 'salary', 'wallet', 'commission', 'bg_charges', 'government', 'fd_loss', 'interest')
SITE_SETS = {'all': None, 'A': {A}, 'B': {B}, 'AB': {A, B}}


def check(label, got, want, tol=0.005):
    CHECKS[0] += 1
    if isinstance(want, (int, float)) and not isinstance(want, bool):
        ok = isinstance(got, (int, float)) and not isinstance(got, bool) and abs(float(got) - float(want)) <= tol
    else:
        ok = got == want
    if not ok:
        FAILS.append(f'{label}: expected {want!r} got {got!r}')


def r2(x):
    return round(x + 0.0, 2)


# ── journey facts (inputs of money_journey.py) ───────────────────────────────
# cost: (date, site, family, amount, source key, category, party key, checked)
COST = [('2026-10-22', A, 'supplier_bills', 11800, 'bt1', None, 'party_supplier', 'unchecked'),
        ('2026-11-03', B, 'supplier_bills', 3000, 'bt2', None, 'party_gang', 'unchecked'),
        ('2026-10-23', A, 'daily_kharch', 2500.50, 'ex1', 'Machinery Hire', 'party_supplier', 'checked'),
        ('2026-10-31', B, 'daily_kharch', 120.25, 'ex2c', 'Tea & Snacks', None, 'unchecked'),
        ('2026-11-01', A, 'daily_kharch', 0.75, 'ex3', 'Stationery', None, 'unchecked'),
        ('2026-10-31', A, 'salary', 5940, 'slip', None, 'staff_party', 'unchecked'),   # Basic 9,000 + HRA 10% = 9,900 × 60 %
        ('2026-10-31', B, 'salary', 3960, 'slip', None, 'staff_party', 'unchecked'),   # × 40 %
        ('2026-10-26', A, 'wallet', 100.75, 'w1', 'Fuel', None, 'unchecked'),
        ('2026-10-27', A, 'wallet', 30, 'w2', 'Food', None, 'rejected'),
        ('2026-10-28', A, 'wallet', -30, 'w2r', 'Food', None, 'unchecked'),
        ('2026-10-29', OFFICE, 'commission', 400, 'p2', 'P2 commission', None, 'unchecked'),
        ('2026-10-27', A, 'bg_charges', 295, 'bg', None, None, 'unchecked'),         # 250 + GST 45
        ('2026-10-30', A, 'government', 100, 'r1', None, None, 'checked'),           # other deduction expensed; TDS 600 recoverable
        ('2026-11-12', B, 'fd_loss', 50, 'fd', None, None, 'unchecked')]
INCOME = [('2026-10-30', A, 'rg', 30000), ('2026-11-01', B, 'oi', 350), ('2026-11-12', B, 'oi', 30)]  # retention 1,500 earned → revenue 30,000
DAILY = 50000 * 0.12 / 365   # loan B: 50,000 drawn 21-Oct, repaid 14-Nov (principal 0 that day), closed 14-Nov


def acc(day):
    """Accrued interest as of `day`: completed monthly periods rounded + the running period rounded."""
    d = date.fromisoformat(day)
    if d < date(2026, 10, 21):
        return 0.0
    oct_days = (min(d, date(2026, 10, 31)) - date(2026, 10, 21)).days + 1
    if d <= date(2026, 10, 31):
        return r2(oct_days * DAILY)
    nov_days = (min(d, date(2026, 11, 13)) - date(2026, 11, 1)).days + 1
    return r2(r2(11 * DAILY) + r2(nov_days * DAILY))


def interest_rows(start, end, daily=False):
    """(date, amount) rows exactly as the expense population dates them (month-end chunks, or per day)."""
    first, last = date.fromisoformat(max(start, '2026-10-21')), date.fromisoformat(min(end, '2026-11-14'))
    out, cursor = [], first
    while cursor <= last:
        month_end = (cursor.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        stop = cursor if daily else min(last, month_end)
        amount = r2(acc(stop.isoformat()) - acc((cursor - timedelta(days=1)).isoformat()))
        if amount:
            out.append((stop.isoformat(), amount))
        cursor = stop + timedelta(days=1)
    return out


def cost_facts(start, end, sites, daily=False):
    rows = [{'date': d, 'site': s, 'family': f, 'amount': a, 'key': k, 'category': c, 'party': p, 'checked': ch}
            for d, s, f, a, k, c, p, ch in COST if start <= d <= end and (sites is None or s in sites)]
    if sites is None or B in sites:
        rows += [{'date': d, 'site': B, 'family': 'interest', 'amount': a, 'key': 'loan', 'category': 'Accrued loan interest', 'party': 'party_lender',
                  'checked': 'unchecked'} for d, a in interest_rows(start, end, daily)]
    return rows


def income_facts(start, end, sites):
    return [(d, s, k, a) for d, s, k, a in INCOME if start <= d <= end and (sites is None or s in sites)]


# cash (company scope): (date, account, purpose, direction, amount, cost family or None, group, internal)
BANK, FACT, SITEW = 'B13 TEST Bank', 'Factory Cash Wallet', 'F175 SiteA Wallet'
CASH = [('2026-10-21', BANK, 'Loan drawdowns', 'in', 50000, None, 'financing'),
        ('2026-10-22', BANK, 'FD funded', 'out', 10000, None, 'investing'),
        ('2026-10-23', BANK, 'Expenses (daily kharch)', 'out', 2500.50, 'daily_kharch', 'operating'),
        ('2026-10-24', FACT, 'Wallet transfers', 'out', 150, None, 'internal'),
        ('2026-10-24', SITEW, 'Wallet transfers', 'in', 150, None, 'internal'),
        ('2026-10-25', BANK, 'Supplier & contractor payments', 'out', 11800, 'supplier_bills', 'operating'),
        ('2026-10-26', SITEW, 'Site & staff cash spend', 'out', 100.75, 'wallet', 'operating'),
        ('2026-10-27', BANK, 'BG charges', 'out', 295, 'bg_charges', 'operating'),
        ('2026-10-27', SITEW, 'Site & staff cash spend', 'out', 30, 'wallet', 'operating'),
        ('2026-10-28', SITEW, 'Site & staff cash spend', 'out', -30, 'wallet', 'operating'),
        ('2026-10-30', BANK, 'Government receipts', 'in', 27800, None, 'operating'),
        ('2026-10-31', FACT, 'Expenses (daily kharch)', 'out', 120.25, 'daily_kharch', 'operating'),
        ('2026-11-01', BANK, 'Expenses (daily kharch)', 'out', 0.75, 'daily_kharch', 'operating'),
        ('2026-11-02', BANK, 'P2 collections', 'in', 19600, None, 'operating'),
        ('2026-11-03', SITEW, 'Wallet transfers', 'out', 49.25, None, 'internal'),
        ('2026-11-03', FACT, 'Wallet transfers', 'in', 49.25, None, 'internal'),
        ('2026-11-05', BANK, 'Salary paid', 'out', 5000, 'salary', 'operating'),
        ('2026-11-05', BANK, 'Loan interest paid', 'out', 300, 'interest', 'financing'),
        ('2026-11-06', BANK, 'Supplier & contractor payments', 'out', 3000, 'supplier_bills', 'operating'),
        ('2026-11-07', BANK, 'Supplier & contractor payments', 'out', -3000, 'supplier_bills', 'operating'),
        ('2026-11-08', BANK, 'Supplier & contractor payments', 'out', 3000, 'supplier_bills', 'operating'),
        ('2026-11-12', BANK, 'FD principal returned', 'in', 9950, None, 'investing'),
        ('2026-11-12', BANK, 'FD interest received', 'in', 30, None, 'investing'),
        ('2026-11-14', BANK, 'Salary paid', 'out', 4000, 'salary', 'operating'),
        ('2026-11-14', BANK, 'Loan principal repaid', 'out', 50000, None, 'financing'),
        ('2026-11-14', BANK, 'Loan interest paid', 'out', 94.52, 'interest', 'financing'),
        ('2026-11-15', BANK, 'Salary paid', 'out', 1, 'salary', 'operating'),
        ('2026-11-15', BANK, 'Salary paid', 'out', 899, 'salary', 'operating')]
BANK_OPENING = ('2026-10-20', 100000)
GROUP = {'operating': 'Operating', 'investing': 'Investing (FD)', 'financing': 'Financing (loans)', 'other': 'Other / adjustments'}


def cash_facts(start, end):
    return [dict(zip(('date', 'account', 'purpose', 'direction', 'amount', 'family', 'group'), c)) for c in CASH if start <= c[0] <= end]


def balance_delta(day):
    """Change of bank + cash custody as of `day` (inclusive) caused by the journey."""
    bank = (BANK_OPENING[1] if BANK_OPENING[0] <= day else 0) + sum((c[4] if c[3] == 'in' else -c[4]) for c in CASH if c[1] == BANK and c[0] <= day)
    cash = sum((c[4] if c[3] == 'in' else -c[4]) for c in CASH if c[1] != BANK and c[0] <= day)
    return r2(bank), r2(cash)


# ── helpers ──────────────────────────────────────────────────────────────────
def sec(snap, code, w, sc, name='summary'):
    return (snap[f'{code}|{w}|{sc}'].get('sections') or {}).get(name)


def delta(after, code, w, sc, key, name='summary'):
    x, y = sec(BEFORE, code, w, sc, name) or {}, sec(after, code, w, sc, name) or {}
    return r2((y.get(key) or 0) - (x.get(key) or 0))


def by(rows, key, value='amount'):
    out = defaultdict(float)
    for r in rows or []:
        out[r.get(key)] += r.get(value) or 0
    return out


def row_delta(after, code, w, sc, name, key, value='amount'):
    x, y = by(sec(BEFORE, code, w, sc, name), key, value), by(sec(after, code, w, sc, name), key, value)
    return {k: r2(y.get(k, 0) - x.get(k, 0)) for k in set(x) | set(y) if r2(y.get(k, 0) - x.get(k, 0))}


def nonzero(d):
    return {k: r2(v) for k, v in d.items() if r2(v)}


def ops(rows):
    rg = sum(a for _, _, k, a in rows['income'] if k == 'rg')
    oi = sum(a for _, _, k, a in rows['income'] if k == 'oi')
    cn = sum(r['amount'] for r in rows['cost'] if r['family'] != 'interest')
    ci = sum(r['amount'] for r in rows['cost'] if r['family'] == 'interest')
    return {'recognised_revenue': r2(rg), 'other_income': r2(oi), 'total_income': r2(rg + oi), 'non_interest_cost': r2(cn), 'interest_cost': r2(ci),
            'total_cost': r2(cn + ci), 'gross_profit': r2(rg - cn), 'net_profit': r2(rg + oi - cn - ci)}


SITE_NAMES = {A: 'Full175 Site A', B: 'Full175 Site B', OFFICE: 'OFFICE'}
EXPENSE_CODES = ('E01', 'E02', 'E03', 'E04', 'E05', 'E06', 'E07', 'E08', 'E09', 'D05', 'L05', 'F05')


# ── delta ties per window × scope ────────────────────────────────────────────
def tie_costs(after, w, sc):
    start, end = WINDOWS[w]
    sites = SITE_SETS[sc]
    facts = cost_facts(start, end, sites)
    fam = nonzero(by(facts, 'family'))
    total = r2(sum(r['amount'] for r in facts))
    tag = f'{w}/{sc}'
    for code in EXPENSE_CODES:
        check(f'{code} {tag} total cost Δ', delta(after, code, w, sc, 'total_expense'), total)
        for f in FAMILIES:
            check(f'{code} {tag} {f} Δ', delta(after, code, w, sc, f), fam.get(f, 0))
        check(f'{code} {tag} by_family Δ', row_delta(after, code, w, sc, 'by_family', 'family'), fam)
        check(f'{code} {tag} minus rows Δ', delta(after, code, w, sc, 'correction_amount'), r2(sum(r['amount'] for r in facts if r['amount'] < 0)))
        check(f'{code} {tag} by_site Δ', row_delta(after, code, w, sc, 'by_site', 'site_id', 'total'), nonzero(by(facts, 'site')))
        check(f'{code} {tag} checked Δ', delta(after, code, w, sc, 'checked_amount'), r2(sum(r['amount'] for r in facts if r['checked'] == 'checked')))
        check(f'{code} {tag} sources sum = total', (sec(after, code, w, sc, 'sources') or {}).get('sum'), sec(after, code, w, sc)['total_expense'])
        if code != 'E09':
            check(f'{code} {tag} entries Δ', delta(after, code, w, sc, 'entry_count'), len(facts))
    daily = cost_facts(start, end, sites, daily=True)
    check(f'E09 {tag} entries Δ (interest per day)', delta(after, 'E09', w, sc, 'entry_count'), len(daily))
    check(f'E09 {tag} by day Δ', row_delta(after, 'E09', w, sc, 'daily', 'date', 'total'), nonzero(by(daily, 'date')))
    months = defaultdict(float)
    for r in facts:
        months[r['date'][:7]] += r['amount']
    for code in ('E04', 'F05'):
        check(f'{code} {tag} by month Δ', row_delta(after, code, w, sc, 'monthly', 'month', 'total'), nonzero(months))
    cats = nonzero(by([r for r in facts if r['category'] and r['family'] in ('daily_kharch', 'wallet')], 'category'))
    got = row_delta(after, 'E03', w, sc, 'by_category', 'category')
    check(f'E03 {tag} kharch / wallet categories Δ', {k: v for k, v in got.items() if k in cats or k in ('Machinery Hire', 'Tea & Snacks', 'Stationery', 'Fuel', 'Food')}, cats)
    status = nonzero(by(facts, 'checked'))
    check(f'E08 {tag} by status Δ', row_delta(after, 'E08', w, sc, 'by_status', 'checked_status'), status)
    check(f'E08 {tag} rejected Δ', delta(after, 'E08', w, sc, 'rejected_amount'), status.get('rejected', 0))
    party_ids = {k: IDS[k] for k in ('party_supplier', 'party_gang', 'staff_party', 'party_lender')}
    want = nonzero(by([{**r, 'pid': party_ids.get(r['party'])} for r in facts if r['party']], 'pid'))
    got = row_delta(after, 'E07', w, sc, 'by_party', 'party_id', 'total')
    check(f'E07 {tag} B13 parties Δ', {k: v for k, v in got.items() if k in party_ids.values()}, want)
    check(f'E07 {tag} unlinked Δ', delta(after, 'E07', w, sc, 'unlinked_amount'), r2(total - sum(want.values())))
    # profit family
    o = ops({'cost': facts, 'income': income_facts(start, end, sites)})
    for code in ('Q18', 'F07'):
        for k, v in o.items():
            check(f'{code} {tag} {k} Δ', delta(after, code, w, sc, k), v)
    for k in ('recognised_revenue', 'non_interest_cost', 'gross_profit'):
        check(f'Q17 {tag} {k} Δ', delta(after, 'Q17', w, sc, k), o[k])
    for k in ('recognised_revenue', 'other_income', 'total_cost', 'gross_profit', 'net_profit'):
        check(f'F01 {tag} {k} Δ', delta(after, 'F01', w, sc, k), o[k])
    check(f'Q21 {tag} source net profit Δ', delta(after, 'Q21', w, sc, 'source_net_profit'), o['net_profit'])
    check(f'Q21 {tag} source total cost Δ', delta(after, 'Q21', w, sc, 'source_total_cost'), o['total_cost'])
    check(f'Q16 {tag} income / cost Δ', (delta(after, 'Q16', w, sc, 'recognised_revenue'), delta(after, 'Q16', w, sc, 'source_cost')), (o['total_income'], o['total_cost']))
    site_rows = defaultdict(lambda: {'cost': [], 'income': []})
    for r in facts:
        site_rows[r['site']]['cost'].append(r)
    for i in income_facts(start, end, sites):
        site_rows[i[1]]['income'].append(i)
    for code in ('Q18', 'F07', 'F01'):
        got = row_delta(after, code, w, sc, 'by_site', 'site', 'net_profit')
        check(f'{code} {tag} by site net Δ', got, nonzero({SITE_NAMES[s]: ops(v)['net_profit'] for s, v in site_rows.items()}))
    got = row_delta(after, 'Q17', w, sc, 'by_site', 'site', 'gross_profit')
    check(f'Q17 {tag} by site gross Δ', got, nonzero({SITE_NAMES[s]: ops(v)['gross_profit'] for s, v in site_rows.items()}))
    months = defaultdict(lambda: {'cost': [], 'income': []})
    for r in facts:
        months[r['date'][:7]]['cost'].append(r)
    for i in income_facts(start, end, sites):
        months[i[0][:7]]['income'].append(i)
    check(f'F07 {tag} by month net Δ', row_delta(after, 'F07', w, sc, 'monthly', 'month', 'net_profit'), nonzero({m: ops(v)['net_profit'] for m, v in months.items()}))


def tie_cash(after, w):
    start, end = WINDOWS[w]
    c = cash_facts(start, end)
    ext = [x for x in c if x['group'] != 'internal']
    m_in = r2(sum(x['amount'] for x in ext if x['direction'] == 'in'))
    m_out = r2(sum(x['amount'] for x in ext if x['direction'] == 'out'))
    t = r2(sum(x['amount'] for x in c if x['group'] == 'internal' and x['direction'] == 'in'))
    prev = (date.fromisoformat(start) - timedelta(days=1)).isoformat()
    ob, oc = balance_delta(prev)
    cb, cc = balance_delta(end)
    introduced = BANK_OPENING[1] if start <= BANK_OPENING[0] <= end else 0
    tag = f'{w}/all'
    want = {'opening': r2(ob + oc), 'opening_introduced': introduced, 'money_in': m_in, 'money_out': m_out, 'transfers_in': t, 'transfers_out': t,
            'closing': r2(cb + cc), 'net_external': r2(m_in - m_out)}
    for k, v in want.items():
        check(f'Q20 {tag} {k} Δ', delta(after, 'Q20', w, 'all', k), v)
    check(f'Q20 {tag} opening + in − out = closing (journey)', r2(want['opening'] + introduced + m_in - m_out), want['closing'])
    check(f'Q20 {tag} money_out by purpose Δ', row_delta(after, 'Q20', w, 'all', 'money_out', 'purpose'), nonzero(by([x for x in ext if x['direction'] == 'out'], 'purpose')))
    check(f'Q20 {tag} money_in by purpose Δ', row_delta(after, 'Q20', w, 'all', 'money_in', 'purpose'), nonzero(by([x for x in ext if x['direction'] == 'in'], 'purpose')))
    check(f'Q20 {tag} B13 bank closing', next((a['closing'] for a in sec(after, 'Q20', w, 'all', 'by_account') if a['account'] == BANK), 0) if end >= BANK_OPENING[0] else 0, cb)
    check(f'Q20 {tag} every account ties (check = 0)', [a['account'] for a in sec(after, 'Q20', w, 'all', 'by_account') if a.get('difference')], [])
    out_rows = [x for x in ext if x['direction'] == 'out']
    check(f'Q19 {tag} total out Δ', delta(after, 'Q19', w, 'all', 'total_out'), m_out)
    check(f'Q19 {tag} bank / cash out Δ', (delta(after, 'Q19', w, 'all', 'bank_out'), delta(after, 'Q19', w, 'all', 'cash_out')),
          (r2(sum(x['amount'] for x in out_rows if x['account'] == BANK)), r2(sum(x['amount'] for x in out_rows if x['account'] != BANK))))
    check(f'Q19 {tag} by purpose Δ', row_delta(after, 'Q19', w, 'all', 'by_purpose', 'purpose'), nonzero(by(out_rows, 'purpose')))
    check(f'Q19 {tag} wallet transfers Δ', delta(after, 'Q19', w, 'all', 'internal_transfers'), t)
    nets = defaultdict(float)
    for x in ext:
        nets[x['group']] += x['amount'] if x['direction'] == 'in' else -x['amount']
    for g in GROUP:
        check(f'F06 {tag} net {g} Δ', delta(after, 'F06', w, 'all', f'net_{g}'), r2(nets.get(g, 0)))
    for k, v in (('opening_liquid', want['opening']), ('opening_introduced', introduced), ('closing_liquid', want['closing']), ('money_in', m_in), ('money_out', m_out)):
        check(f'F06 {tag} {k} Δ', delta(after, 'F06', w, 'all', k), v)
    stmt = defaultdict(float)
    for x in ext:
        stmt[x['purpose']] += x['amount'] if x['direction'] == 'in' else -x['amount']
    check(f'F06 {tag} statement net by purpose Δ', row_delta(after, 'F06', w, 'all', 'statement', 'purpose', 'net'), nonzero(stmt))
    for k, v in (('money_in', m_in), ('money_out', m_out), ('closing_liquid', want['closing'])):
        check(f'F01 {tag} {k} Δ', delta(after, 'F01', w, 'all', k), v)
    # E05: cost (accrual) vs money out, family by family; non-cost money out separately
    cash_fam = nonzero(by([x for x in out_rows if x['family']], 'family'))
    got = {r['family']: r for r in sec(after, 'E05', w, 'all', 'family_bridge')}
    was = {r['family']: r for r in sec(BEFORE, 'E05', w, 'all', 'family_bridge')}
    check(f'E05 {tag} cash by family Δ', nonzero({f: got.get(f, {}).get('cash', 0) - was.get(f, {}).get('cash', 0) for f in FAMILIES}), cash_fam)
    check(f'E05 {tag} money out not cost Δ', row_delta(after, 'E05', w, 'all', 'cash_not_cost', 'purpose'), nonzero(by([x for x in out_rows if not x['family']], 'purpose')))
    check(f'E05 {tag} total money out Δ', delta(after, 'E05', w, 'all', 'total_money_out'), m_out)
    check(f'E05 {tag} non-cash cost Δ (P2 + govt + FD loss)', delta(after, 'E05', w, 'all', 'noncash_cost'),
          r2(sum(r['amount'] for r in cost_facts(start, end, None) if r['family'] in ('commission', 'government', 'fd_loss'))))
    # Q16 money blocks at the end date
    check(f'Q16 {tag} bank / cash / liquid Δ', tuple(delta(after, 'Q16', w, 'all', k) for k in ('bank_balance', 'cash_balance', 'liquid_money')), (cb, cc, r2(cb + cc)))
    check(f'Q16 {tag} period money in / out Δ', (delta(after, 'Q16', w, 'all', 'period_money_in'), delta(after, 'Q16', w, 'all', 'period_money_out')), (m_in, m_out))
    fd_open = '2026-10-22' <= end < '2026-11-12'
    bg_open = '2026-10-27' <= end < '2026-11-14'
    check(f'Q16 {tag} FD principal / free / BG exposure Δ', tuple(delta(after, 'Q16', w, 'all', k) for k in ('fd_funded_principal', 'fd_free_principal', 'fd_under_lien', 'bg_active_exposure')),
          (10000 if fd_open else 0, 10000 if fd_open else 0, 0, 20000 if bg_open else 0))
    pay = 0
    if '2026-10-31' <= end < '2026-11-05':
        pay += 9900
    elif '2026-11-05' <= end < '2026-11-14':
        pay += 4900
    elif '2026-11-14' <= end < '2026-11-15':
        pay += 900
    if '2026-10-21' <= end < '2026-11-14':
        pay += 50000 + max(0, r2(acc(end) - (300 if end >= '2026-11-05' else 0)))
    rec = (2100 if end >= '2026-10-30' else 0) + (19600 if '2026-10-29' <= end < '2026-11-02' else 0)
    if '2026-11-05' <= end < '2026-11-14':
        rec += max(0, r2(300 - acc(end)))  # interest paid ahead of accrual is prepaid
    check(f'Q16 {tag} payables Δ (salary, loan principal, interest due)', delta(after, 'Q16', w, 'all', 'total_payables'), r2(pay))
    check(f'Q16 {tag} receivables Δ (govt TDS + earned retention, P2)', delta(after, 'Q16', w, 'all', 'total_receivables'), r2(rec))


INSIGHTS = {'revenue': [('2026-10-30', 28500)], 'other_income': [('2026-11-01', 350)], 'salary': [('2026-11-05', 5000), ('2026-11-14', 4000), ('2026-11-15', 900)],
            'government': [('2026-10-30', 700)]}
BRIDGE_LINE = {'Govt revenue': 'revenue', 'Other income': 'other_income', 'Salary': 'salary', 'Govt deductions': 'government', 'Loan interest': None, 'FD principal loss': None}
COST_LINE = {'Supplier / contractor bills': 'supplier_bills', 'Daily kharch': 'daily_kharch', 'Wallet / site cash spend': 'wallet', 'P2 commission': 'commission',
             'BG charges': 'bg_charges', 'Independent payments': 'payments'}


def tie_q21(after, w, sc):
    start, end = WINDOWS[w]
    tag = f'{w}/{sc}'
    s = sec(after, 'Q21', w, sc)
    bridge = sec(after, 'Q21', w, sc, 'bridge')
    check(f'Q21 {tag} bridge lines add up to the difference', r2(sum(r['effect'] for r in bridge)), s['difference'])
    check(f'Q21 {tag} difference = source − Insights', s['difference'], r2(s['source_net_profit'] - s['insights_net_profit']))
    check(f'Q21 {tag} source = Q18 net / cost', (s['source_net_profit'], s['source_total_cost']), (sec(after, 'Q18', w, sc)['net_profit'], sec(after, 'Q18', w, sc)['total_cost']))
    check(f'Q21 {tag} no rounding plug beyond paise', all(abs(r['effect']) < 1 for r in bridge if r['kind'] == 'rounding'), True)
    check(f'Q21 {tag} differing lines marked', ([r['line'] for r in bridge if r['entry'] == 'differs'], s['differing_lines']),
          ([r['line'] for r in bridge if r['effect']], sum(1 for r in bridge if r['effect'])))
    if sc != 'all':
        return
    was = {r['line']: r for r in sec(BEFORE, 'Q21', w, sc, 'bridge')}
    facts = cost_facts(start, end, None)
    for r in bridge:
        if r['kind'] == 'rounding':
            continue
        di = r2(r['insights'] - was.get(r['line'], {}).get('insights', 0))
        if r['line'] in COST_LINE:
            want = r2(sum(x['amount'] for x in facts if x['family'] == COST_LINE[r['line']]))
        else:
            key = BRIDGE_LINE.get(r['line'])
            want = r2(sum(a for d, a in INSIGHTS.get(key, []) if start <= d <= end)) if key else 0
        check(f'Q21 {tag} Insights side Δ {r["line"]} (Insights formulas unchanged)', di, want)


def cross(after, w, sc):
    tag = f'{w}/{sc}'
    total = sec(after, 'E01', w, sc)['total_expense']
    for code in ('E02', 'E03', 'E04', 'E05', 'E06', 'E07', 'E08', 'E09', 'D05', 'L05', 'F05'):
        check(f'X {tag} {code} total = E01', sec(after, code, w, sc)['total_expense'], total)
    for code in ('Q18', 'F07', 'F01'):
        check(f'X {tag} {code} total cost = E01', sec(after, code, w, sc)['total_cost'], total)
    check(f'X {tag} Q16 source cost = E01', sec(after, 'Q16', w, sc)['source_cost'], total)
    check(f'X {tag} Q17 non-interest = E01 − interest', sec(after, 'Q17', w, sc)['non_interest_cost'], r2(total - sec(after, 'E01', w, sc)['interest']))
    check(f'X {tag} E01 families add up', r2(sum(sec(after, 'E01', w, sc)[f] for f in FAMILIES)), total)
    for code in ('Q17', 'F07', 'F01'):
        check(f'X {tag} {code} net/gross = Q18', sec(after, code, w, sc)['gross_profit'], sec(after, 'Q18', w, sc)['gross_profit'])
    q18 = sec(after, 'Q18', w, sc)
    check(f'X {tag} Q18 net = income − cost', q18['net_profit'], r2(q18['total_income'] - q18['total_cost']))
    check(f'X {tag} Q18 bridge ends at net', sec(after, 'Q18', w, sc, 'bridge')[-1]['amount'], q18['net_profit'])
    check(f'X {tag} Q18 bridge lines add up', r2(sum(r['amount'] for r in sec(after, 'Q18', w, sc, 'bridge')[:-1])), q18['net_profit'])
    e06 = sec(after, 'E06', w, sc)
    check(f'X {tag} E06 top + rest = total', r2(e06['top_amount'] + e06['remaining_amount']), total)
    e08 = sec(after, 'E08', w, sc)
    check(f'X {tag} E08 checked + unchecked = total', r2(e08['checked_amount'] + e08['unchecked_amount']), total)
    q20 = sec(after, 'Q20', w, sc)
    for code, keys in (('Q19', ('total_out',)), ('F06', ('money_out',)), ('E05', ('total_money_out',)), ('Q16', ('period_money_out',))):
        check(f'X {tag} {code} money out = Q20', sec(after, code, w, sc)[keys[0]], q20['money_out'])
    check(f'X {tag} F06 closing = Q20 closing', sec(after, 'F06', w, sc)['closing_liquid'], q20['closing'])
    check(f'X {tag} Q16 liquid = Q20 closing', sec(after, 'Q16', w, sc)['liquid_money'], q20['closing'])
    check(f'X {tag} Q20 opening + added + in − out ± transfers = closing', r2(q20['opening'] + q20['opening_introduced'] + q20['money_in'] - q20['money_out']
          + q20['transfers_in'] - q20['transfers_out']), q20['closing'])
    f06 = sec(after, 'F06', w, sc)
    check(f'X {tag} F06 groups add up', r2(f06['opening_liquid'] + f06['opening_introduced'] + f06['net_operating'] + f06['net_investing'] + f06['net_financing']
          + f06['net_other'] + f06['net_transfers']), f06['closing_liquid'])


# ── live row / filter / access / export checks ───────────────────────────────
class Api:
    def __init__(self, s):
        self.s = s

    def get(self, path, params=None):
        r = self.s.get(LOCAL + path, params=params, timeout=180)
        return r.status_code, (r.json() if r.headers.get('content-type', '').startswith('application/json') else {})

    def ok(self, label, path, params=None):
        code, body = self.get(path, params)
        check(f'{label} HTTP', code, 200)
        return body if code == 200 else {'sections': {}}


def journey_rows(api):
    w = {'date_from': '2026-10-20', 'date_to': '2026-11-18'}
    rows = api.ok('J E01', '/api/expense-reports/summary', w)['sections']['sources']
    keyed = {'bt1': IDS['bt1'], 'bt2': IDS['bt2'], 'ex1': IDS['ex1'], 'ex2c': IDS['ex2c'], 'ex3': IDS['ex3'], 'slip': IDS['slip'], 'w1': IDS['w1'], 'w2': IDS['w2'],
             'w2r': IDS['w2r'], 'p2': IDS['p2'], 'bg': IDS['bg'], 'r1': IDS['r1'], 'fd': IDS['fd'], 'loan': IDS['loan']}
    mine = [r for r in rows if r['source_id'] in keyed.values()]
    got = sorted((r['date'], r['site_id'], r['family'], r['amount'], r['checked_status']) for r in mine)
    want = sorted((r['date'], r['site'], r['family'], r['amount'], r['checked']) for r in cost_facts('2026-10-20', '2026-11-18', None))
    check('J B13 cost rows (date, site, family, amount, checking) = journey', got, want)
    cats = {r['source_id']: r['category'] for r in mine if r['family'] in ('daily_kharch', 'wallet')}
    check('J kharch / wallet categories', {k: cats.get(IDS[k]) for k in ('ex1', 'ex2c', 'ex3', 'w1', 'w2')},
          {'ex1': 'Machinery Hire', 'ex2c': 'Tea & Snacks', 'ex3': 'Stationery', 'w1': 'Fuel', 'w2': 'Food'})
    check('J EX2 shows the corrected amount only (130 → 120.25)', [r['amount'] for r in mine if r['source_id'] == IDS['ex2c']], [120.25])
    check('J wallet reversal is a minus row', [r['amount'] for r in mine if r['source_id'] == IDS['w2r']], [-30.0])
    check('J salary = earned slip split 60/40 on 31-Oct', sorted(r['amount'] for r in mine if r['source_id'] == IDS['slip']), [3960.0, 5940.0])
    check('J interest Oct 180.82 + Nov 213.70', sorted((r['date'], r['amount']) for r in mine if r['source_id'] == IDS['loan']), [('2026-10-31', 180.82), ('2026-11-14', 213.7)])
    check('J payments of BT1/BT2 are not cost (bills are)', [r for r in mine if r['family'] == 'payments'], [])
    l05 = api.ok('J L05', '/api/reports/expense-register', {'from_date': '2026-10-20', 'to_date': '2026-11-18'})
    check('J L05 has every kind of kharch (families)', sorted({r['family'] for r in l05['sections']['sources'] if r['source_id'] in keyed.values()}),
          sorted({'supplier_bills', 'daily_kharch', 'salary', 'wallet', 'commission', 'bg_charges', 'government', 'fd_loss', 'interest'}))
    check('J L05 rows = E01 rows', sorted((r['source_id'], r['amount']) for r in l05['sections']['sources']), sorted((r['source_id'], r['amount']) for r in rows))
    lines = api.ok('J Q19', '/api/simple-reports/company/where-money-went', w)['sections']['lines']
    rev = [l for l in lines if l['account'] == BANK and l['amount'] < 0]
    check('J Q19 cheque-return reversal is a minus row (−3,000)', [(l['date'], l['amount'], l['purpose']) for l in rev], [('2026-11-07', -3000.0, 'Supplier & contractor payments')])
    q21 = api.ok('J Q21', '/api/simple-reports/company/detailed-analysis', {**w, 'view': 'report'})
    legacy = api.ok('J Insights', '/api/simple-reports/company/detailed-analysis', w)
    check('J Q21 cards = Insights cards (unchanged)', [(c['label'], c['value']) for c in q21['sections']['cards']], [(k.get('label'), k.get('value')) for k in legacy['kpis']])
    check('J Q21 Insights net profit = Insights card source', q21['sections']['summary']['insights_net_profit'], legacy['profit_components']['net_profit'])


def filters(api):
    w = {'date_from': '2026-10-20', 'date_to': '2026-11-18'}
    full = api.ok('F D05', '/api/detailed-reports/total-expense', w)['sections']['summary']
    for f in FAMILIES:
        s = api.ok(f'F D05 {f}', '/api/detailed-reports/total-expense', {**w, 'expense_types': f})['sections']['summary']
        check(f'F D05 only {f} = its family total', (s['total_expense'], s[f]), (full[f], full[f]))
    for old, new in (('roznamcha', 'wallet'), ('p2_commission', 'commission'), ('loan_interest', 'interest'), ('bg', 'bg_charges'), ('bills', 'supplier_bills')):
        s = api.ok(f'F D05 old filter {old}', '/api/detailed-reports/total-expense', {**w, 'expense_types': old})['sections']['summary']
        check(f'F D05 old filter {old} → {new}', s['total_expense'], full[new])
    two = api.ok('F D05 salary+interest', '/api/detailed-reports/total-expense', {**w, 'expense_types': 'salary,interest'})['sections']['summary']
    check('F D05 salary + interest', two['total_expense'], r2(full['salary'] + full['interest']))
    s = api.ok('F E01 checked', '/api/expense-reports/summary', {**w, 'checked_status': 'checked'})['sections']['summary']
    check('F E01 checked filter = checked amount', s['total_expense'], full['checked_amount'])
    s = api.ok('F E01 party', '/api/expense-reports/summary', {**w, 'party_id': IDS['party_lender']})['sections']['summary']
    check('F E01 lender party = B13 interest', (s['total_expense'], s['interest']), (394.52, 394.52))
    s = api.ok('F E01 keyword', '/api/expense-reports/summary', {**w, 'keyword': 'Machinery'})['sections']['summary']
    check('F E01 keyword Machinery', s['total_expense'], 2500.5)
    s = api.ok('F E01 amount range', '/api/expense-reports/summary', {**w, 'amount_min': 2500, 'amount_max': 2501})['sections']
    check('F E01 amount 2,500–2,501 only EX1', [(r['source_id'], r['amount']) for r in s['sources']], [(IDS['ex1'], 2500.5)])
    s = api.ok('F L05 category', '/api/reports/expense-register', {'from_date': '2026-10-20', 'to_date': '2026-11-18', 'category': 'Tea & Snacks'})['sections']
    check('F L05 category Tea & Snacks', [(r['source_id'], r['amount']) for r in s['sources']], [(IDS['ex2c'], 120.25)])
    s = api.ok('F E06 limit', '/api/expense-reports/top-expenses', {**w, 'limit': 3})['sections']
    check('F E06 limit 3 sorted by size', [abs(r['amount']) for r in s['top_expenses']], sorted([abs(r['amount']) for r in s['top_expenses']], reverse=True))
    check('F E06 limit 3 count', len(s['top_expenses']), 3)
    check('F E06 limit 0 rejected', api.get('/api/expense-reports/top-expenses', {**w, 'limit': 0})[0], 422)


def access(api_owner):
    va, ro = Api(login_session('FU1750', '9017532602')), Api(login_session('FU1750', '9017532604'))
    other, none = Api(login_session('JO2026', '9000000201')), Api(login_session('JO2026', '9000000209'))
    w = {'date_from': '2026-10-20', 'date_to': '2026-11-18'}
    own_a = {code: api_owner.ok(f'R owner {code} A', REPORTS[code][0], REPORTS[code][1](w['date_from'], w['date_to'], A)) for code in ('E01', 'Q18', 'Q17', 'D05', 'L05')}
    for label, api in (('viewer A', va), ('read-only', ro)):
        for code in ('E01', 'Q18', 'Q17', 'D05', 'L05'):
            body = api.ok(f'R {label} {code}', REPORTS[code][0], REPORTS[code][1](w['date_from'], w['date_to'], None))
            check(f'R {label} {code} = owner Site A view', body['sections'].get('summary'), own_a[code]['sections'].get('summary'))
        for code in ('E01', 'Q18', 'D05', 'F05'):
            check(f'R {label} {code} asks Site B → 403', api.get(REPORTS[code][0], REPORTS[code][1](w['date_from'], w['date_to'], B))[0], 403)
        e = api.ok(f'R {label} E01 sources', '/api/expense-reports/summary', w)['sections']['sources']
        check(f'R {label} sees only Site A rows', {r['site_id'] for r in e} <= {A}, True)
    for code in ('E01', 'Q18', 'Q19', 'Q21', 'F05', 'L05'):
        code_other, body = other.get(REPORTS[code][0], REPORTS[code][1](w['date_from'], w['date_to'], None))
        text = json.dumps(body)
        check(f'R cross-company {code} has no FU1750 B13 data', code_other in (200, 403, 404) and not any(IDS[k] in text for k in ('bt1', 'ex1', 'slip', 'loan', 'r1')), True)
        status, body = other.get(REPORTS[code][0], REPORTS[code][1](w['date_from'], w['date_to'], A))
        money_values = [v for k, v in ((body.get('sections') or {}).get('summary') or {}).items() if isinstance(v, (int, float)) and k != 'kpi_count']  # card count is layout, not data
        check(f'R cross-company {code} FU1750 Site A id → nothing (403/404 or all zero)', status in (403, 404) or (status == 200 and not any(money_values)), True)
        check(f'R no-access employee {code} → 403', none.get(REPORTS[code][0], REPORTS[code][1](w['date_from'], w['date_to'], None))[0], 403)


def exports(api):
    import openpyxl
    w = ('2026-10-20', '2026-11-18')
    lead = {'Q16': 'liquid_money', 'Q17': 'gross_profit', 'Q18': 'net_profit', 'Q19': 'total_out', 'Q20': 'closing', 'Q21': 'difference', 'F01': 'net_profit',
            'F05': 'total_expense', 'F06': 'closing_liquid', 'F07': 'net_profit', 'D05': 'total_expense', 'L05': 'total_expense'}
    for code in REPORTS:
        data = api.ok(f'E {code}', REPORTS[code][0], REPORTS[code][1](*w, None))
        key = lead.get(code, 'total_expense')
        for fmt in ('excel', 'pdf'):
            r = api.s.post(LOCAL + '/api/export/report', json={'data': data, 'report_name': data['report_name'], 'format': fmt, 'readable': True}, timeout=180)
            check(f'E {code} {fmt} HTTP', r.status_code, 200)
            check(f'E {code} {fmt} bytes', len(r.content) > 800, True)
            if fmt == 'excel' and r.status_code == 200:
                book = openpyxl.load_workbook(io.BytesIO(r.content))
                values = {c.value for ws in book.worksheets for row in ws.iter_rows() for c in row if isinstance(c.value, (int, float))}
                check(f'E {code} excel carries {key}', any(abs(v - data['sections']['summary'][key]) < 0.005 for v in values), True)


def probes_wrote_nothing():
    q = {'company_id': CID}
    counts = {'expenses': DB.expenses.count_documents({**q, 'remarks': {'$regex': '^B13'}}),
              'salary_payments': DB.salary_payments.count_documents({**q, 'slip_id': IDS['slip']}),
              'p2_receipts': DB.p2_receipts.count_documents({**q, 'p2_deal_id': IDS['p2']}),
              'payments (B13 bank)': sorted((p.get('source_module') or 'manual', p['payment_type']) for p in DB.payments.find({**q, 'bank_account_id': IDS['bank']})),
              'bg_charges': DB.bg_charges.count_documents({**q, 'bg_id': IDS['bg']})}
    check('J probes wrote nothing (B13 docs)', counts, {'expenses': 3, 'salary_payments': 4, 'p2_receipts': 1, 'payments (B13 bank)': sorted([('manual', 'supplier')] * 3 + [('payment_reversal', 'supplier')] + [('salary', 'staff_salary')] * 4
                         + [('loan', 'loan_repayment')] * 2), 'bg_charges': 1})  # salary / loan cash mirrors + PA1–PA3 + one reversal
    check('J probes rejected (journal)', sorted(k for k, v in J['operations'].items() if v['status'] == 'expected_rejection'),
          sorted(k for k in J['operations'] if k.startswith('x_') and k != 'x_pay_reverse_twice'))
    check('J Factory Cash 625.80 → 404.80 (−150 imprest −120.25 kharch +49.25 returned)', (J['factory_before'], J['factory_after']), (625.8, 404.8))


def plain(entry):
    """Q21 gained display-only keys after the pre-journey snapshot (bridge row `entry`, summary `differing_lines`); compare without them."""
    sections = entry.get('sections') or {}
    summary = sections.get('summary') or {}
    if 'gross_margin' in summary or 'net_margin' in summary:  # margins now always print 2 decimals (-10025.67% / -323.50%)
        sections = {**sections, 'summary': {**summary, **{k: f"{float(summary[k][:-1])}%" for k in ('gross_margin', 'net_margin')
                                                        if str(summary.get(k, '')).endswith('%')}}}
    if 'bridge' in sections and 'cards' in sections:
        sections = {**sections, 'summary': {k: v for k, v in sections['summary'].items() if k != 'differing_lines'},
                    'bridge': [{k: v for k, v in r.items() if k != 'entry'} for r in sections['bridge']]}
    return {**entry, 'sections': sections}


def main(mode):
    owner = login_session('FU1750', '9017532522')
    after = take(owner)
    name = 'after' if mode == 'after' else 'after_cleanup'
    (OUT / f'snap_{name}.json').write_text(json.dumps(after, indent=0, default=str))
    check('all report calls 200', sorted(k for k, v in after.items() if v['status'] != 200), [])
    if mode == 'clean':
        for k in BEFORE:
            check(f'C {k} = pre-journey', json.dumps(plain(after[k]), sort_keys=True), json.dumps(BEFORE[k], sort_keys=True))
        left = [c for c in DB.list_collection_names() if DB[c].count_documents({'id': {'$in': list(IDS.values())}})]
        check('C no doc keeps a B13 journey id', left, [])
    else:
        for w in WINDOWS:
            for sc in SCOPES:
                tie_costs(after, w, sc)
                tie_q21(after, w, sc)
                cross(after, w, sc)
            tie_cash(after, w)
            print(w, 'checks', CHECKS[0], 'fails', len(FAILS), flush=True)
        api = Api(owner)
        journey_rows(api)
        filters(api)
        probes_wrote_nothing()
        exports(api)
        access(api)
    out = {'mode': mode, 'checks': CHECKS[0], 'failures': len(FAILS), 'failure_list': FAILS[:300]}
    (OUT / f'money_tie_{mode}.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != 'failure_list'}))
    for f in FAILS[:80]:
        print('FAIL', f[:400])


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'after')
