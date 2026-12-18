"""Phase 62 pocket 5 (test-side, curl, GETs only): refresh the snapshot under guide 5.6.0.
Owner / Checker / Site Supervisor: /version, /catalog (with `pinned`), /pins. Owner: Site Performance and its Project
Overview roop with two sites (`site=a,b`, the plain comma the app sends) and with one site, Current Status with one site
and its site drill. The WA2606 reverse / original entry answers are kept as recorded fixtures for scripts/p62.
usage: python3 scripts/verify/rec62.py   → .snapshot/ST7301/<role>/ + scripts/p62/recorded-wa2606.json + /tmp/p62/rec.json
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "offline-checks"))
import record as R  # noqa: E402

A, B = "19d839b6-160b-4059-a39b-fbf5d0488528", "d4ba400d-26f2-4eac-9137-0e13b9629c50"  # S1 Site, Lock Test Site
SP, OV = "full.projects.site-performance", "full.projects.overview"
out = {}
for role in ("owner", "checker", "supervisor"):
    r = R.Rec("ST7301", role)
    got = {p: r.get(p, True) for p in ("/version", "/catalog", "/pins")}
    out[role] = {p: a[0] for p, a in got.items()}
    out[role]["guide"] = (got["/version"][1] or {}).get("guide_version")
    out[role]["pinned"] = (got["/catalog"][1] or {}).get("pinned")
    if role == "owner":
        for p in (f"/reports/{SP}?site={A},{B}", f"/reports/{OV}?site={A},{B}", f"/reports/{SP}?site={A}", f"/reports/current-status?sites={A}",
                  f"/reports/current-status?sites={A}&date_from=2026-04-01&date_to=2026-12-18"):
            out[role][p] = r.get(p, True)[0]
    r.save()
w = R.Rec("WA2606", "owner")
rev = "/entries/expenses/6c7d14f9-366d-5275-860e-4f86a8bc06e4"
org = "/entries/expenses/a67e23f3-c572-4b9b-ad13-404cda584e29"
fx = {"_fixture": "recorded live from WA2606 (Owner) on 2026-12-18, guide 5.6.0: REV00040 and its original EXP00039"}
for k, p in (("reverse", rev), ("original", org)):
    st, body = w.get(p, True)[:2]
    fx[k] = {"path": p, "status": st, "body": body}
os.makedirs(os.path.join(os.path.dirname(__file__), "..", "p62"), exist_ok=True)
json.dump(fx, open(os.path.join(os.path.dirname(__file__), "..", "p62", "recorded-wa2606.json"), "w"), indent=1, ensure_ascii=False)
out["wa2606"] = {k: fx[k]["status"] for k in ("reverse", "original")}
os.makedirs("/tmp/p62", exist_ok=True)
json.dump(out, open("/tmp/p62/rec.json", "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str)[:2500])
