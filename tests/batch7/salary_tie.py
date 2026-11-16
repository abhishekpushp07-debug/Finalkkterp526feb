"""Batch7 salary reports — GET-only tie (milan) for old FU1750 payroll + the new B7TEST 0→end journey.

Independent oracle: expected B7TEST figures are computed here from the journey INPUTS with the product's
payroll rules (HRA 10%, employee PF 12% / ESI 0.75%, employer PF 12% / ESI 3.25% of basic, largest-remainder
paise split with site-id tie break) — never copied from a response. Then, for 8 windows × 4 site scopes:
  after − before == B7TEST expected delta   (old entries untouched, new journey counted exactly once)
plus cross-report agreement (S01=S06, S01↔S02↔S05↔CTC, CTC01=CTC02=CTC03, S03=S07, S07↔D07, S07↔S04 arrears),
site additivity (A + B = All = A,B), staff filter, staff ledgers, bank book, Factory cash, readable Excel/PDF,
site-viewer / read-only / cross-company access. Writes nothing.
"""
import io
import json
import sys
from collections import defaultdict
from datetime import date
from decimal import Decimal, ROUND_FLOOR, ROUND_HALF_UP
from pathlib import Path

sys.path.insert(0, '/app/backend/tests')
sys.path.insert(0, '/app/tests/batch7')
from auth_session_helper import BASE_URL, login_session  # noqa: E402
from report_matrix import A, B, BANK, REPORTS, SCOPES, WINDOWS, capture  # noqa: E402

J = json.loads(Path('/app/test_reports/batch7/salary_journey.json').read_text())
IDS = J['ids']
BEFORE = json.loads(Path('/app/test_reports/batch7/matrix_before.json').read_text())
TODAY = date.today().isoformat()
NAME, DESIG = 'B7TEST Payroll Staff', 'B7TEST Supervisor'
CHECKS, FAILS = [0], []
D = Decimal


def check(label, got, want, tol=0.005):
    CHECKS[0] += 1
    if isinstance(want, (int, float, Decimal)) and not isinstance(want, bool):
        ok = got is not None and abs(float(got) - float(want)) <= tol
    else:
        ok = got == want
    if not ok:
        FAILS.append(f'{label}: expected {want!r} got {got!r}')


def r2(x):
    return D(str(x)).quantize(D('0.01'), rounding=ROUND_HALF_UP)


# ── independent payroll model from the journey inputs ───────────────────────
SPLIT = [(A, D(70)), (B, D(30))]


def split(amount):
    """Largest remainder in paise; ties go to the smaller site id (established product rule)."""
    amount = D(str(amount))
    if amount < 0:
        return {k: -v for k, v in split(-amount).items()}
    paise = int(amount * 100)
    raw = [(sid, D(paise) * pct / 100) for sid, pct in SPLIT]
    floors = {sid: int(v.to_integral_value(rounding=ROUND_FLOOR)) for sid, v in raw}
    order = sorted(raw, key=lambda t: (-(t[1] - floors[t[0]]), t[0]))
    for sid, _ in order[:paise - sum(floors.values())]:
        floors[sid] += 1
    return {sid: D(v) / 100 for sid, v in floors.items()}


BASIC = D('12000.40')


def slip(month, date_, bonus=D(0), penalty=D(0), recovery=D(0)):
    hra = r2(BASIC * D('0.10'))
    earnings = {'Basic': BASIC, 'HRA': hra, **({'Bonus': bonus} if bonus else {})}
    pf, esi = r2(BASIC * D('0.12')), r2(BASIC * D('0.0075'))
    deds = {'PF': pf, 'ESI': esi, **({'Penalty': penalty} if penalty else {})}
    gross = sum(earnings.values())
    ent = gross - sum(deds.values())
    epf, eesi = r2(BASIC * D('0.12')), r2(BASIC * D('0.0325'))
    return {'month': month, 'date': date_, 'earnings': earnings, 'deds': deds, 'gross': gross, 'ent': ent, 'rec': recovery,
            'net': ent - recovery, 'epf': epf, 'eesi': eesi, 'ctc': gross + epf + eesi}


