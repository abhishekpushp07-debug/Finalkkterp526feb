"""Government + Bank party journeys entered through the app's own APIs (same payloads as the app screens).

User rule (2026-11-15): Government/Bank parties settle like suppliers — cost is the bill only; every payment
(linked, opening or advance) only settles the party ledger. Only complete 0→end journeys in FU1750.
Government "B7 Govt Mining Office" (Site A): dated opening 200 → paid; royalty bill 1000 (A, checked) paid
700 + mistaken 50 (cancelled) + 300; cess bill 300.50 (B) paid 150.25 Factory cash + 150.25 bank; advance 25
(B) later used by an inspection demand bill 25. Bank "B7 Bank Charges Desk" (Site B): dated opening 40;
BG commission bill 118 (B) + opening paid by one 158 payment; processing bill 59 (A) paid in Factory cash;
mistaken 10 cancelled the same day. Probes (cross-site allocation, cash beyond Factory cash) write nothing.
Expected final: both party ledgers 0.00; B7 bank 3466.75; Factory Cash Wallet 786.75.
Every mutation is journaled with a stable Idempotency-Key, so a re-run never duplicates. NEVER edit payloads.
"""
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session, BASE_URL  # noqa: E402

JOURNAL = Path('/app/test_reports/govtbank/govt_bank_journey.json')
SITE_A = '784cea58-f95f-4a1a-9ecb-b02c01269803'
SITE_B = '773bec4c-ef2f-417a-a70d-353efdfb07d7'
FACTORY_W = 'c2db6549-6af2-494c-b327-79293f78bbab'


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
    idem = hashlib.sha256(f'FU1750:govtbank:{key}'.encode()).hexdigest()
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


def get(s, path, params=None):
    r = s.get(f'{BASE_URL}{path}', params=params, timeout=120)
    assert r.status_code == 200, f'{path}: {r.status_code} {r.text[:200]}'
    return r.json()


