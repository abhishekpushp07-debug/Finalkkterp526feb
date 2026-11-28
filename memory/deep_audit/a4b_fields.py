"""Deep Audit A4b (read-only): fields the frontend reads straight off a GET response that the backend never sent
(top level only, from the A2 sweep shapes). Heuristic: `X.data.key` / `X.data?.key` / `({ data }) => data.key`
within the 25 lines after the call. Usage: python /app/memory/deep_audit/a4b_fields.py"""
import json
import re

inv = json.load(open("/app/memory/deep_audit/a1_inventory.json"))
sweep = {r["key"]: r for r in json.load(open("/app/memory/deep_audit/a2_get_sweep.json"))["rows"]}
ACCESS = re.compile(r"\b(?:res|r|resp|response|result|out|reply|data|d|x|rr|res2|json)\??\.data\??\.([A-Za-z_]\w*)|\(\s*\{\s*data\s*\}\s*\)\s*=>\s*data\??\.([A-Za-z_]\w*)")
DATA_VAR = re.compile(r"\bdata\??\.([A-Za-z_]\w*)")
SKIP = {"length", "map", "filter", "forEach", "find", "slice", "reduce", "some", "every", "concat", "sort", "includes", "join", "keys"}
cache, out = {}, []
for call in inv["calls"]:
    if call["method"] not in (None, "GET"):
        continue
    keys = [m for m in call["matches"] if m.startswith("GET ")]
    if len(keys) != 1:
        continue
    row = sweep.get(keys[0])
    if not row or row["status"] != 200 or not isinstance(row.get("shape"), (dict, list)):
        continue
    path = "/app/frontend/src/" + call["file"]
    lines = cache.setdefault(path, open(path, encoding="utf-8").read().split("\n"))
    window = "\n".join(lines[call["line"] - 1: call["line"] + 25])
    used = {a or b for a, b in ACCESS.findall(window)}
    if re.search(r"const\s*\{\s*data\s*\}\s*=\s*await", "\n".join(lines[call["line"] - 2: call["line"] + 1])):
        used |= set(DATA_VAR.findall(window))
    used -= SKIP
    shape = row["shape"]
    if isinstance(shape, list):
        missing = sorted(used)
        kind = "response is a list"
    else:
        missing = sorted(k for k in used if k not in shape)
        kind = "keys not in response"
    if missing:
        out.append({"route": keys[0], "at": f"{call['file']}:{call['line']}", "kind": kind, "reads": missing,
                    "response_keys": sorted(shape)[:25] if isinstance(shape, dict) else "list"})
json.dump(out, open("/app/memory/deep_audit/a4b_fields.json", "w"), indent=1)
print(len(out))
for o in out:
    print(o["route"], o["at"], o["kind"], o["reads"], "| has:", o["response_keys"] if isinstance(o["response_keys"], str) else o["response_keys"][:12])