SLIPS = {'sep': slip('2026-09', '2026-09-30', D('500.25'), D('100.10'), D(1000)), 'oct': slip('2026-10', '2026-10-31', recovery=D(500))}
PAYOUTS = [('sep', '2026-10-03', D('6000')), ('sep', '2026-10-05', D('50.25')), ('sep', '2026-10-07', D('5020.29')),
           ('sep', '2026-10-09', D('-5020.29')), ('sep', '2026-10-10', D('5020.29')), ('oct', '2026-11-05', D('10000')),
           ('oct', '2026-11-12', D('1170.39'))]
BANK_FLOWS = [('2026-09-10', D(-1500))] + [(d, -a) for k, d, a in PAYOUTS if d != '2026-10-05']
ADVANCE = [('2026-09-10', D(1500)), ('2026-09-30', D(-1000)), ('2026-10-31', D(-500))]


def part(scope, amount_map_or_value):
    """Selected sites' share; scope None = whole."""
    if scope is None:
        return amount_map_or_value if not isinstance(amount_map_or_value, dict) else sum(amount_map_or_value.values())
    sites = scope.split(',')
    return sum(v for k, v in amount_map_or_value.items() if k in sites)


def share(scope, value):
    return value if scope is None else part(scope, split(value))


def comp_share(scope, comps, target):
    """Component shares for a site part, any rounding paisa on the largest component (so parts add to target)."""
    if scope is None or set(scope.split(',')) >= {A, B}:
        return dict(comps)
    out = {k: part(scope, split(v)) for k, v in comps.items()}
    gap = target - sum(out.values())
    if gap:
        top = max(out, key=out.get)
        out[top] += gap
    return out


def window_of(wk):
    w = WINDOWS[wk]
    end = w.get('date_to') or (f"{w['month']}-{'30' if w['month'].endswith('09') else '31'}" if 'month' in w else TODAY)
    return w.get('date_from'), w.get('month'), end


def earned(wk):
    """Slips earned in the window (S01/S02/S05/S06/CTC)."""
    start, month, end = window_of(wk)
    if month:
        return [k for k, s in SLIPS.items() if s['month'] == month]
    return [k for k, s in SLIPS.items() if (not start or s['date'] >= start) and s['date'] <= end]


def cash_cut(wk):
    """S01/S02/S05/S06 cash cutoff: date_to or today (a month filter alone does not cut cash)."""
    return WINDOWS[wk].get('date_to') or TODAY


def paid(key, cut, scope):
    """Site share of a slip's cash = split of its running paid total (no stray paisa once fully paid)."""
    return share(scope, sum((a for k, d, a in PAYOUTS if k == key and d <= cut), D(0)))


def payout_share(index, scope):
    """One payout's site share = split(running total after it) − split(running total before it), per slip."""
    key = PAYOUTS[index][0]
    before = sum((a for k, _, a in PAYOUTS[:index] if k == key), D(0))
    return share(scope, before + PAYOUTS[index][2]) - share(scope, before)


def facts(key, cut, scope):
    s = SLIPS[key]
    whole = scope is None or set(scope.split(',')) >= {A, B}
    sc = None if whole else scope
    gross, ent = share(sc, s['gross']), share(sc, s['ent'])
    rec = ent - share(sc, s['net']) if s['date'] <= cut else D(0)
    net = ent - rec
    pay = paid(key, cut, sc)
    epf, eesi = share(sc, s['epf']), share(sc, s['eesi'])
    return {'gross': gross, 'employee_deductions': gross - ent, 'entitlement_before_recovery': ent, 'advance_recovered': rec,
            'net_payable': net, 'paid_through_cutoff': pay, 'residual_due': net - pay, 'employer_pf': epf, 'employer_esi': eesi,
            'ctc': gross + epf + eesi, 'status': 'paid' if net - pay <= 0 else 'partial' if pay > 0 else 'unpaid',
            'earnings': comp_share(sc, s['earnings'], gross), 'deds': comp_share(sc, s['deds'], gross - ent)}


