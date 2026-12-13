"""AST pass over every pytest test function: what do its assertions actually verify?"""
import ast
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path("/app")
DEAD = re.compile(r"GC0001|XX0000|LO2600|TE4676|TE7134|TE1475|IT5105|PE9301")
STATUS = re.compile(r"status_code")


def kind(node, src):
    """One assert -> its strength class."""
    text = ast.get_source_segment(src, node.test) or ""
    if re.search(r"\bor True\b", text):
        return "always_true"
    if re.search(r"len\(.*\)\s*>=\s*0", text):
        return "always_true"
    if STATUS.search(text) and not re.search(r"\.json\(\)|\[\"|\['|data|body|total|amount|balance", text):
        return "status_only"
    if re.search(r"isinstance\(|is not None|\bin\s+\w+\.json\(\)|\bin\s+(data|body|res|resp|j)\b", text) and not re.search(r"==|!=|<|>", text):
        return "shape_only"
    if re.search(r"==|!=|<=|>=|<|>|approx|\bnot in\b|\bin\b", text):
        return "value"
    return "truthy"


def scan(path):
    src = path.read_text(errors="ignore")
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return None, []
    out = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
            asserts = [n for n in ast.walk(node) if isinstance(n, ast.Assert)]
            kinds = Counter(kind(a, src) for a in asserts)
            body = ast.get_source_segment(src, node) or ""
            calls_helper_assert = bool(re.search(r"\b(expect|check|verify|assert_\w+|must|ensure)\w*\(", body))
            skips = len(re.findall(r"pytest\.skip\(", body))
            cls = ("no_assert" if not asserts and not calls_helper_assert else
                   "helper_only" if not asserts else
                   "always_true_only" if set(kinds) <= {"always_true"} else
                   "status_only" if set(kinds) <= {"status_only", "always_true"} else
                   "shape_only" if set(kinds) <= {"status_only", "shape_only", "truthy", "always_true"} else "has_value_assert")
            out.append({"name": node.name, "line": node.lineno, "asserts": len(asserts), "class": cls, "skips": skips,
                        "kinds": dict(kinds)})
    return src, out


def main():
    files = sorted(p for d in (ROOT / "backend/tests", ROOT / "tests") for p in d.rglob("test_*.py") if "loadtest" not in p.parts)
    total, per_file, dead_tests = Counter(), [], 0
    examples = {}
    for p in files:
        src, tests = scan(p)
        if src is None:
            total["syntax_error_files"] += 1
            continue
        dead = bool(DEAD.search(src))
        for t in tests:
            total[t["class"]] += 1
            total["tests"] += 1
            if t["skips"]:
                total["tests_with_skip_path"] += 1
            if dead:
                dead_tests += 1
            examples.setdefault(t["class"], []).append(f"{p.relative_to(ROOT)}:{t['line']} {t['name']}")
        per_file.append({"file": str(p.relative_to(ROOT)), "dead": dead, "tests": tests})
    total["tests_in_dead_company_files"] = dead_tests
    Path("/app/memory/test_audit/data/asserts.json").write_text(json.dumps({"total": total, "files": per_file}, indent=1))
    print(json.dumps(total, indent=1))
    for k in ("no_assert", "always_true_only", "status_only", "shape_only"):
        print("==", k, len(examples.get(k, [])))
        for e in examples.get(k, [])[:6]:
            print("   ", e)


if __name__ == "__main__":
    main()
