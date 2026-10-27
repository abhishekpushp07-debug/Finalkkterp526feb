"""One-off, preview-only, exact-ID cleanup with durable existing command journal.

Not a public reset endpoint. Explicit plan hash required. No production discovery.
On uncertain write outcome the existing company lock remains held for recovery.
"""
import argparse
import asyncio
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys

from bson import BSON, json_util
from dotenv import dotenv_values

sys.path.insert(0, '/app/backend')
from cleanup160_plan import CID, CODE, CACHE, HISTORY, TRANSACTIONS, DUPLICATE, digest, values


async def execute(plan_path, expected_hash):
    blob = plan_path.read_bytes()
    assert hashlib.sha256(blob).hexdigest() == expected_hash, 'Plan changed'
    plan = json_util.loads(blob)
    assert plan['scope'] == {'company_id': CID, 'company_code': CODE}
    env = dotenv_values('/app/backend/.env')
    from motor.motor_asyncio import AsyncIOMotorClient
    from business_commands.journal import JournalDatabase
    from business_commands.service import command_handler
    from business_commands.context import request_context

    client = AsyncIOMotorClient(env['MONGO_URL'])
    raw = client[env['DB_NAME']]
    safe = JournalDatabase(raw)
    assert await raw.companies.find_one({'id': CID, 'code': CODE})
    owner = await raw.users.find_one({'company_id': CID, 'phone': '1'}, {'_id': 0})
    assert owner, 'Existing preview owner absent'
    command_key = 'cleanup160-' + expected_hash
    context = {'method': 'DELETE', 'path': '/maintenance/preview-cleanup160',
               'key': command_key, 'company_id': CID, 'resolved_user': owner}
    token = request_context.set(context)

    async def cleanup(user):
        current = {}
        for collection in sorted({r['collection'] for r in plan['rows']}):
            async for doc in raw[collection].find({'company_id': CID}):
                if collection == 'business_commands' and doc['_id'] == context['command_id']:
                    continue
                current[(collection, str(doc['_id']))] = doc
        planned = {(r['collection'], str(r['pk'])): r for r in plan['rows']}
        assert set(planned) == set(current), 'Company changed since planning; stop'
        for key, r in planned.items():
            assert digest(current[key]) == r['hash'], f'Record changed: {key}'
        selected = [r for r in plan['rows'] if r['disposition'] == 'DELETE']
        assert 0 < len(selected) < 1000, 'Journal bounded batch required'
        preimages = [{'collection': r['collection'], 'document': current[(r['collection'], str(r['pk']))]}
                     for r in selected]
        assert sum(len(BSON.encode(x)) + 200 for x in preimages) < 3_800_000
        for row in preimages:
            c, doc = row['collection'], row['document']
            assert doc['company_id'] == CID
            assert c in TRANSACTIONS | CACHE or (c in {'parties', 'salary_staff'}
                                                and doc.get('id') in DUPLICATE)
        # Private local recovery copy, never in web root or committed artifacts.
        backup_dir = Path('/app/.cleanup-snapshots')
        backup_dir.mkdir(mode=0o700, exist_ok=True)
        os.chmod(backup_dir, 0o700)
        backup = backup_dir / (command_key + '.json')
        fd = os.open(backup, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w') as f:
            f.write(json_util.dumps({'scope': plan['scope'], 'plan_sha256': expected_hash,
                                    'preimages': preimages}))
            f.flush()
            os.fsync(f.fileno())
        for r in selected:
            result = await safe[r['collection']].delete_one({'company_id': CID, '_id': r['pk']})
            assert result.deleted_count == 1, 'Exact deletion mismatch'

        # Verify inside the held lock before success/audit emission.
        after = {}
        for collection in sorted({r['collection'] for r in plan['rows']}):
            async for doc in raw[collection].find({'company_id': CID}):
                if collection == 'business_commands' and doc['_id'] == context['command_id']:
                    continue
                after[(collection, str(doc['_id']))] = doc
        remaining = {k for k, r in planned.items() if r['disposition'] != 'DELETE'}
        assert set(after) == remaining
        assert all(digest(after[k]) == planned[k]['hash'] for k in remaining)
        removed_ids = {r['id'] for r in selected if r.get('id')}
        assert not [(k, f, v) for k, d in after.items() if k[0] not in HISTORY
                    for f, v in values(d) if v in removed_ids]
        # Durable bank cache epoch invalidates other process cache keys too.
        await raw.report_versions.update_one({'_id': 'bank-book'}, {'$inc': {'revision': 1}}, upsert=True)
        return {'status': 'applied', 'scope': plan['scope'], 'plan_sha256': expected_hash,
                'deleted_by_collection': dict(Counter(r['collection'] for r in selected)),
                'deleted_total': len(selected), 'unchanged_existing_records': len(remaining),
                'new_dangling_references': 0, 'local_recovery_copy': str(backup),
                'off_server_backup': False, 'finished_at': datetime.now(timezone.utc).isoformat()}

    try:
        result = await command_handler(cleanup, raw)(user=owner)
        result['command_id'] = context.get('command_id')
        Path('/app/test_reports/cleanup160_applied.json').write_text(json.dumps(result, indent=2))
        print(json.dumps(result, indent=2))
    finally:
        request_context.reset(token)
        client.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', action='store_true', required=True)
    parser.add_argument('--plan-sha256', required=True)
    args = parser.parse_args()
    asyncio.run(execute(Path('/app/test_reports/cleanup160_reviewed_plan.json'), args.plan_sha256))