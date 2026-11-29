"""Phase 2 (Checking speed) proof: /checking/pending of 5 companies, full and light, sizes, ids, order and counts.

Usage (from /app/backend): python tests/tools/a_checking_snap.py <label>  -> /app/test_reports/phase2_snaps/<label>.json
"""
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from auth_session_helper import BASE_URL, login_session

PEOPLE = [("ST7301", "9111107301"), ("ST7301", "9111107303"), ("ST7301", "9111107302"), ("JO2026", "9000000203"),
          ("WA2606", "9111102607"), ("NI0901", "9111100903"), ("FU1750", "9017532522")]
READS = [("all", {}), ("payments", {"module": "payments"}), ("labour", {"module": "labour_register"}),
         ("search_te", {"search": "te"}), ("legacy", {"include_legacy": "true"})]


def read(s, params):
    r = s.get(f"{BASE_URL}/api/checking/pending", params=params, timeout=120)
    if r.status_code != 200:
        return {"status": r.status_code}
    d = r.json()
    raw = r.content
    return {"status": 200, "raw_bytes": len(raw), "gzip_bytes": len(gzip.compress(raw, 6)),
            "keys": [(e["_module"], e["id"]) for e in d["entries"]], "total": d.get("total"), "types": d.get("types"),
            "legacy_total": d.get("legacy_total"), "capped": d.get("capped"), "cap": d.get("cap"), "entries": d["entries"]}


def main(label, light):
    out = {}
    for code, phone in PEOPLE:
        try:
            s = login_session(code, phone)
        except Exception as exc:  # a person who cannot sign in is reported, not hidden
            out[f"{code} {phone}"] = {"login_error": str(exc)[:200]}
            continue
        for name, params in READS:
            out[f"{code} {phone} {name}"] = read(s, {**params, **({"light": "true"} if light else {})})
    path = Path("/app/test_reports/phase2_snaps")
    path.mkdir(parents=True, exist_ok=True)
    (path / f"{label}.json").write_text(json.dumps(out, default=str))
    for k, v in out.items():
        print(k, v.get("status"), v.get("raw_bytes"), v.get("gzip_bytes"), len(v.get("keys") or []), v.get("total"), v.get("legacy_total"), v.get("capped"))


if __name__ == "__main__":
    main(sys.argv[1], len(sys.argv) > 2 and sys.argv[2] == "light")
