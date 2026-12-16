"""Phase 22 pockets 1, 3, 5, 7, 9, 10, 14, 15 (API side): what the website gives each role. GETs only, tokens reused,
answers recorded into .snapshot/<company>/<role>. -> /tmp/verify/rights_more.json"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "offline-checks"))
import record as R  # noqa: E402

WHO = [("ST7301", "owner"), ("ST7301", "checker"), ("ST7301", "supervisor"), ("WA2606", "owner"), ("TE3200", "owner")]
own = R.Rec("ST7301", "owner")
entries = [p for p in own.manifest["answers"] if p.startswith("/checking/") and p.count("/") == 3][:12]
out = {}
for co, role in WHO:
    r = R.Rec(co, role)
    g = lambda p: r.get(p, force=True)  # noqa: E731
    _, cat = g("/catalog")
    reps = [x["id"] for gr in (cat or {}).get("groups", []) for x in gr.get("reports", [])] if isinstance(cat, dict) else []
    naye = (cat or {}).get("naye") or {}
    _, ms = g("/masters")
    can = {m["key"]: "".join(k[0] for k, v in m.get("can", {}).items() if v) for m in (ms or {}).get("masters", [])} if isinstance(ms, dict) else {}
    ust, uo = g("/universal/options")
    sst, sites = g("/lists/sites?search=&limit=50")
    dec = {}
    if co == "ST7301":
        for p in entries:
            st, b = g(p)
            dec[p.split("/")[2]] = dec.get(p.split("/")[2], []) + [b.get("can_decide") if st == 200 and isinstance(b, dict) else st]
    r.save()
    out[f"{co}/{role}"] = {"catalog": len(reps), "naye_lines": sum(len(x.get("lines", x.get("reports", []))) for x in naye.get("groups", [])) if isinstance(naye, dict) else 0,
                           "masters_can": can, "universal": ust, "universal_books": len((uo or {}).get("books", [])) if ust == 200 else 0,
                           "sites": (sst, len((sites or {}).get("items", [])) if sst == 200 else None), "can_decide": dec}
    o = out[f"{co}/{role}"]
    print(co, role, "catalog", o["catalog"], "naye", o["naye_lines"], "universal", ust, o["universal_books"], "sites", o["sites"], "masters see/add/change", sum("s" in v for v in can.values()), sum("a" in v for v in can.values()), sum("c" in v for v in can.values()), "decide", dec, flush=True)
json.dump(out, open("/tmp/verify/rights_more.json", "w"), indent=1)
