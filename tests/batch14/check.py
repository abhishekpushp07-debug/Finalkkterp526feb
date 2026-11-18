"""Batch14 math tie on the TEST journey (Site B) + Site A unchanged. Hand-worked expectations, as of 2026-11-18.
Programme start 2026-09-01 -> Sep = m1, Oct = m2, Nov = m3."""
import json
import sys
from pathlib import Path

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session  # noqa: E402

J = json.loads(Path('/app/test_reports/batch14/journey.json').read_text())
B, A, AS_OF = J['site_id'], '784cea58-f95f-4a1a-9ecb-b02c01269803', '2026-11-18'
FAIL = []


def eq(label, got, want, tol=0.011):
    ok = (got is None and want is None) or (got is not None and want is not None and abs(got - want) <= tol) if not isinstance(want, str) else got == want
    print(f"{'PASS' if ok else 'FAIL'} {label}: got {got} want {want}")
    if not ok:
        FAIL.append(label)


def get(s, path, **params):
    r = s.get(f'{BASE_URL}/api{path}', params=params, timeout=120)
    assert r.status_code == 200, (path, r.status_code, r.text[:300])
    return r.json()['sections']


def row(rows, **match):
    hits = [r for r in rows if all(r.get(k) == v for k, v in match.items())]
    assert len(hits) == 1, (match, len(hits))
    return hits[0]


def main():
    s = login_session('FU1750', '9017532522')
    t1 = get(s, '/wp-reports/T1-planned-vs-achieved', site_id=B, as_of=AS_OF)
    f, b = row(t1['stages'], stage='B14 TEST Foundation'), row(t1['stages'], stage='B14 TEST Brickwork')
    for k, v in dict(planned_cum=100, achieved_cum=75, gap=-25, remaining=25, months_left=0, status='behind').items():
        eq(f'T1 foundation {k}', f[k], v)
    for k, v in dict(planned_month=40, achieved_month=35, planned_cum=70, achieved_cum=75, gap=5, next_target=30, months_left=1, status='ahead').items():
        eq(f'T1 brickwork {k}', b[k], v)
    for k, v in dict(planned_cum=85, achieved_cum=75, gap=-10).items():
        eq(f'T1 site B overall {k}', t1['summary'][k], v)
    t2 = get(s, '/wp-reports/T2-slippage', site_id=B, as_of=AS_OF)
    slip = row(t2['slipping'], stage='B14 TEST Foundation')
    eq('T2 foundation level', slip['slip_level'], 'critical')
    eq('T2 foundation note', slip['plan_note'], 'Plan months are over')
    eq('T2 brickwork needed / month', row(t2['stages'], stage='B14 TEST Brickwork')['needed_per_month'], 25)
    eq('T2 slipping count', t2['summary']['slipping_count'], 1)

    m1 = get(s, '/wp-reports/M1-target-vs-executed', site_id=B, as_of=AS_OF)['stage_items']
    c, k, sd = (row(m1, stage=st, item_name=n) for st, n in (('B14 TEST Foundation', 'B9 Cement'), ('B14 TEST Brickwork', 'B9 Bricks'), ('B14 TEST Brickwork', 'B2Mat Sand')))
    for key, v in dict(target_qty=25, target_amt=9500, wp_qty=26, wp_amt=10088.19, stock_qty=26, stock_amt=10088.19, var_qty=1, var_amt=588.19,
                       qty_effect=380, price_effect=208.19, qty_status='excess', amt_status='over budget', entry='same').items():
        eq(f'M1 cement {key}', c[key], v)
    for key, v in dict(target_qty=2400, wp_qty=900, wp_amt=7650, var_qty=-1500, var_amt=-12750, qty_effect=-12750, price_effect=0, qty_status='short').items():
        eq(f'M1 bricks {key}', k[key], v)
    for key, v in dict(wp_qty=12, wp_amt=480, stock_qty=0, wp_vs_stock_qty=12, wp_vs_stock_amt=480, wp_source='manual', entry='differs').items():
        eq(f'M1 sand {key}', sd[key], v)

    s1 = get(s, '/wp-reports/S1-stock-vs-planned', site_id=B, as_of=AS_OF)['items']
    br = row(s1, item_name='B9 Bricks')
    for key, v in dict(remaining_qty=1500, on_hand=1100, gap_qty=-400, baseline_gap_qty=-1300, status='short').items():
        eq(f'S1 bricks {key}', br[key], v)
    eq('S1 cement on hand (78 − 30 + 4)', row(s1, item_name='B9 Cement')['on_hand'], 52)
    s3 = get(s, '/wp-reports/S3-availability-risk', site_id=B, as_of=AS_OF)
    st = row(s3['stages'], stage='B14 TEST Brickwork')
    eq('S3 brickwork worst short %', st['worst_short_pct'], 26.67)
    eq('S3 brickwork risk', st['risk'], 'high')
    s2 = row(get(s, '/wp-reports/S2-upcoming-need', site_id=B, start=AS_OF)['items'], item_name='B9 Bricks')
    eq('S2 bricks need 30 d (960×13/30 + 720×17/31)', s2['need_30'], 416 + 720 * 17 / 31, 0.001)
    eq('S2 bricks need 60 d', s2['need_60'], 1136)
    eq('S2 bricks short 60 d', s2['short_60'], 36)
    m3 = get(s, '/wp-reports/M3-monthly-trend', site_id=B, date_to=AS_OF)
    sep, octo = row(m3['months'], month='2026-09'), row(m3['months'], month='2026-10')
    eq('M3 Sep target (9500×50%)', sep['target_value'], 4750)
    eq('M3 Sep status', sep['status'], 'no use recorded')
    eq('M3 Oct target (4750 + 6120 + 120)', octo['target_value'], 10990)
    eq('M3 Oct actual (11640.22 − 1552.03)', octo['actual_value'], 10088.19)
    eq('M3 Nov target (8160 + 160)', row(m3['months'], month='2026-11')['target_value'], 8320)

    j28 = get(s, '/reports/projects/progress-tracking', site_id=B, to_date=AS_OF)
    sb = row(j28['sites'], source_id=B)
    for key, v in dict(planned_cum=85, achieved_cum=75, gap=-10, status='behind').items():
        eq(f'J28 site B {key}', sb[key], v)
    eq('J28 billed % (3-site project, no WO)', sb['billing_pct'], None)
    j30 = get(s, '/reports/projects/material-consumption-vs-budget', site_id=B, to_date=AS_OF)
    tb = row(j30['sites'], source_id=B)
    eq('J30 site B WP − stock value (sand 480 manual)', tb['wp_vs_stock_value'], 480)
    day = get(s, '/reports/projects/daily-progress', date='2026-10-10')
    eq('J34 10 Oct material used value', day['summary']['material_used_value'], 11640.22)
    a = get(s, '/wp-reports/T1-planned-vs-achieved', site_id=A, as_of=AS_OF)['summary']
    eq('Site A unchanged planned', a['planned_cum'], 100)
    eq('Site A unchanged achieved', a['achieved_cum'], 45)
    print('\nFAILED:', FAIL if FAIL else 'none')
    sys.exit(1 if FAIL else 0)


if __name__ == '__main__':
    main()
