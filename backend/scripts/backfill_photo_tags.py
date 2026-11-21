"""One-time: give every older photo its party / site / date tags (owner rule; see /app/memory/LAST_PHASE.md).
python scripts/backfill_photo_tags.py        -> dry run (counts)
python scripts/backfill_photo_tags.py apply  -> writes tags only on files that have none"""
import sys

from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, '/app/backend')
from documents.service import MODULES  # noqa: E402

env = dotenv_values('/app/backend/.env')
DB = MongoClient(env['MONGO_URL'])[env['DB_NAME']]


def tags(row):
    entity = DB[MODULES[row['module']]['collection']].find_one({'id': row['entity_id'], 'company_id': row['company_id']}, {'_id': 0}) or {}
    party = DB.parties.find_one({'id': entity.get('party_id'), 'company_id': row['company_id']}, {'_id': 0, 'name': 1}) if entity.get('party_id') else None
    site = DB.sites.find_one({'id': entity.get('site_id'), 'company_id': row['company_id']}, {'_id': 0, 'name': 1}) if entity.get('site_id') else None
    return {'party_id': entity.get('party_id'), 'party_name': (party or {}).get('name') or entity.get('paid_to'),
            'site_id': entity.get('site_id'), 'site_name': (site or {}).get('name'), 'entry_date': entity.get(MODULES[row['module']]['date'])}


if __name__ == '__main__':
    rows = list(DB.uploaded_files.find({'tags': {'$exists': False}, 'module': {'$in': list(MODULES)}}, {'_id': 1, 'module': 1, 'entity_id': 1, 'company_id': 1}))
    print('files without tags:', len(rows))
    if sys.argv[1:] == ['apply']:
        for row in rows:
            DB.uploaded_files.update_one({'_id': row['_id'], 'tags': {'$exists': False}}, {'$set': {'tags': tags(row)}})
        print('tagged:', len(rows), '· left:', DB.uploaded_files.count_documents({'tags': {'$exists': False}, 'module': {'$in': list(MODULES)}}))
