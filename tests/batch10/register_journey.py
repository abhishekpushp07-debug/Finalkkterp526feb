"""Batch10 Registers — one complete 0→end bills/challans/GRN/payments journey on FU1750 through the app's own APIs (journaled, resumable).

Masters (all named "B10 TEST …"): bank with a dated opening, two suppliers (Site A / Site B), one labour contractor, two items.
Challans: C1 Site A delivery invoiced in two parts (partly billed at 31-Oct, fully billed from 05-Nov); C2 Site B dated 31-Oct
with discount + GST invoiced 01-Nov (month edge); C3 Site A left unbilled. Direct bills: B4 Site B with line GST + transport (stock
bill receipt), B5 labour bill with retention + TDS. Payments: bank / cash / advance / partial / a wrong payment cancelled (minus row),
two checked entries, a direct GRN. Probes must write nothing. Test data is KEPT (user: "Rehne do").
Expected (B10 parties only): bills 46,271.72 · challans 26,750.00 · payments gross 29,900.65, reversal −2,000.00, net 27,900.65
(cash 200.65, bank 27,700.00) · Factory Cash −200.65.
"""
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session, BASE_URL  # noqa: E402

JOURNAL = Path('/app/test_reports/batch10/register_journey.json')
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
    idem = hashlib.sha256(f'FU1750:batch10:{key}'.encode()).hexdigest()
    row = row or {'op_key': key, 'method': method, 'path': path, 'request': body, 'payload_hash': digest, 'idempotency_key': idem, 'attempts': []}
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


def get(s, path):
    r = s.get(f'{BASE_URL}{path}', timeout=60)
    assert r.status_code == 200, f'{path}: {r.status_code} {r.text[:200]}'
    return r.json()


def line(item, qty, rate, tax=None):
    row = {'item_id': item['id'], 'item_name': item['name'], 'unit': item['unit'], 'quantity': qty, 'rate': rate, 'amount': round(qty * rate, 2)}
    if tax is not None:
        t = round(row['amount'] * tax / 100, 2)
        row.update(tax_percent=tax, tax_amount=t, total_amount=round(row['amount'] + t, 2), track_inventory=True)
    return row


def masters(state, s):
    ids = state.setdefault('ids', {})
    op(state, s, 'unit_ltr', 'POST', '/api/masters/units', {'name': 'B10 Litre', 'symbol': 'b10ltr', 'unit_type': 'volume'})
    if 'bank' not in ids:
        ids['bank'] = op(state, s, 'bank', 'POST', '/api/bank-accounts', {'bank_name': 'B10 TEST Bank', 'account_name': 'B10 TEST Registers',
                         'account_no': '175100001', 'ifsc_code': 'SBIN0001751', 'opening_balance': 0, 'opening_balance_date': '2026-10-20'})['response']['account']['id']
    if 'bank_opening' not in ids:
        ids['bank_opening'] = op(state, s, 'bank_opening', 'POST', '/api/opening-balances', {'kind': 'bank', 'entity_id': ids['bank'],
            'effective_date': '2026-10-20', 'amount': 60000, 'direction': 'credit', 'reference': 'B10 TEST bank opening',
            'notes': 'Isolated dated opening for the Batch10 register journey'})['response']['entry']['id']
    op(state, s, 'bank_opening_post', 'POST', f"/api/opening-balances/{ids['bank_opening']}/post", {'confirmed': True})
    for key, name, ptype, code, site in (('sand', 'B10 TEST Sand Supplier', 'supplier', 'B10SAND', SITE_A),
                                         ('paint', 'B10 TEST Paint Supplier', 'supplier', 'B10PANT', SITE_B),
                                         ('gang', 'B10 TEST Labour Gang', 'labour_contractor', 'B10GANG', SITE_A)):
        if key not in ids:
            ids[key] = op(state, s, f'party_{key}', 'POST', '/api/parties', {'party_type': ptype, 'name': name, 'code': code,
                          'assigned_site_id': site, 'opening_balance': 0, 'opening_balance_type': 'cr'})['response']['party']['id']
    items = state.setdefault('items', {})
    for key, name, unit, code in (('sand', 'B10 TEST Sand', 'bag', 'B10-SND'), ('paint', 'B10 TEST Paint', 'b10ltr', 'B10-PNT')):
        if key not in items:
            item = op(state, s, f'item_{key}', 'POST', '/api/items', {'name': name, 'unit': unit, 'code': code})['response']['item']
            items[key] = {'id': item['id'], 'name': item['name'], 'unit': unit}
    JOURNAL.write_text(json.dumps(state, indent=1))
    return ids, items


