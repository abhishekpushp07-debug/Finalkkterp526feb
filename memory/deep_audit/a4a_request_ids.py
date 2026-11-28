"""Deep Audit A4a-2 (static): of the unscoped filters, those whose id/key value comes straight from the function's own
arguments (path id, body field) — the only ones that can reach another company's record from a request.
Usage: python /app/memory/deep_audit/a4a_request_ids.py"""
import ast, json, os
from a4a_tenant_scan import READ, WRITE, SAFE_COLLS, chain, keys_of

ROOT = "/app/backend"


def from_args(expr, args):
    if isinstance(expr, ast.Name):
        return expr.id in args
    if isinstance(expr, ast.Attribute):
        base = expr
        while isinstance(base, ast.Attribute):
            base = base.value
        return isinstance(base, ast.Name) and base.id in args
    if isinstance(expr, ast.Subscript):
        return from_args(expr.value, args)
    if isinstance(expr, ast.Dict):           # {"$in": ids}
        return any(from_args(v, args) for v in expr.values)
    return False


def main():
    out = []
    for base, _, files in os.walk(ROOT):
        if any(x in base for x in ("/tests", "/scripts", "/tools", "__pycache__", "/migrations")):
            continue
        for f in files:
            if not f.endswith(".py"):
                continue
            p = os.path.join(base, f)
            try:
                tree = ast.parse(open(p, encoding="utf-8").read())
            except SyntaxError:
                continue
            for fn in ast.walk(tree):
                if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                args = {a.arg for a in fn.args.args + fn.args.kwonlyargs} - {"self", "user", "current_user", "request", "req_user"}
                for node in ast.walk(fn):
                    if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)) or node.func.attr not in READ | WRITE:
                        continue
                    c = chain(node.func.value)
                    if not c or not c[0].endswith("db") or not node.args:
                        continue
                    coll = c[1] if len(c) > 1 else "?"
                    q = node.args[0]
                    k = keys_of(q)
                    if coll in SAFE_COLLS or k is None or "company_id" in k or "**" in k or not isinstance(q, ast.Dict):
                        continue
                    hits = [kk.value for kk, v in zip(q.keys, q.values) if isinstance(kk, ast.Constant) and from_args(v, args)]
                    if hits:
                        out.append({"file": p.replace(ROOT + "/", ""), "line": node.lineno, "function": fn.name, "db": c[0],
                                    "collection": coll, "op": node.func.attr, "keys_from_args": hits, "params": sorted(args)[:8]})
    json.dump(out, open("/app/memory/deep_audit/a4a_request_ids.json", "w"), indent=1)
    print(len(out))
    for h in out:
        print(f"{h['file']}:{h['line']} {h['function']} {h['db']}.{h['collection']}.{h['op']} {h['keys_from_args']}")


if __name__ == "__main__":
    main()
