"""F-80 (test-side, live, read-only GETs only): the website's 21-JAWAB-5.6 answers on ST7301.
usage: python3 scripts/p80/live80.py → prints one line per check, the raw bits in /tmp/live80.json
"""
import json
import subprocess
import sys
from urllib.parse import urlencode

sys.path.insert(0, __file__.rsplit("/", 2)[0] + "/offline-checks")
from record import API, UA, token  # noqa: E402

T = token("ST7301", "owner")
OUT = {}


def get(path, params=None):
    url = API + path + ("?" + urlencode(params) if params else "")
    out = subprocess.run(["curl", "-s", "-m", "90", "-A", UA, "-H", f"Authorization: Bearer {T}", "-w", "\n%{http_code}", url], capture_output=True, timeout=100)
    data, _, code = out.stdout.rpartition(b"\n")
    try:
        return int(code), json.loads(data or b"null")
    except Exception:  # noqa: BLE001
        return int(code or 0), None


def opens(body):
    """Every open in an answer: (where, label, open)."""
    found = []
    for i, b in enumerate((body or {}).get("blocks") or []):
        if b.get("open"):
            found.append((f"b{i}", b.get("title"), b["open"]))
        for it in b.get("items") or []:
            if it.get("open"):
                found.append((f"b{i}", it.get("label"), it["open"]))
        for r in b.get("rows") or []:
            if isinstance(r, dict) and r.get("_open"):
                found.append((f"b{i}", r.get("_open", {}).get("title") or next(iter(r.values()), None), r["_open"]))
    return found


def main():
    st, ab = get("/reports/audit-book")
    bank = [o for o in opens(ab) if "bank" in str(o[1]).lower()]
    print("audit-book", st, "bank opens", [(o[1], o[2].get("report"), o[2].get("params")) for o in bank])
    for _, _, o in bank:
        s2, b2 = get("/reports/" + o["report"], o.get("params") or {})
        print("  →", o["report"], s2, "period", ((b2 or {}).get("applied") or {}).get("period"))
    st, es = get("/reports/expense.summary")
    OUT["expense.summary"] = es
    print("expense.summary", st, "applied", (es or {}).get("applied"))
    for where, label, o in opens(es):
        if any(k in str(label).lower() for k in ("daily", "p2", "commission")):
            s2, b2 = get("/reports/" + o["report"], o.get("params") or {})
            tiles = [(t.get("label"), t.get("value")) for b in (b2 or {}).get("blocks") or [] if b.get("type") == "tiles" for t in b.get("items") or []][:4]
            print("  open", label, "→", o["report"], o.get("params"), s2, "period", ((b2 or {}).get("applied") or {}).get("period"), tiles)
    adv = [b for b in (es or {}).get("blocks") or [] if "advance" in str(b.get("title", "")).lower()]
    print("supplier advance blocks", [(b.get("title"), len(b.get("rows") or [])) for b in adv])
    st, uc = get("/reports/quick.sites.unchecked-control")
    print("unchecked-control", st, "order", [b.get("type") for b in (uc or {}).get("blocks") or []])
    for k in ("company-insights.expenses", "company-insights.loans"):
        print(k, get("/reports/" + k)[0])
    json.dump(OUT, open("/tmp/live80.json", "w"))


if __name__ == "__main__":
    main()
