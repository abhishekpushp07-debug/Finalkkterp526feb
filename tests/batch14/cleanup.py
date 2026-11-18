"""Batch14 cleanup (user: "Test ke baad delete kar do" — only Batch 14 TEST entries): put FU1750 back to the pre-journey snapshot.
python cleanup.py scan   -> dry run: every FU1750 doc created / changed / removed since snapshot.py
python cleanup.py apply  -> private backup of the current state, then delete new docs, restore changed / removed docs

Kept on purpose: login audit rows and user login fields (real logins, not journey entries). Any change outside the collections the
journey writes stops the run, so nothing that is not a Batch14 TEST entry is touched."""
import sys
from datetime import datetime, timezone
from pathlib import Path

from bson import json_util
from dotenv import dotenv_values
from pymongo import MongoClient

CID = 'ba520f66-00a8-4cb7-be9f-2a16f3841947'
SNAP = Path('/app/.cleanup-snapshots/batch14_pre.json')
BACKUP = Path('/app/.cleanup-snapshots/batch14_pre_cleanup.json')
RESULT = Path('/app/test_reports/batch14/cleanup_applied.json')
JOURNEY = {'wp_site_config', 'wp_stage', 'wp_stage_plan_monthly', 'wp_stage_achieved_monthly', 'wp_stage_material_plan',
           'wp_stage_material_exec', 'stock_transactions', 'inventory_stock', 'number_series', 'audit_logs', 'daily_summary', 'business_commands'}
env = dotenv_values('/app/backend/.env')
DB = MongoClient(env['MONGO_URL'])[env['DB_NAME']]


def kept(name, doc):
    return (name == 'audit_logs' and doc.get('action') == 'login') or name in ('users', 'user_settings')


def plan():
    snap = json_util.loads(SNAP.read_text())
    before = {n: {d['_id']: d for d in docs} for n, docs in snap['docs'].items()}
    new, changed, removed, unexpected = [], [], [], []
    for name in sorted(set(DB.list_collection_names()) | set(before)):
        now = {d['_id']: d for d in DB[name].find({'company_id': CID})}
        old = before.get(name, {})
        rows = ([('new', name, d) for i, d in now.items() if i not in old and not kept(name, d)]
                + [('changed', name, old[i]) for i, d in now.items() if i in old and d != old[i] and not kept(name, d)]
                + [('removed', name, d) for i, d in old.items() if i not in now])
        for kind, n, d in rows:
            (unexpected if n not in JOURNEY else {'new': new, 'changed': changed, 'removed': removed}[kind]).append((kind, n, d))
    grown = {n: (snap['global_counts'].get(n, 0), DB[n].estimated_document_count()) for n in DB.list_collection_names()
             if DB[n].estimated_document_count() > snap['global_counts'].get(n, 0)}
    return new, changed, removed, unexpected, grown


def show(new, changed, removed, unexpected, grown):
    for kind, rows in (('DELETE (created after snapshot)', new), ('RESTORE (changed)', changed), ('RE-INSERT (removed)', removed)):
        print(f'{kind}: {len(rows)}')
        for _, n, d in rows:
            print(f"   {n}: {d.get('id') or d.get('_id')} {d.get('stage_name') or d.get('txn_no') or d.get('item_name') or d.get('action') or ''}")
    print('UNEXPECTED (outside journey collections):', len(unexpected))
    for kind, n, d in unexpected:
        print(f"   {kind} {n}: {d.get('id') or d.get('_id')}")
    print('global collections that grew (info, includes login/session rows):', grown)


def apply(new, changed, removed, unexpected):
    if unexpected:
        raise SystemExit('Stopped: changes outside the Batch14 journey collections — review scan output first')
    BACKUP.write_text(json_util.dumps({'taken_at': datetime.now(timezone.utc).isoformat(),
                                       'docs': [(n, d) for n in JOURNEY for d in DB[n].find({'company_id': CID})]}))
    for _, n, d in new:
        DB[n].delete_one({'_id': d['_id'], 'company_id': CID})
    for _, n, d in changed + removed:
        DB[n].replace_one({'_id': d['_id']}, d, upsert=True)
    left = plan()
    RESULT.parent.mkdir(parents=True, exist_ok=True)
    RESULT.write_text(json_util.dumps({'applied_at': datetime.now(timezone.utc).isoformat(), 'deleted': len(new), 'restored': len(changed),
                                       're_inserted': len(removed), 'left_after': [len(x) for x in left[:4]]}, indent=2))
    print(RESULT.read_text())


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'scan'
    result = plan()
    show(*result)
    if mode == 'apply':
        apply(*result[:4])