MONEY = ['gross', 'employee_deductions', 'entitlement_before_recovery', 'advance_recovered', 'net_payable',
         'paid_through_cutoff', 'residual_due', 'employer_pf', 'employer_esi', 'ctc']


def tot(rows, keys):
    return {k: sum((r[k] for r in rows), D(0)) for k in keys}


def balances(cut, scope, start=None):
    """S03/S07 B7TEST staff row: cumulative salary due after dated recovery, cash, advance (site A) — through cut."""
    sc = None if scope is None or set(scope.split(',')) >= {A, B} else scope

    def at(c):
        due = sum((share(sc, SLIPS[k]['net']) for k in SLIPS if SLIPS[k]['date'] <= c), D(0))
        pay = sum((paid(k, c, sc) for k in SLIPS), D(0))
        return due, pay
    due, pay = at(cut)
    adv = sum((a for d, a in ADVANCE if d <= cut), D(0)) if sc is None or A in sc.split(',') else D(0)
    prev = (date.fromisoformat(start).toordinal() - 1) if start else None
    pdue, ppay = at(date.fromordinal(prev).isoformat()) if prev else (D(0), D(0))
    cost = sum((share(sc, SLIPS[k]['gross']) for k in SLIPS if (not start or SLIPS[k]['date'] >= start) and SLIPS[k]['date'] <= cut), D(0))
    return {'total_salary_due': due, 'total_salary_paid': pay, 'balance': due - pay, 'advance_outstanding': adv,
            'combined_balance': due - pay - adv, 'opening_salary_balance': pdue - ppay, 'period_salary_paid': pay - ppay,
            'period_earned_salary_cost': cost}


def num(x):
    return float(x) if x is not None else None


def summ(m, key):
    return (m[key]['body'].get('sections') or {}).get('summary') or {}


def section(m, key, name):
    return (m[key]['body'].get('sections') or {}).get(name) or []


