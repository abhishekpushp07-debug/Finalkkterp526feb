"""Batch8 Roznamcha — one complete 0→end cash journey on FU1750 through the app's own APIs (journaled, resumable).

New staff "B8 Cash Staff" (Site A) gets a new wallet; Factory gives imprest to the staff wallet and to Site A wallet;
staff spends at Site A and Site B, Site A wallet spends at Site A (incl. 10-31 / 11-01 month edge and a 0.35 paise entry);
checker checks / rejects; three expenses are reversed (one after checking, one after rejection, one unchecked) and a
reversal is checked; remaining cash goes back to Factory; staff wallet is emptied and closed. Probes must write nothing.
Test data is KEPT (user: "Rehne do" — he deletes everything at the end himself).
Expected final: B8 Staff Wallet 0.00 (inactive), Site A wallet 20.00 (unchanged), Factory 786.75 − 160.95 = 625.80.
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session, BASE_URL  # noqa: E402

JOURNAL = Path('/app/test_reports/batch8/rozn_journey.json')
FACTORY = 'c2db6549-6af2-494c-b327-79293f78bbab'
SITE_A_W = 'c523e452-169f-4341-be5e-d384575cc449'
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
    idem = hashlib.sha256(f'FU1750:batch8:{key}'.encode()).hexdigest()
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


def expense(state, s, key, wallet, amount, day, site, paid_to, category, purpose, bill_ref='', expected=(200,), mode='cash', party=None):
    return op(state, s, key, 'POST', '/api/roznamcha/expense', {
        'wallet_id': wallet, 'amount': amount, 'entry_date': day, 'site_id': site, 'paid_to_name': paid_to,
        'linked_party_id': party, 'linked_party_type': 'supplier' if party else None, 'category': category, 'purpose': purpose,
        'payment_mode': mode, 'remarks': f'B8 {purpose}', 'bill_ref': bill_ref, 'challan_ref': ''}, expected)


def transfer(state, s, key, src, dst, amount, day, note, expected=(200,)):
    return op(state, s, key, 'POST', '/api/roznamcha/transfer', {
        'from_wallet_id': src, 'to_wallet_id': dst, 'amount': amount, 'entry_date': day, 'narration': note}, expected)


def check(state, s, key, expense_id, status, expected=(200,)):
    return op(state, s, key, 'POST', f'/api/roznamcha/expenses/{expense_id}/check?status={status}', {}, expected)


def reverse(state, s, key, expense_id, day, reason, expected=(200,)):
    return op(state, s, key, 'POST', f'/api/source-actions/roznamcha_expenses/{expense_id}',
              {'action': 'reverse_expense', 'date': day, 'reason': reason}, expected)


def journey(state, s):
    ids = state.setdefault('ids', {})
    party = op(state, s, 'staff_party', 'POST', '/api/parties', {
        'party_type': 'staff', 'name': 'B8 Cash Staff', 'code': 'B8CASH', 'phone': '9017599801', 'assigned_site_id': SITE_A,
        'opening_balance': 0, 'opening_balance_type': 'cr'})['response']['party']['id']
    wallet = op(state, s, 'staff_wallet', 'POST', '/api/roznamcha/wallets', {
        'wallet_type': 'STAFF', 'owner_id': party, 'name': 'B8 Staff Wallet', 'opening_balance': 0, 'opening_date': '2026-10-01'})['response']['wallet']['id']
    ids.update(party=party, staff_wallet=wallet)
    transfer(state, s, 't1_factory_to_staff', FACTORY, wallet, 300, '2026-10-02', 'B8 imprest to staff')
    transfer(state, s, 't2_factory_to_site_a', FACTORY, SITE_A_W, 200, '2026-10-02', 'B8 imprest to Site A')
    e = {}
    e['e1'] = expense(state, s, 'e1_staff_transport_a', wallet, 120.5, '2026-10-03', SITE_A, 'B8 Tempo Wala', 'Transport', 'Shuttering shifting', 'B8-T1')
    e['e2'] = expense(state, s, 'e2_staff_food_b', wallet, 75.25, '2026-10-04', SITE_B, 'B8 Dhaba', 'Food', 'Labour lunch')
    e['e3'] = expense(state, s, 'e3_site_a_fuel', SITE_A_W, 150, '2026-10-05', SITE_A, 'B8 Diesel Pump', 'Fuel', 'Mixer diesel', 'B8-D1')
    e['e6'] = expense(state, s, 'e6_staff_paise_b', wallet, 0.35, '2026-10-15', SITE_B, 'B8 Paise Test', 'Miscellaneous', 'Paise check')
    e['e4'] = expense(state, s, 'e4_site_a_tools_month_end', SITE_A_W, 40.1, '2026-10-31', SITE_A, 'B8 Hardware', 'Tools', 'Binding wire')
    e['e5'] = expense(state, s, 'e5_staff_repair_next_month', wallet, 60, '2026-11-01', SITE_A, 'B8 Mistri', 'Repair', 'Pump repair')
    for k, row in e.items():
        ids[k] = row['response']['expense_id']
    check(state, s, 'c_e1_checked', ids['e1'], 'checked')
    check(state, s, 'c_e2_rejected', ids['e2'], 'rejected')
    check(state, s, 'c_e3_checked', ids['e3'], 'checked')
    check(state, s, 'c_e6_checked', ids['e6'], 'checked')
    ids['r3'] = reverse(state, s, 'r3_reverse_checked_fuel', ids['e3'], '2026-10-06', 'B8 diesel bill entered twice')['response']['result']['reversal']['id']
    check(state, s, 'c_r3_checked', ids['r3'], 'checked')
    ids['r2'] = reverse(state, s, 'r2_reverse_rejected_food', ids['e2'], '2026-10-20', 'B8 rejected lunch bill refunded by dhaba')['response']['result']['reversal']['id']
    ids['r5'] = reverse(state, s, 'r5_reverse_unchecked_repair', ids['e5'], '2026-11-02', 'B8 pump repair done under warranty')['response']['result']['reversal']['id']
    transfer(state, s, 't3_staff_return_factory', wallet, FACTORY, 179.15, '2026-11-03', 'B8 staff returns remaining cash')
    transfer(state, s, 't4_site_a_return_factory', SITE_A_W, FACTORY, 159.9, '2026-11-03', 'B8 Site A returns unused imprest')
    op(state, s, 'staff_wallet_close', 'PUT', f'/api/roznamcha/wallets/{wallet}/toggle', {})
    return ids


def probes(state, s, ids):
    w = ids['staff_wallet']
    expense(state, s, 'p_more_than_wallet', SITE_A_W, 5000, '2026-10-03', SITE_A, 'probe', 'Other', 'probe overspend', expected=(409,))
    expense(state, s, 'p_bank_mode', SITE_A_W, 1, '2026-10-03', SITE_A, 'probe', 'Other', 'probe bank', expected=(409,), mode='bank')
    expense(state, s, 'p_three_decimals', SITE_A_W, 1.005, '2026-10-03', SITE_A, 'probe', 'Other', 'probe paise', expected=(400, 422))
    expense(state, s, 'p_closed_wallet', w, 1, '2026-11-04', SITE_A, 'probe', 'Other', 'probe closed wallet', expected=(409,))
    expense(state, s, 'p_unknown_site', SITE_A_W, 1, '2026-10-03', 'b8-no-such-site', 'probe', 'Other', 'probe site', expected=(400, 404))
    expense(state, s, 'p_wrong_party_type', SITE_A_W, 1, '2026-10-03', SITE_A, 'probe', 'Other', 'probe party', expected=(400,), party=ids['party'])
    expense(state, s, 'p_before_opening', SITE_A_W, 1, '2026-05-31', SITE_A, 'probe', 'Other', 'probe before opening', expected=(400, 409, 422))
    check(state, s, 'p_bad_status', ids['e4'], 'approved', expected=(400,))
    check(state, s, 'p_unknown_expense', 'b8-no-such-expense', 'checked', expected=(404,))
    reverse(state, s, 'p_reverse_twice', ids['e3'], '2026-10-07', 'B8 probe second reversal', expected=(409,))
    reverse(state, s, 'p_reverse_a_reversal', ids['r3'], '2026-10-07', 'B8 probe reversal of reversal', expected=(409,))
    reverse(state, s, 'p_reverse_before_expense', ids['e4'], '2026-10-30', 'B8 probe reversal predates expense', expected=(409,))
    viewer_b = login_session('FU1750', '9017532603')
    check(state, viewer_b, 'p_site_b_viewer_checks_site_a', ids['e4'], 'checked', expected=(403,))
    reader = login_session('FU1750', '9017532604')
    check(state, reader, 'p_read_only_checks', ids['e4'], 'checked', expected=(403,))
    reverse(state, reader, 'p_read_only_reverses', ids['e4'], '2026-11-05', 'B8 probe read only reversal', expected=(403,))
    expense(state, reader, 'p_read_only_spends', SITE_A_W, 1, '2026-10-03', SITE_A, 'probe', 'Other', 'probe read only', expected=(403,))


def main():
    JOURNAL.parent.mkdir(parents=True, exist_ok=True)
    state = json.loads(JOURNAL.read_text()) if JOURNAL.exists() else {'company': 'FU1750', 'started_at': now()}
    s = login_session('FU1750', '9017532522')
    ids = journey(state, s)
    probes(state, s, ids)
    state['finished_at'] = now()
    JOURNAL.write_text(json.dumps(state, indent=1))
    print('journey complete', json.dumps(ids, indent=1))


if __name__ == '__main__':
    main()
