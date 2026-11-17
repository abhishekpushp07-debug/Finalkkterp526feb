"""Batch12 Bank book / loans / interest / FD-BG — one complete 0→end journey on FU1750 through the app's own APIs (journaled, resumable).

Masters ("B12 TEST …"): bank with a dated opening 2,00,000 (20-Oct); lender party.
Loans: L1 Site A 1,00,000 @12% (draw 60,000 · draw 20,000 reversed · interest 600 · principal 10,000 reversed · principal 5,000);
L2 Site B 50,000 @9% (draw 50,000 · interest 400 · refund 100 of unused interest).
FD/BG: FD1 Site A funded 40,000 (release 10,000+120 reversed, release 10,000+150) backing BG1 30,000 (lien 30,000 → 20,000; charges 300+54 GST, 100);
FD2 Site B record-only 15,000 (no bank); BG2 Site B 10,000 (charge 150) closed; FD3 Site B 8,000 closed 13-Nov for 8,050 (interest 60, loss 10).
Bank closing expected 2,73,696.00. Probes must write nothing. Cleanup after testing (user: "Test ke baad hata do").
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session, BASE_URL  # noqa: E402

JOURNAL = Path('/app/test_reports/batch12/finance_journey.json')
CID = 'ba520f66-00a8-4cb7-be9f-2a16f3841947'
SITE_A, SITE_B = '784cea58-f95f-4a1a-9ecb-b02c01269803', '773bec4c-ef2f-417a-a70d-353efdfb07d7'
COUNTED = ('bank_accounts', 'opening_balances', 'parties', 'loans_v2', 'loan_disbursements_v2', 'loan_payments_v2', 'loan_schedule_v2', 'payments',
           'fd_master', 'fd_cash_movements', 'fd_income', 'bg_master', 'bg_charges', 'bg_lien_events', 'expenses', 'other_income', 'audit_logs', 'business_commands')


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
    idem = hashlib.sha256(f'FU1750:batch12:{key}'.encode()).hexdigest()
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


def get(s, path, params=None):
    r = s.get(f'{BASE_URL}{path}', params=params, timeout=60)
    assert r.status_code == 200, f'{path}: {r.status_code} {r.text[:200]}'
    return r.json()


def masters(state, s):
    ids = state.setdefault('ids', {})
    if 'bank' not in ids:
        ids['bank'] = op(state, s, 'bank', 'POST', '/api/bank-accounts', {'bank_name': 'B12 TEST Bank', 'account_name': 'B12 TEST Finance',
                         'account_no': '175120001', 'ifsc_code': 'SBIN0001752', 'opening_balance': 0, 'opening_balance_date': '2026-10-20'})['response']['account']['id']
    if 'bank_opening' not in ids:
        ids['bank_opening'] = op(state, s, 'bank_opening', 'POST', '/api/opening-balances', {'kind': 'bank', 'entity_id': ids['bank'],
            'effective_date': '2026-10-20', 'amount': 200000, 'direction': 'credit', 'reference': 'B12 TEST bank opening',
            'notes': 'Isolated dated opening for the Batch12 journey'})['response']['entry']['id']
    op(state, s, 'bank_opening_post', 'POST', f"/api/opening-balances/{ids['bank_opening']}/post", {'confirmed': True})
    if 'lender' not in ids:
        ids['lender'] = op(state, s, 'party_lender', 'POST', '/api/parties', {'party_type': 'lender', 'name': 'B12 TEST Lender', 'code': 'B12LNDR',
                           'opening_balance': 0, 'opening_balance_type': 'cr'})['response']['party']['id']
    save(state)
    return ids


def journey(state, s):
    ids = masters(state, s)
    bank = ids['bank']

    def keep(key, method, path, body, pick):
        if key not in ids:
            ids[key] = pick(op(state, s, key, method, path, body)['response'])
            save(state)
        return ids[key]

    def loan(key, name, start, principal, rate, site):
        return keep(key, 'POST', '/api/loans-v2', {'lender_type': 'PARTY', 'lender_party_id': ids['lender'], 'loan_name': name, 'start_date': start,
                    'principal_amount': principal, 'principal_basis': 'drawdowns', 'interest_rate': rate, 'interest_frequency': 'MONTHLY',
                    'repayment_type': 'INTEREST_ONLY', 'day_count_convention': 'ACTUAL/365', 'tenure_months': 12, 'site_id': site,
                    'bank_account_id': bank, 'notes': f'B12 TEST {key}'}, lambda r: r['loan']['id'])

    def draw(key, loan_key, day, amount):
        return keep(key, 'POST', f"/api/loans-v2/{ids[loan_key]}/disbursements", {'date': day, 'amount': amount, 'bank_account_id': bank,
                    'reference': f'B12 {key}', 'remarks': f'B12 TEST {key}'}, lambda r: r['disbursement']['id'])

    def pay(key, loan_key, day, interest, principal):
        return keep(key, 'POST', f"/api/loans-v2/{ids[loan_key]}/payments", {'date': day, 'amount_total': round(interest + principal, 2),
                    'allocation_interest': interest, 'allocation_principal': principal, 'bank_account_id': bank, 'remarks': f'B12 TEST {key}'},
                    lambda r: r['payment']['id'])

    def fd(key, site, number, principal, start, maturity, rate, basis='funded'):
        return keep(key, 'POST', '/api/fd-bg/fd', {'site_id': site, 'bank_account_id': bank, 'fd_number': number, 'principal_amount': principal,
                    'start_date': start, 'maturity_date': maturity, 'interest_rate': rate, 'funding_basis': basis, 'notes': f'B12 TEST {key}'},
                    lambda r: r['fd']['id'])

    def bg(key, site, number, amount, issue, expiry, fd_key=None, lien=None):
        return keep(key, 'POST', '/api/fd-bg/bg', {'site_id': site, 'bg_number': number, 'bank_account_id': bank, 'beneficiary_name': 'B12 TEST PWD Division',
                    'bg_amount': amount, 'issue_date': issue, 'expiry_date': expiry, 'linked_fd_id': ids[fd_key] if fd_key else None,
                    'lien_amount': lien, 'notes': f'B12 TEST {key}'}, lambda r: r['bg']['id'])

    def charge(key, bg_key, day, kind, amount, gst=0):
        op(state, s, key, 'POST', f"/api/fd-bg/bg/{ids[bg_key]}/charges", {'charge_date': day, 'charge_type': kind, 'amount': amount, 'gst_amount': gst,
           'payment_reference': f'B12 {key}', 'remarks': f'B12 TEST {key}'})

    def action(key, module, target, body):
        op(state, s, key, 'POST', f'/api/source-actions/{module}/{ids[target]}', body)

    loan('l1', 'B12 TEST L1', '2026-10-21', 100000, 12, SITE_A)
    draw('d1', 'l1', '2026-10-21', 60000)
    fd('fd1', SITE_A, 'B12-FD-01', 40000, '2026-10-22', '2027-10-22', 7)
    fd('fd2', SITE_B, 'B12-FD-02', 15000, '2026-10-23', '2026-11-30', 6.5, 'record_only')
    bg('bg1', SITE_A, 'B12-BG-01', 30000, '2026-10-24', '2027-04-24', 'fd1', 30000)
    charge('c1', 'bg1', '2026-10-24', 'COMMISSION', 300, 54)
    loan('l2', 'B12 TEST L2', '2026-10-25', 50000, 9, SITE_B)
    draw('d3', 'l2', '2026-10-25', 50000)
    charge('c2', 'bg1', '2026-10-26', 'STAMP', 100)
    bg('bg2', SITE_B, 'B12-BG-02', 10000, '2026-10-27', '2027-01-27')
    charge('c3', 'bg2', '2026-10-27', 'COMMISSION', 150)
    draw('d2', 'l1', '2026-10-28', 20000)
    fd('fd3', SITE_B, 'B12-FD-03', 8000, '2026-10-29', '2026-11-29', 6)
    action('rd2', 'loans_v2', 'l1', {'action': 'reverse_drawdown', 'target_id': ids['d2'], 'date': '2026-10-30', 'reason': 'B12 TEST drawdown credited twice'})
    pay('p1', 'l1', '2026-11-01', 600, 0)
    pay('p4', 'l2', '2026-11-05', 400, 0)
    action('r1', 'fd_master', 'fd1', {'action': 'release', 'date': '2026-11-06', 'reason': 'B12 TEST part release', 'amount': 10000, 'interest': 120, 'principal_loss': 0})
    op(state, s, 'rf1', 'POST', f"/api/loans-v2/{ids['l2']}/interest-refunds", {'date': '2026-11-06', 'amount': 100, 'bank_account_id': bank,
       'reason': 'B12 TEST unused prepaid interest returned'})
    action('lien1', 'bg_master', 'bg1', {'action': 'change_lien', 'date': '2026-11-07', 'reason': 'B12 TEST bank reduced lien', 'amount': 20000})
    if 'r1_move' not in ids:
        moves = get(s, f"/api/fd-bg/fd/{ids['fd1']}").get('cash_movements') or []
        ids['r1_move'] = next(m['id'] for m in moves if m.get('movement_date') == '2026-11-06' and m.get('amount', 0) > 0)
        save(state)
    action('rr1', 'fd_master', 'fd1', {'action': 'reverse_release', 'target_id': ids['r1_move'], 'date': '2026-11-08', 'reason': 'B12 TEST release booked with wrong interest'})
    action('r2', 'fd_master', 'fd1', {'action': 'release', 'date': '2026-11-09', 'reason': 'B12 TEST part release corrected', 'amount': 10000, 'interest': 150, 'principal_loss': 0})
    pay('p2', 'l1', '2026-11-10', 0, 10000)
    op(state, s, 'rv2', 'POST', f"/api/loans-v2/{ids['l1']}/payments/{ids['p2']}/reverse", {'date': '2026-11-12', 'reason': 'B12 TEST cheque returned'})
    op(state, s, 'fd3_close', 'POST', f"/api/fd-bg/fd/{ids['fd3']}/close", {'amount_received': 8050, 'interest_earned': 60, 'close_date': '2026-11-13',
       'interest_to_site': True, 'principal_loss': 10, 'reason': 'B12 TEST premature closure (penalty 10)'})
    pay('p3', 'l1', '2026-11-14', 0, 5000)
    op(state, s, 'bg2_close', 'POST', f"/api/fd-bg/bg/{ids['bg2']}/close", None)
    return ids


def probes(state, s, ids):
    bank = ids['bank']
    act = lambda key, module, target, body: op(state, s, key, 'POST', f'/api/source-actions/{module}/{ids[target]}', body, expected=(409,))  # noqa: E731
    act('x_fd_over_release', 'fd_master', 'fd1', {'action': 'release', 'date': '2026-11-15', 'reason': 'B12 probe over release', 'amount': 25000, 'interest': 0, 'principal_loss': 0})
    act('x_fd_reverse_twice', 'fd_master', 'fd1', {'action': 'reverse_release', 'target_id': ids['r1_move'], 'date': '2026-11-15', 'reason': 'B12 probe reverse again'})
    act('x_draw_reverse_twice', 'loans_v2', 'l1', {'action': 'reverse_drawdown', 'target_id': ids['d2'], 'date': '2026-11-15', 'reason': 'B12 probe reverse again'})
    op(state, s, 'x_overdraw', 'POST', f"/api/loans-v2/{ids['l1']}/disbursements", {'date': '2026-11-15', 'amount': 50000, 'bank_account_id': bank,
       'reference': 'B12 X', 'remarks': 'B12 probe beyond approved'}, expected=(409,))
    op(state, s, 'x_pay_reverse_twice', 'POST', f"/api/loans-v2/{ids['l1']}/payments/{ids['p2']}/reverse", {'date': '2026-11-15', 'reason': 'B12 probe reverse again'}, expected=(409,))
    op(state, s, 'x_refund_excess', 'POST', f"/api/loans-v2/{ids['l2']}/interest-refunds", {'date': '2026-11-15', 'amount': 5000, 'bank_account_id': bank,
       'reason': 'B12 probe refund beyond prepaid'}, expected=(409,))
    op(state, s, 'x_overpay_principal', 'POST', f"/api/loans-v2/{ids['l1']}/payments", {'date': '2026-11-15', 'amount_total': 90000, 'allocation_interest': 0,
       'allocation_principal': 90000, 'bank_account_id': bank, 'remarks': 'B12 probe'}, expected=(409,))
    op(state, s, 'x_charge_closed_bg', 'POST', f"/api/fd-bg/bg/{ids['bg2']}/charges", {'charge_date': '2026-11-15', 'charge_type': 'COMMISSION', 'amount': 10,
       'gst_amount': 0, 'remarks': 'B12 probe'}, expected=(409,))
    viewer_b = login_session('FU1750', '9017532603')
    op(state, viewer_b, 'x_viewer_b_fd_site_a', 'POST', '/api/fd-bg/fd', {'site_id': SITE_A, 'bank_account_id': bank, 'fd_number': 'B12-FD-X',
       'principal_amount': 1, 'start_date': '2026-11-15', 'maturity_date': '2027-11-15', 'funding_basis': 'funded'}, expected=(403,))
    reader = login_session('FU1750', '9017532604')
    op(state, reader, 'x_reader_loan_pay', 'POST', f"/api/loans-v2/{ids['l1']}/payments", {'date': '2026-11-15', 'amount_total': 1, 'allocation_interest': 1,
       'allocation_principal': 0, 'bank_account_id': bank, 'remarks': 'B12 probe'}, expected=(403,))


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
