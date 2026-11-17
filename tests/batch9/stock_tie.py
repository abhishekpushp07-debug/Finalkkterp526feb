"""Batch9 Stock reports — GET-only tie (milan) of N01 N02 N03 N06 N07 N08 N09, I13 I14 I16 I18–I22 I24, D13, Q04, V46.

Independent oracle = raw stock documents replayed here (never copied from a response) + the B9 journey inputs
(hard-coded expected paise). For 8 windows × 4 site scopes every report is compared with the replay and with each other
(I13 = N01, I14 bridge = N01 at start/end, D13 = I14, I16 = N08, I20 = N09, I21 = N06, I22 = N07, V46 = Q04), plus
exports, site-viewer / read-only / cross-company access and "probes wrote nothing". Writes nothing.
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
from auth_session_helper import BASE_URL, login_session  # noqa: E402

LOCAL = 'http://localhost:8001'
CID = 'ba520f66-00a8-4cb7-be9f-2a16f3841947'
A, B = '784cea58-f95f-4a1a-9ecb-b02c01269803', '773bec4c-ef2f-417a-a70d-353efdfb07d7'
J = json.loads(Path('/app/test_reports/batch9/stock_journey.json').read_text())
IDS = J['ids']
CEM, STL, BRK = IDS['item_cement'], IDS['item_steel'], IDS['item_bricks']
IN = {'grn_receive', 'bill_receive', 'transfer_in', 'adjustment_plus', 'opening_stock', 'return_in'}
OUT = {'consumption', 'transfer_out', 'adjustment_minus', 'return_out', 'issue'}
TODAY = '2026-11-17'
WINDOWS = {'all': (None, TODAY), 'fy': ('2026-04-01', TODAY), 'jun30': ('2026-06-30', '2026-06-30'), 'aug': ('2026-08-01', '2026-08-31'),
           'sep': ('2026-09-01', '2026-09-30'), 'oct': ('2026-10-01', '2026-10-31'), 'oct06': ('2026-10-06', '2026-10-06'), 'nov': ('2026-11-01', TODAY)}
SCOPES = {'all': None, 'A': {A}, 'B': {B}, 'AB': {A, B}}
# B9 journey inputs → final positions (paise) after 2026-11-03
B9_FINAL = {(A, CEM): (35, 1317235), (A, STL): (180.5, 1128125), (B, CEM): (78, 3026458), (B, STL): (200, 1235000), (B, BRK): (2000, 1700000)}
CHECKS, FAILS = [0], []
env = dotenv_values('/app/backend/.env')
DB = MongoClient(env['MONGO_URL'])[env['DB_NAME']]
MASTER_IDS = {i['id'] for i in DB['items'].find({'company_id': CID}, {'_id': 0, 'id': 1})}


def check(label, got, want, tol=0.011):
    CHECKS[0] += 1
    if isinstance(want, (int, float)) and not isinstance(want, bool) and want is not None:
        ok = isinstance(got, (int, float)) and abs(float(got) - float(want)) <= tol
    else:
        ok = got == want
    if not ok:
        FAILS.append(f'{label}: expected {want!r} got {got!r}')


def paise(v):
    return int(round(float(v) * 100))


def rs(p):
    return round(p / 100, 2)


# ── raw replay oracle ──────────────────────────────────────────────────────
DOCS = sorted(DB.stock_transactions.find({'company_id': CID}, {'_id': 0}), key=lambda d: (d['txn_date'], d.get('created_at') or '', d['id']))
PARENTS = {d['id']: d for c in ('bills', 'challans') for d in DB[c].find({'company_id': CID}, {'_id': 0})}
PARTY = {p['id']: p['name'] for p in DB.parties.find({'company_id': CID}, {'_id': 0, 'id': 1, 'name': 1})}
MASTER = {(m['site_id'], m['item_id'], m.get('unit', ''), m.get('wp_stage_id')): m for m in DB.inventory_stock.find({'company_id': CID}, {'_id': 0})}


def lines(docs):
    for d in docs:
        sign = 1 if d['txn_type'] in IN else -1 if d['txn_type'] in OUT else 0
        for li in d.get('items', []):
            value = li.get('amount') if li.get('amount') is not None else li.get('quantity', 0) * (li.get('rate') or 0)
            yield d, li, sign, paise(value)


def visible(d, sites):
    return sites is None or d.get('site_id') in sites


def positions(sites, end):
    pos = {}
    for d, li, sign, v in lines(x for x in DOCS if visible(x, sites) and x['txn_date'] <= end):
        key = (d['site_id'], li.get('item_id'), li.get('unit', ''), li.get('stock_wp_stage_id', li.get('wp_stage_id')))
        p = pos.setdefault(key, {'qty': 0.0, 'value': 0, 'last': d['txn_date'], 'item': li.get('item_name')})
        p['qty'] = round(p['qty'] + sign * li.get('quantity', 0), 4)
        p['value'] += sign * v
        p['last'] = d['txn_date']
    return pos


def before(day):
    return (date.fromisoformat(day) - timedelta(days=1)).isoformat() if day else None


def period_docs(sites, start, end):
    return [d for d in DOCS if visible(d, sites) and (not start or d['txn_date'] >= start) and d['txn_date'] <= end]


def receipts(sites, start, end):
    out = []
    for d, li, sign, v in lines(x for x in period_docs(sites, start, end) if x['txn_type'] in ('grn_receive', 'bill_receive')):
        parent = PARENTS.get(d.get('source_bill_id') or d.get('source_challan_id'), {})
        if parent.get('transfer_id') or parent.get('document_type') == 'site_to_site' or parent.get('bill_type') == 'site_transfer_bill':
            continue
        out.append({'party': parent.get('party_id') or d.get('party_id'), 'item': li.get('item_id'), 'unit': li.get('unit', ''),
                    'qty': li['quantity'], 'value': v, 'date': d['txn_date'], 'doc': d['id']})
    return out


class Api:
    def __init__(self, s):
        self.s = s

    def get(self, path, params=None):
        r = self.s.get(LOCAL + path, params={k: v for k, v in (params or {}).items() if v is not None}, timeout=120)
        return r.status_code, (r.json() if r.headers.get('content-type', '').startswith('application/json') else r.content)


def n_params(start, end, sites):
    return {'date_from': start, 'date_to': end, 'sites': ','.join(sorted(sites)) if sites else None}


def i_params(start, end, sites):
    return {'from_date': start or '2000-01-01', 'to_date': end, 'site_id': next(iter(sites)) if sites else None}


def key_of(p):
    return (p['site_id'], p['item_id'], p['unit'], p.get('wp_stage_id'))


# ── 1. positions: N01 = I13 = replay; I24; N03/I18; N09/I20; I19 ────────────
def tie_positions(api, wk, sk):
    start, end = WINDOWS[wk]
    sites = SCOPES[sk]
    want = positions(sites, end)
    tag = f'{wk}|{sk}'
    st, n01 = api.get('/api/inventory-reports/valuation', n_params(start, end, sites))
    check(f'{tag} N01 200', st, 200)
    got = {key_of(p): p for p in n01['data']}
    check(f'{tag} N01 position keys', sorted(map(str, got)), sorted(map(str, want)))
    for k, w in want.items():
        g = got.get(k, {})
        check(f'{tag} N01 {w["item"]} qty', g.get('quantity'), w['qty'])
        check(f'{tag} N01 {w["item"]} value', g.get('value'), rs(w['value']))
        check(f'{tag} N01 {w["item"]} last movement', g.get('last_movement'), w['last'])
    total = rs(sum(w['value'] for w in want.values()))
    check(f'{tag} N01 total', n01['total_value'], total)
    if end >= '2026-11-03':
        for (site, item), (qty, val) in B9_FINAL.items():
            if sites is None or site in sites:
                g = next((p for p in n01['data'] if p['site_id'] == site and p['item_id'] == item), {})
                check(f'{tag} B9 final {item[:6]}@{site[:6]}', (g.get('quantity'), g.get('value')), (qty, rs(val)))
    live = {k: w for k, w in want.items() if w['qty'] or w['value']}
    low = {k for k, w in want.items() if 0 < w['qty'] <= MASTER.get(k, {}).get('reorder_level', 0)}
    zero = {k for k, w in want.items() if w['qty'] == 0}
    st, n03 = api.get('/api/inventory-reports/low-stock', n_params(start, end, sites))
    check(f'{tag} N03 low/zero', (n03['summary']['low_stock'], n03['summary']['zero_stock']), (len(low), len(zero)))
    cutoff = (date.fromisoformat(end) - timedelta(days=90)).isoformat()
    dead = {k for k, w in want.items() if w['qty'] > 0 and w['last'] < cutoff}
    st, n09 = api.get('/api/inventory-reports/dead-stock', n_params(start, end, sites))
    check(f'{tag} N09 dead keys', sorted(map(str, (key_of(p) for p in n09['data']))), sorted(map(str, dead)))
    if sk == 'AB':
        return
    ip = i_params(start, end, sites)
    st, i13 = api.get('/api/reports/inventory/stock-summary', ip)
    check(f'{tag} I13 200', st, 200)
    s13 = i13['sections']['summary']
    check(f'{tag} I13 total = N01', (s13['total_value'], s13['stock_positions'], s13['low_stock'], s13['zero_stock']),
          (total, len(live), len(low), len(zero)))
    check(f'{tag} I13 by-site sum', rs(sum(paise(r['stock_value']) for r in i13['sections']['by_site'])), rs(sum(w['value'] for w in live.values())))
    check(f'{tag} I13 positions = N01', sorted((str(key_of(p)), p['quantity'], p['value']) for p in i13['sections']['positions']),
          sorted((str(k), w['qty'], rs(w['value'])) for k, w in live.items()))
    st, i24 = api.get('/api/reports/inventory/expiry-tracking', ip)
    check(f'{tag} I24 in hand', i24['sections']['summary']['positions_in_hand'], sum(w['qty'] > 0 for w in want.values()))
    st, i20 = api.get('/api/reports/inventory/dead-stock', ip)
    check(f'{tag} I20 = N09', sorted(str(key_of(p)) for p in i20['sections']['dead_items']), sorted(map(str, dead)))
    check(f'{tag} I20 value', i20['sections']['summary']['dead_stock_value'], rs(sum(want[k]['value'] for k in dead)))
    st, i18 = api.get('/api/reports/inventory/reorder-analysis', ip)
    due = {}
    for k, w in want.items():
        m = MASTER.get(k, {})
        lvl, mn = m.get('reorder_level', 0), m.get('min_stock', 0)
        if (lvl > 0 or mn > 0) and (w['qty'] <= lvl or w['qty'] < mn):
            need = round(max(lvl, mn) - w['qty'], 4)
            due[str(k)] = (need, round(need * (w['value'] / 100) / w['qty'], 2) if w['qty'] else None)
    check(f'{tag} I18 due', {str(key_of(r)): (r['order_quantity'], r['estimated_cost']) for r in i18['sections']['items_to_reorder']}, due)
    if end >= '2026-11-03' and sites in (None, {A}):
        row = next((r for r in i18['sections']['items_to_reorder'] if r['item_id'] == CEM and r['site_id'] == A), {})
        check(f'{tag} I18 B9 cement A', (row.get('status'), row.get('order_quantity'), row.get('estimated_cost')), ('At or below reorder level', 15, 5645.29))
    if end >= '2026-11-03' and sites in (None, {B}):
        row = next((r for r in i18['sections']['items_to_reorder'] if r['item_id'] == STL and r['site_id'] == B), {})
        check(f'{tag} I18 B9 steel B', (row.get('status'), row.get('order_quantity'), row.get('estimated_cost')), ('Below minimum stock', 50, 3087.5))
    st, i19 = api.get('/api/reports/inventory/abc-analysis', ip)
    items = defaultdict(int)
    for k, w in want.items():
        if w['qty'] > 0:
            items[(k[1], k[2])] += w['value']
    grand, run, cls = sum(items.values()), 0, {}
    for k, v in sorted(items.items(), key=lambda kv: (-kv[1], next(w['item'] for kk, w in want.items() if (kk[1], kk[2]) == kv[0]))):
        share = run / grand * 100 if grand else 0
        run += v
        cls[str(k)] = 'A' if share < 70 else 'B' if share < 90 else 'C'
    check(f'{tag} I19 classes', {str((r['item_id'], r['unit'])): r['category'] for r in i19['sections']['items']}, cls)
    check(f'{tag} I19 total', i19['sections']['summary']['total_value'], rs(grand))


# ── 2. movements: N02 = I14 = D13 = replay; bridge ──────────────────────────
def tie_movements(api, wk, sk):
    start, end = WINDOWS[wk]
    sites = SCOPES[sk]
    tag = f'{wk}|{sk}'
    docs = period_docs(sites, start, end)
    inward = sum(v for d, li, sign, v in lines(docs) if sign > 0)
    outward = sum(v for d, li, sign, v in lines(docs) if sign < 0)
    st, n02 = api.get('/api/inventory-reports/movement', n_params(start, end, sites))
    check(f'{tag} N02 docs', sorted(r['source_id'] for r in n02['data']), sorted({d['id'] for d in docs}))
    for r in n02['data']:
        d = next(x for x in docs if x['id'] == r['source_id'])
        check(f'{tag} N02 {d["txn_no"]} total', r['total'], rs(sum(v for _, _, _, v in lines([d]))))
    opening = rs(sum(w['value'] for w in positions(sites, before(start)).values())) if start else 0
    closing = rs(sum(w['value'] for w in positions(sites, end).values()))
    st, dd = api.get('/api/detailed-reports/inventory-transactions', {**n_params(start, end, sites), 'limit': 200})
    cards = dd['cards']
    for page in range(2, dd['pages'] + 1):
        cards += api.get('/api/detailed-reports/inventory-transactions', {**n_params(start, end, sites), 'limit': 200, 'page': page})[1]['cards']
    check(f'{tag} D13 every doc once', sorted(c['id'] for c in cards), sorted(d['id'] for d in docs))
    check(f'{tag} D13 in/out', (dd['summary']['inward_value'], dd['summary']['outward_value'], dd['summary']['count']), (rs(inward), rs(outward), len(docs)))
    for c in cards:
        d = next(x for x in docs if x['id'] == c['id'])
        check(f'{tag} D13 {d["txn_no"]} amount/direction', (c['total_amount'], c['direction']),
              (d.get('total_amount'), 'Inward' if d['txn_type'] in IN else 'Outward'))
    if sk == 'AB':
        return
    st, i14 = api.get('/api/reports/inventory/movement-summary', i_params(start, end, sites))
    s14 = i14['sections']['summary']
    check(f'{tag} I14 summary', (s14['inward_value'], s14['outward_value'], s14['total_transactions']), (rs(inward), rs(outward), len(docs)))
    check(f'{tag} I14 bridge', (s14['opening_value'], s14['closing_value']), (opening, closing))
    check(f'{tag} I14 opening + in − out = closing', round(s14['opening_value'] + s14['inward_value'] - s14['outward_value'], 2), closing)
    check(f'{tag} I14 by-type sum = in', rs(sum(paise(r['value']) for r in i14['sections']['by_type'] if r['direction'] == 'Inward')), rs(inward))
    check(f'{tag} D13 net = I14 net', dd['summary']['net_value'], s14['net_value_change'])


# ── 3. consumption N08 = I16 ────────────────────────────────────────────────
def tie_consumption(api, wk, sk):
    start, end = WINDOWS[wk]
    sites = SCOPES[sk]
    tag = f'{wk}|{sk}'
    want = defaultdict(lambda: [0.0, 0.0, 0, 0])
    for d, li, sign, v in lines(period_docs(sites, start, end)):
        back = d['txn_type'] == 'return_in' and d.get('source_consumption_id')
        if d['txn_type'] in ('consumption', 'issue') or back:
            k = str((d['site_id'], li.get('item_id'), li.get('unit', ''), li.get('wp_stage_id')))
            want[k][1 if back else 0] += li['quantity']
            want[k][3 if back else 2] += v
    st, n08 = api.get('/api/inventory-reports/consumption', n_params(start, end, sites))
    got = {str((r['site_id'], r['item_id'], r['unit'], r['wp_stage_id'])): r for r in n08['data']}
    check(f'{tag} N08 keys', sorted(got), sorted(want))
    for k, (qi, qr, vi, vr) in want.items():
        r = got.get(k, {})
        check(f'{tag} N08 {k[-40:]}', (r.get('issued_quantity'), r.get('returned_quantity'), r.get('issued_value'), r.get('returned_value'), r.get('net_value')),
              (round(qi, 4), round(qr, 4), rs(vi), rs(vr), rs(vi - vr)))
    net = rs(sum(w[2] - w[3] for w in want.values()))
    check(f'{tag} N08 consumed', n08['summary']['consumed_value'], net)
    if sk != 'AB':
        st, i16 = api.get('/api/reports/inventory/consumption-analysis', i_params(start, end, sites))
        check(f'{tag} I16 = N08', (i16['sections']['summary']['net_consumed_value'], i16['sections']['summary']['issued_value']),
              (net, rs(sum(w[2] for w in want.values()))))
        check(f'{tag} I16 by-site sum', rs(sum(paise(r['net_value']) for r in i16['sections']['by_site'])), net)
    if wk == 'aug' and sk in ('all', 'A'):
        r = got.get(str((A, CEM, 'bag', None)), {})
        check(f'{tag} B9 Aug cement A use', (r.get('issued_quantity'), r.get('returned_quantity'), r.get('net_value')), (60, 5, 20900.0))


# ── 4. purchases: N06 = I21, N07 = I22, Q04 = V46 ───────────────────────────
def tie_purchases(api, wk, sk):
    start, end = WINDOWS[wk]
    sites = SCOPES[sk]
    tag = f'{wk}|{sk}'
    rows = receipts(sites, start, end)
    items, parties = defaultdict(list), defaultdict(int)
    for r in rows:
        items[str((r['item'], r['unit']))].append(r)
        parties[r['party']] += r['value']
    st, n06 = api.get('/api/inventory-reports/rate-history', n_params(start, end, sites))
    got = {str((r['item_id'], r['unit'])): r for r in n06['data']}
    check(f'{tag} N06 items', sorted(got), sorted(items))
    for k, rs_ in items.items():
        rates = [x['value'] / 100 / x['qty'] for x in rs_]
        g = got.get(k, {})
        check(f'{tag} N06 {k[-30:]} min/max', (round(g.get('min_rate') or 0, 4), round(g.get('max_rate') or 0, 4)), (round(min(rates), 4), round(max(rates), 4)))
        check(f'{tag} N06 {k[-30:]} weighted', round(g.get('weighted_average_rate') or 0, 4), round(sum(x['value'] for x in rs_) / 100 / sum(x['qty'] for x in rs_), 4), tol=0.0001)
    st, n07 = api.get('/api/inventory-reports/supplier-purchase', n_params(start, end, sites))
    check(f'{tag} N07 by supplier', {r['party_id']: r['received_stock_value'] for r in n07['data']}, {k: rs(v) for k, v in parties.items()})
    if sk == 'AB':
        return
    ip = i_params(start, end, sites)
    st, i21 = api.get('/api/reports/inventory/rate-variance', ip)
    check(f'{tag} I21 = N06', sorted((str((r['item_id'], r['unit'])), r['min_rate'], r['max_rate']) for r in i21['sections']['by_item']),
          sorted((k, g['min_rate'], g['max_rate']) for k, g in got.items()))
    st, i22 = api.get('/api/reports/inventory/supplier-wise-purchase', ip)
    check(f'{tag} I22 = N07', {r['party_id']: r['received_stock_value'] for r in i22['sections']['by_supplier']}, {k: rs(v) for k, v in parties.items()})
    if wk in ('all', 'fy') and sk == 'all':
        cem = next(r for r in i21['sections']['by_item'] if r['item_id'] == CEM)
        check(f'{tag} B9 cement rates', (cem['min_rate'], cem['max_rate'], cem['variance_pct'], round(cem['weighted_average_rate'], 4)), (372.25, 395.0, 6.11, 382.3158))
        stl = next(r for r in i21['sections']['by_item'] if r['item_id'] == STL)
        check(f'{tag} B9 steel rates', (stl['min_rate'], stl['max_rate'], stl['variance_pct'], stl['latest_rate']), (61.75, 62.5, 1.21, 61.75))
        check(f'{tag} B9 supplier values', ({r['party_id']: r['received_stock_value'] for r in i22['sections']['by_supplier']}.get(IDS['ct']),
              {r['party_id']: r['received_stock_value'] for r in i22['sections']['by_supplier']}.get(IDS['sh'])), (70100.0, 46140.0))
    st, q04 = api.get('/api/simple-reports/suppliers/rate-compare', {'date_from': start, 'date_to': end, 'site_ids': ip['site_id']})
    st, v46 = api.get('/api/reports/parties/rate-comparison', ip)
    v46_rows = v46['sections']['supplier_rates'] + v46['sections']['fees_and_charges']
    check(f'{tag} V46 materials + fees = Q04 pairs', sorted((r['supplier_id'], r['item_id'], r['unit'], r['weighted_rate']) for r in v46_rows),
          sorted((r['supplier_id'], r['item_id'], r['unit'], r['weighted_rate']) for r in q04['sections']['by_supplier_item']))
    check(f'{tag} V46 material = item master', sorted({r['item_id'] for r in v46['sections']['supplier_rates']}),
          sorted({r['item_id'] for r in q04['sections']['by_supplier_item'] if r['item_id'] in MASTER_IDS}))
    mat = [r for r in q04['sections']['by_supplier_item'] if r['item_id'] in MASTER_IDS]
    best = {}
    for r in mat:
        k = (r['item_id'], r['unit'], r['rate_basis'])
        best[k] = min(best.get(k, r['weighted_rate']), r['weighted_rate'])
    check(f'{tag} V46 extra paid', v46['sections']['summary']['paid_above_best_rate'],
          rs(sum(paise((r['weighted_rate'] - best[(r['item_id'], r['unit'], r['rate_basis'])]) * r['quantity']) for r in mat)))
    if wk in ('all', 'fy') and sk == 'all':
        steel = next(r for r in v46['sections']['comparisons'] if r['item_id'] == STL)
        check(f'{tag} V46 B9 steel', (steel['best_supplier'], steel['best_rate'], steel['highest_rate'], steel['spread_pct'], steel['suppliers_compared']),
              ('B9 Cement Traders', 61.75, 62.5, 1.21, 2))
        cem = next(r for r in v46['sections']['comparisons'] if r['item_id'] == CEM)
        check(f'{tag} V46 B9 cement billed only', (cem['best_supplier'], cem['best_rate'], cem['suppliers_compared']), ('B9 Cement Traders', 380.0, 1))


def tie_transit(api):
    for day, qty in (('2026-10-05', 30), ('2026-10-06', 30), ('2026-10-07', 0)):
        st, n05 = api.get('/api/inventory-reports/by-site', {'date_to': day})
        row = next((t for t in n05['sections'].get('in_transit', []) if t['source_id'] == IDS['t1']), None)
        check(f'TRANSIT {day} B9 cement', (row or {}).get('in_transit_qty', 0), qty)
        if qty:
            check(f'TRANSIT {day} B9 value', row['in_transit_value'], 11290.59)


def tie_exports(owner):
    s = owner
    for slug in ('stock-summary', 'rate-variance', 'movement-summary'):
        for fmt in ('excel', 'pdf'):
            r = s.get(f'{LOCAL}/api/reports/export/inventory/{slug}', params={'format': fmt, 'from_date': '2026-04-01', 'to_date': TODAY}, timeout=120)
            check(f'EXPORT {slug} {fmt}', r.status_code, 200)
            if fmt == 'pdf' and r.ok:
                check(f'EXPORT {slug} pdf bytes', r.content[:4], b'%PDF')
            if fmt == 'excel' and r.ok:
                from openpyxl import load_workbook
                cells = {c for ws in load_workbook(io.BytesIO(r.content)).worksheets for row in ws.iter_rows(values_only=True) for c in row if c is not None}
                if slug == 'stock-summary':
                    check('EXPORT I13 excel has B9 cement A value', 13172.35 in cells, True)
                if slug == 'rate-variance':
                    check('EXPORT I21 excel has cement spread', 6.11 in cells, True)
    data = s.get(f'{LOCAL}/api/inventory-reports/valuation', params={'date_to': TODAY}, timeout=60).json()
    for fmt in ('excel', 'pdf'):
        r = s.post(f'{LOCAL}/api/export/report', json={'data': data, 'report_name': data['report_name'], 'format': fmt}, timeout=120)
        check(f'EXPORT N01 {fmt}', r.status_code, 200)


def tie_access():
    for who, phone, own, other in (('site_a_viewer', '9017532602', A, B), ('site_b_viewer', '9017532603', B, A), ('read_only', '9017532604', A, B)):
        api = Api(login_session('FU1750', phone))
        for path, params, rows in (('/api/inventory-reports/valuation', {}, lambda b: b['data']),
                                   ('/api/reports/inventory/stock-summary', {'to_date': TODAY}, lambda b: b['sections']['positions']),
                                   ('/api/detailed-reports/inventory-transactions', {'limit': 200}, lambda b: b['cards'])):
            st, body = api.get(path, params)
            if st == 403:
                check(f'ACCESS {who} {path} denied consistently', api.get(path, {**params, 'sites': own, 'site_id': own})[0], 403)
                continue
            check(f'ACCESS {who} {path} own site only', {r['site_id'] for r in rows(body)} <= {own}, True)
            check(f'ACCESS {who} {path} other site', api.get(path, {**params, 'sites': other, 'site_id': other})[0], 403)
    other = Api(login_session('JO2026', '9000000201'))
    for path in ('/api/inventory-reports/valuation', '/api/reports/inventory/stock-summary', '/api/detailed-reports/inventory-transactions',
                 '/api/reports/inventory/supplier-wise-purchase', '/api/reports/parties/rate-comparison'):
        st, body = other.get(path)
        check(f'ACCESS cross-company {path} no leak', 'B9 ' in json.dumps(body, default=str), False)
    none = Api(login_session('JO2026', '9000000209'))
    check('ACCESS no-grant employee I13', none.get('/api/reports/inventory/stock-summary')[0], 403)


def tie_probes():
    ops = J['operations']
    check('PROBES all rejected', sorted(k for k, v in ops.items() if k.startswith('p_') and v['status'] != 'expected_rejection'), [])
    check('PROBES left no stock rows', DB.stock_transactions.count_documents({'company_id': CID, 'remarks': {'$regex': 'B9 probe'}}), 0)
    pre = json.loads(Path('/app/test_reports/batch9/pre_journey_counts.json').read_text())
    # 14 stock docs (opening, 2 challan GRNs, 2 bill receipts, direct GRN, 3 uses, return, transfer out+in, count shortage,
    # surplus adj); 3 challans = 2 supplier + 1 internal site_to_site transfer challan; 3 bills (1 converted), 1 count, 1 opening
    for coll, delta in (('stock_transactions', 14), ('items', 3), ('parties', 2), ('units', 2), ('challans', 3), ('bills', 3), ('stock_counts', 1), ('opening_balances', 1)):
        check(f'PROBES {coll} delta', DB[coll].count_documents({'company_id': CID}) - pre[coll], delta)


def main():
    owner = login_session('FU1750', '9017532522')
    api = Api(owner)
    for wk in WINDOWS:
        for sk in SCOPES:
            tie_positions(api, wk, sk)
            tie_movements(api, wk, sk)
            tie_consumption(api, wk, sk)
            tie_purchases(api, wk, sk)
        print('window', wk, 'checks', CHECKS[0], 'fails', len(FAILS), flush=True)
    tie_transit(api)
    tie_exports(owner)
    tie_access()
    tie_probes()
    result = {'checks': CHECKS[0], 'failures': len(FAILS), 'failed': FAILS[:300]}
    Path('/app/test_reports/batch9/stock_tie.json').write_text(json.dumps(result, indent=1))
    print('CHECKS', CHECKS[0], 'FAILURES', len(FAILS))
    for f in FAILS[:60]:
        print('  FAIL', f)


if __name__ == '__main__':
    main()
