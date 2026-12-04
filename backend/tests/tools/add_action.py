"""Add a reviewed action record for a new control: python add_action.py FILE OWNER TAG 'onClick={...}' TEMPLATE_KEY_SUBSTRING [line]."""
import hashlib, json, re, sys

P = "/app/frontend/src/services/controlPolicyManifest.json"
raw = open(P).read()
data = json.loads(raw)
file, owner, tag, code, template = sys.argv[1:6]
key = f"{file}:{owner}:{tag}:" + hashlib.sha256(re.sub(r"\s+", " ", code).encode()).hexdigest()[:12]
base = next(v for k, v in data.items() if template in k)
record = {**base, "file": file, "owner": owner, "code": code}
if len(sys.argv) > 6:
    record["line"] = int(sys.argv[6])
data[key] = record
indent = 2 if raw.startswith('{\n  "') else 1
open(P, "w").write(json.dumps(data, indent=indent, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
print("ok", key, json.dumps(record)[:200])
