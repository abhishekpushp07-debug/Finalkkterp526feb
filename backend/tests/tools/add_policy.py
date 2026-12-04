"""Append route policies keeping the file's own layout: python add_policy.py 'PUT /api/x' perm legacy module feature action endpoint."""
import json, sys

P = "/app/backend/access_control/route_policies.json"
raw = open(P).read()
data = json.loads(raw)
key, perm, legacy, module, feature, action, endpoint = sys.argv[1:8]
data[key] = {"kind": "business", "permission": perm, "legacy_permissions": [legacy], "module": module,
             "feature": feature, "action": action, "endpoint": endpoint}
out = json.dumps(data, indent=1, ensure_ascii=False) + ("\n" if raw.endswith("\n") else "")
open(P, "w").write(out)
print("ok", key)
