"""Pocket 12: every Company Insights KPI drilldown answers without an error; its first total = the KPI figure (money KPIs)."""
import sys

import probe

BAD, SEEN = [], []
for code in ("ST7301", "WA2606"):
    body = probe.get(code, "/api/simple-reports/company/detailed-analysis").json()
    kpis, period = body["kpis"], body.get("period") or {}
    for k in [k for k in kpis if k.get("drilldown_type")]:
        extra = {"party_type": k.get("drilldown_party_type"), "source_key": k.get("drilldown_source_key"), "date_from": period.get("from"), "date_to": period.get("to")}
        q = "&".join(f"{a}={b}" for a, b in {"type": k["drilldown_type"], **{a: b for a, b in extra.items() if b}}.items())
        r = probe.get(code, f"/api/simple-reports/kpi-drilldown?{q}")
        if r.status_code != 200:
            BAD.append((code, k["label"], q, r.status_code, r.text[:140]))
            continue
        totals = r.json().get("grand_totals") or []
        first = next((t for t in totals if t.get("type") == k.get("type")), None)
        SEEN.append((code, k["label"], k.get("value"), first and first.get("value")))
        same = any(round((t.get("value") or 0) * 100) == round(k["value"] * 100) for t in totals if t.get("type") == "currency") if isinstance(k.get("value"), (int, float)) else True
        if k.get("type") == "currency" and first and not same:
            BAD.append((code, k["label"], q, "kpi", k["value"], first.get("label"), first["value"]))
    print(code, "kpi drilldowns", len([k for k in kpis if k.get("drilldown_type")]))
print("BAD", len(BAD))
for b in BAD:
    print(" ", b)
sys.exit(1 if BAD else 0)
