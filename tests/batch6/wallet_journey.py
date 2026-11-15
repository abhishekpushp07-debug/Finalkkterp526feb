"""Batch6 wallet journeys entered through the app's own APIs (same payloads as the app screens).

User rules (2026-11-15): only complete 0→end journeys in FU1750; every cash payment is paid from ONE
"Factory Cash Wallet" (= the existing Office wallet, renamed); old cash payment PAY00010 is linked too;
an unaffordable cash payment is refused; a cancelled cash payment restores the wallet; cash coming in
(refunds, other income) goes to no wallet.
Journeys: factory setup + link old cash, Site B wallet, Office→Staff2, Staff2→Site B, Site A→Site B,
Site B cash expense (checked), Staff2→Staff1, Site B→Office, Staff2→Office (emptied) then closed,
Office minus adjustment, B6 Cash Vendor bill paid in cash, mistaken cash payment cancelled, cash
expense. Probes are expected rejections that write nothing. Every mutation is journaled with a stable
Idempotency-Key, so a re-run never duplicates.
Expected final: Factory 996.00, Site A 20.00, Site B 5.25, Staff1 55.00, Staff2 0.00 (inactive); total 1076.25.
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session, BASE_URL  # noqa: E402

JOURNAL = Path('/app/test_reports/batch6/wallet_journey.json')
OFFICE_W = 'c2db6549-6af2-494c-b327-79293f78bbab'   # F175 Office Wallet → Factory Cash Wallet
SITE_A_W = 'c523e452-169f-4341-be5e-d384575cc449'   # F175 SiteA Wallet
STAFF1_W = '56558c10-d23e-4a5a-871d-da34295629b3'   # F175 Staff Wallet (Full175 Payroll Staff)
SITE_A = '784cea58-f95f-4a1a-9ecb-b02c01269803'
SITE_B = '773bec4c-ef2f-417a-a70d-353efdfb07d7'
STAFF2_PARTY = '7b042d6b-931d-4ae1-9774-678befb656a4'  # existing staff party "B1StaffLender Staff"
AUG_SLIP = 'bf157215-42d0-4225-b686-998117a8cbbe'      # Full175 Payroll Staff Aug-2026 (unpaid 100.01)
LOAN_L1 = '4d773fbf-3886-4c7d-942b-eb093c104167'       # LOAN00002 (latest event 2026-10-01)
WALLET_MSG = 'Factory Cash Wallet'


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
    idem = hashlib.sha256(f'FU1750:batch6:{key}'.encode()).hexdigest()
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
    print(key, r.status_code, row['status'])
    return row


def transfer(state, s, key, src, dst, amount, day, note, expected=(200,)):
    return op(state, s, key, 'POST', '/api/roznamcha/transfer', {
        'from_wallet_id': src, 'to_wallet_id': dst, 'amount': amount, 'entry_date': day, 'narration': note}, expected)


def cash_payment(state, s, key, party, amount, day, note, allocations=None, expected=(200,), contains=None):
    body = {'payment_date': day, 'payment_type': 'supplier', 'party_id': party, 'party_type': 'supplier', 'site_id': SITE_B,
            'bank_account_id': None, 'is_cash': True, 'amount': amount, 'reference_no': 'B6 cash', 'remarks': note}
    if allocations:
        body['allocations'] = allocations
    return op(state, s, key, 'POST', '/api/payments', body, expected, contains)


def factory_setup(state, s):
    op(state, s, 'w_office_rename', 'PUT', f'/api/roznamcha/wallets/{OFFICE_W}', {
        'wallet_type': 'OFFICE', 'owner_id': 'office', 'name': 'Factory Cash Wallet', 'opening_balance': 120.0})
    op(state, s, 'p_site_wallet_as_factory', 'PUT', f'/api/roznamcha/wallets/{SITE_A_W}/factory-cash', {}, expected=(409,))
    op(state, s, 'w_office_factory', 'PUT', f'/api/roznamcha/wallets/{OFFICE_W}/factory-cash', {})
    op(state, s, 'link_existing_cash', 'POST', '/api/roznamcha/factory-cash/link-existing', {})


def wallet_journeys(state, s):
    site_b = op(state, s, 'w_site_b', 'POST', '/api/roznamcha/wallets', {
        'wallet_type': 'SITE', 'owner_id': SITE_B, 'name': 'F175 SiteB Wallet', 'opening_balance': 25.5, 'opening_date': '2026-09-01'})
    site_b_w = site_b['response']['wallet']['id']
    staff2 = op(state, s, 'w_staff2', 'POST', '/api/roznamcha/wallets', {
        'wallet_type': 'STAFF', 'owner_id': STAFF2_PARTY, 'name': 'F175 Staff2 Wallet', 'opening_balance': 0, 'opening_date': '2026-09-01'})
    staff2_w = staff2['response']['wallet']['id']
    transfer(state, s, 't1_office_to_staff2', OFFICE_W, staff2_w, 100, '2026-09-02', 'B6 imprest to staff2')
    transfer(state, s, 't2_staff2_to_site_b', staff2_w, site_b_w, 60, '2026-09-03', 'B6 staff2 hands cash to Site B')
    transfer(state, s, 't3_site_a_to_site_b', SITE_A_W, site_b_w, 10, '2026-09-04', 'B6 Site A lends cash to Site B')
    exp = op(state, s, 'e1_site_b_expense', 'POST', '/api/roznamcha/expense', {
        'wallet_id': site_b_w, 'amount': 40.25, 'entry_date': '2026-09-05', 'site_id': SITE_B,
        'paid_to_name': 'B6 Tempo Driver', 'linked_party_id': None, 'linked_party_type': None, 'category': 'Transport',
        'purpose': 'Cement shifting', 'payment_mode': 'cash', 'remarks': 'B6 Site B tempo hire', 'bill_ref': 'B6-TMP-01', 'challan_ref': ''})
    exp_id = exp['response']['expense_id']
    op(state, s, 'e1_check', 'POST', f'/api/roznamcha/expenses/{exp_id}/check?status=checked', {})
    transfer(state, s, 't4_staff2_to_staff1', staff2_w, STAFF1_W, 10, '2026-09-06', 'B6 staff2 to staff1')
    transfer(state, s, 't5_site_b_return_office', site_b_w, OFFICE_W, 50, '2026-09-07', 'B6 Site B returns cash to office')
    transfer(state, s, 't6_staff2_return_office', staff2_w, OFFICE_W, 30, '2026-09-08', 'B6 staff2 returns remaining cash')
    op(state, s, 'a1_office_minus', 'POST', '/api/roznamcha/adjustment', {
        'wallet_id': OFFICE_W, 'entry_type': 'DEBIT', 'amount': 5, 'entry_date': '2026-09-09', 'reason': 'B6 cash count short at office'})
    op(state, s, 'w_staff2_close', 'PUT', f'/api/roznamcha/wallets/{staff2_w}/toggle', {})
    return site_b_w, staff2_w, exp_id


def cash_payment_journeys(state, s):
    vendor = op(state, s, 'v_party', 'POST', '/api/parties', {
        'party_type': 'supplier', 'name': 'B6 Cash Vendor', 'code': 'B6CASHV', 'assigned_site_id': SITE_B,
        'opening_balance': 0, 'opening_balance_type': 'cr'})['response']['party']['id']
    bill = op(state, s, 'v_bill', 'POST', '/api/bills', {
        'bill_date': '2026-09-11', 'bill_type': 'supplier_bill', 'party_id': vendor, 'party_type': 'supplier', 'site_id': SITE_B,
        'line_items': [{'item_name': 'B6 cement loading labour (service)', 'track_inventory': False, 'quantity': 1,
                        'rate': 12.5, 'amount': 12.5, 'total_amount': 12.5}],
        'subtotal': 12.5, 'grand_total': 12.5, 'retention_amount': 0, 'withholding_amount': 0,
        'remarks': 'B6 Site B loading labour'})['response']['bill']['id']
    paid = cash_payment(state, s, 'v_cash_pay', vendor, 12.5, '2026-09-12', 'B6 bill paid in cash from factory',
                        [{'bill_id': bill, 'amount': 12.5, 'allocation_date': '2026-09-12'}])['response']['payment']['id']
    wrong = cash_payment(state, s, 'v_cash_mistake', vendor, 5, '2026-09-12', 'B6 same cash entered twice by mistake')['response']['payment']['id']
    op(state, s, 'v_cash_mistake_cancel', 'POST', f'/api/payments/{wrong}/reverse',
       {'reversal_date': '2026-09-13', 'reason': 'B6 duplicate cash entry cancelled'})
    expense = op(state, s, 'x_cash_expense', 'POST', '/api/expenses', {
        'expense_date': '2026-09-13', 'site_id': SITE_B, 'category': 'Miscellaneous', 'description': 'B6 tea for loading labour',
        'party_id': None, 'bank_account_id': None, 'is_cash': True, 'amount': 7, 'remarks': 'B6 cash expense from factory'})
    return vendor, bill, paid, wrong, expense['response']['expense']['id']


def probes(state, s, site_b_w, staff2_w, vendor):
    transfer(state, s, 'p_into_inactive', OFFICE_W, staff2_w, 1, '2026-09-10', 'probe inactive', expected=(409,))
    transfer(state, s, 'p_overdraw', site_b_w, OFFICE_W, 100, '2026-09-10', 'probe overdraw', expected=(409,))
    transfer(state, s, 'p_same_wallet', site_b_w, site_b_w, 1, '2026-09-10', 'probe same', expected=(400,))
    transfer(state, s, 'p_three_decimals', OFFICE_W, site_b_w, 1.005, '2026-09-10', 'probe paise', expected=(400,))
    transfer(state, s, 'p_before_opening', OFFICE_W, site_b_w, 1, '2026-08-31', 'probe before opening', expected=(400, 409, 422))
    op(state, s, 'p_bank_mode_expense', 'POST', '/api/roznamcha/expense', {
        'wallet_id': site_b_w, 'amount': 1, 'entry_date': '2026-09-10', 'site_id': SITE_B, 'paid_to_name': 'probe',
        'linked_party_id': None, 'linked_party_type': None, 'category': 'Other', 'purpose': '', 'payment_mode': 'bank',
        'remarks': 'probe', 'bill_ref': '', 'challan_ref': ''}, expected=(409,))
    cash_payment(state, s, 'p_cash_pay_short', vendor, 5000, '2026-09-14', 'probe more than factory cash', expected=(409,), contains=WALLET_MSG)
    cash_payment(state, s, 'p_cash_pay_before_wallet', vendor, 1, '2026-05-31', 'probe before factory opening', expected=(409,), contains=WALLET_MSG)
    op(state, s, 'p_cash_expense_short', 'POST', '/api/expenses', {
        'expense_date': '2026-09-14', 'site_id': SITE_B, 'category': 'Miscellaneous', 'description': 'probe', 'party_id': None,
        'bank_account_id': None, 'is_cash': True, 'amount': 5000, 'remarks': 'probe'}, expected=(409,), contains=WALLET_MSG)
    op(state, s, 'p_cash_advance_short', 'POST', '/api/payments', {
        'payment_date': '2026-09-14', 'payment_type': 'staff_advance', 'party_id': STAFF2_PARTY, 'party_type': 'staff', 'site_id': SITE_A,
        'bank_account_id': None, 'is_cash': True, 'amount': 5000, 'remarks': 'probe'}, expected=(409,), contains=WALLET_MSG)
    op(state, s, 'p_cash_salary_short', 'POST', '/api/salary-v2/payments', {
        'slip_id': AUG_SLIP, 'amount': 5000, 'payment_date': '2026-09-14', 'payment_mode': 'cash', 'bank_account_id': None,
        'remarks': 'probe'}, expected=(409,), contains=WALLET_MSG)
    op(state, s, 'p_cash_loan_short', 'POST', f'/api/loans-v2/{LOAN_L1}/payments', {
        'date': '2026-11-14', 'amount_total': 5000, 'allocation_principal': 5000, 'allocation_interest': 0,
        'bank_account_id': None, 'remarks': 'probe'}, expected=(409,), contains=WALLET_MSG)
    viewer = login_session('FU1750', '9017532602')
    transfer(state, viewer, 'p_viewer_other_site', site_b_w, SITE_A_W, 1, '2026-09-10', 'probe viewer', expected=(403,))
    reader = login_session('FU1750', '9017532604')
    op(state, reader, 'p_reader_link_existing', 'POST', '/api/roznamcha/factory-cash/link-existing', {}, expected=(403,))
    op(state, reader, 'p_reader_set_factory', 'PUT', f'/api/roznamcha/wallets/{SITE_A_W}/factory-cash', {}, expected=(403,))


def main():
    JOURNAL.parent.mkdir(parents=True, exist_ok=True)
    state = json.loads(JOURNAL.read_text()) if JOURNAL.exists() else {'company': 'FU1750', 'started_at': now()}
    s = login_session('FU1750', '9017532522')
    factory_setup(state, s)
    site_b_w, staff2_w, exp_id = wallet_journeys(state, s)
    vendor, bill, paid, wrong, expense = cash_payment_journeys(state, s)
    probes(state, s, site_b_w, staff2_w, vendor)
    state['finished_at'] = now()
    state['ids'] = {'office': OFFICE_W, 'site_a': SITE_A_W, 'site_b': site_b_w, 'staff1': STAFF1_W, 'staff2': staff2_w,
                    'site_b_expense': exp_id, 'vendor': vendor, 'vendor_bill': bill, 'cash_payment': paid,
                    'mistaken_payment': wrong, 'cash_expense': expense}
    JOURNAL.write_text(json.dumps(state, indent=1))
    print('journeys complete', state['ids'])


if __name__ == '__main__':
    main()
