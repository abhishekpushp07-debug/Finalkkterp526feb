"""Deep Audit A4a (read-only, static): Mongo calls whose filter is a literal dict without company_id.
Reads are not scoped by the database layer (writes through `db` are guarded by JournalDatabase._assert_company;
writes through `raw_db` are not), so these are the places a request could see or touch another company.
Usage: python /app/memory/deep_audit/a4a_tenant_scan.py"""
import ast
import json
import os

ROOT = "/app/backend"
READ = {"find", "find_one", "count_documents", "distinct", "aggregate"}
WRITE = {"update_one", "update_many", "delete_one", "delete_many", "replace_one", "find_one_and_update", "find_one_and_delete",
         "find_one_and_replace"}
OUT = "/app/memory/deep_audit/a4a_tenant_scan.json"
SAFE_COLLS = {"companies", "permissions", "feature_flags", "ci_runs", "shared_counters", "system", "hsn_codes"}


def keys_of(node):
    if isinstance(node, ast.Dict):
        out = set()
        for k, v in zip(node.keys, node.values):
            if k is None:            # **spread: unknown, treat as scoped
                out.add("**")
            elif isinstance(k, ast.Constant):
                out.add(str(k.value))
                if k.value in ("$and", "$or") and isinstance(v, ast.List):
                    for e in v.elts:
                        out |= keys_of(e) or {"**"}
        return out
    if isinstance(node, ast.List):   # aggregate pipeline: look at the first $match
        for st in node.elts:
            if isinstance(st, ast.Dict):
                for k, v in zip(st.keys, st.values):
                    if isinstance(k, ast.Constant) and k.value == "$match":
                        return keys_of(v)
        return {"<pipeline-without-match>"}
    return None


def chain(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
    elif isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
        parts.append(node.value.id + "[]")
    return list(reversed(parts))


def scan(path):
    tree = ast.parse(open(path, encoding="utf-8").read())
    hits = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
            continue
        op = node.func.attr
        if op not in READ | WRITE:
            continue
        c = chain(node.func.value)
        if not c or c[0] not in ("db", "raw_db", "self.db", "database") and not c[0].endswith("db"):
            continue
        coll = c[1] if len(c) > 1 else "?"
        if coll in SAFE_COLLS or not node.args:
            continue
        k = keys_of(node.args[0])
        if k is None:
            continue                 # filter built elsewhere: not judged here
        if "company_id" in k or "**" in k:
            continue
        hits.append({"file": path.replace(ROOT + "/", ""), "line": node.lineno, "db": c[0], "collection": coll, "op": op,
                     "keys": sorted(k), "write": op in WRITE})
    return hits


def main():
    hits = []
    for base, dirs, files in os.walk(ROOT):
        if any(x in base for x in ("/tests", "/scripts", "/tools", "__pycache__", "/migrations")):
            continue
        for f in files:
            if f.endswith(".py"):
                try:
                    hits += scan(os.path.join(base, f))
                except SyntaxError:
                    pass
    json.dump(hits, open(OUT, "w"), indent=1)
    from collections import Counter
    print("unscoped literal filters", len(hits), "| writes", sum(h["write"] for h in hits),
          "| raw_db writes", sum(h["write"] and h["db"] == "raw_db" for h in hits))
    print(Counter(tuple(h["keys"]) for h in hits).most_common(25))


if __name__ == "__main__":
    main()
