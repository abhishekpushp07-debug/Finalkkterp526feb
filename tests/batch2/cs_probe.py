"""Batch2 read-only probe: Current Status comparison reports vs native ledgers (GET only)."""
import json, sys
sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session, BASE_URL

ALL = {"date_from": "2000-01-01", "date_to": "2099-12-31"}
OWNERS = {"FU1750": "9017532522", "JO2026": "9000000201"}  # GC0001/XX0000 deleted 2026-11-14 (user-approved cleanup)


def probe(code):
    s = login_session(code, OWNERS[code])
    ca = s.get(f"{BASE_URL}/api/simple-reports/company/concurrent-parties", params={**ALL, "site_ids": "all"}, timeout=120).json()
    rep = {p["party_id"]: p for p in ca["parties"]}
    parties = s.get(f"{BASE_URL}/api/parties", params={"page_size": 500}, timeout=60).json()
    plist = parties.get("data") or parties.get("parties") or parties
    rows = []
    for p in plist:
        led = s.get(f"{BASE_URL}/api/ledgers/{p['id']}", timeout=120)
        summ = led.json().get("summary", {}) if led.status_code == 200 else {}
        r = rep.get(p["id"], {})
        closing = summ.get("closing_balance")
        status = r.get("status", 0.0)
        rows.append({"name": p["name"], "type": p["party_type"], "status_master": p.get("status"),
                     "bill": r.get("bill_total", 0.0), "paid": r.get("pay_total", 0.0), "report_status": status,
                     "ledger_closing": closing, "ledger_http": led.status_code,
                     "match": closing is not None and round(status + closing, 0) == 0})
    return {"grand": ca["grand_total"], "rows": rows, "unknown_ids": [k for k in rep if k not in {p['id'] for p in plist}]}


if __name__ == "__main__":
    out = {c: probe(c) for c in (sys.argv[1:] or OWNERS)}
    for c, v in out.items():
        bad = [r for r in v["rows"] if not r["match"]]
        print(c, "grand", v["grand"], "parties", len(v["rows"]), "mismatch", len(bad), "unknown", v["unknown_ids"])
        for r in bad[:40]:
            print("   ", r["type"], r["status_master"], r["name"][:40], "bill", r["bill"], "paid", r["paid"], "status", r["report_status"], "ledger", r["ledger_closing"], r["ledger_http"])
    json.dump(out, open('/tmp/cs_probe.json', 'w'), indent=1)
