import asyncio, json, sys
sys.path.insert(0, '/app/tests/batch2')
from dbq import db
async def main():
    out = {}
    for cid, code in [('ba520f66-00a8-4cb7-be9f-2a16f3841947', 'FU1750')] + [(c['id'], c['code']) for c in await db.companies.find({}, {'_id': 0, 'id': 1, 'code': 1}).to_list(None)]:
        out[code] = {n: await db[n].count_documents({'company_id': cid}) for n in sorted(await db.list_collection_names()) if not n.startswith('system.')}
        out[code] = {k: v for k, v in out[code].items() if v}
    print(json.dumps(out))
asyncio.run(main())
