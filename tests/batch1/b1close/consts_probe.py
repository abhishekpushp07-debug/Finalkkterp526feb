import json, sys
sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session
from dotenv import dotenv_values
from pymongo import MongoClient
env = dotenv_values('/app/backend/.env'); db = MongoClient(env['MONGO_URL'])[env['DB_NAME']]
cid = 'ba520f66-00a8-4cb7-be9f-2a16f3841947'
s = login_session('FU1750', '9017532522')
S = json.load(open('/app/test_reports/batch1/supplier_ledger_journey.json'))
T = json.load(open('/app/test_reports/batch1/trade_journey.json'))
U = json.load(open('/app/test_reports/batch1/trade_ui_journey.json'))
P = {'supplier': S['supplier_id'], 'ret_supplier': S['retention_supplier_id'], 'labour': T['parties']['labour_contractor'], 'sub': T['parties']['subcontractor'],
     'ui_labour': U['parties']['labour_contractor'], 'ui_sub': U['parties']['subcontractor']}
for name, pid in P.items():
    led = s.get(BASE_URL + f'/api/ledgers/{pid}', timeout=60).json()['summary']
    q = s.get(BASE_URL + '/api/simple-reports/suppliers/transactions', params={'supplier_ids': pid}, timeout=60).json()['sections']
    cash = round(sum(p['amount'] for p in db.payments.find({'company_id': cid, 'party_id': pid})), 2)
    bills = [b['id'] for b in db.bills.find({'company_id': cid, 'party_id': pid}, {'id': 1})]
    tax = round(sum(r['amount'] for r in db.bill_withholding_remittances.find({'company_id': cid, 'bill_id': {'$in': bills}})), 2)
    rows = q['transactions']
    neg = [r['type'] for r in rows if min(r['unapplied_advance'], r['held_retention'], r['tax_due']) < 0]
    sites = sorted({r['site_name'] for r in rows})
    print(name, 'ledger', led['payable_now'], led['held_retention'], led['withholding_due'], led['unapplied_advance'], led['cash_paid_net'],
          '| Q02', q['summary']['closing_supplier_liability'], q['summary']['closing_held_retention'], q['summary']['closing_tax_due'], q['summary']['closing_unapplied_advance'],
          q['summary']['period_supplier_cash_net'], q['summary']['period_tax_remitted'], '| DB cash', cash, 'tax', tax, 'neg', neg, sites, 'n', len(rows),
          'pays', db.payments.count_documents({'company_id': cid, 'party_id': pid}), 'bills', len(bills))
