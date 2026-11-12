"""B1StaffLender native public-API journal (FU1750). Resumable; recorded writes are never replayed."""
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session

ROOT = Path('/app/test_reports/batch1')
FILE = ROOT / 'staff_lender_journey.json'
FIX = json.loads(Path('/app/test_reports/full175/manifest.json').read_text())
A, B = FIX['masters']['F175A']['id'], FIX['masters']['F175B']['id']
J = json.loads(FILE.read_text()) if FILE.exists() else {'operations': {}, 'requests': [], 'ids': {}, 'rejections': {}}
TAG = 'B1StaffLender'


def save():
    tmp = FILE.with_suffix('.tmp')
    tmp.write_text(json.dumps(J, indent=2, default=str))
    tmp.replace(FILE)


def call(s, method, path, body=None, params=None):
    started = time.monotonic()
    r = s.request(method, BASE_URL + path, json=body, params=params, timeout=120)
    data = r.json() if 'json' in r.headers.get('content-type', '') else {'bytes': len(r.content), 'sha256': hashlib.sha256(r.content).hexdigest()}
    J['requests'].append({'method': method, 'path': path, 'params': params, 'request': body, 'status': r.status_code,
                          'seconds': round(time.monotonic() - started, 3), 'response': data, 'at': datetime.now(timezone.utc).isoformat()})
    save()
    return r.status_code, data


def write(s, key, path, body, method='POST', expected=200):
    old = J['operations'].get(key)
    if old:
        assert old['request'] == body and old['path'] == path, f'Resume input changed for {key}'
        assert 'status' in old, f'Uncertain write {key}: reconcile before retry'
        return old['response']
    J['operations'][key] = {'method': method, 'path': path, 'request': body, 'started_at': datetime.now(timezone.utc).isoformat()}
    save()
    status, data = call(s, method, path, body)
    J['operations'][key].update(status=status, response=data)
    save()
    assert status == expected, (key, status, data)
    print('WRITE', key, status, flush=True)
    return data


def reject(s, key, path, body, expected):
    """Guard probes: must be refused, so nothing is written."""
    if key in J['rejections']:
        return J['rejections'][key]
    status, data = call(s, 'POST', path, body)
    J['rejections'][key] = {'path': path, 'request': body, 'status': status, 'response': data, 'expected': expected}
    save()
    print('REJECT', key, status, data.get('detail') if isinstance(data, dict) else data, flush=True)
    return J['rejections'][key]


def read(s, path, params=None):
    status, data = call(s, 'GET', path, params=params)
    assert status == 200, (path, status, data)
    return data


def opening(s, key, body):
    entry = write(s, key, '/api/opening-balances', body)['entry']['id']
    write(s, key + '-post', f'/api/opening-balances/{entry}/post', {'confirmed': True})
    J['ids'][key] = entry
    return entry


