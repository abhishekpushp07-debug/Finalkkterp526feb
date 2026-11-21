"""Shared route list + id filling for the Phase 2 sweeps (no login here)."""
import json
import re
from pathlib import Path

from dotenv import dotenv_values
from pymongo import MongoClient

BASE = dotenv_values('/app/frontend/.env')['REACT_APP_BACKEND_URL'].rstrip('/')
env = dotenv_values('/app/backend/.env')
mdb = MongoClient(env['MONGO_URL'])[env['DB_NAME']]
POL = json.loads(Path('/app/backend/access_control/route_policies.json').read_text())
SKIP = re.compile(r'^/api/(ceo|cron|ci/|seed|admin/backups|backup|auth/login|business-commands)')
ROUTES = sorted(k.split(' ', 1)[1] for k in POL if k.startswith('GET ') and not SKIP.match(k.split(' ', 1)[1]))
PARAM_COLL = {'bill_id': 'bills', 'challan_id': 'challans', 'payment_id': 'payments', 'expense_id': 'expenses', 'site_id': 'sites',
              'party_id': 'parties', 'item_id': 'items', 'account_id': 'bank_accounts', 'bank_account_id': 'bank_accounts',
              'project_id': 'projects', 'loan_id': 'loans_v2', 'deal_id': 'p2_deals', 'staff_id': 'salary_staff', 'slip_id': 'salary_slips',
              'transfer_id': 'site_transfers_v2', 'receipt_id': 'govt_receipts', 'wallet_id': 'roznamcha_wallets', 'stage_id': 'wp_stage',
              'user_id': 'users', 'unit_id': 'units', 'category_id': 'item_categories', 'entity_id': 'bills', 'record_id': 'bills'}
FIXED = {'module': 'bills', 'month': '2026-11', 'date': '2026-11-20', 'report_type': 'bill_register', 'kind': 'bank-book',
         'report_id': 'Q01', 'format': 'xlsx', 'filename': 'none.pdf', 'section': 'finance', 'code': 'Q01'}
NI = mdb.companies.find_one({'code': 'NI0901'})['id']
own_ids = {}
for p, coll in PARAM_COLL.items():
    d = mdb[coll].find_one({'company_id': NI, 'id': {'$exists': True}}, {'id': 1}, sort=[('_id', -1)])
    if d:
        own_ids[p] = d['id']


def fill(path, ids):
    return re.sub(r'\{(\w+)(?::\w+)?\}', lambda m: str(ids.get(m.group(1)) or FIXED.get(m.group(1)) or 'audit-missing-id'), path)
