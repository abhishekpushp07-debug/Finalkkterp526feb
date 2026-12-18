"""Phase 61 pocket 1 (test-side, curl, GETs only): refresh the snapshot for guide 5.5.1.
Owner / Checker / Site Supervisor: /version, /home, /catalog. Owner: the 13 Full Reports of 18-CHANGES-5.5 §6.4 and
Category Kharch (default + its next pages), plus every `_open` target of Category Kharch's first page once.
The 5.5.0 catalogs are kept as catalog-5.5.0.json next to the manifest before they are replaced.
usage: python3 scripts/verify/rec61.py   → .snapshot/ST7301/<role>/ + /tmp/p61/rec.json
"""
import json
import os
import shutil
import sys
from urllib.parse import urlencode

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "offline-checks"))
import record as R  # noqa: E402

FULL13 = ["full.operations.approval-workflow", "full.operations.document-aging", "full.projects.site-performance", "full.projects.overview",
          "full.financial.bank-reconciliation", "full.projects.cost-analysis", "full.projects.material-consumption-vs-budget",
          "full.parties.supplier-analysis", "full.parties.credit-analysis", "full.parties.subcontractor-analysis",
          "full.parties.labour-contractor-analysis", "full.projects.progress-tracking", "full.projects.daily-progress"]
os.makedirs("/tmp/p61", exist_ok=True)
out = {}
for role in ("owner", "checker", "supervisor"):
    r = R.Rec("ST7301", role)
    old = r.manifest["answers"].get("/catalog")
    keep = f"{r.dir}/catalog-5.5.0.json"
    if old and not os.path.exists(keep):
        shutil.copy(f"{r.dir}/{old['file']}", keep)
    got = {p: r.get(p, True) for p in ("/version", "/home", "/catalog")}
    out[role] = {p: a[0] for p, a in got.items()}
    out[role]["guide"] = (got["/version"][1] or {}).get("guide_version")
    if role == "owner":
        for rid in FULL13 + ["category-kharch"]:
            out[role][rid] = r.get(f"/reports/{rid}", True)[0]
        ck = r.get("/reports/category-kharch")[1]
        opens = []
        for b in (ck or {}).get("blocks", []):
            if b.get("type") != "table":
                continue
            for row in b.get("rows", []):
                o = row.get("_open")
                if o:
                    opens.append({"table": b.get("id"), "open": o})
            pg = b.get("page") or {}
            off = 0
            while pg.get("more") and off < 2:  # the next two pages of each paged table
                off += 1
                nxt = r.get(f"/reports/category-kharch?{urlencode(R.next_page(pg))}", True)[1]
                pg = {}
                for nb in (nxt or {}).get("blocks", []):
                    if nb.get("id") == b.get("id"):
                        pg = nb.get("page") or {}
                        opens += [{"table": nb.get("id"), "open": row.get("_open")} for row in nb.get("rows", []) if row.get("_open")]
        shapes = {}
        for o in opens:
            k = ("entry" if "entry" in o["open"] else "report:" + o["open"].get("report", "?") if "report" in o["open"] else "path-only") + f" @{o['table']}"
            shapes[k] = shapes.get(k, 0) + 1
        out["category-kharch-opens"] = shapes
        # each kind of target asked once (entry path / report with params)
        seen = set()
        for o in opens:
            op = o["open"]
            k = "entry" if "entry" in op else op.get("report")
            if k in seen:
                continue
            seen.add(k)
            p = op["path"] if "entry" in op else f"/reports/{op['report']}?{urlencode(op.get('params') or {})}"
            out.setdefault("targets", {})[p] = r.get(p, True)[0]
    r.save()
json.dump(out, open("/tmp/p61/rec.json", "w"), indent=1)
print(json.dumps(out, indent=1)[:3000])
