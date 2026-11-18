"""Batch13 cleanup (user: "Sirf Batch 13 ki TEST entries" after testing): remove ONLY the B13 TEST money journey from FU1750,
plus the later test writes made on those B13 records (e.g. retention received on the B13 receipt). The window runs from the journey
start to now; every command after the journey must touch only B13 records (checked below) or the run stops.

python cleanup.py scan   -> dry run: plan + any unplanned doc that still mentions a journey id
python cleanup.py apply  -> private backup, then delete created docs / restore touched docs to their journal preimage

Source of truth = the journey's own business_commands (durable preimages): before=None -> created by the journey (delete),
before=doc -> restore that exact pre-journey doc. Journey-window audit rows (non-login) and derived daily_summary caches
are removed; the pre-existing daily_summary days the journey touched are rebuilt from the remaining source documents.
Login audit rows are kept (real logins, not journey entries)."""
import asyncio
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from bson import json_util
from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, '/app/backend')
CID = 'ba520f66-00a8-4cb7-be9f-2a16f3841947'
J = json.loads(Path('/app/test_reports/batch13/money_journey.json').read_text())
START = J['started_at'][:19]
J_END = (datetime.fromisoformat(J['finished_at']) + timedelta(seconds=10)).isoformat()[:19]
END = datetime.now(timezone.utc).isoformat()[:19]
SEED = set(J['ids'].values())
BACKUP = Path('/app/.cleanup-snapshots/batch13_pre_cleanup.json')
RESULT = Path('/app/test_reports/batch13/cleanup_applied.json')
env = dotenv_values('/app/backend/.env')
DB = MongoClient(env['MONGO_URL'])[env['DB_NAME']]


def window(field='created_at'):
    return {'company_id': CID, field: {'$gte': START, '$lte': END}}


def plan():
    commands = sorted(DB.business_commands.find(window()), key=lambda c: c['created_at'])
    after_journey(commands)
    touched = {}
    for c in commands:
        if c['state'] == 'succeeded':
            for p in c.get('preimages') or []:
                touched.setdefault((p['collection'], p['document_id']), p['before'])
    deletes = {(col, _id) for (col, _id), before in touched.items() if before is None}
    restores = {(col, _id): before for (col, _id), before in touched.items() if before is not None}
    deletes |= {('audit_logs', d['_id']) for d in DB.audit_logs.find({**window(), 'action': {'$ne': 'login'}}, {'_id': 1})}
    deletes |= {('daily_summary', d['_id']) for d in DB.daily_summary.find(window(), {'_id': 1})}
    deletes |= {('business_commands', c['_id']) for c in commands}
    # docs not covered by a journal preimage are found by their own journey ids (created inside the window)
    for name in DB.list_collection_names():
        for d in DB[name].find({**window(), 'id': {'$in': list(SEED)}}, {'_id': 1}):
            deletes.add((name, d['_id']))
    rebuild = sorted({d['date'] for d in DB.daily_summary.find(window('updated_at'), {'date': 1, 'created_at': 1})
                      if not (START <= str(d.get('created_at') or '')[:19] <= END)})
    return commands, deletes, restores, rebuild


def after_journey(commands):
    """Later test writes are allowed only when they act on a B13 record (its id in the path, or every doc they touched mentions one)."""
    for c in (c for c in commands if c['created_at'][:19] > J_END and c['state'] == 'succeeded'):
        if any(i in c['operation'] for i in SEED):
            print('LATER B13 WRITE', c['created_at'][:19], c['method'], c['operation'])
            continue
        for p in c.get('preimages') or []:
            doc = DB[p['collection']].find_one({'id': p['document_id']}) or DB[p['collection']].find_one({'_id': p['document_id']}) or {}
            assert p['collection'] in ('number_series', 'bank_accounts') or any(i in json_util.dumps(doc) for i in SEED), \
                f"stop: later write {c['operation']} touched non-B13 {p['collection']} {p['document_id']}"
        print('LATER B13 WRITE', c['created_at'][:19], c['method'], c['operation'])


def unplanned(ids, planned):
    hits = []
    for name in DB.list_collection_names():
        for doc in DB[name].find({}):
            if (name, doc.get('_id')) in planned:
                continue
            text = json_util.dumps(doc)
            found = [i for i in ids if i in text]
            if found:
                hits.append((name, str(doc.get('_id')), doc.get('action') or doc.get('id'), found[:3]))
    return hits


def counts():
    return {c: DB[c].count_documents({'company_id': CID}) for c in J['pre_counts']}


async def rebuild_days(days):
    from materialization import rebuild_day
    return [await rebuild_day(CID, d) for d in days]


def main(mode):
    commands, deletes, restores, rebuild = plan()
    docs = {(col, _id): DB[col].find_one({'_id': _id}) for col, _id in deletes | set(restores)}
    gone = {k for k, v in docs.items() if v is None and k in deletes}  # created then hard-deleted inside the journey (OI5)
    print('ALREADY GONE (deleted by the journey itself)', sorted(map(str, gone)))
    deletes -= gone
    docs = {k: v for k, v in docs.items() if k not in gone}
    missing = [k for k, v in docs.items() if v is None]
    assert not missing, f'planned docs missing: {missing[:5]}'
    ids = SEED | {d.get('id') for (col, _), d in docs.items() if col != 'roznamcha_wallets' and col != 'number_series' and d.get('id')}
    ids.discard(None)
    by_col = {}
    for col, _ in deletes:
        by_col[col] = by_col.get(col, 0) + 1
    print('commands', len(commands), 'DELETE', dict(sorted(by_col.items())))
    for (col, _id), before in restores.items():
        now = docs[(col, _id)]
        print('RESTORE', col, _id, {k: (now.get(k), before.get(k)) for k in set(now) | set(before) if now.get(k) != before.get(k)})
    print('REBUILD daily_summary days', rebuild)
    hits = unplanned(ids, set(docs))
    print('UNPLANNED REFERENCES', len(hits), json.dumps(hits, default=str)[:1500])
    assert not hits, 'stop: other docs reference journey ids'
    if mode != 'apply':
        return
    before_counts = counts()
    BACKUP.parent.mkdir(mode=0o700, exist_ok=True)
    BACKUP.write_text(json_util.dumps({'deleted': [[c, d] for (c, _), d in docs.items() if (c, _) in deletes],
                                       'restored_from': [[c, docs[(c, i)], b] for (c, i), b in restores.items()]}))
    os.chmod(BACKUP, 0o600)
    for (col, _id), before in restores.items():
        r = DB[col].replace_one({'_id': _id, **{k: v for k, v in docs[(col, _id)].items() if k != '_id'}}, before)
        assert r.modified_count == 1, f'{col} {_id} changed since planning; not restored'
    for col in by_col:
        keys = [i for c, i in deletes if c == col]
        r = DB[col].delete_many({'_id': {'$in': keys}})
        assert r.deleted_count == len(keys), (col, r.deleted_count, len(keys))
    rebuilt = asyncio.run(rebuild_days(rebuild))
    after = counts()
    RESULT.write_text(json.dumps({'applied_at': datetime.now(timezone.utc).isoformat(), 'window': [START, END], 'journey_end': J_END, 'deleted': dict(sorted(by_col.items())),
                                  'restored': [f'{c}:{i}' for c, i in restores], 'rebuilt_days': rebuilt, 'counts_before': before_counts,
                                  'counts_after': after, 'backup': str(BACKUP)}, indent=1, default=str))
    print('APPLIED', json.dumps(after))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'scan')