def staff_journey(s, bank):
    ids = J['ids']
    staff = write(s, 'staff-create', '/api/salary-v2/staff', {'name': TAG + ' Staff', 'phone': '9017599101', 'designation': 'TEST site engineer',
        'joining_date': '2026-07-01', 'base_salary': 1000.07, 'pf_enabled': True,
        'site_allocations': [{'site_id': A, 'allocation_pct': 60, 'effective_from': '2026-07-01'}, {'site_id': B, 'allocation_pct': 40, 'effective_from': '2026-07-01'}]})['staff']
    ids.update(staff_id=staff['id'], staff_party_id=staff['masters_party_id'])
    pid, sid = staff['masters_party_id'], staff['id']
    opening(s, 'arrears-300', {'kind': 'salary_arrears', 'entity_id': sid, 'site_id': A, 'effective_date': '2026-07-01', 'amount': 300,
        'direction': 'credit', 'reference': TAG + ' arrears 300', 'notes': 'TEST dated salary arrears carry-forward'})
    opening(s, 'opening-advance-50', {'kind': 'staff_advance', 'entity_id': pid, 'site_id': B, 'effective_date': '2026-07-01', 'amount': 50,
        'direction': 'credit', 'reference': TAG + ' advance 50', 'notes': 'TEST dated staff advance carry-forward'})
    adv = write(s, 'advance-200', '/api/staff-advances', {'advance_date': '2026-07-10', 'staff_party_id': pid, 'site_id': A, 'amount': 200,
        'is_cash': False, 'bank_account_id': bank, 'purpose': 'TEST B1 advance', 'remarks': 'TEST bank advance 200'})
    ids.update(advance_id=adv['advance']['id'], advance_payment_id=adv['payment']['id'])
    july = write(s, 'payroll-2026-07', '/api/salary-v2/payroll/run', {'month': '2026-07', 'staff_ids': [sid], 'override_components': {sid: {'advance_recovery': 150}}})['slips'][0]
    ids['july_slip'] = july['id']
    pay = lambda key, slip, amount, when: write(s, key, '/api/salary-v2/payments', {'slip_id': slip, 'amount': amount, 'payment_date': when,
        'payment_mode': 'bank', 'bank_account_id': bank, 'remarks': 'TEST ' + key})['payment']
    ids['pay_july_500'] = pay('pay-july-500', july['id'], 500, '2026-08-05')['id']
    ids['pay_arrears_120'] = pay('pay-arrears-120', ids['arrears-300'], 120, '2026-08-06')['id']
    refund = write(s, 'refund-40', f"/api/staff-advances/{ids['advance_id']}/settle", {'settlement_date': '2026-08-10', 'amount': 40,
        'settlement_type': 'bank_refund', 'bank_account_id': bank, 'remarks': 'TEST bank refund 40'})
    ids.update(refund_settlement=refund['settlement']['id'], refund_payment=refund['payment']['id'])
    write(s, 'refund-40-reverse', f"/api/source-actions/staff_advances/{ids['advance_id']}", {'action': 'reverse_settlement',
        'target_id': ids['refund_settlement'], 'date': '2026-08-12', 'reason': 'TEST refund cheque bounced'})
    aug = write(s, 'payroll-2026-08', '/api/salary-v2/payroll/run', {'month': '2026-08', 'staff_ids': [sid]})['slips'][0]
    ids['aug_slip'] = aug['id']
    detail = read(s, f"/api/staff-advances/{ids['advance_id']}")
    recovery = next(r for r in detail['settlements'] if r['settlement_type'] == 'salary_recovery')
    ids['recovery_100'] = recovery['id']
    write(s, 'recovery-100-reverse', f"/api/source-actions/staff_advances/{ids['advance_id']}", {'action': 'reverse_settlement',
        'target_id': recovery['id'], 'date': '2026-09-01', 'reason': 'TEST recovery deferred'})
    ids['pay_july_rest'] = pay('pay-july-430.07', july['id'], 430.07, '2026-09-02')['id']
    ids['pay_aug_full'] = pay('pay-aug-980.07', aug['id'], 980.07, '2026-09-03')['id']
    rev = write(s, 'pay-aug-reverse', f"/api/salary-v2/payments/{ids['pay_aug_full']}/reverse", {'reversal_date': '2026-09-05', 'reason': 'TEST duplicate payout'})
    ids.update(pay_aug_reversal=rev['reversal']['id'], pay_aug_reversal_cash=rev['payment']['id'])
    ids['pay_aug_400'] = pay('pay-aug-400', aug['id'], 400, '2026-09-06')['id']
    save()
    reject(s, 'reverse-contra', f"/api/salary-v2/payments/{ids['pay_aug_reversal']}/reverse", {'reversal_date': '2026-09-07', 'reason': 'TEST contra of contra'}, 409)
    reject(s, 'reverse-before-payout', f"/api/salary-v2/payments/{ids['pay_aug_400']}/reverse", {'reversal_date': '2026-09-01', 'reason': 'TEST predated reversal'}, 400)
    reject(s, 'overpay-aug', '/api/salary-v2/payments', {'slip_id': aug['id'], 'amount': 580.08, 'payment_date': '2026-09-07', 'payment_mode': 'bank', 'bank_account_id': bank, 'remarks': 'TEST overpay'}, 400)
    status, again = call(s, 'POST', f"/api/salary-v2/payments/{ids['pay_aug_full']}/reverse", {'reversal_date': '2026-09-08', 'reason': 'TEST retry same reversal'})
    J['rejections']['reverse-retry'] = {'status': status, 'response': again, 'expected': 200}
    save()
    # 400 payout was reversed through the Salary Payments screen (journal key ui-reverse-aug-400); repay it natively.
    assert J['operations'].get('ui-reverse-aug-400', {}).get('status') == 200, 'Run the UI reversal step first'
    ids['pay_aug_400_again'] = pay('pay-aug-400-again', aug['id'], 400, '2026-09-08')['id']
    save()