def journey(state, s):
    ids, it = masters(state, s)
    sand, paint = it['sand'], it['paint']

    def challan(key, party, site, day, lines, note, **charges):
        if key not in ids:
            sub = round(sum(x['amount'] for x in lines), 2)
            grand = round(sub - charges.get('discount_amount', 0) + charges.get('transport_charge', 0) + charges.get('gst_amount', 0), 2)
            ids[key] = op(state, s, key, 'POST', '/api/challans', {'challan_date': day, 'site_id': site, 'party_id': party, 'party_type': 'supplier',
                          'line_items': lines, **charges, 'grand_total': grand, 'remarks': note})['response']['challan']['id']
        return ids[key]

    def invoice(key, challan_key, day, qty=None):
        body = {'bill_date': day, **({'quantities': [{'line_index': 0, 'quantity': qty}]} if qty else {})}
        if key not in ids:
            ids[key] = op(state, s, key, 'POST', f"/api/challans/{ids[challan_key]}/convert-to-bill", body)['response']['bill']['id']
        return ids[key]

    def bill(key, party, ptype, btype, site, day, lines, note, **extra):
        if key not in ids:
            sub = round(sum(x['amount'] for x in lines), 2)
            tax = round(sum(x.get('tax_amount', 0) for x in lines), 2)
            grand = round(sub + tax + extra.get('transport_charge', 0), 2)
            ids[key] = op(state, s, key, 'POST', '/api/bills', {'bill_date': day, 'bill_type': btype, 'party_id': party, 'party_type': ptype,
                          'site_id': site, 'line_items': lines, 'subtotal': sub, 'grand_total': grand, 'retention_amount': 0,
                          'withholding_amount': 0, 'remarks': note, **extra})['response']['bill']['id']
        return ids[key]

    def pay(key, party, ptype, site, day, value, allocations=(), cash=False):
        if key not in ids:
            body = {'payment_date': day, 'payment_type': 'supplier', 'party_id': party, 'party_type': ptype, 'site_id': site,
                    'bank_account_id': None if cash else ids['bank'], 'is_cash': cash, 'amount': value,
                    'reference_no': f'B10 {key}', 'remarks': f'B10 TEST {key}'}
            if allocations:
                body['allocations'] = [{'bill_id': ids[b], 'amount': a, 'allocation_date': day} for b, a in allocations]
            ids[key] = op(state, s, key, 'POST', '/api/payments', body)['response']['payment']['id']
        return ids[key]

    def check(key, module, entry):
        if f'{key}_verify' not in state.get('operations', {}):
            data = op(state, s, f'{key}_open', 'POST', f'/api/checking/{module}/{ids[entry]}/open', {'page_session_id': f'B10 {key} review'})['response']
            time.sleep((data.get('remaining_seconds') or 0) + 1)
        op(state, s, f'{key}_verify', 'POST', f'/api/checking/{module}/{ids[entry]}/verify', {'checked_status': 'checked', 'checkbox_confirmed': True,
           'comment': f'B10 {key} checked', 'request_id': f'B10 {key} review'})

    S, P, G = ids['sand'], ids['paint'], ids['gang']
    challan('c1', S, SITE_A, '2026-10-24', [line(sand, 200, 45.5)], 'B10 TEST sand delivery Site A (two invoices)', transport_charge=600)
    op(state, s, 'c1_approve', 'POST', f"/api/challans/{ids['c1']}/approve", {})
    invoice('b1', 'c1', '2026-10-28', 120)
    challan('c2', P, SITE_B, '2026-10-31', [line(paint, 40, 312.75)], 'B10 TEST paint delivery Site B (month end)', discount_amount=10, gst_amount=2250)
    op(state, s, 'c2_approve', 'POST', f"/api/challans/{ids['c2']}/approve", {})
    invoice('b3', 'c2', '2026-11-01')
    pay('p1', S, 'supplier', SITE_A, '2026-11-02', 5820, [('b1', 5820)])
    bill('b4', P, 'supplier', 'supplier_bill', SITE_B, '2026-11-03', [line(paint, 10, 315.4, tax=18)], 'B10 TEST paint direct bill Site B', transport_charge=100)
    pay('p2', P, 'supplier', SITE_B, '2026-11-04', 10000, [('b3', 10000)])
    invoice('b2', 'c1', '2026-11-05')
    bill('b5', G, 'labour_contractor', 'labour_bill', SITE_A, '2026-11-06',
         [{'item_name': 'B10 TEST plastering labour', 'track_inventory': False, 'quantity': 1, 'rate': 18000, 'amount': 18000, 'total_amount': 18000}],
         'B10 TEST labour bill with retention and TDS', retention_amount=900, withholding_amount=180)
    pay('p3', S, 'supplier', SITE_A, '2026-11-07', 125.4, cash=True)
    pay('p4', G, 'labour_contractor', SITE_A, '2026-11-08', 8000, [('b5', 8000)])
    pay('p5', P, 'supplier', SITE_B, '2026-11-09', 2000)
    challan('c3', S, SITE_A, '2026-11-10', [line(sand, 50, 46)], 'B10 TEST sand delivery Site A (not billed yet)')
    op(state, s, 'p5_cancel', 'POST', f"/api/payments/{ids['p5']}/reverse", {'reversal_date': '2026-11-11', 'reason': 'B10 TEST paid to the wrong account'})
    pay('p6', S, 'supplier', SITE_A, '2026-11-12', 3880, [('b2', 3880)])
    pay('p7', P, 'supplier', SITE_B, '2026-11-13', 75.25, [('b4', 75.25)], cash=True)
    op(state, s, 'grn_paint_b', 'POST', '/api/inventory/grn', {'grn_date': '2026-11-14', 'site_id': SITE_B, 'party_id': P,
       'remarks': 'B10 TEST direct GRN paint Site B', 'items': [line(paint, 5, 310)]})
    check('p1_check', 'payments', 'p1')
    check('b1_check', 'bills', 'b1')
    return ids, it


