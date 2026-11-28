"""Deep Audit A1 (read-only): every backend route + every frontend call that names an /api path, and how they meet.
Writes /app/memory/deep_audit/a1_inventory.json and prints the headline numbers. Nothing in the app is touched.
Usage: cd /app/backend && python /app/memory/deep_audit/a1_inventory.py"""
import inspect
import json
import os
import re
import sys

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import server  # noqa: E402
from fastapi.routing import APIRoute  # noqa: E402

FRONT = "/app/frontend/src"
OUT = "/app/memory/deep_audit/a1_inventory.json"
POLICIES = json.load(open("/app/backend/access_control/route_policies.json"))


def ann(a):
    return getattr(a, "__name__", None) or str(a).replace("typing.", "")


def flat_deps(dep, seen=None):
    seen = seen if seen is not None else []
    for d in dep.dependencies:
        name = getattr(d.call, "__qualname__", None) or getattr(d.call, "__name__", None) or type(d.call).__name__
        seen.append(f"{getattr(d.call, '__module__', '?')}.{name}")
        flat_deps(d, seen)
    return seen


def body_fields(model):
    fields = getattr(model, "model_fields", None)
    if not fields:
        return None
    return {k: {"type": ann(f.annotation), "required": f.is_required()} for k, f in fields.items()}


def backend_routes():
    rows = []
    for r in server.app.routes:
        if not isinstance(r, APIRoute):
            continue
        fn = r.endpoint
        try:
            src_file, line = inspect.getsourcefile(fn), inspect.getsourcelines(fn)[1]
            src = inspect.getsource(fn)
        except (OSError, TypeError):
            src_file, line, src = None, None, ""
        d = r.dependant
        body = []
        for p in d.body_params:
            t = p.field_info.annotation if hasattr(p.field_info, "annotation") else p.type_
            body.append({"name": p.name, "type": ann(t), "required": p.required, "fields": body_fields(t)})
        for m in sorted(r.methods - {"HEAD", "OPTIONS"}):
            key = f"{m} {r.path}"
            rows.append({
                "key": key, "method": m, "path": r.path, "endpoint": f"{fn.__module__}.{fn.__name__}",
                "file": src_file and src_file.replace("/app/backend/", ""), "line": line,
                "path_params": [p.name for p in d.path_params],
                "query": [{"name": p.alias or p.name, "type": ann(p.field_info.annotation if hasattr(p.field_info, 'annotation') else p.type_),
                           "required": p.required} for p in d.query_params],
                "body": body, "headers": [p.alias or p.name for p in d.header_params],
                "deps": sorted(set(flat_deps(d))), "response_model": ann(r.response_model) if r.response_model else None,
                "status_code": r.status_code, "policy": POLICIES.get(key),
                "src": {
                    "http_exc": sorted(set(re.findall(r"HTTPException\(\s*(?:status_code\s*=\s*)?(\d{3})", src))),
                    "error_dict_return": bool(re.search(r"return\s*\{\s*['\"](error|ok|success)['\"]\s*:", src)),
                    "str_e_detail": bool(re.search(r"detail\s*=\s*(f?['\"][^'\"]*\{(e|exc|err)\}|str\((e|exc|err)\))", src)),
                    "broad_except": len(re.findall(r"except\s+Exception", src)),
                    "request_json": "await request.json()" in src or "request.json()" in src,
                    "dict_body": bool(re.search(r":\s*(dict|Dict\[[^\]]*\])\s*(=\s*Body|\)|,)", inspect.signature(fn).__str__())) if src else False,
                    "lines": src.count("\n"),
                },
            })
    return rows


LIT = re.compile(r"`(?:[^`\\]|\\.)*`|'(?:[^'\\\n]|\\.)*'|\"(?:[^\"\\\n]|\\.)*\"")
DEF = re.compile(r"(?:const|let|var)\s+([A-Za-z_]\w*)\s*=\s*(`[^`]*`|'[^']*'|\"[^\"]*\"|process\.env\.REACT_APP_BACKEND_URL|BACKEND_URL)\s*;")
METHOD = re.compile(r"\.(get|post|put|patch|delete)\s*\(\s*$", re.I)
FETCH_M = re.compile(r"method\s*:\s*['\"](GET|POST|PUT|PATCH|DELETE)['\"]", re.I)
HOST = re.compile(r"^\$\{(?:process\.env\.REACT_APP_BACKEND_URL|BACKEND_URL|backendUrl|BACKEND|API_URL)\}")


