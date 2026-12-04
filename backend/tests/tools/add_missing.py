"""Add manifest records for controls listed by frontend/scripts/policy_missing.cjs, copying a reviewed record of the same kind.
python tests/tools/add_missing.py FILE.jsx [FILE ...] --like KEY_SUBSTRING [--like-for CODE_SUBSTRING=KEY_SUBSTRING ...]"""
import json, subprocess, sys

P = "/app/frontend/src/services/controlPolicyManifest.json"
args = sys.argv[1:]
files = [a for a in args if not a.startswith("--") and "=" not in a and a not in ()]
like, rules = None, []
i = 0
files = []
while i < len(args):
    if args[i] == "--like":
        like = args[i + 1]; i += 2
    elif args[i] == "--like-for":
        code, key = args[i + 1].split("=", 1); rules.append((code, key)); i += 2
    else:
        files.append(args[i]); i += 1
out = subprocess.run(["node", "scripts/policy_missing.cjs", *files], cwd="/app/frontend", capture_output=True, text=True, check=True).stdout
raw = open(P).read()
data = json.loads(raw)
for line in filter(None, out.splitlines()):
    r = json.loads(line)
    pick = next((k for c, k in rules if c in r["code"]), like)
    base = next(v for k, v in data.items() if pick in k)
    data[r["key"]] = {**base, "file": r["file"], "owner": r["owner"], "line": r["line"], "code": r["code"]}
    print("added", r["key"], data[r["key"]].get("action"), data[r["key"]].get("permission", ""))
open(P, "w").write(json.dumps(data, indent=2, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
