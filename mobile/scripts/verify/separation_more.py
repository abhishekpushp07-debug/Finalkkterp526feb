"""Phase 21 pockets 10, 12, 13 (API side): per company catalog / naye / Universal options / masters, and one file per
company (Content-Disposition name). GETs only, Owner tokens reused; JSON answers are recorded into .snapshot."""
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "offline-checks"))
import record as R  # noqa: E402

out = {}
for c in ["ST7301", "WA2606", "TE3200"]:
    r = R.Rec(c, "owner")
    _, cat = r.get("/catalog", force=True)
    _, uo = r.get("/universal/options", force=True)
    _, ms = r.get("/masters", force=True)
    _, home = r.get("/home", force=True)
    reps = [x["id"] for g in (cat.get("groups") or []) for x in g.get("reports", [])] if isinstance(cat, dict) else []
    files = []
    for p, a in r.manifest["answers"].items():
        if p.startswith("/reports/") and a["status"] == 200:
            files += re.findall(r'"type": "file"[^}]*?"path": "([^"]+)"', open(f"{r.dir}/{a['file']}").read())
        if files:
            break
    fh = None
    if files:
        h = subprocess.run(["curl", "-s", "-m", "60", "-A", R.UA, "-H", f"Authorization: Bearer {r.tok}", "-D", "-", "-o", "/dev/null", R.API + files[0]], capture_output=True, text=True).stdout
        fh = {"path": files[0], "status": h.split("\r\n")[0], "disposition": next((x for x in h.split("\r\n") if x.lower().startswith("content-disposition")), "")[:120]}
    r.save()
    out[c] = {"company": (home or {}).get("company") if isinstance(home, dict) else None, "catalog_reports": len(reps), "naye": bool(isinstance(cat, dict) and cat.get("naye")),
              "universal_books": [b.get("key") for b in (uo or {}).get("books", [])][:6], "universal_company": (uo or {}).get("company"),
              "masters": len((ms or {}).get("masters", ms if isinstance(ms, list) else [])), "file": fh}
    print(c, json.dumps(out[c], ensure_ascii=False)[:400], flush=True)
json.dump(out, open("/tmp/verify/sep_more.json", "w"), indent=1, ensure_ascii=False)
