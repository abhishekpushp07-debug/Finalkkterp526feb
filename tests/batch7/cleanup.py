"""Batch7 cleanup: remove only the B7TEST salary journey and restore touched counters/wallet to pre_journey values.

python cleanup.py scan   -> dry run: plan + every doc in ANY collection that references a test id
python cleanup.py apply  -> backup (pre_cleanup snapshot) then delete/restore, guarded by expected current values
Login audit rows (real test-account logins) are kept: they are not journey entries.
"""
import asyncio
import json
import sys

from bson import json_util

sys.path.insert(0, '/app/tests/batch7')
from db_snapshot import diff, save  # noqa: E402
from dbq import db  # noqa: E402

DELETE_COLLS = {'business_commands', 'daily_summary', 'parties', 'payments', 'roznamcha_entries', 'salary_payments',
                'salary_slips', 'salary_staff', 'staff_advance_settlements', 'staff_advances'}
RESTORE_COLLS = {'number_series', 'roznamcha_wallets'}


async def plan():
    rep = await diff('pre_journey', quiet=True)
    unexpected = set(rep) - DELETE_COLLS - RESTORE_COLLS - {'audit_logs'}
    assert not unexpected, f'unexpected collections changed: {unexpected}'
    assert not any(r['removed'] for r in rep.values()), 'pre-journey docs were removed'
    deletes = {c: rep[c]['added'] for c in DELETE_COLLS if c in rep}
    assert not any(rep[c]['changed'] for c in DELETE_COLLS if c in rep), 'pre-journey docs changed in delete collections'
    ids = {d['id'] for docs in deletes.values() for d in docs if d.get('id')}
    ids |= {str(d['_id']) for docs in deletes.values() for d in docs}
    audit = rep.get('audit_logs', {'added': [], 'changed': []})
    assert not audit['changed']
    test_audit = [d for d in audit['added'] if d.get('action') != 'login']
    logins = [d for d in audit['added'] if d.get('action') == 'login']
    restores = [(c, before, after) for c in RESTORE_COLLS for before, after in rep.get(c, {}).get('changed', [])]
    restored_ids = {after.get('id') for _, _, after in restores}
    for d in test_audit:
        refs = {str(d.get(k)) for k in ('record_id', 'entity_id')}
        assert refs & (ids | restored_ids), f'audit row not linked to a test doc: {d["id"]}'
    return deletes, test_audit, logins, restores, ids


async def references(ids, planned):
    """Every doc anywhere (any company, any collection) whose content mentions a test id but is not planned."""
    hits = []
    for name in await db.list_collection_names():
        async for doc in db[name].find({}):
            if (name, doc.get('_id')) in planned:
                continue
            text = json_util.dumps(doc)
            found = [i for i in ids if i in text]
            if found:
                hits.append((name, str(doc['_id']), doc.get('action') or doc.get('id'), found[:3]))
    return hits


async def main(mode):
    deletes, test_audit, logins, restores, ids = await plan()
    planned = {(c, d['_id']) for c, docs in deletes.items() for d in docs} | {('audit_logs', d['_id']) for d in test_audit}
    planned |= {(c, after['_id']) for c, _, after in restores}
    print('DELETE', {c: len(v) for c, v in sorted(deletes.items())}, 'audit_logs', len(test_audit))
    print('KEEP login audit rows', len(logins))
    for c, before, after in restores:
        print('RESTORE', c, after.get('id') or after['_id'],
              {k: (after.get(k), before.get(k)) for k in set(before) | set(after) if before.get(k) != after.get(k)})
    hits = await references(ids, planned)
    print('UNPLANNED REFERENCES', len(hits), json.dumps(hits, default=str)[:2000])
    assert not hits, 'stop: other docs reference test ids'
    if mode != 'apply':
        return
    await save('pre_cleanup')
    for c, docs in deletes.items():
        r = await db[c].delete_many({'_id': {'$in': [d['_id'] for d in docs]}})
        assert r.deleted_count == len(docs), (c, r.deleted_count, len(docs))
    r = await db.audit_logs.delete_many({'_id': {'$in': [d['_id'] for d in test_audit]}})
    assert r.deleted_count == len(test_audit)
    for c, before, after in restores:
        keys = [k for k in set(before) | set(after) if before.get(k) != after.get(k)]
        assert all(k in before for k in keys), (c, keys)
        guard = {'_id': after['_id'], **{k: after[k] for k in keys}}
        r = await db[c].update_one(guard, {'$set': {k: before[k] for k in keys}})
        assert r.modified_count == 1, f'{c} {after["_id"]} changed since journey; not restored'
    print('APPLIED')

if __name__ == '__main__':
    asyncio.run(main(sys.argv[1]))
