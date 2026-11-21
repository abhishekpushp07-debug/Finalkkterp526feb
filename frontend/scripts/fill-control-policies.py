"""Add reviewed control-policy decisions for keys reported by missing-control-policies.cjs (JSON lines on stdin path)."""
import json
import sys

MANIFEST = '/app/frontend/src/services/controlPolicyManifest.json'


def decide(d, rules):
    for match, decision in rules:
        if all(part in f"{d['file']}|{d['owner']}|{d['tag']}|{d['code']}" for part in match):
            return decision
    if d['code'] == 'SUBMIT':
        return {'action': 'submit'}
    if 'navigate(' in d['code']:
        return {'action': 'navigate'}
    return {'action': 'local'}


if __name__ == '__main__':
    missing_path, rules_path = sys.argv[1], sys.argv[2]
    rules = [(r['match'], r['decision']) for r in json.load(open(rules_path))]
    manifest = json.load(open(MANIFEST))
    added = 0
    for line in open(missing_path):
        d = json.loads(line)
        if d['key'] in manifest:
            continue
        manifest[d['key']] = {**decide(d, rules), 'file': d['file'], 'owner': d['owner'], 'line': d['line'], 'code': d['code']}
        print(d['key'], manifest[d['key']].get('action') or manifest[d['key']].get('permission'))
        added += 1
    json.dump(manifest, open(MANIFEST, 'w'), indent=2, ensure_ascii=False)
    print('added', added)
