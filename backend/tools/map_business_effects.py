"""Read-only source analysis. Generated graph is an audit index, NOT correctness proof."""
import ast
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
READS = {"find", "find_one", "aggregate", "count_documents", "distinct"}
WRITES = {"insert_one", "insert_many", "update_one", "update_many", "delete_one", "delete_many", "find_one_and_update", "bulk_write", "replace_one"}


def text(node):
    return ast.unparse(node) if node else ""


def catalog():
    modules, nodes, routes = {}, {}, []
    for path in sorted(ROOT.rglob("*.py")):
        if any(part in {"tests", "tools", "__pycache__", ".venv"} for part in path.relative_to(ROOT).parts):
            continue
        try:
            tree = ast.parse(path.read_text())
        except (SyntaxError, UnicodeError):
            continue
        module = str(path.relative_to(ROOT).with_suffix("")).replace("/", ".")
        imports = {}
        prefix = ""
        for node in tree.body:
            if isinstance(node, ast.ImportFrom) and node.module:
                imports.update({a.asname or a.name: f"{node.module}.{a.name}" for a in node.names})
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) and text(node.value.func).endswith("APIRouter"):
                for keyword in node.value.keywords:
                    if keyword.arg == "prefix" and isinstance(keyword.value, ast.Constant):
                        prefix = keyword.value.value
        modules[module] = imports
        for node in tree.body:
            if not isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)):
                continue
            key = f"{module}.{node.name}"
            info = {"function": key, "file": str(path.relative_to(ROOT)), "line": node.lineno,
                "reads": set(), "writes": set(), "calls": set(), "unresolved_db": set(), "guards": set()}
            for call in (n for n in ast.walk(node) if isinstance(n, ast.Call)):
                name = text(call.func)
                if isinstance(call.func, ast.Name):
                    info["calls"].add(imports.get(name, f"{module}.{name}"))
                if any(word in name for word in ["permission", "site_access", "site_scope", "validate", "guard_", "correction_reason"]):
                    info["guards"].add(name)
                if isinstance(call.func, ast.Attribute) and call.func.attr in READS | WRITES:
                    owner = text(call.func.value)
                    if owner.startswith("db.") or owner.startswith("raw_db."):
                        info["writes" if call.func.attr in WRITES else "reads"].add(owner.split(".")[1])
                    elif owner.startswith("db[") or owner.startswith("raw_db["):
                        info["unresolved_db"].add(owner)
            nodes[key] = info
            for decorator in node.decorator_list:
                if not isinstance(decorator, ast.Call) or not isinstance(decorator.func, ast.Attribute):
                    continue
                method = decorator.func.attr.upper()
                if method not in {"GET", "POST", "PUT", "PATCH", "DELETE"} or not decorator.args:
                    continue
                relative = decorator.args[0]
                if isinstance(relative, ast.Constant) and isinstance(relative.value, str):
                    routes.append({"method": method, "path": prefix + relative.value, "function": key,
                        "dependencies": text(node.args)})

    def effects(key, visited=None):
        visited = set() if visited is None else visited
        result = {"reads": set(), "writes": set(), "guards": set(), "unresolved_db": set()}
        if key in visited or key not in nodes:
            return result
        visited.add(key)
        info = nodes[key]
        for field in result:
            result[field].update(info[field])
        for child in info["calls"]:
            downstream = effects(child, visited)
            for field in result:
                result[field].update(downstream[field])
        return result

    from business_commands.context import is_command_path
    collections = defaultdict(lambda: {"writers": [], "readers": []})
    for route in routes:
        info = nodes[route["function"]]
        route.update({"file": info["file"], "line": info["line"], **{k: sorted(v) for k, v in effects(route["function"]).items()}})
        route["journal_path_matched"] = is_command_path(route["path"])
        route["review_flags"] = []
        if route["method"] == "GET" and route["writes"]:
            route["review_flags"].append("possible_write_on_read")
        if route["method"] != "GET" and len(route["writes"]) > 1 and not route["journal_path_matched"]:
            route["review_flags"].append("possible_multi_source_save_outside_journal")
        if route["unresolved_db"]:
            route["review_flags"].append("dynamic_collection_requires_manual_trace")
        for mode, field in [("readers", "reads"), ("writers", "writes")]:
            for collection in route[field]:
                collections[collection][mode].append(f"{route['method']} {route['path']}")
    return {"purpose": "Feature-intent audit navigation, not automated correctness/security certification",
        "limitations": ["Dynamic calls, decorators, framework dependencies and module indirection need manual tracing",
            "A guard symbol is not proof it enforces the right company/site boundary",
            "Reads/writes include reachable helpers conservatively; verify runtime state branches",
            "Historical legacy collections may differ from authoritative current sources"],
        "route_count": len(routes), "collection_count": len(collections), "routes": routes,
        "collection_effect_graph": dict(sorted(collections.items()))}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = catalog()
    Path(args.output).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"routes": result["route_count"], "collections": result["collection_count"],
        "review_flagged_routes": sum(bool(row["review_flags"]) for row in result["routes"])}))