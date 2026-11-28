"""Pocket A1 (2026-11-28): prove the Individual TDS rename changed only words. Each of the 38 files is compared with
commit 9fe9b293 (Phase 1 done, before pockets 20-23) with every string/JSX text blanked: the code shape must be identical.
Files that pockets 20/22/fixes also changed on purpose are listed with their code-level differences for review."""
import io, json, re, subprocess, sys, tokenize

BASE = "9fe9b293"
SRC = open("/app/memory/p21/rename_individual_tds.py").read()
FILES = sorted(set(("backend/" if k == "B" else "frontend/src/") + f for k, f in re.findall(r'\((B|F)\+"([^"]+)"', SRC)))
NODE = r"""
const fs = require('fs'); const p = require('/app/frontend/node_modules/@babel/parser');
const strip = n => { if (Array.isArray(n)) return n.map(strip); if (!n || typeof n !== 'object') return n; const o = {};
  for (const [k, v] of Object.entries(n)) { if (['start','end','loc','range','extra','comments','leadingComments','trailingComments','innerComments'].includes(k)) continue;
    o[k] = (k === 'value' || k === 'raw' || k === 'cooked') && (n.type === 'StringLiteral' || n.type === 'JSXText' || n.type === 'TemplateElement' || k === 'cooked' || k === 'raw') ? '§' : strip(v); }
  if (n.type === 'TemplateElement') o.value = '§'; return o; };
const opts = { sourceType: 'module', plugins: ['jsx', 'classProperties', 'optionalChaining', 'nullishCoalescingOperator', 'dynamicImport'] };
const [a, b] = process.argv.slice(1).map(f => JSON.stringify(strip(p.parse(fs.readFileSync(f, 'utf8'), opts).program)));
console.log(a === b ? 'SAME' : 'DIFF');
"""


def py_shape(text):
    out = []
    for t in tokenize.generate_tokens(io.StringIO(text).readline):
        if t.type in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT):
            continue
        name = tokenize.tok_name[t.type]
        out.append((name, "§" if name in ("STRING", "FSTRING_MIDDLE") else t.string))
    return out


def main():
    same, diff = [], []
    for path in FILES:
        base = subprocess.run(["git", "-C", "/app", "show", f"{BASE}:{path}"], capture_output=True, text=True).stdout
        now = open(f"/app/{path}").read()
        if path.endswith(".py"):
            ok = py_shape(base) == py_shape(now)
        else:
            open("/tmp/p21_base.js", "w").write(base)
            ok = subprocess.run(["node", "-e", NODE, "/tmp/p21_base.js", f"/app/{path}"], capture_output=True, text=True).stdout.strip() == "SAME"
        (same if ok else diff).append(path)
    print(json.dumps({"files": len(FILES), "only_words_changed": len(same), "code_also_changed": diff}, indent=1))


if __name__ == "__main__":
    sys.exit(main())
