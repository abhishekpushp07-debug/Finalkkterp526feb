"""Exact preview cleanup plan. Read-only; no inferred audit-snapshot dependencies.

Keeps proven source journeys and complete shared-stock chains. Masters/configuration
remain protected, except the explicitly identified duplicate payroll setup pair.
The first heuristic inventory is historical evidence, NOT an executable plan.
"""
from collections import Counter, defaultdict, deque
from pathlib import Path
import hashlib
import json
import re

from bson import json_util
from dotenv import dotenv_values
from pymongo import MongoClient

ROOT = Path('/app/test_reports')
CID = '014a960f-19ad-41ef-9348-f27d67d563a1'
CODE = 'XX0000'
TRANSACTIONS = set('''bg_charges bg_expenses bg_lien_events bg_master
bill_retention_events bill_withholding_remittances bills challans expenses
fd_cash_movements fd_income fd_master govt_receipt_events govt_receipts
loan_disbursements_v2 loan_payments_v2 loan_rate_events loan_schedule_v2 loans_v2
p2_deals p2_expenses p2_receipts payments roznamcha_entries roznamcha_expenses
salary_payments salary_slips staff_advance_settlements staff_advances
stock_transactions site_transfers_v2 equipment_assignments inventory_stock'''.split())
HISTORY = {'audit_logs', 'business_commands', 'verification_audit'}
CACHE = {'daily_summary'}
MASTER_KEYS = set('''company_id created_by updated_by verified_by checked_by user_id
project_id site_id from_site_id to_site_id office_site_id party_id lender_party_id
staff_party_id supplier_id staff_id item_id vehicle_id equipment_id bank_id
bank_account_id wallet_id counterparty_wallet_id stage_id wp_stage_id
stock_wp_stage_id source_wp_stage_id designation_id'''.split())
MANIFESTS = [
    'phase1_connected/phase1v112_manifest.iter113.json',
    'phase2_linked/phase2v114_manifest.iter115.json',
    *[f'phaud{n}_manifest.json' for n in (116,117,119,120,122,123,124,155,156,159)],
    'phaud130_ui_manifest.json', 'phaud132_fuel_ui_manifest.json',
    'phaud138_permissions_manifest.json', 'phaud151_payroll_manifest.json',
    'phaud146_147_permissions_manifest.json',
]
DUPLICATE = {'9b32099a-2af9-4986-8665-ba8d95b465bc',
             '9fd199aa-717a-408b-a4e5-38f5cc51a837'}
DUPLICATE_CHAIN = DUPLICATE | {'566fdcdd-64b3-4729-8426-fd5b278b2e26',
    '64382536-8fc9-4130-bd4f-f6684557327b', 'fe228854-38d8-4bd2-a9a5-d0012d470fce',
    'b7fbb886-34ec-4a91-9562-a684c9f335cf', 'd3933276-8ed5-4916-9ade-967aaa63b6f3'}
