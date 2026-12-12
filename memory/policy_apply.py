"""python3 /root/policy_apply.py FILES... -- 'Owner~code-part=action[:destination]' ...
Every event-bearing JSX element of FILES that has no control-policy entry gets one from the first matching rule; unmatched ones are listed."""
import json
import subprocess
import sys

MANIFEST = "/app/frontend/src/services/controlPolicyManifest.json"
cut = sys.argv.index("--")
files, rules = sys.argv[1:cut], []
for arg in sys.argv[cut + 1:]:
    left, right = arg.rsplit("=", 1)
    owner, part = left.split("~", 1)
    action, _, dest = right.partition(":")
    rules.append((owner, part, action, dest))
rows = [json.loads(x) for x in subprocess.run(["node", "/root/policy_keys.js", *files], capture_output=True, text=True, cwd="/app/frontend").stdout.splitlines() if x.strip()]
data = json.loads(open(MANIFEST).read())
for row in rows:
    if row["key"] in data:
        continue
    rule = next((r for r in rules if r[0] == row["owner"] and r[1] in row["code"]), None)
    if not rule:
        print("UNMATCHED", row["key"], row["code"])
        continue
    data[row["key"]] = {"action": rule[2], **({"destination": rule[3]} if rule[3] else {}), "file": row["file"], "owner": row["owner"], "line": row["line"], "code": row["code"]}
    print("added", row["key"], rule[2], rule[3])
open(MANIFEST, "w").write(json.dumps(data, indent=2, ensure_ascii=False))
