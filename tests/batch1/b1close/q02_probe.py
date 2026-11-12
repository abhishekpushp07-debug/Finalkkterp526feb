import json, sys
sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session
s = login_session('FU1750', '9017532522')
S = json.load(open('/app/test_reports/batch1/supplier_ledger_journey.json'))
pid = sys.argv[1] if len(sys.argv) > 1 else S['supplier_id']
led = s.get(BASE_URL + f'/api/ledgers/{pid}', timeout=60).json()
print('LEDGER', {k: v for k, v in led['summary'].items() if not isinstance(v, (list, dict))})
for e in led['entries']:
    print(f"  {e['date']} {e['type']:<26} {e.get('site_name','')[:14]:<14} D{e['debit']:>8} C{e['credit']:>8} B{e['balance']:>8} | {e['description'][:60]}")
q = s.get(BASE_URL + '/api/simple-reports/suppliers/transactions', params={'supplier_ids': pid}, timeout=60).json()
print('Q02', q['sections']['summary'])
for e in q['sections']['transactions']:
    print(f"  {e['date']} {e['type']:<22} {e['source_type']:<8} L{e['liability_delta']:>8} H{e['held_delta']:>6} T{e['tax_delta']:>5} A{e['advance_delta']:>8} cash{e['cash_out']:>8} | liab {e['supplier_liability']:>7} held {e['held_retention']:>6} tax {e['tax_due']:>5} adv {e['unapplied_advance']:>7} pay {e['payable_now']:>7} net {e['net_position']:>7}")