def bases(text):
    out = {}
    for name, val in DEF.findall(text):
        v = val.strip("`'\"")
        if val in ("process.env.REACT_APP_BACKEND_URL", "BACKEND_URL") or v == "":
            out[name] = ""
            continue
        v = HOST.sub("", v)
        if v.startswith("/api") and "${" not in v:
            out[name] = v.rstrip("/")
    return out


def norm(raw, base_of):
    s = raw[1:-1]
    m = re.match(r"^\$\{([A-Za-z_]\w*)\}", s)
    if m and m.group(1) in base_of:
        s = base_of[m.group(1)] + s[m.end():]
    s = HOST.sub("", s)
    i = s.find("/api/")
    if i < 0 and s != "/api":
        return None
    s = s[i:]
    s = re.split(r"[?#]", s)[0]
    s = re.sub(r"\$\{[^}]*\}", "{}", s)
    dynamic = s.endswith("/") or s.endswith("{}") and s.count("/") <= 2
    return s.rstrip("/") or "/api", s.endswith("/")


def frontend_calls():
    calls = []
    imported_api = {"API": "/api"}  # services that `import { API }` get BACKEND_URL/api
    for root, _, files in os.walk(FRONT):
        for f in files:
            if not f.endswith((".js", ".jsx", ".ts", ".tsx")):
                continue
            p = os.path.join(root, f)
            text = open(p, encoding="utf-8").read()
            base_of = {**imported_api, **bases(text)}
            for m in LIT.finditer(text):
                lit = m.group(0)
                if "/api" not in lit and not re.match(r"^`\$\{[A-Za-z_]\w*\}/", lit):
                    continue
                r = norm(lit, base_of)
                if not r:
                    continue
                path, prefix = r
                before = text[max(0, m.start() - 60):m.start()]
                after = text[m.end():m.end() + 200]
                mm = METHOD.search(before)
                method = mm.group(1).upper() if mm else None
                if not method and re.search(r"fetch\s*\(\s*$", before):
                    fm = FETCH_M.search(after)
                    method = fm.group(1).upper() if fm else "GET"
                calls.append({"file": p.replace("/app/frontend/src/", ""), "line": text.count("\n", 0, m.start()) + 1,
                              "path": path, "prefix": prefix, "method": method, "raw": lit[:140]})
    return calls


def seg_match(route_path, call_path, prefix):
    rs = route_path.strip("/").split("/")
    cs = call_path.strip("/").split("/")
    if prefix:
        if len(cs) > len(rs):
            return False
        rs = rs[:len(cs)]
    elif len(rs) != len(cs):
        if not (rs and rs[-1].endswith(":path}") and len(cs) >= len(rs)):
            return False
        cs = cs[:len(rs)]
    for r, c in zip(rs, cs):
        if r.startswith("{") or c == "{}" or "{}" in c:
            continue
        if r != c:
            return False
    return True


def main():
    routes = backend_routes()
    calls = frontend_calls()
    by_key = {r["key"]: r for r in routes}
    for r in routes:
        r["consumers"] = []
    unmatched, method_miss = [], []
    for c in calls:
        hits = [r for r in routes if seg_match(r["path"], c["path"], c["prefix"])]
        same = [r for r in hits if not c["method"] or r["method"] == c["method"]]
        # Prefer exact static matches over parameter matches for the same call.
        exact = [r for r in same if r["path"].count("{") == 0 and r["path"].strip("/") == c["path"].strip("/")]
        chosen = exact or same
        for r in chosen:
            by_key[r["key"]]["consumers"].append(f"{c['file']}:{c['line']}")
        c["matches"] = [r["key"] for r in chosen][:6]
        if not hits:
            unmatched.append(c)
        elif not same:
            method_miss.append({**c, "paths_with_other_methods": sorted({r['key'] for r in hits})[:6]})
    no_consumer = [r["key"] for r in routes if not r["consumers"]]
    json.dump({"routes": routes, "calls": calls, "unmatched_calls": unmatched, "method_mismatch_calls": method_miss,
               "routes_without_frontend_consumer": no_consumer}, open(OUT, "w"), indent=1, default=str)
    meth = {}
    for r in routes:
        meth[r["method"]] = meth.get(r["method"], 0) + 1
    print("routes", len(routes), meth, "| policies", len(POLICIES))
    print("routes without policy", sum(1 for r in routes if not r["policy"]))
    print("frontend api literals", len(calls), "| unmatched", len(unmatched), "| method mismatch", len(method_miss))
    print("routes with no frontend consumer", len(no_consumer))


if __name__ == "__main__":
    main()
