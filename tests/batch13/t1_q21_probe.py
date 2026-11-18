"""T1 probe: Q21 detailed analysis structure + insights tie (read-only)."""
import sys, json
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session, BASE_URL

s = login_session("FU1750", "9017532522")
U = f"{BASE_URL}/api/simple-reports/company/detailed-analysis"
WINDOWS = [("2026-11-18", "2026-11-18", None), ("2026-04-01", "2026-11-18", None), ("2026-10-01", "2026-10-31", None),
           ("2026-11-01", "2026-11-18", None), ("2026-04-01", "2026-11-18", "784cea58-f95f-4a1a-9ecb-b02c01269803")]
for df, dt, site in WINDOWS:
    p = {"date_from": df, "date_to": dt, "include_office": "true", "view": "report"}
    if site:
        p["site_ids"] = site
    r = s.get(U, params=p)
    d = r.json()
    if "-v" in sys.argv and df == "2026-11-18":
        print(json.dumps(d)[:3000])
    secs = d.get("sections", {})
    summ = secs.get("summary", {})
    print(df, dt, site, r.status_code, "summary:", json.dumps(summ)[:600])
    for key, sec in secs.items():
        rows = sec.get("rows") if isinstance(sec, dict) else None
        if rows and any("Govt" in json.dumps(x) for x in rows[:40]):
            for x in rows:
                if "Govt income" in json.dumps(x):
                    print("   ", key, json.dumps(x)[:300])
    p.pop("view")
    r2 = s.get(U, params=p).json()
    print("   insights view keys:", list(r2.keys())[:15], json.dumps(r2.get("summary", r2.get("net_profit")))[:300])
