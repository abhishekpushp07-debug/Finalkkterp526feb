"""Batch13 Profit / Kharcha / Cash flow — one complete 0→end journey on FU1750 through the app's own APIs (journaled, resumable).

Every kind of kharcha once, each taken to its end (user: "Har tarah ka kharcha"; TEST entries deleted after testing):
bank "B13 TEST Bank" opening 1,00,000 (20-Oct) · supplier bill BT1 Site A 11,800 paid · gang bill BT2 Site B 3,000 paid, payment reversed, re-paid ·
daily kharch EX1 A bank 2,500.50 (party, checked) · EX2 B cash 130 → edited 120.25 · EX3 A bank 0.75 (1-Nov edge) · salary staff Basic 9,000 + HRA 10% = 9,900
(A 60 / B 40) Oct slip paid 5,000 + 4,000 + 1 + 899 · Site A wallet: imprest 150, fuel 100.75, food 30 rejected + reversed, 49.25 returned ·
P2 deal 20,000 @2% (commission 400) collected 19,600 · loan B 50,000 @12% drawn 21-Oct, interest 300, repaid 14-Nov with the rest, closed ·
BG A 20,000 charge 250 + GST 45, closed · FD B 10,000 closed 12-Nov for 9,980 (interest 30, loss 50) · govt receipt R1 A 30,000
(TDS 600 recoverable, retention 1,500 earned, other 100 expensed, net 27,800, checked) · other income OI1 B cash 350.
Probes must write nothing.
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

JOURNAL = Path('/app/test_reports/batch13/money_journey.json')
CID = 'ba520f66-00a8-4cb7-be9f-2a16f3841947'
SITE_A, SITE_B = '784cea58-f95f-4a1a-9ecb-b02c01269803', '773bec4c-ef2f-417a-a70d-353efdfb07d7'
FACTORY, SITE_A_W = 'c2db6549-6af2-494c-b327-79293f78bbab', 'c523e452-169f-4341-be5e-d384575cc449'
COUNTED = ('bank_accounts', 'opening_balances', 'parties', 'bills', 'payments', 'expenses', 'salary_staff', 'salary_slips', 'salary_payments',
           'roznamcha_entries', 'roznamcha_expenses', 'p2_deals', 'p2_receipts', 'p2_expenses', 'loans_v2', 'loan_disbursements_v2', 'loan_payments_v2',
           'fd_master', 'fd_cash_movements', 'fd_income', 'bg_master', 'bg_charges', 'bg_expenses', 'govt_receipts', 'other_income', 'audit_logs',
           'business_commands')


def now():
    return datetime.now(timezone.utc).isoformat()


def save(state):
    JOURNAL.write_text(json.dumps(state, indent=1))


def op(state, s, key, method, path, body, expected=(200,), contains=None):
    ops = state.setdefault('operations', {})
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    row = ops.get(key)
    if row and row['payload_hash'] != digest:
        raise AssertionError(f'payload changed for {key}')
    if row and row['status'] in ('success', 'expected_rejection'):
        return row
    assert not row or 'status_code' not in row, f'{key} finished as {row.get("status")}: reconcile before retry'
    idem = hashlib.sha256(f'FU1750:batch13:{key}'.encode()).hexdigest()
    row = row or {'op_key': key, 'method': method, 'path': path, 'request': body, 'payload_hash': digest, 'idempotency_key': idem, 'attempts': []}
    ops[key] = row
    row['attempts'].append(now())
    save(state)
    r = s.request(method, f'{BASE_URL}{path}', json=body, headers={'Idempotency-Key': idem}, timeout=120)
    negative = all(c >= 400 for c in expected)
    ok = r.status_code in expected and (not contains or contains in r.text)
    row.update(status_code=r.status_code, response=r.json() if r.headers.get('content-type', '').startswith('application/json') else r.text[:500],
               status='expected_rejection' if ok and negative else 'success' if ok else 'failed', finished_at=now())
    save(state)
    assert ok, f'{key}: HTTP {r.status_code} {r.text[:300]}'
    print(key, r.status_code, row['status'], flush=True)
    return row


def get(s, path):
    r = s.get(f'{BASE_URL}{path}', timeout=60)
    assert r.status_code == 200, f'{path}: {r.status_code} {r.text[:200]}'
    return r.json()


def journey(state, s):
    ids = state.setdefault('ids', {})

    def keep(key, method, path, body, pick):
        if key not in ids:
            ids[key] = pick(op(state, s, key, method, path, body)['response'])
            save(state)
        return ids[key]

    def check(key, module, entry, status='checked'):
        if f'{key}_verify' not in state.get('operations', {}):
            data = op(state, s, f'{key}_open', 'POST', f'/api/checking/{module}/{ids[entry]}/open', {'page_session_id': f'B13 {key} review'})['response']
            time.sleep((data.get('remaining_seconds') or 0) + 1)
        op(state, s, f'{key}_verify', 'POST', f'/api/checking/{module}/{ids[entry]}/verify', {'checked_status': status, 'checkbox_confirmed': True,
           'comment': f'B13 {key} {status}', 'request_id': f'B13 {key} review'})

    # ── masters ──
    bank = keep('bank', 'POST', '/api/bank-accounts', {'bank_name': 'B13 TEST Bank', 'account_name': 'B13 TEST Money', 'account_no': '175130001',
                'ifsc_code': 'SBIN0001753', 'opening_balance': 0, 'opening_balance_date': '2026-10-20'}, lambda r: r['account']['id'])
    keep('bank_opening', 'POST', '/api/opening-balances', {'kind': 'bank', 'entity_id': bank, 'effective_date': '2026-10-20', 'amount': 100000,
         'direction': 'credit', 'reference': 'B13 TEST bank opening', 'notes': 'Isolated dated opening for the Batch13 journey'}, lambda r: r['entry']['id'])
    op(state, s, 'bank_opening_post', 'POST', f"/api/opening-balances/{ids['bank_opening']}/post", {'confirmed': True})
    for key, name, ptype, code, site in (('supplier', 'B13 TEST Supplier', 'supplier', 'B13SUP', SITE_A), ('gang', 'B13 TEST Gang', 'labour_contractor', 'B13GANG', SITE_B),
                                         ('lender', 'B13 TEST Lender', 'lender', 'B13LNDR', None)):
        keep(f'party_{key}', 'POST', '/api/parties', {'party_type': ptype, 'name': name, 'code': code, **({'assigned_site_id': site} if site else {}),
             'opening_balance': 0, 'opening_balance_type': 'cr'}, lambda r: r['party']['id'])
    sup, gang, lender = ids['party_supplier'], ids['party_gang'], ids['party_lender']

    def bill(key, party, ptype, btype, site, day, item, amount, tax=0):
        return keep(key, 'POST', '/api/bills', {'bill_date': day, 'bill_type': btype, 'party_id': party, 'party_type': ptype, 'site_id': site,
                    'line_items': [{'item_name': item, 'track_inventory': False, 'quantity': 1, 'rate': amount, 'amount': amount,
                                    **({'tax_percent': 18, 'tax_amount': tax} if tax else {}), 'total_amount': round(amount + tax, 2)}],
                    'subtotal': amount, 'grand_total': round(amount + tax, 2), 'retention_amount': 0, 'withholding_amount': 0, 'remarks': f'B13 TEST {key}'},
                    lambda r: r['bill']['id'])

    def pay(key, party, ptype, site, day, value, bill_key):
        return keep(key, 'POST', '/api/payments', {'payment_date': day, 'payment_type': 'supplier', 'party_id': party, 'party_type': ptype, 'site_id': site,
                    'bank_account_id': bank, 'is_cash': False, 'amount': value, 'reference_no': f'B13 {key}', 'remarks': f'B13 TEST {key}',
                    'allocations': [{'bill_id': ids[bill_key], 'amount': value, 'allocation_date': day}]}, lambda r: r['payment']['id'])

    def kharch(key, day, site, category, amount, cash, party=None):
        return keep(key, 'POST', '/api/expenses', {'expense_date': day, 'site_id': site, 'category': category, 'description': f'B13 TEST {category}',
                    'party_id': party, 'bank_account_id': None if cash else bank, 'is_cash': cash, 'amount': amount, 'remarks': f'B13 TEST {key}'},
                    lambda r: r['expense']['id'])

    def wallet_spend(key, amount, day, paid_to, category, purpose):
        return keep(key, 'POST', '/api/roznamcha/expense', {'wallet_id': SITE_A_W, 'amount': amount, 'entry_date': day, 'site_id': SITE_A,
                    'paid_to_name': paid_to, 'linked_party_id': None, 'linked_party_type': None, 'category': category, 'purpose': purpose,
                    'payment_mode': 'cash', 'remarks': f'B13 {purpose}', 'bill_ref': f'B13-{key}', 'challan_ref': ''}, lambda r: r['expense_id'])

    def transfer(key, src, dst, amount, day, note):
        op(state, s, key, 'POST', '/api/roznamcha/transfer', {'from_wallet_id': src, 'to_wallet_id': dst, 'amount': amount, 'entry_date': day, 'narration': note})

    # ── 0 → end, in date order ──
    keep('loan', 'POST', '/api/loans-v2', {'lender_type': 'PARTY', 'lender_party_id': lender, 'loan_name': 'B13 TEST Loan', 'start_date': '2026-10-21',
         'principal_amount': 50000, 'principal_basis': 'drawdowns', 'interest_rate': 12, 'interest_frequency': 'MONTHLY', 'repayment_type': 'INTEREST_ONLY',
         'day_count_convention': 'ACTUAL/365', 'tenure_months': 12, 'site_id': SITE_B, 'bank_account_id': bank, 'notes': 'B13 TEST loan'}, lambda r: r['loan']['id'])
    keep('draw', 'POST', f"/api/loans-v2/{ids['loan']}/disbursements", {'date': '2026-10-21', 'amount': 50000, 'bank_account_id': bank,
         'reference': 'B13 draw', 'remarks': 'B13 TEST draw'}, lambda r: r['disbursement']['id'])
    bill('bt1', sup, 'supplier', 'supplier_bill', SITE_A, '2026-10-22', 'B13 TEST cement supply', 10000, 1800)
    keep('fd', 'POST', '/api/fd-bg/fd', {'site_id': SITE_B, 'bank_account_id': bank, 'fd_number': 'B13-FD-01', 'principal_amount': 10000,
         'start_date': '2026-10-22', 'maturity_date': '2027-10-22', 'interest_rate': 7, 'funding_basis': 'funded', 'notes': 'B13 TEST fd'}, lambda r: r['fd']['id'])
    kharch('ex1', '2026-10-23', SITE_A, 'Machinery Hire', 2500.50, False, sup)
    transfer('t1', FACTORY, SITE_A_W, 150, '2026-10-24', 'B13 imprest to Site A')
    pay('pa1', sup, 'supplier', SITE_A, '2026-10-25', 11800, 'bt1')
    wallet_spend('w1', 100.75, '2026-10-26', 'B13 Diesel Pump', 'Fuel', 'Mixer diesel')
    keep('bg', 'POST', '/api/fd-bg/bg', {'site_id': SITE_A, 'bg_number': 'B13-BG-01', 'bank_account_id': bank, 'beneficiary_name': 'B13 TEST PWD Division',
         'bg_amount': 20000, 'issue_date': '2026-10-27', 'expiry_date': '2027-04-27', 'linked_fd_id': None, 'lien_amount': None, 'notes': 'B13 TEST bg'},
         lambda r: r['bg']['id'])
    op(state, s, 'bg_charge', 'POST', f"/api/fd-bg/bg/{ids['bg']}/charges", {'charge_date': '2026-10-27', 'charge_type': 'COMMISSION', 'amount': 250,
       'gst_amount': 45, 'payment_reference': 'B13 bgc', 'remarks': 'B13 TEST bg charge'})
    wallet_spend('w2', 30, '2026-10-27', 'B13 Dhaba', 'Food', 'Labour lunch')
    op(state, s, 'w2_reject', 'POST', f"/api/roznamcha/expenses/{ids['w2']}/check?status=rejected", {})
    keep('w2r', 'POST', f"/api/source-actions/roznamcha_expenses/{ids['w2']}", {'action': 'reverse_expense', 'date': '2026-10-28',
         'reason': 'B13 rejected lunch bill refunded by dhaba'}, lambda r: r['result']['reversal']['id'])
    keep('p2', 'POST', '/api/p2/deals', {'deal_date': '2026-10-29', 'counterparty_party_id': sup, 'bill_amount': 20000, 'commission_type': 'PERCENT',
         'commission_rate_or_amount': 2, 'notes': 'B13 TEST P2 deal', 'attachment': None}, lambda r: r['deal']['id'])
    keep('r1', 'POST', '/api/govt-receipts', {'receipt_date': '2026-10-30', 'site_id': SITE_A, 'ra_bill_no': 'RA-B13-01', 'gross_amount': 30000, 'net_amount': 27800,
         'payment_mode': 'neft', 'cheque_no': 'B13-NEFT-R1', 'bank_account_id': bank, 'remarks': 'B13 TEST r1', 'tds_deduction': 600, 'tds_treatment': 'recoverable',
         'retention_deduction': 1500, 'retention_basis': 'earned', 'other_deduction': 100, 'other_treatment': 'expense'}, lambda r: r['receipt']['id'])
    kharch('ex2c', '2026-10-31', SITE_B, 'Tea & Snacks', 130, True)  # 'ex2' 150 was refused: only 136.75 dated cash on 31-Oct (nothing written)
    keep('staff', 'POST', '/api/salary-v2/staff', {'name': 'B13 TEST Payroll Staff', 'phone': '9017599131', 'designation': 'B13 TEST Supervisor',
         'joining_date': '2026-10-01', 'base_salary': 9000, 'pf_enabled': False, 'esi_enabled': False,
         'site_allocations': [{'site_id': SITE_A, 'allocation_pct': 60, 'effective_from': '2026-10-01'},
                              {'site_id': SITE_B, 'allocation_pct': 40, 'effective_from': '2026-10-01'}]}, lambda r: r['staff']['id'])
    if 'staff_party' not in ids:
        ids['staff_party'] = state['operations']['staff']['response']['staff']['masters_party_id']
    keep('slip', 'POST', '/api/salary-v2/payroll/run', {'month': '2026-10', 'staff_ids': [ids['staff']]}, lambda r: r['slips'][0]['id'])
    op(state, s, 'ex2_edit', 'PUT', f"/api/expenses/{ids['ex2c']}", {'expense_date': '2026-10-31', 'site_id': SITE_B, 'category': 'Tea & Snacks',
       'description': 'B13 TEST Tea & Snacks', 'party_id': None, 'bank_account_id': None, 'is_cash': True, 'amount': 120.25, 'remarks': 'B13 TEST ex2 corrected'})
    kharch('ex3', '2026-11-01', SITE_A, 'Stationery', 0.75, False)
    keep('oi1', 'POST', '/api/other-income/entries', {'site_id': SITE_B, 'income_source': 'Scrap Sale', 'received_from': 'B13 TEST Scrap Dealer',
         'income_date': '2026-11-01', 'payment_mode': 'cash', 'cash_amount': 350, 'bank_amount': 0, 'bank_account_id': None, 'reference_no': 'B13 oi1',
         'remarks': 'B13 TEST oi1'}, lambda r: r['entry']['id'])
    op(state, s, 'p2_receipt', 'POST', '/api/p2/receipts', {'p2_deal_id': ids['p2'], 'receipt_date': '2026-11-02', 'amount_received': 19600, 'mode': 'bank',
       'bank_account_id': bank, 'cash_wallet_id': None, 'reference_no': 'B13-P2-NEFT', 'remarks': 'B13 TEST full collection closes the deal'})
    bill('bt2', gang, 'labour_contractor', 'labour_bill', SITE_B, '2026-11-03', 'B13 TEST shuttering labour', 3000)
    transfer('t2', SITE_A_W, FACTORY, 49.25, '2026-11-03', 'B13 Site A returns unused imprest')
    keep('sal1', 'POST', '/api/salary-v2/payments', {'slip_id': ids['slip'], 'amount': 5000, 'payment_date': '2026-11-05', 'payment_mode': 'bank',
         'bank_account_id': bank, 'remarks': 'B13 TEST sal1'}, lambda r: r['payment']['id'])
    keep('lp1', 'POST', f"/api/loans-v2/{ids['loan']}/payments", {'date': '2026-11-05', 'amount_total': 300, 'allocation_interest': 300, 'allocation_principal': 0,
         'bank_account_id': bank, 'remarks': 'B13 TEST interest'}, lambda r: r['payment']['id'])
    pay('pa2', gang, 'labour_contractor', SITE_B, '2026-11-06', 3000, 'bt2')
    op(state, s, 'pa2_reverse', 'POST', f"/api/payments/{ids['pa2']}/reverse", {'reversal_date': '2026-11-07', 'reason': 'B13 TEST cheque returned unpaid'})
    pay('pa3', gang, 'labour_contractor', SITE_B, '2026-11-08', 3000, 'bt2')
    op(state, s, 'fd_close', 'POST', f"/api/fd-bg/fd/{ids['fd']}/close", {'amount_received': 9980, 'interest_earned': 30, 'close_date': '2026-11-12',
       'interest_to_site': True, 'principal_loss': 50, 'reason': 'B13 TEST premature closure (penalty 50)'})
    keep('sal2', 'POST', '/api/salary-v2/payments', {'slip_id': ids['slip'], 'amount': 4000, 'payment_date': '2026-11-14', 'payment_mode': 'bank',
         'bank_account_id': bank, 'remarks': 'B13 TEST sal2'}, lambda r: r['payment']['id'])
    keep('sal3', 'POST', '/api/salary-v2/payments', {'slip_id': ids['slip'], 'amount': 1, 'payment_date': '2026-11-15', 'payment_mode': 'bank',
         'bank_account_id': bank, 'remarks': 'B13 probe overpay'}, lambda r: r['payment']['id'])  # slip is 9,900 (HRA 10%): a real part payment
    keep('sal4', 'POST', '/api/salary-v2/payments', {'slip_id': ids['slip'], 'amount': 899, 'payment_date': '2026-11-15', 'payment_mode': 'bank',
         'bank_account_id': bank, 'remarks': 'B13 TEST sal4 final'}, lambda r: r['payment']['id'])
    keep('lp2', 'POST', f"/api/loans-v2/{ids['loan']}/payments", {'date': '2026-11-14', 'amount_total': 50094.52, 'allocation_interest': 94.52,
         'allocation_principal': 50000, 'bank_account_id': bank, 'remarks': 'B13 TEST repay all'}, lambda r: r['payment']['id'])
    op(state, s, 'loan_close', 'POST', f"/api/loans-v2/{ids['loan']}/close", {'date': '2026-11-14', 'reason': 'B13 TEST loan repaid in full'})
    op(state, s, 'bg_close', 'POST', f"/api/fd-bg/bg/{ids['bg']}/close", None)
    check('ex1_check', 'expenses', 'ex1')
    check('r1_check', 'govt_receipts', 'r1')
    return ids


def probes(state, s, ids):
    base = {'expense_date': '2026-11-15', 'category': 'Probe', 'description': 'B13 probe', 'party_id': None, 'bank_account_id': None, 'is_cash': True, 'remarks': 'B13 probe'}
    op(state, s, 'x_kharch_zero', 'POST', '/api/expenses', {**base, 'site_id': SITE_A, 'amount': 0}, expected=(400, 422))
    op(state, s, 'x_kharch_no_site', 'POST', '/api/expenses', {**base, 'site_id': 'b13-no-such-site', 'amount': 1}, expected=(403, 404))
    op(state, s, 'x_kharch_bank_missing', 'POST', '/api/expenses', {**base, 'site_id': SITE_A, 'amount': 1, 'is_cash': False}, expected=(400, 409, 422))
    op(state, s, 'x_salary_overpay2', 'POST', '/api/salary-v2/payments', {'slip_id': ids['slip'], 'amount': 0.01, 'payment_date': '2026-11-15', 'payment_mode': 'bank',
       'bank_account_id': ids['bank'], 'remarks': 'B13 probe overpay of a fully paid slip'}, expected=(400, 409))
    op(state, s, 'x_p2_over_receipt', 'POST', '/api/p2/receipts', {'p2_deal_id': ids['p2'], 'receipt_date': '2026-11-15', 'amount_received': 1, 'mode': 'bank',
       'bank_account_id': ids['bank'], 'cash_wallet_id': None, 'reference_no': 'B13-X', 'remarks': 'B13 probe'}, expected=(400, 409))
    op(state, s, 'x_pay_reverse_twice', 'POST', f"/api/payments/{ids['pa2']}/reverse", {'reversal_date': '2026-11-15', 'reason': 'B13 probe reverse again'},
       contains='Payment already reversed')  # idempotent: returns the existing reversal, writes nothing
    op(state, s, 'x_charge_closed_bg', 'POST', f"/api/fd-bg/bg/{ids['bg']}/charges", {'charge_date': '2026-11-15', 'charge_type': 'COMMISSION', 'amount': 10,
       'gst_amount': 0, 'remarks': 'B13 probe'}, expected=(409,))
    viewer_b = login_session('FU1750', '9017532603')
    op(state, viewer_b, 'x_viewer_b_kharch_site_a', 'POST', '/api/expenses', {**base, 'site_id': SITE_A, 'amount': 1}, expected=(403,))
    reader = login_session('FU1750', '9017532604')
    op(state, reader, 'x_reader_kharch', 'POST', '/api/expenses', {**base, 'site_id': SITE_A, 'amount': 1}, expected=(403,))
    op(state, reader, 'x_reader_kharch_edit', 'PUT', f"/api/expenses/{ids['ex3']}", {**base, 'site_id': SITE_A, 'amount': 5, 'expense_date': '2026-11-01'},
       expected=(403,))


def main():
    JOURNAL.parent.mkdir(parents=True, exist_ok=True)
    state = json.loads(JOURNAL.read_text()) if JOURNAL.exists() else {'company': 'FU1750', 'started_at': now()}
    s = login_session('FU1750', '9017532522')
    if 'pre_counts' not in state:
        env = dotenv_values('/app/backend/.env')
        db = MongoClient(env['MONGO_URL'])[env['DB_NAME']]
        state['pre_counts'] = {c: db[c].count_documents({'company_id': CID}) for c in COUNTED}
        state['factory_before'] = get(s, '/api/roznamcha/factory-cash')['balance']
        save(state)
    ids = journey(state, s)
    probes(state, s, ids)
    state['factory_after'] = get(s, '/api/roznamcha/factory-cash')['balance']
    state['finished_at'] = now()
    save(state)
    print('journey complete', json.dumps(ids, indent=1))


if __name__ == '__main__':
    main()