def lender_journey(s, bank):
    ids = J['ids']
    lender = write(s, 'lender-party', '/api/parties', {'name': TAG + ' Lender', 'code': 'B1LENDER', 'party_type': 'lender',
        'opening_balance': 0, 'opening_balance_type': 'cr'})['party']['id']
    ids['lender_party_id'] = lender
    loan = lambda key, body: write(s, key, '/api/loans-v2', {'lender_type': 'PARTY', 'lender_party_id': lender, 'interest_frequency': 'MONTHLY',
        'repayment_type': 'INTEREST_ONLY', 'day_count_convention': 'ACTUAL/365', 'tenure_months': 12, 'bank_account_id': bank,
        'principal_basis': 'drawdowns', 'notes': 'TEST ' + TAG, **body})['loan']['id']
    l1 = ids['loan1'] = loan('loan1', {'loan_name': TAG + ' L1', 'start_date': '2026-07-01', 'principal_amount': 100000, 'interest_rate': 12, 'site_id': A})
    draw = lambda key, when, amount: write(s, key, f'/api/loans-v2/{l1}/disbursements', {'date': when, 'amount': amount, 'bank_account_id': bank,
        'reference': TAG + ' ' + key, 'remarks': 'TEST ' + key})['disbursement']['id']
    ids['draw_50000'] = draw('draw-50000', '2026-07-01', 50000)
    ids['draw_20000'] = draw('draw-20000', '2026-07-15', 20000)
    pay = lambda key, loan_id, when, interest, principal, target=None: write(s, key, f'/api/loans-v2/{loan_id}/payments', {'date': when,
        'amount_total': round(interest + principal, 2), 'allocation_interest': interest, 'allocation_principal': principal,
        'linked_schedule_id': target, 'bank_account_id': bank, 'remarks': 'TEST ' + key})['payment']['id']
    ids['l1_interest_1000'] = pay('l1-interest-1000', l1, '2026-08-01', 1000, 0)
    ids['l1_principal_10000'] = pay('l1-principal-10000', l1, '2026-08-20', 0, 10000)
    write(s, 'l1-principal-reverse', f"/api/loans-v2/{l1}/payments/{ids['l1_principal_10000']}/reverse", {'date': '2026-08-25', 'reason': 'TEST cheque returned'})
    write(s, 'l1-rate-10', f'/api/loans-v2/{l1}/rate-changes', {'date': '2026-09-01', 'interest_rate': 10, 'reason': 'TEST negotiated rate'})
    october = next(r['id'] for r in read(s, f'/api/loans-v2/{l1}/schedule')['schedule'] if r['period_start_date'] == '2026-10-01')
    ids['l1_october'] = october
    ids['l1_prepay_500'] = pay('l1-prepay-october-500', l1, '2026-09-03', 500, 0, october)
    write(s, 'l1-refund-200', f'/api/loans-v2/{l1}/interest-refunds', {'date': '2026-09-04', 'amount': 200, 'linked_schedule_id': october,
        'bank_account_id': bank, 'reason': 'TEST unused prepaid interest'})
    write(s, 'l1-draw-reverse', f'/api/source-actions/loans_v2/{l1}', {'action': 'reverse_drawdown', 'target_id': ids['draw_20000'],
        'date': '2026-09-10', 'reason': 'TEST drawdown returned'})
    ids['l1_pay_6500'] = pay('l1-pay-6500', l1, '2026-10-01', 1500, 5000)
    l2 = ids['loan2'] = loan('loan2', {'loan_name': TAG + ' L2', 'start_date': '2026-06-01', 'principal_amount': 30000, 'interest_rate': 9, 'site_id': B})
    opening(s, 'l2-principal-30000', {'kind': 'loan', 'entity_id': l2, 'effective_date': '2026-07-01', 'amount': 30000, 'direction': 'credit',
        'reference': TAG + ' L2 principal', 'notes': 'TEST dated loan principal carry-forward'})
    opening(s, 'l2-prior-interest-450', {'kind': 'loan_interest_due', 'entity_id': l2, 'effective_date': '2026-07-01', 'amount': 450,
        'direction': 'credit', 'reference': TAG + ' L2 prior interest', 'notes': 'TEST prior accrued interest payable'})
    opening(s, 'l2-prepaid-100', {'kind': 'loan_interest_credit', 'entity_id': l2, 'effective_date': '2026-07-01', 'amount': 100,
        'direction': 'credit', 'reference': TAG + ' L2 prepaid credit', 'notes': 'TEST prepaid interest carried forward'})
    ids['l2_prior_450'] = pay('l2-prior-450', l2, '2026-08-01', 450, 0, ids['l2-prior-interest-450'])
    ids['l2_interest_300'] = pay('l2-interest-300', l2, '2026-09-01', 300, 0)
    save()


