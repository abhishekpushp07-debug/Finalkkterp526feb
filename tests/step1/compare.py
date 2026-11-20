"""python compare.py before.json after.json -> every difference except the new information-only fields of Step 1."""
import json
import sys

NEW = {'company_challan_no', 'vehicle_no', 'company_challan_nos', 'system_challan_nos', 'vehicle_nos', 'challan_refs'}
VOLATILE = {'generated_at', 'as_of_time', 'cached', 'cache_hit', 'took_ms'}


def strip(v):
    if isinstance(v, dict):
        return {k: strip(x) for k, x in v.items() if k not in NEW and k not in VOLATILE}
    if isinstance(v, list):
        return [strip(x) for x in v]
    return v


def diff(a, b, path, out):
    if len(out) > 40:
        return
    if type(a) is not type(b):
        out.append(f'{path}: {str(a)[:80]!r} -> {str(b)[:80]!r}')
    elif isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append(f'{path}.{k}: only in {"after" if k not in a else "before"}')
            else:
                diff(a[k], b[k], f'{path}.{k}', out)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append(f'{path}: {len(a)} rows -> {len(b)} rows')
        for i, (x, y) in enumerate(zip(a, b)):
            diff(x, y, f'{path}[{i}]', out)
    elif a != b:
        out.append(f'{path}: {str(a)[:80]!r} -> {str(b)[:80]!r}')


before, after = (strip(json.load(open(p))) for p in sys.argv[1:3])
bad = 0
for name in sorted(set(before) | set(after)):
    out = []
    diff(before.get(name), after.get(name), name, out)
    rows = json.dumps(after.get(name)).count('"id"')
    print(('SAME ' if not out else 'DIFF ') + name, f'({rows} ids)')
    for line in out[:12]:
        print('   ', line)
    bad += bool(out)
print('RESULT:', 'no difference' if not bad else f'{bad} payloads differ')
