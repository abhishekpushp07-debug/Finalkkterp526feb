"""Phase 12 static scan: Mongo filters written as dict literals without a company_id key (reviewed by hand, not auto-failed)."""
import ast
import json
import pathlib
import sys

ROOT = pathlib.Path("/app/backend")
METHODS = {"find_one", "update_one", "update_many", "delete_one", "delete_many", "find_one_and_update", "replace_one",
           "find_one_and_delete", "find_one_and_replace", "count_documents", "find", "distinct", "aggregate"}
WRITES = {"update_one", "update_many", "delete_one", "delete_many", "find_one_and_update", "replace_one", "find_one_and_delete", "find_one_and_replace"}


def keys_of(node):
    if not isinstance(node, ast.Dict):
        return None
    out = set()
    for k, v in zip(node.keys, node.values):
        if k is None:
            out.add("**")
        elif isinstance(k, ast.Constant) and isinstance(k.value, str):
            out.add(k.value)
            if k.value in ("$and", "$or") and isinstance(v, (ast.List, ast.Tuple)):
                for item in v.elts:
                    out |= keys_of(item) or set()
    return out


def scan():
    rows = []
    for path in ROOT.rglob("*.py"):
        rel = str(path.relative_to(ROOT))
        if rel.startswith(("tests/", "scripts/", "tools/", "ci/")) or "/tests/" in rel:
            continue
        tree = ast.parse(path.read_text(), filename=rel)
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in METHODS and node.args):
                continue
            first = node.args[0]
            if node.func.attr == "aggregate":
                if not (isinstance(first, ast.List) and first.elts and isinstance(first.elts[0], ast.Dict)):
                    continue
                stage = first.elts[0]
                if not (stage.keys and isinstance(stage.keys[0], ast.Constant) and stage.keys[0].value == "$match"):
                    continue
                first = stage.values[0]
            keys = keys_of(first)
            if keys is None or "company_id" in keys or "**" in keys:
                continue
            coll = node.func.value.attr if isinstance(node.func.value, ast.Attribute) else getattr(node.func.value, "id", "?")
            rows.append({"file": rel, "line": node.lineno, "coll": coll, "op": node.func.attr, "write": node.func.attr in WRITES, "keys": sorted(keys)})
    return rows


if __name__ == "__main__":
    rows = scan()
    json.dump(rows, open(sys.argv[1] if len(sys.argv) > 1 else "/root/sal/p12/static_filters.json", "w"), indent=1)
    print(len(rows), "filters without company_id;", sum(r["write"] for r in rows), "of them writes")
