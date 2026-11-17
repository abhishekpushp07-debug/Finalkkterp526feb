"""Batch11 Govt receipts / other income / tax / receivables — one complete 0→end journey on FU1750 through the app's own APIs (journaled, resumable).

Masters ("B11 TEST …"): bank with a dated opening 10,000; GST supplier (Site A); labour gang with TDS (Site B).
Bills: BT1 11,800 (line GST 1,800) · BT3 5,900 (header GST 900) · BT2 labour 20,000 with TDS 400.
Receipts: R1 Site A 1,00,000 (TDS 2,000 + GST 1,800 recoverable, retention 5,000 deferred, other 500 expensed, net 90,700);
R2 Site B 50,000 (TDS 1,000 expensed, retention 2,500 earned, net 46,500); R3 Site A 20,000 reversed on 05-Nov.
Settlements: R1 TDS collected 2,000 · R1 GST write-off 800 then reversed · R1 retention 5,000 collected · R2 retention 1,000 part collected.
Other income: 5 entries (cash / bank / both), OI4 edited 425.75 → 450.25, OI5 deleted (audit log only). Tax: GST bill 11,800 (GST 1,800),
labour bill 20,000 with TDS 400 remitted; supplier advance 3,200. Probes must write nothing. Cleanup after testing (user: "Test ke baad hata do").
"""
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session, BASE_URL  # noqa: E402

JOURNAL = Path('/app/test_reports/batch11/income_journey.json')
CID = 'ba520f66-00a8-4cb7-be9f-2a16f3841947'
SITE_A, SITE_B = '784cea58-f95f-4a1a-9ecb-b02c01269803', '773bec4c-ef2f-417a-a70d-353efdfb07d7'
COUNTED = ('govt_receipts', 'govt_receipt_events', 'other_income', 'bills', 'payments', 'parties', 'bank_accounts', 'opening_balances', 'audit_logs', 'business_commands')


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
    idem = hashlib.sha256(f'FU1750:batch11:{key}'.encode()).hexdigest()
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


def masters(state, s):
    ids = state.setdefault('ids', {})
    if 'bank' not in ids:
        ids['bank'] = op(state, s, 'bank', 'POST', '/api/bank-accounts', {'bank_name': 'B11 TEST Bank', 'account_name': 'B11 TEST Receipts',
                         'account_no': '175110001', 'ifsc_code': 'SBIN0001751', 'opening_balance': 0, 'opening_balance_date': '2026-10-20'})['response']['account']['id']
    if 'bank_opening' not in ids:
        ids['bank_opening'] = op(state, s, 'bank_opening', 'POST', '/api/opening-balances', {'kind': 'bank', 'entity_id': ids['bank'],
            'effective_date': '2026-10-20', 'amount': 10000, 'direction': 'credit', 'reference': 'B11 TEST bank opening',
            'notes': 'Isolated dated opening for the Batch11 journey'})['response']['entry']['id']
    op(state, s, 'bank_opening_post', 'POST', f"/api/opening-balances/{ids['bank_opening']}/post", {'confirmed': True})
    for key, name, ptype, code, site in (('gst', 'B11 TEST GST Supplier', 'supplier', 'B11GST', SITE_A),
                                         ('gang', 'B11 TEST TDS Gang', 'labour_contractor', 'B11GANG', SITE_B)):
        if key not in ids:
            ids[key] = op(state, s, f'party_{key}', 'POST', '/api/parties', {'party_type': ptype, 'name': name, 'code': code,
                          'assigned_site_id': site, 'opening_balance': 0, 'opening_balance_type': 'cr'})['response']['party']['id']
    JOURNAL.write_text(json.dumps(state, indent=1))
    return ids


