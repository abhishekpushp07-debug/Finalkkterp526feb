"""Batch7 — one complete 0→end salary journey on FU1750 through the app's public APIs (journaled, resumable).

Staff B7TEST Payroll Staff: base 12000.40, PF+ESI, Site A 70% / Site B 30%.
Sep-2026 slip (bonus 500.25, penalty 100.10, advance recovery 1000) and Oct-2026 slip (recovery 500) against one
1500 bank advance; payouts by bank + Factory cash, one payout reversal and re-pay, guard probes that must write
nothing. Ends with salary due 0 and advance 0. Recorded writes are never replayed.
Test data is removed afterwards by cleanup.py (user choice: "Test ke baad hata do").
"""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session  # noqa: E402

FILE = Path('/app/test_reports/batch7/salary_journey.json')
J = json.loads(FILE.read_text()) if FILE.exists() else {'operations': {}, 'requests': [], 'ids': {}, 'rejections': {}}
A, B = '784cea58-f95f-4a1a-9ecb-b02c01269803', '773bec4c-ef2f-417a-a70d-353efdfb07d7'
BANK = 'a0cfd978-ab7b-4975-8c00-fbd4081c01ca'
TAG = 'B7TEST'


def save():
    tmp = FILE.with_suffix('.tmp')
    tmp.write_text(json.dumps(J, indent=2, default=str))
    tmp.replace(FILE)


def call(s, method, path, body=None):
    started = time.monotonic()
    r = s.request(method, BASE_URL + path, json=body, timeout=120)
    data = r.json() if 'json' in r.headers.get('content-type', '') else {'text': r.text[:300]}
    J['requests'].append({'method': method, 'path': path, 'request': body, 'status': r.status_code,
                          'seconds': round(time.monotonic() - started, 3), 'response': data, 'at': datetime.now(timezone.utc).isoformat()})
    save()
    return r.status_code, data


def write(s, key, path, body, expected=200):
    old = J['operations'].get(key)
    if old:
        assert old['request'] == body and old['path'] == path, f'Resume input changed for {key}'
        assert 'status' in old, f'Uncertain write {key}: reconcile before retry'
        return old['response']
    J['operations'][key] = {'path': path, 'request': body, 'started_at': datetime.now(timezone.utc).isoformat()}
    save()
    status, data = call(s, 'POST', path, body)
    J['operations'][key].update(status=status, response=data)
    save()
    assert status == expected, (key, status, data)
    print('WRITE', key, status, flush=True)
    return data


def reject(s, key, path, body, expected):
    if key not in J['rejections']:
        status, data = call(s, 'POST', path, body)
        J['rejections'][key] = {'path': path, 'request': body, 'status': status, 'response': data, 'expected': expected}
        save()
        print('REJECT', key, status, data.get('detail') if isinstance(data, dict) else data, flush=True)
    assert J['rejections'][key]['status'] == expected, J['rejections'][key]


def pay(s, key, slip, amount, when, mode='bank'):
    body = {'slip_id': slip, 'amount': amount, 'payment_date': when, 'payment_mode': mode,
            'bank_account_id': BANK if mode != 'cash' else None, 'remarks': f'{TAG} {key}'}
    return write(s, key, '/api/salary-v2/payments', body)['payment']


def journey(s):
    ids = J['ids']
    staff = write(s, 'staff-create', '/api/salary-v2/staff', {'name': f'{TAG} Payroll Staff', 'phone': '9017599701',
        'designation': f'{TAG} Supervisor', 'joining_date': '2026-09-01', 'base_salary': 12000.40, 'pf_enabled': True, 'esi_enabled': True,
        'site_allocations': [{'site_id': A, 'allocation_pct': 70, 'effective_from': '2026-09-01'},
                             {'site_id': B, 'allocation_pct': 30, 'effective_from': '2026-09-01'}]})['staff']
    ids.update(staff_id=staff['id'], party_id=staff['masters_party_id'])
    sid, pid = staff['id'], staff['masters_party_id']
    adv = write(s, 'advance-1500', '/api/staff-advances', {'advance_date': '2026-09-10', 'staff_party_id': pid, 'site_id': A,
        'amount': 1500, 'is_cash': False, 'bank_account_id': BANK, 'purpose': f'{TAG} advance', 'remarks': f'{TAG} bank advance 1500'})
    ids.update(advance_id=adv['advance']['id'], advance_payment_id=adv['payment']['id'])
    sep = write(s, 'payroll-2026-09', '/api/salary-v2/payroll/run', {'month': '2026-09', 'staff_ids': [sid],
        'override_components': {sid: {'bonus': 500.25, 'penalty': 100.10, 'advance_recovery': 1000}}})['slips'][0]
    ids['sep_slip'] = sep['id']
    save()
    reject(s, 'pay-before-slip-date', '/api/salary-v2/payments', {'slip_id': sep['id'], 'amount': 100, 'payment_date': '2026-09-29',
        'payment_mode': 'bank', 'bank_account_id': BANK, 'remarks': f'{TAG} predated payout'}, 400)
    ids['pay_sep_6000'] = pay(s, 'pay-sep-6000', sep['id'], 6000, '2026-10-03')['id']
    ids['pay_sep_cash'] = pay(s, 'pay-sep-cash-50.25', sep['id'], 50.25, '2026-10-05', 'cash')['id']
    ids['pay_sep_5020'] = pay(s, 'pay-sep-5020.29', sep['id'], 5020.29, '2026-10-07')['id']
    rev = write(s, 'pay-sep-5020.29-reverse', f"/api/salary-v2/payments/{ids['pay_sep_5020']}/reverse",
                {'reversal_date': '2026-10-09', 'reason': f'{TAG} duplicate payout'})
    ids.update(pay_sep_reversal=rev['reversal']['id'], pay_sep_reversal_cash=rev['payment']['id'])
    save()
    reject(s, 'overpay-sep', '/api/salary-v2/payments', {'slip_id': sep['id'], 'amount': 5020.30, 'payment_date': '2026-10-09',
        'payment_mode': 'bank', 'bank_account_id': BANK, 'remarks': f'{TAG} overpay'}, 400)
    ids['pay_sep_5020_again'] = pay(s, 'pay-sep-5020.29-again', sep['id'], 5020.29, '2026-10-10')['id']
    reject(s, 'recovery-beyond-advance', '/api/salary-v2/payroll/run', {'month': '2026-10', 'staff_ids': [sid],
        'override_components': {sid: {'advance_recovery': 600}}}, 409)
    oct_ = write(s, 'payroll-2026-10', '/api/salary-v2/payroll/run', {'month': '2026-10', 'staff_ids': [sid],
        'override_components': {sid: {'advance_recovery': 500}}})['slips'][0]
    ids['oct_slip'] = oct_['id']
    save()
    ids['pay_oct_10000'] = pay(s, 'pay-oct-10000', oct_['id'], 10000, '2026-11-05')['id']
    reject(s, 'cash-beyond-factory', '/api/salary-v2/payments', {'slip_id': oct_['id'], 'amount': 1170.39, 'payment_date': '2026-11-12',
        'payment_mode': 'cash', 'bank_account_id': None, 'remarks': f'{TAG} cash beyond factory'}, 409)
    ids['pay_oct_rest'] = pay(s, 'pay-oct-1170.39', oct_['id'], 1170.39, '2026-11-12')['id']
    save()


if __name__ == '__main__':
    journey(login_session('FU1750', '9017532522'))
    print(json.dumps(J['ids'], indent=1))