# ── checks ───────────────────────────────────────────────────────────────────
def tie_deltas(after):
    for wk in WINDOWS:
        start, month, end = window_of(wk)
        for sk, scope in SCOPES.items():
            tag = f'{wk}/{sk}'
            keys = earned(wk)
            cut = cash_cut(wk)
            new = [facts(k, cut, scope) for k in keys]
            exp = tot(new, MONEY)
            # S01 / S06 / S02 / S05 / CTC deltas
            for code in ('S01', 'S06'):
                b, a = summ(BEFORE, f'{code}|{wk}|{sk}'), summ(after, f'{code}|{wk}|{sk}')
                for k in MONEY:
                    check(f'{code} {tag} Δ{k}', num(a.get(k)) - num(b.get(k)), exp[k])
                check(f'{code} {tag} Δslips', a.get('total_slips', 0) - b.get('total_slips', 0), len(keys))
            b, a = summ(BEFORE, f'S02|{wk}|{sk}'), summ(after, f'S02|{wk}|{sk}')
            for k_app, k_exp in (('gross_salary_cost', 'gross'), ('employer_pf', 'employer_pf'), ('employer_esi', 'employer_esi'),
                                 ('ctc', 'ctc'), ('entitlement', 'entitlement_before_recovery'), ('advance_recovered', 'advance_recovered'),
                                 ('paid_through_cutoff', 'paid_through_cutoff'), ('salary_due', 'residual_due')):
                check(f'S02 {tag} Δ{k_app}', num(a.get(k_app)) - num(b.get(k_app)), exp[k_exp])
            b, a = summ(BEFORE, f'S05|{wk}|{sk}'), summ(after, f'S05|{wk}|{sk}')
            for k in ('gross', 'employee_deductions', 'entitlement_before_recovery', 'advance_recovered', 'net_payable', 'employer_pf', 'employer_esi', 'ctc'):
                check(f'S05 {tag} Δ{k}', num(a.get(k)) - num(b.get(k)), exp[k])
            comps = defaultdict(D)
            for f in new:
                for name, v in {**f['earnings'], **f['deds']}.items():
                    comps[name] += v
            rows_b = {r['component']: r['amount'] for n in ('earnings', 'employee_deductions') for r in section(BEFORE, f'S05|{wk}|{sk}', n)}
            rows_a = {r['component']: r['amount'] for n in ('earnings', 'employee_deductions') for r in section(after, f'S05|{wk}|{sk}', n)}
            for name in set(rows_a) | set(comps):
                check(f'S05 {tag} Δcomponent {name}', rows_a.get(name, 0) - rows_b.get(name, 0), comps.get(name, D(0)))
            for code in ('CTC01', 'CTC02', 'CTC03'):
                b, a = summ(BEFORE, f'{code}|{wk}|{sk}'), summ(after, f'{code}|{wk}|{sk}')
                check(f'{code} {tag} Δgross', num(a['total_gross']) - num(b['total_gross']), exp['gross'])
                check(f'{code} {tag} Δctc', num(a['total_ctc']) - num(b['total_ctc']), exp['ctc'])
                check(f'{code} {tag} Δpf', num(a['total_employer_pf']) - num(b['total_employer_pf']), exp['employer_pf'])
                check(f'{code} {tag} Δesi', num(a['total_employer_esi']) - num(b['total_employer_esi']), exp['employer_esi'])
            months = {r['month']: r for r in section(after, f'CTC02|{wk}|{sk}', 'breakdown')}
            months_b = {r['month']: r for r in section(BEFORE, f'CTC02|{wk}|{sk}', 'breakdown')}
            for k in keys:
                m = SLIPS[k]['month']
                check(f'CTC02 {tag} {m} Δctc', months.get(m, {}).get('ctc', 0) - months_b.get(m, {}).get('ctc', 0), facts(k, cut, scope)['ctc'])
            staff = [r for r in section(after, f'CTC03|{wk}|{sk}', 'breakdown') if r['staff'] == NAME]
            check(f'CTC03 {tag} staff row', len(staff), 1 if keys else 0)
            if staff:
                check(f'CTC03 {tag} staff ctc', staff[0]['ctc'], exp['ctc'])
                check(f'CTC03 {tag} staff gross', staff[0]['gross'], exp['gross'])
            # S01 rows exact
            rows = [r for r in section(after, f'S01|{wk}|{sk}', 'salary_slips') if r['staff_name'] == NAME]
            check(f'S01 {tag} B7 rows', sorted(r['month'] for r in rows), sorted(SLIPS[k]['month'] for k in keys))
            for r in rows:
                k = 'sep' if r['month'] == '2026-09' else 'oct'
                f = facts(k, cut, scope)
                for m in MONEY:
                    check(f'S01 {tag} {r["month"]} {m}', r[m], f[m])
                check(f'S01 {tag} {r["month"]} status', r['status'], f['status'])
                check(f'S01 {tag} {r["month"]} earnings', {n: round(v, 2) for n, v in r['earnings'].items()},
                      {n: round(float(v), 2) for n, v in f['earnings'].items()})
                check(f'S01 {tag} {r["month"]} designation', r['designation'], DESIG)
                check(f'S01 {tag} {r["month"]} part', r['slip_part'], 'Whole slip' if scope is None or sk == 'AB' else 'Site share')
            d = [r for r in section(after, f'S06|{wk}|{sk}', 'designations') if r['designation'] == DESIG]
            check(f'S06 {tag} designation row', len(d), 1 if keys else 0)
            if d:
                check(f'S06 {tag} headcount', d[0]['headcount'], 1)
                check(f'S06 {tag} slips', d[0]['slip_count'], len(keys))
                for m in MONEY:
                    check(f'S06 {tag} {m}', d[0][m], exp[m])
            # S03 / S07 staff row (S03 month → month-end cutoff; S07 ignores month)
            for code in ('S03', 'S07'):
                c_start = start
                c_end = end if code == 'S03' or not month else TODAY
                row = [r for r in section(after, f'{code}|{wk}|{sk}', 'staff') if r['staff_name'] == NAME]
                check(f'{code} {tag} staff row', len(row), 1)
                if row:
                    want = balances(c_end, scope, c_start)
                    for k, v in want.items():
                        check(f'{code} {tag} {k}', row[0][k], v)
                    check(f'{code} {tag} status', row[0]['status'], 'Settled' if want['balance'] == 0 else 'Dues' if want['balance'] > 0 else 'Overpaid')
                b, a = summ(BEFORE, f'{code}|{wk}|{sk}'), summ(after, f'{code}|{wk}|{sk}')
                want = balances(c_end, scope, c_start)
                for k_app, k_exp in (('total_salary_due', 'total_salary_due'), ('total_salary_paid', 'total_salary_paid'),
                                     ('total_balance', 'balance'), ('total_advance', 'advance_outstanding'), ('period_salary_cost', 'period_earned_salary_cost')):
                    check(f'{code} {tag} Δ{k_app}', num(a.get(k_app)) - num(b.get(k_app)), want[k_exp])
            # S04 as-of status (month-end or date_to cutoff)
            s04 = [r for r in section(after, f'S04|{wk}|{sk}', 'salary_slips') if r['staff_name'] == NAME]
            s04_keys = [k for k in SLIPS if SLIPS[k]['date'] <= end and (not month or SLIPS[k]['month'] == month)]
            check(f'S04 {tag} rows', sorted(r['month'] for r in s04), sorted(SLIPS[k]['month'] for k in s04_keys))
            for r in s04:
                k = 'sep' if r['month'] == '2026-09' else 'oct'
                f = facts(k, end, scope)
                check(f'S04 {tag} {r["month"]} net', r['net_salary'], f['net_payable'])
                check(f'S04 {tag} {r["month"]} paid', r['paid'], f['paid_through_cutoff'])
                check(f'S04 {tag} {r["month"]} status', r['status'], f['status'])
            # D07 payouts (whole payout rows of slips that include the site; site share separately)
            cards = [c for c in after[f'D07|{wk}|{sk}']['body']['cards'] if c.get('staff_name') == NAME]
            pays = [(i, k, d, a) for i, (k, d, a) in enumerate(PAYOUTS) if (not month or SLIPS[k]['month'] == month) and (not start or d >= start)
                    and d <= (WINDOWS[wk].get('date_to') or TODAY)]
            check(f'D07 {tag} B7 rows', len(cards), len(pays))
            check(f'D07 {tag} B7 total', round(sum(c['amount'] for c in cards), 2), sum((a for _, _, _, a in pays), D(0)))
            sb, sa = BEFORE[f'D07|{wk}|{sk}']['body']['summary'], after[f'D07|{wk}|{sk}']['body']['summary']
            check(f'D07 {tag} Δtotal', sa['total_amount'] - sb['total_amount'], sum((a for _, _, _, a in pays), D(0)))
            check(f'D07 {tag} Δcount', sa['count'] - sb['count'], len(pays))
            if scope:
                check(f'D07 {tag} Δsite share', sa['selected_site_share'] - sb['selected_site_share'],
                      sum((payout_share(i, None if sk == 'AB' else scope) for i, _, _, _ in pays), D(0)))
                shares = {c['pay_no']: c['selected_site_share'] for c in cards}
                for i, k, d, a in pays:
                    match = [c for c in cards if c['payment_date'] == d and abs(c['amount'] - float(a)) < 0.001]
                    check(f'D07 {tag} payout {d} {a} share', match[0]['selected_site_share'] if match else None,
                          payout_share(i, None if sk == 'AB' else scope))


