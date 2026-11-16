"""FU1750 whole-company document snapshot and diff (preview only; private, gitignored).

save NAME  -> /app/.cleanup-snapshots/batch7/NAME.json.gz (every document with the company id, every collection)
diff NAME  -> prints new / changed / removed documents per collection versus that snapshot
"""
import asyncio
import gzip
import json
import os
import sys
from pathlib import Path

from bson import json_util

sys.path.insert(0, '/app/tests/batch2')
from dbq import db  # noqa: E402

CID = 'ba520f66-00a8-4cb7-be9f-2a16f3841947'
DIR = Path('/app/.cleanup-snapshots/batch7')


async def dump():
    out = {}
    for name in sorted(await db.list_collection_names()):
        rows = await db[name].find({'company_id': CID}).to_list(None)
        if rows:
            out[name] = {str(r['_id']): r for r in rows}
    return out


def load(name):
    with gzip.open(DIR / f'{name}.json.gz', 'rt') as f:
        return json_util.loads(f.read())


async def save(name):
    DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(DIR, 0o700)
    data = await dump()
    path = DIR / f'{name}.json.gz'
    with gzip.open(path, 'wt') as f:
        f.write(json_util.dumps(data))
    os.chmod(path, 0o600)
    print('saved', path, sum(len(v) for v in data.values()), 'docs in', len(data), 'collections')


async def diff(name, quiet=False):
    old, new = load(name), await dump()
    report = {}
    for coll in sorted(set(old) | set(new)):
        a, b = old.get(coll, {}), new.get(coll, {})
        added = [b[k] for k in b if k not in a]
        removed = [a[k] for k in a if k not in b]
        changed = [(a[k], b[k]) for k in a if k in b and json_util.dumps(a[k], sort_keys=True) != json_util.dumps(b[k], sort_keys=True)]
        if added or removed or changed:
            report[coll] = {'added': added, 'removed': removed, 'changed': changed}
            if not quiet:
                print(f'{coll}: +{len(added)} -{len(removed)} ~{len(changed)}')
                for before, after in changed:
                    keys = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
                    print('   ~', after.get('id') or after['_id'], keys[:12])
    return report


if __name__ == '__main__':
    cmd, label = sys.argv[1], sys.argv[2]
    asyncio.run(save(label) if cmd == 'save' else diff(label))