def lender_guards(s, bank):
    ids = J['ids']
    l1, l2 = ids['loan1'], ids['loan2']
    body = lambda when, interest, principal, target=None: {'date': when, 'amount_total': round(interest + principal, 2), 'allocation_interest': interest,
        'allocation_principal': principal, 'linked_schedule_id': target, 'bank_account_id': bank, 'remarks': 'TEST guard'}
    reject(s, 'l1-draw-reverse-again', f'/api/source-actions/loans_v2/{l1}', {'action': 'reverse_drawdown', 'target_id': ids['draw_20000'],
        'date': '2026-11-01', 'reason': 'TEST second reversal'}, 409)
    reject(s, 'l1-refund-excess', f'/api/loans-v2/{l1}/interest-refunds', {'date': '2026-11-01', 'amount': 5000, 'linked_schedule_id': ids['l1_october'],
        'bank_account_id': bank, 'reason': 'TEST refund beyond prepaid'}, 409)
    reject(s, 'l1-overpay-principal', f'/api/loans-v2/{l1}/payments', body('2026-11-01', 0, 50000), 409)
    reject(s, 'l1-backdated-pay', f'/api/loans-v2/{l1}/payments', body('2026-08-30', 100, 0), 409)
    reject(s, 'l1-reverse-twice', f"/api/loans-v2/{l1}/payments/{ids['l1_principal_10000']}/reverse", {'date': '2026-11-01', 'reason': 'TEST second reversal'}, 409)
    reject(s, 'l1-overdraw', f'/api/loans-v2/{l1}/disbursements', {'date': '2026-11-01', 'amount': 60000, 'bank_account_id': bank,
        'reference': TAG + ' overdraw', 'remarks': 'TEST beyond approved'}, 409)
    reject(s, 'l1-close-open', f'/api/loans-v2/{l1}/close', {'date': '2026-11-01', 'reason': 'TEST close with balance'}, 409)
    reject(s, 'l2-draw-beyond-opening', f'/api/loans-v2/{l2}/disbursements', {'date': '2026-11-01', 'amount': 1, 'bank_account_id': bank,
        'reference': TAG + ' L2 extra', 'remarks': 'TEST beyond approved'}, 409)
    reject(s, 'l2-prior-overpay', f'/api/loans-v2/{l2}/payments', body('2026-11-01', 1, 0, ids['l2-prior-interest-450']), 409)
    reject(s, 'l2-before-start', f'/api/loans-v2/{l2}/payments', body('2026-05-31', 10, 0), 409)


def main():
    s = login_session(FIX['company']['company_code'], FIX['company']['owner_phone'])
    if 'bank_id' not in J['ids']:
        existing = read(s, '/api/bank-accounts', {'limit': 500})['accounts']
        assert not any(b['bank_name'] == TAG + ' Bank' for b in existing), 'Unjournalled fixture bank exists: reconcile'
    bank = J['ids']['bank_id'] = write(s, 'bank-create', '/api/bank-accounts', {'bank_name': TAG + ' Bank', 'account_name': TAG,
        'account_no': '175199001', 'ifsc_code': 'SBIN0001750', 'opening_balance': 0, 'opening_balance_date': '2026-06-30'})['account']['id']
    opening(s, 'bank-opening', {'kind': 'bank', 'entity_id': bank, 'effective_date': '2026-06-30', 'amount': 300000, 'direction': 'credit',
        'reference': TAG + ' bank opening', 'notes': 'TEST isolated dated bank opening'})
    staff_journey(s, bank)
    lender_journey(s, bank)
    lender_guards(s, bank)
    J['complete'] = True
    save()
    print('IDS', json.dumps(J['ids'], indent=1))


if __name__ == '__main__':
    main()
