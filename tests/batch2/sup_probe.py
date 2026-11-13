"""Batch2 Suppliers · read-only shape probe of supplier-family reports for FU1750 (GET only)."""
import json
import sys

sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import login_session, BASE_URL  # noqa: E402

EPS = {
    "Q01": "/api/simple-reports/suppliers/due-summary",
    "Q14": "/api/simple-reports/people/labour-subcontract",
    "Q03": "/api/simple-reports/suppliers/item-spend",
    "V37": "/api/reports/parties/supplier-analysis",
    "V39": "/api/reports/parties/subcontractor-analysis",
    "V40": "/api/reports/parties/labour-contractor-analysis",
    "V41": "/api/reports/parties/outstanding-summary",
    "V48": "/api/reports/parties/transaction-summary",
    "L01": "/api/reports/dues-summary",
    "L06": "/api/reports/party-outstanding",
    "F11": "/api/reports/financial/outstanding-payables",
}


def shape(o, depth=0):
    if depth > 3:
        return "…"
    if isinstance(o, dict):
        return {k: shape(v, depth + 1) for k, v in list(o.items())[:40]}
    if isinstance(o, list):
        return [f"len={len(o)}", shape(o[0], depth + 1)] if o else []
    return o


if __name__ == "__main__":
    s = login_session("FU1750", "9017532522")
    out = {}
    for rid, ep in EPS.items():
        r = s.get(f"{BASE_URL}{ep}", params={"date_from": "2026-04-01", "date_to": "2026-11-13"}, timeout=120)
        out[rid] = {"http": r.status_code, "body": shape(r.json()) if r.headers.get("content-type", "").startswith("application/json") else r.text[:300]}
    json.dump(out, open('/tmp/sup_probe.json', 'w'), indent=1, default=str)
    for rid, v in out.items():
        print(rid, v["http"], json.dumps(v["body"], default=str)[:1200])
        print()
