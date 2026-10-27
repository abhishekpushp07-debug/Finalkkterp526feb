"""Remove only the two iteration160 test reruns; restore exact source preimages.

No counters/revisions/history rollback. No authentication or permission writes.
Default is planning, --apply requires the printed exact plan hash.
"""
import argparse
import asyncio
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys

from bson import json_util
from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, '/app/backend')
from cleanup160_plan import CID, digest, load_rows, values, HISTORY

REPORT = Path('/app/.cleanup-snapshots/cleanup160_test_residue_plan.json')
BASE = Path('/app/test_reports/cleanup160_reviewed_plan.json')
APPLIED = Path('/app/test_reports/cleanup160_applied.json')
ALLOWED_NEW = {'bills', 'challans', 'payments', 'projects', 'site_transfers_v2', 'stock_transactions', 'units'}
RESTORE = {'inventory_stock', 'wp_stage_material_exec'}


def prepare(db):
    baseline = {(r['collection'], str(r['pk'])): r for r in json_util.loads(BASE.read_text())['rows']}
    docs = load_rows(db)
    cutoff = json.loads(APPLIED.read_text())['finished_at']
    new = {k: d for k, d in docs.items() if k not in baseline and k[0] in ALLOWED_NEW}
    assert len(new) == 36, 'Unexpected test residue; inspect before applying'
    for k, d in new.items():
        assert d['company_id'] == CID and d['created_at'] > cutoff
        if k[0] in {'bills', 'payments', 'site_transfers_v2'}:
            assert (d.get('remarks') or '').startswith(('PH1V113_20261027100912', 'PH1V113_20261027101556'))
        if k[0] == 'projects':
            assert d['name'].startswith('RBAC126 Audit Project ')
        if k[0] == 'units':
            assert d['name'].startswith('RBAC126 Unit ') and d['status'] == 'inactive'
    changed = {k: r for k, r in baseline.items() if k[0] in RESTORE and k in docs and digest(docs[k]) != r['hash']}
    before = {}
    for cmd in db.business_commands.find({'company_id': CID, 'created_at': {'$gte': cutoff}}, {'preimages': 1}):
        for step in cmd.get('preimages', []):
            k = (step['collection'], str(step['document_id']))
            b = step.get('before')
            if k in changed and b and digest(b) == changed[k]['hash']:
                before[k] = b
    assert len(changed) == 4 and set(before) == set(changed), 'Missing exact restore preimages'
    removed = {d['id'] for d in new.values()}
    dangling = [(k, f, v) for k, d in docs.items() if k not in new and k[0] not in HISTORY
                for f, v in values(d) if v in removed]
    assert not dangling, f'Residue referenced by retained data: {dangling[:5]}'
    return {'company_id': CID,
            'deletes': [{'collection': k[0], 'before': d, 'hash': digest(d)} for k, d in new.items()],
            'restores': [{'collection': k[0], 'before': docs[k], 'after': b, 'hash': digest(docs[k])} for k, b in before.items()]}


async def apply(expected_hash):
    blob = REPORT.read_bytes()
    assert hashlib.sha256(blob).hexdigest() == expected_hash
    plan = json_util.loads(blob)
    from motor.motor_asyncio import AsyncIOMotorClient
    from business_commands.journal import JournalDatabase
    from business_commands.service import command_handler
    from business_commands.context import request_context
    env = dotenv_values('/app/backend/.env')
    client = AsyncIOMotorClient(env['MONGO_URL'])
    raw = client[env['DB_NAME']]
    safe = JournalDatabase(raw)
    owner = await raw.users.find_one({'company_id': CID, 'phone': '1'}, {'_id': 0})
    assert owner
    context = {'method': 'DELETE', 'path': '/maintenance/cleanup160-test-residue',
               'key': 'cleanup160-residue-' + expected_hash, 'resolved_user': owner, 'company_id': CID}
    token = request_context.set(context)

    async def cleanup(user):
        for step in plan['deletes'] + plan['restores']:
            before = step['before']
            current = await raw[step['collection']].find_one({'company_id': CID, '_id': before['_id']})
            assert current and digest(current) == step['hash'], 'Source changed since residue plan'
        path = Path('/app/.cleanup-snapshots') / ('residue-' + expected_hash + '.json')
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as f:
            f.write(json_util.dumps(plan)); f.flush(); os.fsync(f.fileno())
        for step in plan['deletes']:
            result = await safe[step['collection']].delete_one({'company_id': CID, '_id': step['before']['_id']})
            assert result.deleted_count == 1
        for step in plan['restores']:
            result = await safe[step['collection']].replace_one(
                {'company_id': CID, '_id': step['before']['_id']}, step['after'])
            assert result.matched_count == 1
        for step in plan['restores']:
            row = await raw[step['collection']].find_one({'company_id': CID, '_id': step['after']['_id']})
            assert digest(row) == digest(step['after'])
        await raw.report_versions.update_one({'_id': 'bank-book'}, {'$inc': {'revision': 1}})
        return {'removed_test_rows': len(plan['deletes']), 'restored_stock_preimages': len(plan['restores']),
                'removed_by_collection': dict(Counter(s['collection'] for s in plan['deletes'])),
                'preserved_history_counters_permissions': True, 'plan_sha256': expected_hash}
    try:
        result = await command_handler(cleanup, raw)(user=owner)
        result['command_id'] = context['command_id']
        Path('/app/test_reports/cleanup160_test_residue_applied.json').write_text(json.dumps(result, indent=2))
        # Archive the test-produced manifest before excluding ONLY removed IDs.
        manifest = Path('/app/test_reports/phase1_connected/phase1v112_manifest.iter113.json')
        archive = Path('/app/test_reports/phase1_connected/phase1v112_manifest.before_cleanup160_residue.json')
        if not archive.exists():
            archive.write_bytes(manifest.read_bytes())
        removed = {s['before']['id'] for s in plan['deletes']}
        data = json.loads(manifest.read_text())
        data['created_docs'] = {c: [v for v in ids if v not in removed] for c, ids in data['created_docs'].items()}
        manifest.write_text(json.dumps(data, indent=2))
        print(json.dumps(result, indent=2))
    finally:
        request_context.reset(token); client.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply-sha256')
    args = parser.parse_args()
    if args.apply_sha256:
        asyncio.run(apply(args.apply_sha256))
    else:
        env = dotenv_values('/app/backend/.env')
        plan = prepare(MongoClient(env['MONGO_URL'])[env['DB_NAME']])
        REPORT.write_text(json_util.dumps(plan, indent=2))
        os.chmod(REPORT, 0o600)
        print(json.dumps({'deletes': len(plan['deletes']), 'restores': len(plan['restores']),
                          'sha256': hashlib.sha256(REPORT.read_bytes()).hexdigest()}))