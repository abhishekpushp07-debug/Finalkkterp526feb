"""Golden parity (read only): today's Company Analysis figures of every company against the 9 Dec readiness capture.
Only ST7301 / WA2606 may differ (the only companies tests write to); any other difference is a regression."""
import json
import sys

sys.path.insert(0, "/app/backend/tests/readiness")
import jan1_report as jr  # noqa: E402

WRITABLE = {"ST7301", "WA2606"}

if __name__ == "__main__":
    before = json.load(open("/app/test_reports/jan1_readiness.json"))["golden"]
    now = jr.golden(list(jr.db.companies.find({"is_deleted": {"$ne": True}}, {"_id": 0, "id": 1, "code": 1})))
    bad = []
    for code, figs in sorted(now.items()):
        old = before.get(code)
        diff = {k: (old.get(k), v) for k, v in figs.items() if k != "ms" and isinstance(old, dict) and old.get(k) != v}
        tag = "SAME" if not diff else "TEST-WRITES" if code in WRITABLE else "REGRESSION"
        if tag == "REGRESSION":
            bad.append(code)
        print(code, tag, diff or "", f"{figs.get('ms')} ms" if isinstance(figs, dict) else figs)
    print("REGRESSIONS", bad)
