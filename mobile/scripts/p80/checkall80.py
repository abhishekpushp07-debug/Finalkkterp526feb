"""F-80 (copy of checkall61 for two companies): Check everything once as ST7301 and WA2606 Owner (POST /jobs/check, then GET /jobs/{id}).
A background read-only job (allowed like Phase 56/57); no data writes. Also reads the phones lists (links) of ST7301, WA2606
and TE3200 for the final "phones []" line. usage: python3 scripts/p80/checkall80.py <company> → /tmp/p80-checkall-<company>.json
"""
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "offline-checks"))
CO = sys.argv[1] if len(sys.argv) > 1 else "ST7301"
import record as R  # noqa: E402


def curl(method, path, token, base=R.API):
    out = subprocess.run(["curl", "-s", "-m", "90", "-A", R.UA, "-X", method, "-H", f"Authorization: Bearer {token}", "-w", "\n%{http_code}", base + path],
                         capture_output=True, timeout=100)
    body, _, code = out.stdout.rpartition(b"\n")
    try:
        return int(code), json.loads(body or b"null")
    except Exception:  # noqa: BLE001
        return int(code or 0), body[:300].decode("utf-8", "replace")


out = {}
if True:
    t = R.token(CO, "owner")
    st, b = curl("POST", "/jobs/check", t)
    job = (b or {}).get("job", {}) if isinstance(b, dict) else {}
    t0, seen = time.time(), []
    while job.get("status") not in ("done", "failed") and time.time() - t0 < 280:
        time.sleep(3)
        st, b = curl("GET", f"/jobs/{job.get('id')}", t)
        job = (b or {}).get("job", {}) if isinstance(b, dict) else {}
        seen.append((round(time.time() - t0), job.get("status"), job.get("done"), job.get("total")))
    res = job.get("result") or {}
    lines = res.get("lines") or res.get("reports") or []
    bad = [x for x in lines if isinstance(x, dict) and x.get("ok") is False]
    out["checkall"] = {"status": job.get("status"), "done": job.get("done"), "total": job.get("total"), "seconds": round(time.time() - t0),
                       "summary": {k: v for k, v in res.items() if not isinstance(v, list)}, "not_ok": bad[:10], "polls": len(seen), "error": job.get("error")}
json.dump(out, open(f"/tmp/p80-checkall-{CO}.json", "w"), indent=1, default=str)
print(json.dumps(out, default=str)[:1500])

