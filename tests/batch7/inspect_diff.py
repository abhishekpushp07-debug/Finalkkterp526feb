"""Print a compact view of every doc added/changed since pre_journey (read-only)."""
import asyncio
import json
import sys

sys.path.insert(0, '/app/tests/batch7')
from db_snapshot import diff  # noqa: E402

SKIP = {'_id', 'company_id'}


def brief(d):
    return {k: (v if not isinstance(v, (dict, list)) else str(v)[:120]) for k, v in d.items() if k not in SKIP}


async def main():
    rep = await diff('pre_journey', quiet=True)
    for coll, r in rep.items():
        print(f'\n===== {coll} +{len(r["added"])} ~{len(r["changed"])}')
        for d in r['added']:
            print(' +', json.dumps(brief(d), default=str)[:600])
        for a, b in r['changed']:
            print(' ~', {k: (a.get(k), b.get(k)) for k in set(a) | set(b) if a.get(k) != b.get(k)})

asyncio.run(main())
