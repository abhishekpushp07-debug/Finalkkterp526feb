"""Compare two report_matrix captures: every number/value must match; display-only labels are ignored."""
import json
import re
import sys

LABELS = {'report_name', 'generated_at'}


def walk(x, y, p, out):
    if isinstance(x, (int, float)) and isinstance(y, (int, float)) and not isinstance(x, bool):
        if abs(x - y) > 1e-9:
            out.append((p, x, y))
    elif type(x) is not type(y):
        out.append((p, x, y))
    elif isinstance(x, dict):
        for k in set(x) | set(y):
            if k in LABELS:
                continue
            if k not in x or k not in y:
                out.append((f'{p}.{k}', k in x, k in y))
            else:
                walk(x[k], y[k], f'{p}.{k}', out)
    elif isinstance(x, list):
        if len(x) != len(y):
            out.append((f'{p}[len]', len(x), len(y)))
        else:
            for u, v in zip(x, y):
                walk(u, v, f'{p}[]', out)
    elif isinstance(x, str) and re.sub(r'(\d)\.0%', r'\1%', x) != re.sub(r'(\d)\.0%', r'\1%', y):
        out.append((p, x, y))


before = json.load(open(f'/app/test_reports/batch7/matrix_{sys.argv[1]}.json'))
after = json.load(open(f'/app/test_reports/batch7/matrix_{sys.argv[2]}.json'))
result = {'compared': 0, 'identical': 0, 'mismatches': {}}
for key in sorted(set(before) | set(after)):
    out = []
    if key not in before or key not in after:
        out.append(('surface', key in before, key in after))
    else:
        walk(before[key], after[key], key.split('|')[0], out)
    result['compared'] += 1
    if out:
        result['mismatches'][key] = out[:5]
    else:
        result['identical'] += 1
print(json.dumps({k: v for k, v in result.items() if k != 'mismatches'}), 'mismatched:', len(result['mismatches']))
for k, v in list(result['mismatches'].items())[:20]:
    print(' ', k, json.dumps(v, default=str)[:300])
if len(sys.argv) > 3:
    open(sys.argv[3], 'w').write(json.dumps(result, indent=1, default=str))
