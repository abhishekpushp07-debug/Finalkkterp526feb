"""Batch9 Stock — one complete 0→end material journey on FU1750 through the app's own APIs (journaled, resumable).

Two new suppliers, three new items; dated opening stock; challan receipt → bill conversion; direct stock bills; a direct
GRN with a supplier; consumption + unused return; a full site transfer A→B; a physical stock count with a shortage;
a surplus adjustment (paise); reorder levels; probes that must write nothing. Writes run in date order so carrying
values follow the calendar. Test data is KEPT (user: "Rehne do").
Expected final (as of 2026-11-03+): A Cement 35 bag ₹13,172.35 · A Steel 180.5 kg ₹11,281.25 · B Cement 78 bag ₹30,264.58 ·
B Steel 200 kg ₹12,350.00 · B Bricks 2000 nos ₹17,000.00 (B9 total ₹84,068.18).
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session, BASE_URL  # noqa: E402

JOURNAL = Path('/app/test_reports/batch9/stock_journey.json')
SITE_A, SITE_B = '784cea58-f95f-4a1a-9ecb-b02c01269803', '773bec4c-ef2f-417a-a70d-353efdfb07d7'


def now():
    return datetime.now(timezone.utc).isoformat()


def op(state, s, key, method, path, body, expected=(200,), contains=None):
    ops = state.setdefault('operations', {})
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    row = ops.get(key)
    if row and row['payload_hash'] != digest:
        raise AssertionError(f'payload changed for {key}')
    if row and row['status'] in ('success', 'expected_rejection'):
        return row
    assert not row or 'status_code' not in row, f'{key} finished as {row.get("status")}: reconcile before retry'
    idem = hashlib.sha256(f'FU1750:batch9:{key}'.encode()).hexdigest()
    row = row or {'op_key': key, 'method': method, 'path': path, 'request': body, 'payload_hash': digest,
                  'idempotency_key': idem, 'attempts': []}
    ops[key] = row
    row['attempts'].append(now())
    JOURNAL.write_text(json.dumps(state, indent=1))
    r = s.request(method, f'{BASE_URL}{path}', json=body, headers={'Idempotency-Key': idem}, timeout=120)
    negative = all(c >= 400 for c in expected)
    ok = r.status_code in expected and (not contains or contains in r.text)
    row.update(status_code=r.status_code, response=r.json() if r.headers.get('content-type', '').startswith('application/json') else r.text[:500],
               status='expected_rejection' if ok and negative else 'success' if ok else 'failed', finished_at=now())
    JOURNAL.write_text(json.dumps(state, indent=1))
    assert ok, f'{key}: HTTP {r.status_code} {r.text[:300]}'
    print(key, r.status_code, row['status'], flush=True)
    return row


def line(item, qty, rate=None):
    row = {'item_id': item['id'], 'item_name': item['name'], 'unit': item['unit'], 'quantity': qty}
    if rate is not None:
        row.update(rate=rate, amount=round(qty * rate, 2))
    return row


def masters(state, s):
    ids = state.setdefault('ids', {})
    for key, name, symbol, kind in (('u_kg', 'B9 Kilogram', 'b9kg', 'weight'), ('u_nos', 'B9 Number', 'b9nos', 'count')):
        op(state, s, key, 'POST', '/api/masters/units', {'name': name, 'symbol': symbol, 'unit_type': kind})
    for key, name, code in (('ct', 'B9 Cement Traders', 'B9CEMT'), ('sh', 'B9 Steel House', 'B9STLH')):
        ids[key] = op(state, s, f'party_{key}', 'POST', '/api/parties', {'party_type': 'supplier', 'name': name, 'code': code,
                      'assigned_site_id': SITE_A, 'opening_balance': 0, 'opening_balance_type': 'cr'})['response']['party']['id']
    items = {}
    for key, name, unit, code in (('cement', 'B9 Cement', 'bag', 'B9-CEM'), ('steel', 'B9 TMT Steel', 'b9kg', 'B9-TMT'), ('bricks', 'B9 Bricks', 'b9nos', 'B9-BRK')):
        item = op(state, s, f'item_{key}', 'POST', '/api/items', {'name': name, 'unit': unit, 'code': code})['response']['item']
        items[key] = {'id': item['id'], 'name': item['name'], 'unit': unit}
        ids[f'item_{key}'] = item['id']
    return ids, items


def bill(state, s, key, party, site, day, lines, note):
    total = round(sum(x['amount'] for x in lines), 2)
    body = {'bill_date': day, 'bill_type': 'supplier_bill', 'party_id': party, 'party_type': 'supplier', 'site_id': site,
            'line_items': [{**x, 'track_inventory': True, 'total_amount': x['amount']} for x in lines],
            'subtotal': total, 'grand_total': total, 'retention_amount': 0, 'withholding_amount': 0, 'remarks': note}
    return op(state, s, key, 'POST', '/api/bills', body)['response']['bill']['id']


def challan(state, s, key, party, site, day, lines, note):
    total = round(sum(x['amount'] for x in lines), 2)
    return op(state, s, key, 'POST', '/api/challans', {'challan_date': day, 'site_id': site, 'party_id': party, 'party_type': 'supplier',
              'line_items': lines, 'grand_total': total, 'remarks': note})['response']['challan']['id']


def journey(state, s):
    ids, it = masters(state, s)
    cem, stl, brk = it['cement'], it['steel'], it['bricks']
    ob = op(state, s, 'opening_bricks_b', 'POST', '/api/opening-balances', {'kind': 'stock', 'entity_id': brk['id'], 'site_id': SITE_B,
            'effective_date': '2026-06-30', 'amount': 17000, 'quantity': 2000, 'reference': 'B9 opening bricks Site B'})['response']['entry']['id']
    op(state, s, 'opening_bricks_b_post', 'POST', f'/api/opening-balances/{ob}/post', {'confirmed': True})
    ids['ch1'] = challan(state, s, 'ch1_cement_a_ct', ids['ct'], SITE_A, '2026-08-01', [line(cem, 100, 380)], 'B9 cement delivery Site A')
    op(state, s, 'ch1_approve', 'POST', f"/api/challans/{ids['ch1']}/approve", {})
    op(state, s, 'ch1_convert_approved', 'POST', f"/api/challans/{ids['ch1']}/convert-to-bill", {'bill_date': '2026-08-05'})
    ids['bill_steel_a'] = bill(state, s, 'bill_steel_a_sh', ids['sh'], SITE_A, '2026-08-10', [line(stl, 500, 62.5)], 'B9 TMT steel Site A')
    ids['use1'] = op(state, s, 'use1_cement_a', 'POST', '/api/inventory/consumption', {'consumption_date': '2026-08-15', 'site_id': SITE_A,
                     'work_description': 'B9 footing concrete', 'items': [line(cem, 60)]})['response']['consumption']['id']
    op(state, s, 'use1_return_5', 'POST', f"/api/inventory/consumptions/{ids['use1']}/return", {'return_date': '2026-08-18',
       'items': [{'line_index': 0, 'quantity': 5}], 'reason': 'B9 five bags unused, back to store'})
    op(state, s, 'grn_cement_b_ct', 'POST', '/api/inventory/grn', {'grn_date': '2026-08-20', 'site_id': SITE_B, 'party_id': ids['ct'],
       'remarks': 'B9 direct GRN cement Site B', 'items': [line(cem, 50, 395)]})
    ids['ch2'] = challan(state, s, 'ch2_cement_a_sh', ids['sh'], SITE_A, '2026-09-01', [line(cem, 40, 372.25)], 'B9 cement from steel house (unbilled)')
    ids['bill_steel_b'] = bill(state, s, 'bill_steel_b_ct', ids['ct'], SITE_B, '2026-09-30', [line(stl, 200, 61.75)], 'B9 TMT steel Site B month end')
    op(state, s, 'use2_steel_a', 'POST', '/api/inventory/consumption', {'consumption_date': '2026-10-01', 'site_id': SITE_A,
       'work_description': 'B9 slab steel', 'items': [line(stl, 320)]})
    t = op(state, s, 't1_create', 'POST', '/api/site-transfers', {'transfer_date': '2026-10-05', 'source_site_id': SITE_A,
           'destination_site_id': SITE_B, 'remarks': 'B9 cement A to B', 'line_items': [line(cem, 30)]})['response']['transfer']['id']
    ids['t1'] = t
    op(state, s, 't1_approve', 'POST', f'/api/site-transfers/{t}/approve', {})
    op(state, s, 't1_dispatch', 'POST', f'/api/site-transfers/{t}/dispatch', {})
    op(state, s, 't1_receive', 'POST', f'/api/site-transfers/{t}/receive', {'receipt_date': '2026-10-07', 'items': [{'line_index': 0, 'quantity': 30}]})
    op(state, s, 't1_close', 'POST', f'/api/site-transfers/{t}/close', {})
    sc = op(state, s, 'count_b', 'POST', '/api/stock-count/sessions', {'site_id': SITE_B, 'count_date': '2026-10-31', 'remarks': 'B9 month-end count Site B',
            'items': [{'item_id': cem['id'], 'item_name': cem['name'], 'unit': cem['unit'], 'physical_qty': 78, 'remarks': 'B9 two bags torn'},
                      {'item_id': brk['id'], 'item_name': brk['name'], 'unit': brk['unit'], 'physical_qty': 2000}]})['response']['session']['id']
    ids['count_b'] = sc
    op(state, s, 'count_b_approve', 'POST', f'/api/stock-count/sessions/{sc}/approve', {'approve': True, 'remarks': 'B9 count accepted'})
    op(state, s, 'use3_cement_a', 'POST', '/api/inventory/consumption', {'consumption_date': '2026-11-02', 'site_id': SITE_A,
       'work_description': 'B9 plaster', 'items': [line(cem, 20)]})
    op(state, s, 'adj_steel_a_plus', 'POST', '/api/inventory/adjustment', {'adjustment_date': '2026-11-03', 'site_id': SITE_A,
       'adjustment_type': 'increase', 'items': [line(stl, 0.5, 62.5)], 'remarks': 'B9 count surplus half kg'})
    stock = {(x['site_id'], x['item_id']): x['id'] for x in s.get(f'{BASE_URL}/api/inventory/stock', timeout=60).json()['stocks']}
    ids['stock_a_cement'], ids['stock_b_steel'] = stock[(SITE_A, cem['id'])], stock[(SITE_B, stl['id'])]
    op(state, s, 'reorder_a_cement', 'PUT', f"/api/inventory/stock/{ids['stock_a_cement']}/reorder?min_stock=20&reorder_level=50", {})
    op(state, s, 'reorder_b_steel', 'PUT', f"/api/inventory/stock/{ids['stock_b_steel']}/reorder?min_stock=220&reorder_level=250", {})
    return ids, it


def probes(state, s, ids, it):
    cem, stl = it['cement'], it['steel']
    op(state, s, 'p_overuse', 'POST', '/api/inventory/consumption', {'consumption_date': '2026-11-04', 'site_id': SITE_A,
       'work_description': 'B9 probe', 'items': [line(cem, 500)]}, expected=(409,))
    op(state, s, 'p_negative_grn', 'POST', '/api/inventory/grn', {'grn_date': '2026-11-04', 'site_id': SITE_A, 'party_id': ids['ct'],
       'remarks': 'B9 probe', 'items': [line(cem, -1, 380)]}, expected=(400, 422))
    op(state, s, 'p_return_too_much', 'POST', f"/api/inventory/consumptions/{ids['use1']}/return", {'return_date': '2026-11-04',
       'items': [{'line_index': 0, 'quantity': 56}], 'reason': 'B9 probe over-return'}, expected=(409,))
    op(state, s, 'p_adjust_below_zero', 'POST', '/api/inventory/adjustment', {'adjustment_date': '2026-11-04', 'site_id': SITE_A,
       'adjustment_type': 'decrease', 'items': [line(stl, 9999)], 'remarks': 'B9 probe'}, expected=(409,))
    op(state, s, 'p_count_twice', 'POST', f"/api/stock-count/sessions/{ids['count_b']}/approve", {'approve': True}, expected=(400,))
    viewer_b = login_session('FU1750', '9017532603')
    op(state, viewer_b, 'p_viewer_b_uses_site_a', 'POST', '/api/inventory/consumption', {'consumption_date': '2026-11-04', 'site_id': SITE_A,
       'work_description': 'B9 probe', 'items': [line(cem, 1)]}, expected=(403,))
    reader = login_session('FU1750', '9017532604')
    op(state, reader, 'p_reader_grn', 'POST', '/api/inventory/grn', {'grn_date': '2026-11-04', 'site_id': SITE_A, 'party_id': ids['ct'],
       'remarks': 'B9 probe', 'items': [line(cem, 1, 380)]}, expected=(403,))
    op(state, reader, 'p_reader_reorder', 'PUT', f"/api/inventory/stock/{ids['stock_a_cement']}/reorder?min_stock=1&reorder_level=1", {}, expected=(403,))
    op(state, reader, 'p_reader_count', 'POST', '/api/stock-count/sessions', {'site_id': SITE_A, 'count_date': '2026-11-04',
       'items': [{'item_id': cem['id'], 'item_name': cem['name'], 'unit': cem['unit'], 'physical_qty': 1}]}, expected=(403,))


def main():
    JOURNAL.parent.mkdir(parents=True, exist_ok=True)
    state = json.loads(JOURNAL.read_text()) if JOURNAL.exists() else {'company': 'FU1750', 'started_at': now()}
    s = login_session('FU1750', '9017532522')
    ids, items = journey(state, s)
    probes(state, s, ids, items)
    state['items'] = items
    state['finished_at'] = now()
    JOURNAL.write_text(json.dumps(state, indent=1))
    print('journey complete', json.dumps(ids, indent=1))


if __name__ == '__main__':
    main()
