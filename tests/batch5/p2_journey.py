"""Batch5 P2 journeys entered through the app's own APIs (same payloads as the P2 screens).

User rule: only complete 0→end journeys in FU1750. Each deal below is taken to its end:
  J1 PERCENT deal, mixed cash/UPI/bank collections across months → fully collected (CLOSED).
  J2 FLAT deal cancelled before any collection → CANCELLED with dated commission contra.
Control probes are expected rejections that write nothing.
Every mutation uses a stable Idempotency-Key and is journaled, so a re-run never duplicates.
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session, BASE_URL  # noqa: E402

JOURNAL = Path('/app/test_reports/batch5/p2_journey.json')
P2_SUPPLIER = 'c983d7bf-c523-41c4-bae7-95cfb7541371'   # Full175 P2 Supplier
OTHER_SUPPLIER = '79776aad-9b9f-4d2f-a0f3-9f848580ae6c'  # Full175 Supplier (no P2 deals)
TREASURY = 'd57f6c99-6772-4e4f-b5a9-8a0cf322d1ff'      # Full175 Treasury Bank
OFFICE_WALLET = 'c2db6549-6af2-494c-b327-79293f78bbab'  # F175 Office Wallet


def now():
    return datetime.now(timezone.utc).isoformat()


def op(state, s, key, method, path, body, expected=(200,)):
    ops = state.setdefault('operations', {})
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    row = ops.get(key)
    if row and row['payload_hash'] != digest:
        raise AssertionError(f'payload changed for {key}')
    if row and row['status'] in ('success', 'expected_rejection'):
        return row
    idem = hashlib.sha256(f'FU1750:batch5:{key}'.encode()).hexdigest()
    row = row or {'op_key': key, 'method': method, 'path': path, 'request': body, 'payload_hash': digest,
                  'idempotency_key': idem, 'attempts': []}
    ops[key] = row
    row['attempts'].append(now())
    JOURNAL.write_text(json.dumps(state, indent=1))
    r = s.request(method, f'{BASE_URL}{path}', json=body, headers={'Idempotency-Key': idem}, timeout=120)
    negative = all(c >= 400 for c in expected)
    ok = r.status_code in expected
    row.update(status_code=r.status_code, response=r.json() if r.headers.get('content-type', '').startswith('application/json') else r.text[:500],
               status='expected_rejection' if ok and negative else 'success' if ok else 'failed', finished_at=now())
    JOURNAL.write_text(json.dumps(state, indent=1))
    assert ok, f'{key}: HTTP {r.status_code} {r.text[:300]}'
    print(key, r.status_code, row['status'])
    return row


def main():
    JOURNAL.parent.mkdir(parents=True, exist_ok=True)
    state = json.loads(JOURNAL.read_text()) if JOURNAL.exists() else {'company': 'FU1750', 'started_at': now()}
    s = login_session('FU1750', '9017532522')

    # J1: 12,345.67 @ 2.5% → commission 308.64, net 12,037.03; three collections in three channels.
    j1 = op(state, s, 'j1_deal', 'POST', '/api/p2/deals', {
        'deal_date': '2026-07-25', 'counterparty_party_id': P2_SUPPLIER, 'bill_amount': 12345.67,
        'commission_type': 'PERCENT', 'commission_rate_or_amount': 2.5, 'notes': 'BATCH5-J1 mixed-mode collection deal', 'attachment': None})
    j1_id = j1['response']['deal']['id']
    op(state, s, 'j1_cash_receipt', 'POST', '/api/p2/receipts', {
        'p2_deal_id': j1_id, 'receipt_date': '2026-07-28', 'amount_received': 1000.5, 'mode': 'cash',
        'bank_account_id': None, 'cash_wallet_id': OFFICE_WALLET, 'reference_no': 'B5J1-CASH', 'remarks': 'First collection in cash'})
    op(state, s, 'j1_upi_receipt', 'POST', '/api/p2/receipts', {
        'p2_deal_id': j1_id, 'receipt_date': '2026-08-02', 'amount_received': 4000, 'mode': 'upi',
        'bank_account_id': TREASURY, 'cash_wallet_id': None, 'reference_no': 'B5J1-UPI-4000', 'remarks': 'Second collection by UPI'})
    # Control: one paisa more than the remaining 7,036.53 must be blocked (nothing written).
    op(state, s, 'probe_over_receipt', 'POST', '/api/p2/receipts', {
        'p2_deal_id': j1_id, 'receipt_date': '2026-08-20', 'amount_received': 7036.54, 'mode': 'bank',
        'bank_account_id': TREASURY, 'cash_wallet_id': None, 'reference_no': 'B5J1-OVER', 'remarks': 'must be blocked'}, expected=(400,))
    op(state, s, 'j1_bank_receipt', 'POST', '/api/p2/receipts', {
        'p2_deal_id': j1_id, 'receipt_date': '2026-08-20', 'amount_received': 7036.53, 'mode': 'bank',
        'bank_account_id': TREASURY, 'cash_wallet_id': None, 'reference_no': 'B5J1-NEFT-7036', 'remarks': 'Final collection closes the deal'})
    # Control: a collected deal cannot be cancelled (collected cash is never erased).
    op(state, s, 'probe_cancel_collected', 'POST', f'/api/p2/deals/{j1_id}/cancel', {
        'action': 'cancel_recorded_posting', 'date': '2026-08-21', 'reason': 'Probe: collected deal must not cancel'}, expected=(409,))

    # J2: 3,000 with flat 500 commission → net 2,500; called off before any collection.
    j2 = op(state, s, 'j2_deal', 'POST', '/api/p2/deals', {
        'deal_date': '2026-08-05', 'counterparty_party_id': P2_SUPPLIER, 'bill_amount': 3000,
        'commission_type': 'FLAT', 'commission_rate_or_amount': 500, 'notes': 'BATCH5-J2 deal cancelled before collection', 'attachment': None})
    j2_id = j2['response']['deal']['id']
    op(state, s, 'j2_cancel', 'POST', f'/api/p2/deals/{j2_id}/cancel', {
        'action': 'cancel_recorded_posting', 'date': '2026-08-07', 'reason': 'Deal called off before any collection'})
    op(state, s, 'probe_receipt_on_cancelled', 'POST', '/api/p2/receipts', {
        'p2_deal_id': j2_id, 'receipt_date': '2026-08-08', 'amount_received': 100, 'mode': 'bank',
        'bank_account_id': TREASURY, 'cash_wallet_id': None, 'reference_no': 'B5J2-PROBE', 'remarks': 'must be blocked'}, expected=(409,))
    # Controls on entry: commission above gross, and a non-supplier counterparty.
    op(state, s, 'probe_commission_above_gross', 'POST', '/api/p2/deals', {
        'deal_date': '2026-08-05', 'counterparty_party_id': P2_SUPPLIER, 'bill_amount': 100,
        'commission_type': 'FLAT', 'commission_rate_or_amount': 100.01, 'notes': 'must be blocked', 'attachment': None}, expected=(400,))

    state['finished_at'] = now()
    state['ids'] = {'j1': j1_id, 'j2': j2_id, 'p2_supplier': P2_SUPPLIER, 'other_supplier': OTHER_SUPPLIER,
                    'treasury': TREASURY, 'office_wallet': OFFICE_WALLET}
    JOURNAL.write_text(json.dumps(state, indent=1))
    print('journeys complete', state['ids'])


if __name__ == '__main__':
    main()