UUID = re.compile(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', re.I)


def digest(doc):
    return hashlib.sha256(json_util.dumps(doc, sort_keys=True,
        json_options=json_util.CANONICAL_JSON_OPTIONS).encode()).hexdigest()


def values(obj, key=''):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k != '_id':
                yield from values(v, k)
    elif isinstance(obj, list):
        for v in obj:
            yield from values(v, key)
    elif isinstance(obj, str):
        yield key, obj


def load_rows(db):
    return {(c, str(d['_id'])): d for c in sorted(db.list_collection_names())
            for d in db[c].find({'company_id': CID})}


def plan(db):
    assert db.companies.find_one({'id': CID, 'code': CODE}), 'Wrong database/company'
    docs = load_rows(db)
    tx = {k: d for k, d in docs.items() if k[0] in TRANSACTIONS}
    identifiers = defaultdict(set)
    for k, d in tx.items():
        identifiers[str(d.get('id', d['_id']))].add(k)
    roots, proofs = set(), []
    for name in MANIFESTS:
        p = ROOT / name
        payload = json.loads(p.read_text())
        roots.update(v for _, v in values(payload) if UUID.fullmatch(v))
        proofs.append({'path': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()})
    # Explicit IDs in passing read-only regression files are also protected.
    # Master IDs never cause reverse fanout of unrelated transactions.
    import xml.etree.ElementTree as ET
    suite = ET.parse(ROOT / 'pytest/iteration158_full_final.xml')
    files = {t.get('classname').split('.')[1] for t in suite.findall('.//testcase')
             if t.find('failure') is None and t.find('skipped') is None}
    for name in files:
        p = Path('/app/backend/tests') / f'{name}.py'
        roots.update(UUID.findall(p.read_text()))
    # Real record-only FD browser closure documented in PHASE1_SOURCE_EVIDENCE_158.
    roots.add('30c549a4-9378-4c2d-ba8f-9b683b511797')

    tokens = defaultdict(set)
    row_tokens = defaultdict(set)
    for k, d in tx.items():
        row_tokens[k].add('id:' + str(d.get('id', d['_id'])))
        for field, v in values(d):
            if field in MASTER_KEYS:
                continue
            # Recognize native/source/mirror/line IDs, including p2_deal_id.
            if v in identifiers or ((field.endswith('_id') or field.endswith('_ids'))
                                    and UUID.fullmatch(v)):
                row_tokens[k].add('id:' + v)
        # Inventory positions are running balances. Preserve the whole position
        # and source component, never remove just its historical movements.
        if k[0] in {'stock_transactions', 'inventory_stock'}:
            lines = d.get('items', []) if k[0] == 'stock_transactions' else [d]
            for line in lines:
                if line.get('item_id') and d.get('site_id'):
                    row_tokens[k].add(f"stock:{d['site_id']}:{line['item_id']}")
        for token in row_tokens[k]:
            tokens[token].add(k)

    roots.difference_update(DUPLICATE_CHAIN)
    keep = set()
    queue = deque(k for identity in roots for k in tokens.get('id:' + identity, []))
    # Forward references from protected non-history business records protect
    # sources too; history preimages do NOT retain everything ever touched.
    for k, d in docs.items():
        if k[0] not in TRANSACTIONS | HISTORY | CACHE:
            for _, v in values(d):
                queue.extend(identifiers.get(v, []))
    while queue:
        k = queue.popleft()
        if k in keep:
            continue
        keep.add(k)
        for token in row_tokens[k]:
            queue.extend(tokens[token] - keep)

    delete = set(tx) - keep
    # The redundant first payroll setup is an explicit disposable trial, not a
    # dependency of the retained second staff. Check all remaining live refs.
    for k, d in docs.items():
        if k[0] in {'parties', 'salary_staff'} and d.get('id') in DUPLICATE:
            refs = [key for key, row in docs.items()
                    if key != k and key not in delete and key[0] not in HISTORY | CACHE
                    and row.get('id') not in DUPLICATE
                    and d['id'] in {v for _, v in values(row)}]
            assert not refs, f'Duplicate setup still referenced: {refs}'
            delete.add(k)
    # Invalidate derived snapshots explicitly; reads already fall back to live
    # source aggregates. No guessed stock adjustment or financial compensation.
    delete.update(k for k in docs if k[0] in CACHE)
    deleted_ids = {d.get('id') for k, d in docs.items() if k in delete and d.get('id')}
    dangling = [(k, field, v) for k, d in docs.items()
                if k not in delete and k[0] not in HISTORY
                for field, v in values(d) if v in deleted_ids]
    assert not dangling, f'New dangling references: {dangling[:10]}'

    rows = []
    for k, d in docs.items():
        disposition = 'DELETE' if k in delete else ('KEEP' if k in keep else 'PROTECTED')
        rows.append({'collection': k[0], 'pk': d['_id'], 'id': d.get('id'),
                     'hash': digest(d), 'disposition': disposition})
    return {'scope': {'company_id': CID, 'company_code': CODE},
            'proofs': proofs, 'rows': rows, 'new_dangling_references': dangling,
            'counts': {x: dict(Counter(r['collection'] for r in rows
                                      if r['disposition'] == x))
                       for x in ['KEEP', 'DELETE', 'PROTECTED']},
            'policy': 'Proven journeys plus inseparable dependencies; no universal evidence certification. All other tenants untouched.'}


if __name__ == '__main__':
    env = dotenv_values('/app/backend/.env')
    client = MongoClient(env['MONGO_URL'])
    result = plan(client[env['DB_NAME']])
    target = ROOT / 'cleanup160_reviewed_plan.json'
    target.write_text(json_util.dumps(result, indent=2))
    print(json.dumps({'path': str(target), 'counts': result['counts']}, indent=2))