def tie_cross(after):
    for wk in WINDOWS:
        start, month, end = window_of(wk)
        for sk in SCOPES:
            t = f'{wk}/{sk}'
            s01, s06, s02, s05 = (summ(after, f'{c}|{wk}|{sk}') for c in ('S01', 'S06', 'S02', 'S05'))
            for k in MONEY:
                check(f'X {t} S01=S06 {k}', s06.get(k), s01.get(k))
            check(f'X {t} S01=S02 gross', s02['gross_salary_cost'], s01['gross'])
            check(f'X {t} S01=S02 due', s02['salary_due'], s01['residual_due'])
            check(f'X {t} S01=S02 paid', s02['paid_through_cutoff'], s01['paid_through_cutoff'])
            check(f'X {t} S01=S05 net', s05['net_payable'], s01['net_payable'])
            check(f'X {t} S05 earnings=gross', s05['total_earnings'], s05['gross'])
            check(f'X {t} S05 components=deductions', s05['employee_deductions_by_component'], s05['employee_deductions'])
            check(f'X {t} S05 bridge', s05['gross'] - s05['employee_deductions'] - s05['advance_recovered'], s05['net_payable'])
            for c in ('CTC01', 'CTC02', 'CTC03'):
                cs = summ(after, f'{c}|{wk}|{sk}')
                check(f'X {t} {c} gross=S01', cs['total_gross'], s01['gross'])
                check(f'X {t} {c} ctc=S01', cs['total_ctc'], s01['ctc'])
                check(f'X {t} {c} rows add up', round(sum(r['ctc'] for r in section(after, f'{c}|{wk}|{sk}', 'breakdown')), 2), cs['total_ctc'])
            if not month:
                check(f'X {t} S03=S07 staff', section(after, f'S03|{wk}|{sk}', 'staff'), section(after, f'S07|{wk}|{sk}', 'staff'))
            if not start:
                s07, s04 = summ(after, f'S07|{wk}|{sk}'), summ(after, f'S04|{wk}|{sk}')
                if not month:
                    check(f'X {t} S07 balance = S01 residual + arrears', s07['total_balance'], round(s01['residual_due'] + s04['opening_arrears_due'], 2))
                    d07 = after[f'D07|{wk}|{sk}']['body']['summary']
                    check(f'X {t} S07 paid = D07', s07['total_salary_paid'], d07.get('selected_site_share', d07['total_amount']) if sk not in ('all', 'AB') else d07['total_amount'])
        # site additivity
        for code in list(REPORTS) + ['D07']:
            s_all, s_a, s_b, s_ab = (after[f'{code}|{wk}|{sk}']['body'] for sk in ('all', 'A', 'B', 'AB'))
            if code == 'D07':
                check(f'ADD {wk} D07 A+B share = all', round(s_a['summary']['selected_site_share'] + s_b['summary']['selected_site_share'], 2), s_all['summary']['total_amount'])
                check(f'ADD {wk} D07 AB share = all', s_ab['summary']['selected_site_share'], s_all['summary']['total_amount'])
                continue
            sa_, sb_, sall, sab = (x['sections']['summary'] for x in (s_a, s_b, s_all, s_ab))
            for k, v in sall.items():
                if isinstance(v, float) and not k.endswith('count') and k not in ('total_staff', 'staff_count', 'total_slips', 'total_sites'):
                    if code == 'S04' and k == 'opening_arrears_due':
                        pass
                    check(f'ADD {wk} {code} {k} A+B', round((sa_.get(k) or 0) + (sb_.get(k) or 0), 2), v)
                    check(f'ADD {wk} {code} {k} AB', sab.get(k), v)


