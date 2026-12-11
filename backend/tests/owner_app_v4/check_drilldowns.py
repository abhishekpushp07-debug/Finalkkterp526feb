"""Pocket 12: every Current Status drilldown (Grand Total and each site, every field) answers without an error and its total = the card's figure."""
import sys

import probe

BAD = []
for code in ("ST7301", "WA2606"):
    data = probe.get(code, "/api/dashboard/company-report/current_status_v1").json()
    period = data.get("filters") or {}
    q = {k: period.get(k) for k in ("date_from", "date_to") if period.get(k)}
    rows = [(None, "Grand", data["company_totals"])] + [(s.get("site_id"), s.get("site_name"), s) for s in data.get("site_table") or []]
    asked = 0
    for site, name, card in rows:
        for field in data["drilldown_fields"]:
            if field not in card:
                continue
            r = probe.get(code, "/api/simple-reports/company/partb-drilldown?" + "&".join(f"{k}={v}" for k, v in {"field": field, **({"site_id": site} if site else {}), **q}.items()))
            asked += 1
            if r.status_code != 200:
                BAD.append((code, name, field, r.status_code, r.text[:120]))
                continue
            meta = r.json().get("meta") or {}
            total, want = meta.get("total"), card.get(field)
            if total is not None and not meta.get("info_only") and isinstance(want, (int, float)) and round(total * 100) != round(want * 100):
                BAD.append((code, name, field, "total", total, "card", want))
    print(code, "drilldowns asked", asked, "sites", len(rows) - 1)
print("BAD", len(BAD))
for b in BAD[:30]:
    print(" ", b)
sys.exit(1 if BAD else 0)