def journey(state, s):
    ids = masters(state, s)
    bank = ids['bank']

    def receipt(key, day, site, ra, gross, net, cheque, **ded):
        if key not in ids:
            body = {'receipt_date': day, 'site_id': site, 'ra_bill_no': ra, 'gross_amount': gross, 'net_amount': net, 'payment_mode': 'neft',
                    'cheque_no': cheque, 'bank_account_id': bank, 'remarks': f'B11 TEST {key}', **ded}
            ids[key] = op(state, s, key, 'POST', '/api/govt-receipts', body)['response']['receipt']['id']
        return ids[key]

    def check(key, module, entry):
        if f'{key}_verify' not in state.get('operations', {}):
            data = op(state, s, f'{key}_open', 'POST', f'/api/checking/{module}/{ids[entry]}/open', {'page_session_id': f'B11 {key} review'})['response']
            time.sleep((data.get('remaining_seconds') or 0) + 1)
        op(state, s, f'{key}_verify', 'POST', f'/api/checking/{module}/{ids[entry]}/verify', {'checked_status': 'checked', 'checkbox_confirmed': True,
           'comment': f'B11 {key} checked', 'request_id': f'B11 {key} review'})

    def settle(key, rec, day, component, kind, amount, ref):
        if key not in ids:
            body = {'date': day, 'reason': f'B11 TEST {key}', 'reference': ref, 'component': component, 'kind': kind, 'amount': amount,
                    **({'bank_account_id': bank} if kind == 'collection' else {})}
            ids[key] = op(state, s, key, 'POST', f"/api/govt-receipts/{ids[rec]}/settlements", body)['response']['event']['id']
        return ids[key]

    def income(key, day, site, source, mode, cash, bank_amt, who):
        if key not in ids:
            body = {'site_id': site, 'income_source': source, 'received_from': who, 'income_date': day, 'payment_mode': mode, 'cash_amount': cash,
                    'bank_amount': bank_amt, 'bank_account_id': bank if bank_amt else None, 'reference_no': f'B11 {key}', 'remarks': f'B11 TEST {key}'}
            ids[key] = op(state, s, key, 'POST', '/api/other-income/entries', body)['response']['entry']['id']
        return ids[key]

    def bill(key, party, ptype, btype, site, day, lines, note, **extra):
        if key not in ids:
            sub = round(sum(x['amount'] for x in lines), 2)
            tax = round(sum(x.get('tax_amount', 0) for x in lines), 2)
            ids[key] = op(state, s, key, 'POST', '/api/bills', {'bill_date': day, 'bill_type': btype, 'party_id': party, 'party_type': ptype,
                          'site_id': site, 'line_items': lines, 'subtotal': sub, 'grand_total': round(sub + tax + extra.get('gst_amount', 0), 2), 'retention_amount': 0,
                          'withholding_amount': 0, 'remarks': note, **extra})['response']['bill']['id']
        return ids[key]

    def pay(key, party, ptype, site, day, value, allocations=()):
        if key not in ids:
            body = {'payment_date': day, 'payment_type': 'supplier', 'party_id': party, 'party_type': ptype, 'site_id': site,
                    'bank_account_id': bank, 'is_cash': False, 'amount': value, 'reference_no': f'B11 {key}', 'remarks': f'B11 TEST {key}'}
            if allocations:
                body['allocations'] = [{'bill_id': ids[b], 'amount': a, 'allocation_date': day} for b, a in allocations]
            ids[key] = op(state, s, key, 'POST', '/api/payments', body)['response']['payment']['id']
        return ids[key]

    receipt('r1', '2026-10-24', SITE_A, 'RA-B11-01', 100000, 90700, 'B11-NEFT-R1', expected_amount=120000, tds_deduction=2000, tds_treatment='recoverable',
            gst_deduction=1800, gst_treatment='recoverable', retention_deduction=5000, retention_basis='deferred', other_deduction=500, other_treatment='expense')
    income('oi1', '2026-10-24', SITE_A, 'Service Income', 'cash', 1500, 0, 'B11 TEST Client A')
    bill('bt1', ids['gst'], 'supplier', 'supplier_bill', SITE_A, '2026-10-25',
         [{'item_name': 'B11 TEST cement supply', 'track_inventory': False, 'quantity': 10, 'rate': 1000, 'amount': 10000, 'tax_percent': 18,
           'tax_amount': 1800, 'total_amount': 11800}], 'B11 TEST GST purchase bill (line GST)')
    receipt('r2', '2026-10-31', SITE_B, 'RA-B11-02', 50000, 46500, 'B11-NEFT-R2', tds_deduction=1000, tds_treatment='expense',
            retention_deduction=2500, retention_basis='earned')
    income('oi2', '2026-10-31', SITE_B, 'Rental Income', 'bank', 0, 2500, 'B11 TEST Tenant')
    receipt('r3', '2026-11-01', SITE_A, 'RA-B11-03', 20000, 20000, 'B11-NEFT-R3')
    income('oi3', '2026-11-01', SITE_A, 'Commission Received', 'both', 300.5, 700.25, 'B11 TEST Agent')
    bill('bt2', ids['gang'], 'labour_contractor', 'labour_bill', SITE_B, '2026-11-02',
         [{'item_name': 'B11 TEST shuttering labour', 'track_inventory': False, 'quantity': 1, 'rate': 20000, 'amount': 20000, 'total_amount': 20000}],
         'B11 TEST labour bill with TDS', withholding_amount=400)
    check('r1_check', 'govt_receipts', 'r1')
    check('r2_check', 'govt_receipts', 'r2')
    check('r3_check', 'govt_receipts', 'r3')
    settle('s1', 'r1', '2026-11-03', 'tds', 'collection', 2000, 'B11-TDS-26AS')
    settle('s2', 'r1', '2026-11-04', 'gst', 'writeoff', 800, 'B11-GST-WO')
    if 'rv3' not in ids:
        ids['rv3'] = op(state, s, 'rv3', 'POST', f"/api/govt-receipts/{ids['r3']}/reverse",
                        {'date': '2026-11-05', 'reason': 'B11 TEST receipt credited twice by bank', 'reference': 'B11-R3-REV'})['response']['event']['id']
    income('oi4', '2026-11-05', SITE_B, 'Scrap Sale', 'cash', 425.75, 0, 'B11 TEST Scrap Dealer')
    income('oi5', '2026-11-06', SITE_A, 'Other', 'cash', 999, 0, 'B11 TEST wrong entry')
    op(state, s, 'oi4_edit', 'PUT', f"/api/other-income/entries/{ids['oi4']}", {'cash_amount': 450.25, 'remarks': 'B11 TEST oi4 corrected weight'})
    op(state, s, 'oi5_delete', 'DELETE', f"/api/other-income/entries/{ids['oi5']}", None)
    check('bt2_check', 'bills', 'bt2')
    op(state, s, 'rem1b', 'POST', f"/api/supplier-settlements/bills/{ids['bt2']}/withholding-remittances", {'effective_date': '2026-11-07', 'amount': 400,
       'reason': 'B11 TEST TDS deposited for gang bill', 'bank_account_id': bank, 'reference': 'B11-TDS-CHALLAN'})
    pay('pa1', ids['gst'], 'supplier', SITE_A, '2026-11-08', 15000, [('bt1', 11800)])
    pay('pa2', ids['gang'], 'labour_contractor', SITE_B, '2026-11-09', 19600, [('bt2', 19600)])
    settle('s3', 'r1', '2026-11-10', 'retention', 'collection', 5000, 'B11-RET-REL')
    bill('bt3', ids['gst'], 'supplier', 'supplier_bill', SITE_A, '2026-11-11',
         [{'item_name': 'B11 TEST sand supply', 'track_inventory': False, 'quantity': 5, 'rate': 1000, 'amount': 5000, 'total_amount': 5000}],
         'B11 TEST GST purchase bill (header GST)', gst_amount=900)
    if 's4' not in ids:
        ids['s4'] = op(state, s, 's4', 'POST', f"/api/govt-receipts/{ids['r1']}/events/{ids['s2']}/reverse",
                       {'date': '2026-11-12', 'reason': 'B11 TEST GST write-off was wrong, still claimable', 'reference': 'B11-GST-WO-REV'})['response']['event']['id']
    settle('s5', 'r2', '2026-11-14', 'retention', 'collection', 1000, 'B11-RET2-PART')
    return ids