def main():
    state = json.loads(JOURNAL.read_text()) if JOURNAL.exists() else {'started_at': now(), 'ids': {}}
    ids = state['ids']
    s = login_session('FU1750', '9017532522')
    if 'factory_before' not in state:
        state['factory_before'] = get(s, '/api/roznamcha/factory-cash')['balance']

    # Masters: the app's own bill/payment type masters, bank account and parties
    have_bt = {b['code'] for b in get(s, '/api/bill-types')['bill_types']}
    for code, label, pt in (('government_bill', 'Government Bill', 'government'), ('bank_charges_bill', 'Bank Charges Bill', 'bank')):
        if code not in have_bt:
            op(state, s, f'bill-type-{code}', 'POST', '/api/bill-types', {'code': code, 'label': label, 'party_type_code': pt})
    have_pt = {p['code'] for p in get(s, '/api/payment-types')['payment_types']}
    for code, name, pt in (('govt_fee', 'Government Fee', 'government'), ('bank_charges', 'Bank Charges', 'bank')):
        if code not in have_pt:
            op(state, s, f'payment-type-{code}', 'POST', '/api/payment-types', {'name': name, 'code': code, 'applicable_party_types': [pt],
                                                                                'description': 'B7 Govt/Bank settlement payment'})
    if 'bank' not in ids:
        row = op(state, s, 'bank-create', 'POST', '/api/bank-accounts', {'bank_name': 'B7 GovtBank Bank', 'account_name': 'B7 GovtBank',
                 'account_no': '175700001', 'ifsc_code': 'SBIN0001757', 'opening_balance': 0, 'opening_balance_date': '2026-09-14'})
        ids['bank'] = row['response']['account']['id']
    if 'bank_opening' not in ids:
        row = op(state, s, 'bank-opening', 'POST', '/api/opening-balances', {'kind': 'bank', 'entity_id': ids['bank'], 'effective_date': '2026-09-14',
                 'amount': 5000, 'direction': 'credit', 'reference': 'B7 GovtBank bank opening', 'notes': 'Isolated dated opening for Govt/Bank journeys'})
        ids['bank_opening'] = row['response']['entry']['id']
    op(state, s, 'bank-opening-post', 'POST', f"/api/opening-balances/{ids['bank_opening']}/post", {'confirmed': True})
    for key, name, ptype, code, site in (('govt', 'B7 Govt Mining Office', 'government', 'B7GOVT', SITE_A),
                                         ('bankp', 'B7 Bank Charges Desk', 'bank', 'B7BANKP', SITE_B)):
        if key not in ids:
            row = op(state, s, f'{key}-party', 'POST', '/api/parties', {'party_type': ptype, 'name': name, 'code': code,
                     'assigned_site_id': site, 'opening_balance': 0, 'opening_balance_type': 'cr'})
            ids[key] = row['response']['party']['id']
    JOURNAL.write_text(json.dumps(state, indent=1))

    def opening(key, party, site, date, amount, note):
        if f'{key}_opening' not in ids:
            row = op(state, s, f'{key}-opening', 'POST', '/api/opening-balances', {'kind': 'party', 'entity_id': party, 'site_id': site,
                     'effective_date': date, 'amount': amount, 'direction': 'credit', 'reference': f'B7 {key} opening dues', 'notes': note})
            ids[f'{key}_opening'] = row['response']['entry']['id']
        op(state, s, f'{key}-opening-post', 'POST', f"/api/opening-balances/{ids[f'{key}_opening']}/post", {'confirmed': True})

    def bill(key, party, ptype, btype, site, date, value, text):
        if key not in ids:
            body = {'bill_date': date, 'bill_type': btype, 'party_id': party, 'party_type': ptype, 'site_id': site,
                    'line_items': [{'item_name': text, 'track_inventory': False, 'quantity': 1, 'rate': value, 'amount': value, 'total_amount': value}],
                    'subtotal': value, 'grand_total': value, 'retention_amount': 0, 'withholding_amount': 0, 'remarks': f'B7 {key}'}
            ids[key] = op(state, s, key, 'POST', '/api/bills', body)['response']['bill']['id']
        return ids[key]

    def pay(key, party, ptype, ptcode, site, date, value, bill_id=None, cash=False, expected=(200,), contains=None):
        body = {'payment_date': date, 'payment_type': ptcode, 'party_id': party, 'party_type': ptype, 'site_id': site,
                'bank_account_id': None if cash else ids['bank'], 'is_cash': cash,
                'amount': value, 'reference_no': f'B7 {key}', 'remarks': f'B7 {key}'}
        if bill_id:
            body['allocations'] = [{'bill_id': bill_id, 'amount': value if isinstance(bill_id, str) else None, 'allocation_date': date}]
        row = op(state, s, key, 'POST', '/api/payments', body, expected, contains)
        if row['status'] == 'success':
            ids[key] = row['response']['payment']['id']
        return row

    def alloc_pay(key, party, ptype, ptcode, site, date, value, allocations, cash=False):
        body = {'payment_date': date, 'payment_type': ptcode, 'party_id': party, 'party_type': ptype, 'site_id': site,
                'bank_account_id': None if cash else ids['bank'], 'is_cash': cash,
                'amount': value, 'reference_no': f'B7 {key}', 'remarks': f'B7 {key}',
                'allocations': [{'bill_id': b, 'amount': a, 'allocation_date': date} for b, a in allocations]}
        ids[key] = op(state, s, key, 'POST', '/api/payments', body)['response']['payment']['id']

    def cancel(key, payment_key, date, reason):
        op(state, s, key, 'POST', f"/api/payments/{ids[payment_key]}/reverse", {'reversal_date': date, 'reason': reason})

    G, K = ids['govt'], ids['bankp']
    # ── Government journey ──
    opening('govt', G, SITE_A, '2026-09-14', 200, 'Royalty dues carried from before cutover')
    pay('g-pay-opening', G, 'government', 'govt_fee', SITE_A, '2026-09-15', 200)
    g1 = bill('g-bill-royalty', G, 'government', 'government_bill', SITE_A, '2026-09-16', 1000, 'Mining royalty demand')
    g2 = bill('g-bill-cess', G, 'government', 'government_bill', SITE_B, '2026-09-17', 300.50, 'Labour cess demand')
    if 'g-royalty-verify' not in state.get('operations', {}):
        data = op(state, s, 'g-royalty-open', 'POST', f'/api/checking/bills/{g1}/open', {'page_session_id': 'B7 govt royalty review'})['response']
        time.sleep((data.get('remaining_seconds') or 0) + 1)
    op(state, s, 'g-royalty-verify', 'POST', f'/api/checking/bills/{g1}/verify', {'checked_status': 'checked', 'checkbox_confirmed': True,
       'comment': 'B7 royalty demand checked', 'request_id': 'B7 govt royalty review'})
    alloc_pay('g-pay-700', G, 'government', 'govt_fee', SITE_A, '2026-09-18', 700, [(g1, 700)])
    pay('g-probe-cross-site', G, 'government', 'govt_fee', SITE_A, '2026-09-18', 10, g2, expected=(409,))
    pay('g-probe-cash-short', G, 'government', 'govt_fee', SITE_B, '2026-09-19', 5000, cash=True, expected=(409,), contains='Factory Cash Wallet')
    alloc_pay('g-pay-cash', G, 'government', 'govt_fee', SITE_B, '2026-09-19', 150.25, [(g2, 150.25)], cash=True)
    alloc_pay('g-pay-mistake', G, 'government', 'govt_fee', SITE_A, '2026-09-20', 50, [(g1, 50)])
    cancel('g-cancel-mistake', 'g-pay-mistake', '2026-09-21', 'B7 entered twice by mistake')
    alloc_pay('g-pay-300', G, 'government', 'govt_fee', SITE_A, '2026-09-22', 300, [(g1, 300)])
    alloc_pay('g-pay-cess-rest', G, 'government', 'govt_fee', SITE_B, '2026-09-23', 150.25, [(g2, 150.25)])
    pay('g-advance', G, 'government', 'govt_fee', SITE_B, '2026-09-24', 25)
    g3 = bill('g-bill-inspection', G, 'government', 'government_bill', SITE_B, '2026-09-25', 25, 'Inspection fee demand')
    advance_body = dict(state['operations']['g-advance']['request'])
    advance_body.update(allocations=[{'bill_id': g3, 'amount': 25, 'allocation_date': '2026-09-25'}],
                        correction_reason='B7 use the advance against the inspection demand')
    op(state, s, 'g-advance-use', 'PUT', f"/api/payments/{ids['g-advance']}", advance_body)

    # ── Bank party journey ──
    opening('bankp', K, SITE_B, '2026-09-14', 40, 'BG commission due from before cutover')
    k1 = bill('k-bill-bg', K, 'bank', 'bank_charges_bill', SITE_B, '2026-09-16', 118, 'BG commission Q3')
    alloc_pay('k-pay-158', K, 'bank', 'bank_charges', SITE_B, '2026-09-18', 158, [(k1, 118)])
    k2 = bill('k-bill-processing', K, 'bank', 'bank_charges_bill', SITE_A, '2026-09-20', 59, 'Loan processing charges')
    alloc_pay('k-pay-cash', K, 'bank', 'bank_charges', SITE_A, '2026-09-21', 59, [(k2, 59)], cash=True)
    pay('k-pay-mistake', K, 'bank', 'bank_charges', SITE_B, '2026-09-22', 10)
    cancel('k-cancel-mistake', 'k-pay-mistake', '2026-09-22', 'B7 wrong party chosen')

    state['finished_at'] = now()
    state['final'] = {
        'govt_ledger': get(s, f'/api/ledgers/{G}')['summary']['closing_balance'],
        'bank_party_ledger': get(s, f'/api/ledgers/{K}')['summary']['closing_balance'],
        'factory_cash': get(s, '/api/roznamcha/factory-cash')['balance'],
    }
    JOURNAL.write_text(json.dumps(state, indent=1))
    print('FINAL', state['final'])


if __name__ == '__main__':
    main()
