"""Lean kit: code census. Every backend / frontend file: lines, module, frozen mark, and counts of risky patterns
(CANDIDATES to look at, never proof). Writes /app/memory/lean/census.json; prints a short summary.
python3 census.py            # build + summary
python3 census.py top RISK   # the 15 files with most of one risk (nocompany, idleak, rejected, scope)
python3 census.py fn FILE    # the Rejected-rule candidate functions of one file (name, line)"""
import ast
import hashlib
import json
import pathlib
import re
import sys

ROOTS = [("/app/backend", (".py",)), ("/app/frontend/src", (".js", ".jsx", ".ts", ".tsx"))]
SKIP = ("node_modules", "__pycache__", "/build/", ".venv", "/components/ui/")
OUT = pathlib.Path("/app/memory/lean/census.json")
EXTRA_FROZEN = {"backend/labour_deals.py", "backend/labour_kist.py"}   # Labour Deals freeze (CHANGELOG 2026-12-03 S8)
CALL = re.compile(r"\bdb\.(\w+)\.(find_one|find|aggregate|count_documents|distinct|update_one|update_many|delete_one|delete_many|find_one_and_update)\(")
MONEY = {"bills", "payments", "challans", "expenses", "roznamcha_expenses", "other_income", "govt_receipts", "salary_payments"}
SITE_COLLS = MONEY | {"sites", "inventory_stock", "stock_transactions", "labour_register", "site_transfers_v2"}


def frozen_paths():
    rules = pathlib.Path("/app/memory/ABSOLUTE_RULES.md").read_text()
    table = rules.split("RULE 0", 1)[1].split("###", 1)[0]
    found = set()
    for name in re.findall(r"`((?:routers|pages)/[\w/]+\.(?:py|js|jsx))`", table):
        found.add(("backend/" if name.endswith(".py") else "frontend/src/") + name)
    return found | EXTRA_FROZEN


def call_text(text, start):
    depth, i = 0, start
    while i < len(text):
        depth += {"(": 1, ")": -1}.get(text[i], 0)
        if depth == 0 and text[i] == ")":
            return text[start:i + 1]
        i += 1
    return text[start:]


WRAP = re.compile(r"counted|counting|COUNTS|counts\(|rejected|checked_status|applicable_|_applicable")
MONEY_READ = re.compile(r"\bdb\.(" + "|".join(sorted(MONEY)) + r")\.(aggregate|find|count_documents)\(")
TOTAL = re.compile(r"\$sum|\bsum\(|\+=|count_documents")


def rejected_candidates(text):
    """Top-level functions that read a money collection, add it up, and never mention the Rejected rule."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    found = []
    nodes = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    nodes += [m for c in tree.body if isinstance(c, ast.ClassDef) for m in c.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]
    for node in nodes:
        body = ast.get_source_segment(text, node) or ""
        if MONEY_READ.search(body) and TOTAL.search(body) and not WRAP.search(body):
            found.append((node.name, node.lineno))
    return found


def risks(rel, text):
    out = {"nocompany": 0, "idleak": 0, "rejected": 0, "scope": 0}
    if not rel.endswith(".py") or "/tests/" in rel or rel.startswith("backend/tests"):
        return out
    for m in CALL.finditer(text):
        coll, op = m.group(1), m.group(2)
        call = call_text(text, m.end() - 1)
        if "company_id" not in call and "cid" not in call and coll not in {"companies", "users", "permissions", "system"}:
            out["nocompany"] += 1
        if op in ("find", "find_one") and '"_id": 0' not in call and "'_id': 0" not in call and "_id" not in call:
            out["idleak"] += 1
    out["rejected"] = len(rejected_candidates(text))
    if "@router.get" in text and any(f"db.{c}." in text for c in SITE_COLLS) \
            and not re.search(r"site_scope|allowed_site|assigned_site|site_ids|scope_sites|sites_of", text):
        out["scope"] = 1
    return out


def build():
    frozen, files = frozen_paths(), {}
    for root, exts in ROOTS:
        for path in sorted(pathlib.Path(root).rglob("*")):
            p = str(path)
            if path.suffix not in exts or any(s in p for s in SKIP) or not path.is_file():
                continue
            rel = p.replace("/app/", "", 1)
            text = path.read_text(errors="ignore")
            parts = rel.split("/")
            kind = "test" if "/tests/" in rel else ("tool" if "/tools/" in rel or "/scripts/" in rel else parts[0])
            module = parts[2] if parts[0] == "frontend" and len(parts) > 3 else (parts[1] if len(parts) > 2 else "(top)")
            files[rel] = {"lines": text.count("\n") + 1, "kind": kind, "module": module, "frozen": rel in frozen,
                          "sha": hashlib.sha1(text.encode()).hexdigest()[:12], "risks": risks(rel, text)}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(files, indent=0))
    return files


def summary(files):
    by_kind = {}
    for f in files.values():
        k = by_kind.setdefault(f["kind"], [0, 0])
        k[0] += 1
        k[1] += f["lines"]
    print("files/lines by kind:", {k: f"{v[0]}/{v[1]}" for k, v in sorted(by_kind.items())})
    frozen = [p for p, f in files.items() if f["frozen"]]
    print(f"frozen files {len(frozen)}:", ", ".join(p.split("/")[-1] for p in frozen))
    totals = {r: sum(f["risks"][r] for f in files.values()) for r in ("nocompany", "idleak", "rejected", "scope")}
    print("risk candidates (to look at, not proof):", totals)


def top(files, risk, n=15):
    ranked = sorted(((f["risks"][risk], p) for p, f in files.items() if f["risks"].get(risk)), reverse=True)[:n]
    for count, path in ranked:
        print(count, path, "(frozen)" if files[path]["frozen"] else "")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "fn":
        print(rejected_candidates(pathlib.Path("/app/" + sys.argv[2]).read_text()))
    elif len(sys.argv) > 2 and sys.argv[1] == "top":
        top(json.loads(OUT.read_text()), sys.argv[2])
    else:
        summary(build())