def probes(state, s, ids):
    bank = ids['bank']
    base = {'payment_mode': 'neft', 'bank_account_id': bank, 'remarks': 'B11 TEST probe'}
    op(state, s, 'x_over_settle', 'POST', f"/api/govt-receipts/{ids['r1']}/settlements", {'date': '2026-11-15', 'reason': 'B11 probe over settle',
       'reference': 'B11-X1', 'component': 'tds', 'kind': 'collection', 'amount': 1, 'bank_account_id': bank}, expected=(409,))
    op(state, s, 'x_backdated', 'POST', f"/api/govt-receipts/{ids['r1']}/settlements", {'date': '2026-11-01', 'reason': 'B11 probe backdated',
       'reference': 'B11-X2', 'component': 'gst', 'kind': 'collection', 'amount': 100, 'bank_account_id': bank}, expected=(409,))
    op(state, s, 'x_reverse_twice', 'POST', f"/api/govt-receipts/{ids['r3']}/reverse", {'date': '2026-11-15', 'reason': 'B11 probe reverse again',
       'reference': 'B11-X3'}, expected=(409,))
    op(state, s, 'x_net_mismatch', 'POST', '/api/govt-receipts', {**base, 'receipt_date': '2026-11-15', 'site_id': SITE_A, 'gross_amount': 1000,
       'tds_deduction': 10, 'net_amount': 1000, 'cheque_no': 'B11-X4'}, expected=(422,))
    op(state, s, 'x_dup_cheque', 'POST', '/api/govt-receipts', {**base, 'receipt_date': '2026-11-15', 'site_id': SITE_A, 'gross_amount': 1000,
       'net_amount': 1000, 'cheque_no': 'B11-NEFT-R1'}, expected=(409,))
    op(state, s, 'x_oi_zero', 'POST', '/api/other-income/entries', {'site_id': SITE_A, 'income_source': 'Other', 'income_date': '2026-11-15',
       'payment_mode': 'cash', 'cash_amount': 0, 'bank_amount': 0, 'remarks': 'B11 TEST probe'}, expected=(400, 422))
    viewer_b = login_session('FU1750', '9017532603')
    op(state, viewer_b, 'x_viewer_b_receipt_a', 'POST', '/api/govt-receipts', {**base, 'receipt_date': '2026-11-15', 'site_id': SITE_A, 'gross_amount': 1,
       'net_amount': 1, 'cheque_no': 'B11-X5'}, expected=(403,))
    op(state, viewer_b, 'x_viewer_b_oi_delete_a', 'DELETE', f"/api/other-income/entries/{ids['oi1']}", None, expected=(403, 404))
    reader = login_session('FU1750', '9017532604')
    op(state, reader, 'x_reader_oi', 'POST', '/api/other-income/entries', {'site_id': SITE_A, 'income_source': 'Other', 'income_date': '2026-11-15',
       'payment_mode': 'cash', 'cash_amount': 1, 'bank_amount': 0, 'remarks': 'B11 TEST probe'}, expected=(403,))
    op(state, reader, 'x_reader_oi_delete', 'DELETE', f"/api/other-income/entries/{ids['oi1']}", None, expected=(403,))


def main():
    JOURNAL.parent.mkdir(parents=True, exist_ok=True)
    state = json.loads(JOURNAL.read_text()) if JOURNAL.exists() else {'company': 'FU1750', 'started_at': now()}
    s = login_session('FU1750', '9017532522')
    if 'pre_counts' not in state:
        env = dotenv_values('/app/backend/.env')
        db = MongoClient(env['MONGO_URL'])[env['DB_NAME']]
        state['pre_counts'] = {c: db[c].count_documents({'company_id': CID}) for c in COUNTED}
        state['factory_before'] = get(s, '/api/roznamcha/factory-cash')['balance']
    ids = journey(state, s)
    probes(state, s, ids)
    state['factory_after'] = get(s, '/api/roznamcha/factory-cash')['balance']
    state['finished_at'] = now()
    JOURNAL.write_text(json.dumps(state, indent=1))
    print('journey complete', json.dumps(ids, indent=1))


if __name__ == '__main__':
    main()
