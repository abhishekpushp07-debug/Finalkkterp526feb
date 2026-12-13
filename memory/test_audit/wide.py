"""Pick the wide-net guardian sets for the surviving mutants: live test files that write bills / stock or check other-company walls."""
import json, re
from pathlib import Path
DATA = Path("/app/memory/test_audit/data")
done = {}
for j in DATA.glob("census_*.jsonl"):
    for l in j.read_text().splitlines():
        if l.strip():
            r = json.loads(l); done[r["file"]] = r
def alive(rel):
    r = done.get(rel)
    return True if r is None else bool((r.get("counts") or {}).get("PASSED")) or r.get("status") == "pass"
SETS = {
 "BILLS": (r"/bills|grand_total|tax_percent|discount_amount|/challans", r"post\([^\n]*(/bills|/challans|/invoices|supplier-invoices)"),
 "COMPANY": (r"(/bills|/payments|/challans)[\s\S]*(WA2606|other company|cross.company|isolation|another company|foreign)", r"."),
 "STOCK": (r"stock|/challans|transfer|/issue|inventory", r"post\([^\n]*(/challans|/stock|transfer|/issue|inventory)"),
}
base = Path("/tmp/audit/env1/backend/tests")
out = {}
for name, (rx, rx2) in SETS.items():
    picks = []
    for p in sorted(base.rglob("test_*.py")):
        if "loadtest" in p.parts: continue
        t = p.read_text(errors="ignore")
        if "/api/cron" in t: continue
        if re.search(rx, t) and re.search(rx2, t) and alive("backend/tests/" + str(p.relative_to(base))):
            picks.append(str(p.relative_to(base)))
    out[name] = picks
    print(name, len(picks))
json.dump(out, open(DATA / "wide_sets.json", "w"), indent=1)