def tie_staff_filter(s):
    for wk in ('all', 'to1009', 'oct_now'):
        w = WINDOWS[wk]
        for code, path in REPORTS.items():
            if code == 'S07':
                continue
            r = s.get(BASE_URL + path, params={**w, 'staff_id': IDS['staff_id']}, timeout=60).json()
            whole = s.get(BASE_URL + path, params=w, timeout=60).json()
            sm = r['sections']['summary']
            if code in ('S01', 'S06', 'S05', 'S02'):
                rows = [x for x in whole['sections'].get('salary_slips', []) if x.get('staff_name') == NAME] if code == 'S01' else None
                cut = cash_cut(wk)
                exp = tot([facts(k, cut, None) for k in earned(wk)], MONEY)
                key = 'gross_salary_cost' if code == 'S02' else 'gross'
                check(f'STAFF {wk} {code} gross only B7', sm.get(key), exp['gross'])
                if rows is not None:
                    check(f'STAFF {wk} S01 rows', len(r['sections']['salary_slips']), len(rows))
            elif code.startswith('CTC'):
                exp = tot([facts(k, cash_cut(wk), None) for k in earned(wk)], MONEY)
                check(f'STAFF {wk} {code} ctc only B7', sm['total_ctc'], exp['ctc'])
            elif code == 'S03':
                check(f'STAFF {wk} S03 one staff', [x['staff_name'] for x in r['sections']['staff']], [NAME])
            elif code == 'S04':
                check(f'STAFF {wk} S04 only B7', {x['staff_name'] for x in r['sections']['salary_slips']} <= {NAME}, True)
        r = s.get(BASE_URL + REPORTS['S07'], params={'staff_id': IDS['staff_id'], **({'date_to': w['date_to']} if 'date_to' in w else {})}, timeout=60).json()
        check(f'STAFF {wk} S07 one staff', [x['staff_name'] for x in r['sections']['staff']], [NAME])