def probes(state, s, ids, it):
    S, P = ids['sand'], ids['paint']
    base = {'payment_type': 'supplier', 'party_type': 'supplier', 'reference_no': 'B10 probe', 'remarks': 'B10 TEST probe'}
    op(state, s, 'x_cash_short', 'POST', '/api/payments', {**base, 'payment_date': '2026-11-15', 'party_id': S, 'site_id': SITE_A,
       'is_cash': True, 'bank_account_id': None, 'amount': 5000}, expected=(409,), contains='Factory Cash Wallet')
    op(state, s, 'x_over_allocate', 'POST', '/api/payments', {**base, 'payment_date': '2026-11-15', 'party_id': P, 'site_id': SITE_B,
       'is_cash': False, 'bank_account_id': ids['bank'], 'amount': 9999, 'allocations': [{'bill_id': ids['b3'], 'amount': 9999,
       'allocation_date': '2026-11-15'}]}, expected=(400, 409, 422))
    op(state, s, 'x_cross_site', 'POST', '/api/payments', {**base, 'payment_date': '2026-11-15', 'party_id': P, 'site_id': SITE_A,
       'is_cash': False, 'bank_account_id': ids['bank'], 'amount': 10, 'allocations': [{'bill_id': ids['b3'], 'amount': 10,
       'allocation_date': '2026-11-15'}]}, expected=(400, 409, 422))
    op(state, s, 'x_invoice_unapproved', 'POST', f"/api/challans/{ids['c3']}/convert-to-bill", {'bill_date': '2026-11-15'}, expected=(400,))
    op(state, s, 'x_invoice_again', 'POST', f"/api/challans/{ids['c1']}/convert-to-bill", {'bill_date': '2026-11-15'}, expected=(400, 409))
    op(state, s, 'x_reverse_backdated', 'POST', f"/api/payments/{ids['p1']}/reverse", {'reversal_date': '2026-11-01', 'reason': 'B10 probe reverse'},
       expected=(400,))
    op(state, s, 'x_zero_payment', 'POST', '/api/payments', {**base, 'payment_date': '2026-11-15', 'party_id': S, 'site_id': SITE_A,
       'is_cash': False, 'bank_account_id': ids['bank'], 'amount': 0}, expected=(400, 422))
    viewer_b = login_session('FU1750', '9017532603')
    op(state, viewer_b, 'x_viewer_b_pays_a', 'POST', '/api/payments', {**base, 'payment_date': '2026-11-15', 'party_id': S, 'site_id': SITE_A,
       'is_cash': False, 'bank_account_id': ids['bank'], 'amount': 1}, expected=(403,))
    reader = login_session('FU1750', '9017532604')
    op(state, reader, 'x_reader_bill', 'POST', '/api/bills', {'bill_date': '2026-11-15', 'bill_type': 'supplier_bill', 'party_id': S,
       'party_type': 'supplier', 'site_id': SITE_A, 'line_items': [{'item_name': 'B10 probe', 'quantity': 1, 'rate': 1, 'amount': 1,
       'total_amount': 1, 'track_inventory': False}], 'subtotal': 1, 'grand_total': 1, 'remarks': 'B10 TEST probe'}, expected=(403,))


def main():
    JOURNAL.parent.mkdir(parents=True, exist_ok=True)
    state = json.loads(JOURNAL.read_text()) if JOURNAL.exists() else {'company': 'FU1750', 'started_at': now()}
    s = login_session('FU1750', '9017532522')
    if 'factory_before' not in state:
        state['factory_before'] = get(s, '/api/roznamcha/factory-cash')['balance']
    ids, items = journey(state, s)
    probes(state, s, ids, items)
    state['factory_after'] = get(s, '/api/roznamcha/factory-cash')['balance']
    state['finished_at'] = now()
    JOURNAL.write_text(json.dumps(state, indent=1))
    print('journey complete', state['factory_before'], '->', state['factory_after'], json.dumps(ids, indent=1))


if __name__ == '__main__':
    main()
