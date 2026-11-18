"""Batch14 pre-journey snapshot of every FU1750 document (+ global counts) so cleanup can put FU1750 back exactly.
python snapshot.py  -> /app/.cleanup-snapshots/batch14_pre.json (refuses to overwrite)"""
from datetime import datetime, timezone
from pathlib import Path

from bson import json_util
from dotenv import dotenv_values
from pymongo import MongoClient

CID = 'ba520f66-00a8-4cb7-be9f-2a16f3841947'
OUT = Path('/app/.cleanup-snapshots/batch14_pre.json')
env = dotenv_values('/app/backend/.env')
DB = MongoClient(env['MONGO_URL'])[env['DB_NAME']]

if __name__ == '__main__':
    if OUT.exists():
        raise SystemExit(f'{OUT} already exists; it is the pre-journey truth, not overwritten')
    OUT.parent.mkdir(parents=True, exist_ok=True)
    names = sorted(DB.list_collection_names())
    docs = {n: list(DB[n].find({'company_id': CID})) for n in names}
    docs = {n: d for n, d in docs.items() if d}
    snap = {'taken_at': datetime.now(timezone.utc).isoformat(), 'company_id': CID, 'docs': docs,
            'global_counts': {n: DB[n].estimated_document_count() for n in names}}
    OUT.write_text(json_util.dumps(snap))
    print('snapshot', OUT, sum(len(d) for d in docs.values()), 'docs in', len(docs), 'collections')