def tie_ledgers(s):
    for cut in ('2026-09-09', '2026-09-10', '2026-09-30', '2026-10-05', '2026-10-07', '2026-10-09', '2026-10-10', '2026-10-31', '2026-11-05', TODAY):
        want = balances(cut, None)
        led = s.get(f"{BASE_URL}/api/ledgers/{IDS['party_id']}", params={'to_date': cut}, timeout=60).json()['summary']
        check(f'LEDGER {cut} salary payable', led['salary_payable'], want['balance'])
        check(f'LEDGER {cut} advance', led['advance_outstanding'], want['advance_outstanding'])
        check(f'LEDGER {cut} closing', led['closing_balance'], want['combined_balance'])
        sal = s.get(f"{BASE_URL}/api/salary-v2/ledger/{IDS['staff_id']}", params={'date_to': cut}, timeout=60).json()['summary']
        check(f'SALARY LEDGER {cut} closing', sal['closing_balance'], want['combined_balance'])
        s07 = s.get(BASE_URL + REPORTS['S07'], params={'staff_id': IDS['staff_id'], 'date_to': cut}, timeout=60).json()['sections']['staff'][0]
        check(f'S07=LEDGER {cut} combined', s07['combined_balance'], led['closing_balance'])
        check(f'S07=LEDGER {cut} payable', s07['balance'], led['salary_payable'])


def tie_bank(after):
    for cut in ('2026-09-30', '2026-10-09', '2026-10-31', '2026-11-30'):
        b, a = BEFORE[f'BANK|{cut}']['body'], after[f'BANK|{cut}']['body']
        check(f'BANK {cut} Δclosing', a['total_balance'] - b['total_balance'], sum((v for d, v in BANK_FLOWS if d <= cut), D(0)))
    check('FACTORY Δbalance', after['FACTORY']['body']['balance'] - BEFORE['FACTORY']['body']['balance'], -50.25)


def tie_exports(s):
    import openpyxl
    body = s.get(BASE_URL + REPORTS['S01'], params={'month': '2026-09', 'site_id': A}, timeout=60).json()
    for fmt in ('excel', 'pdf'):
        r = s.post(BASE_URL + '/api/export/report', json={'data': body, 'report_name': 'Salary Register', 'format': fmt, 'readable': True}, timeout=120)
        check(f'EXPORT {fmt} status', r.status_code, 200)
        if fmt == 'excel' and r.status_code == 200:
            ws = openpyxl.load_workbook(io.BytesIO(r.content)).worksheets[0]
            rows = [[c for c in row if c is not None] for row in ws.iter_rows(values_only=True)]
            text = json.dumps(rows, default=str)
            check('EXPORT excel no raw ids', IDS['sep_slip'] in text, False)
            row = next((x for x in rows if NAME in x), None)
            check('EXPORT excel B7 row', bool(row), True)
            f = facts('sep', TODAY, A)
            if row:
                check('EXPORT excel B7 site-A gross', float(f['gross']) in [v for v in row if isinstance(v, float)], True)
                check('EXPORT excel B7 site-A ctc', float(f['ctc']) in [v for v in row if isinstance(v, float)], True)
        if fmt == 'pdf' and r.status_code == 200:
            check('EXPORT pdf bytes', r.content[:4], b'%PDF')


def tie_access():
    viewers = {'site_a_viewer': ('FU1750', '9017532602', A, B), 'site_b_viewer': ('FU1750', '9017532603', B, A),
               'read_only': ('FU1750', '9017532604', A, B)}
    for who, (code, phone, own, other) in viewers.items():
        s = login_session(code, phone)
        for rc, path in REPORTS.items():
            r = s.get(BASE_URL + path, timeout=60)
            if r.status_code == 403:
                check(f'ACCESS {who} {rc} denied consistently', r.status_code, 403)
                continue
            text = json.dumps(r.json())
            check(f'ACCESS {who} {rc} mixed-site B7 slips hidden', NAME in text, False)
            r = s.get(BASE_URL + path, params={'site_id': other}, timeout=60)
            check(f'ACCESS {who} {rc} other site', r.status_code, 403)
        r = s.get(f"{BASE_URL}/api/salary-v2/slips/{IDS['sep_slip']}", timeout=60)
        check(f'ACCESS {who} B7 slip detail', r.status_code, 403)
    other = login_session('JO2026', '9000000201')
    for rc, path in REPORTS.items():
        r = other.get(BASE_URL + path, timeout=60)
        check(f'ACCESS cross-company {rc} no leak', NAME in r.text, False)
    check('ACCESS cross-company slip', other.get(f"{BASE_URL}/api/salary-v2/slips/{IDS['sep_slip']}", timeout=60).status_code, 404)
    check('ACCESS cross-company ledger', other.get(f"{BASE_URL}/api/ledgers/{IDS['party_id']}", timeout=60).status_code, 404)


def main():
    owner = login_session('FU1750', '9017532522')
    after = capture(owner)
    Path('/app/test_reports/batch7/matrix_after.json').write_text(json.dumps(after, indent=1, sort_keys=True))
    check('all surfaces 200', [k for k, v in after.items() if v['status'] != 200], [])
    for step in (tie_deltas, tie_cross, tie_bank):
        step(after)
    tie_staff_filter(owner)
    tie_ledgers(owner)
    tie_exports(owner)
    tie_access()
    result = {'checks': CHECKS[0], 'failures': len(FAILS), 'failed': FAILS[:300], 'expected_b7': {
        k: {m: str(v) for m, v in s.items() if not isinstance(v, dict)} for k, s in SLIPS.items()}}
    Path('/app/test_reports/batch7/salary_tie.json').write_text(json.dumps(result, indent=1))
    print('CHECKS', CHECKS[0], 'FAILURES', len(FAILS))
    for f in FAILS[:60]:
        print('  FAIL', f)


if __name__ == '__main__':
    main()
