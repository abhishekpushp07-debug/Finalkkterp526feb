"""Step 20 report sweep (read-only): every report in every catalog, as the FU1750 owner.
Per report: default window 200, custom date window 200, then the same payload exported to Excel and PDF via
/api/export/report (the export path the screens use, so screen = export). Also comprehensive /export/{section}/{slug}.
Run: python3 tests/phase2/report_sweep.py"""
import json
import sys
import time

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session  # noqa: E402

CATALOGS = {
    "/api/reports": "/api/reports/catalog", "/api/detailed-reports": "/api/detailed-reports/catalog",
    "/api/expense-reports": "/api/expense-reports/catalog", "/api/inventory-reports": "/api/inventory-reports/catalog",
    "/api/simple-reports": "/api/simple-reports/catalog", "/api/site-transfer-reports": "/api/site-transfer-reports/catalog",
    "/api/roznamcha-reports": "/api/roznamcha-reports/catalog", "/api/salary-v2/ctc-reports": "/api/salary-v2/ctc-reports/catalog",
    "/api/wp-reports": "/api/wp-reports/catalog", "/api/fd-bg-reports": "/api/fd-bg-reports/catalog",
    "/api/p2-reports": "/api/p2-reports/catalog", "/api/site-transfer-kpi": "/api/site-transfer-kpi/catalog",
    "/api/other-income": "/api/other-income/reports/catalog", "/api/salary-v2/reports": "/api/salary-v2/reports/catalog",
}
WINDOW = {"period": "custom", "from_date": "2026-04-01", "to_date": "2026-11-30", "date_from": "2026-04-01", "date_to": "2026-11-30",
          "start_date": "2026-04-01", "end_date": "2026-11-30"}
NEEDS_FILTER = (400, 422)


def endpoints(node, found):
    if isinstance(node, dict):
        if isinstance(node.get("endpoint"), str):
            found.append((node.get("code") or node.get("id"), node.get("name"), node.get("api_path") or node["endpoint"]))
        for value in node.values():
            endpoints(value, found)
    elif isinstance(node, list):
        for value in node:
            endpoints(value, found)
    return found


def main():
    s = login_session("FU1750", "9017532522")
    from pymongo import MongoClient
    from dotenv import dotenv_values
    env = dotenv_values("/app/backend/.env")
    db = MongoClient(env["MONGO_URL"])[env["DB_NAME"]]
    cid = db.companies.find_one({"code": "FU1750"})["id"]
    party = db.parties.find_one({"company_id": cid}, {"_id": 0, "id": 1})["id"]
    rows = []
    for prefix, catalog in CATALOGS.items():
        cat = s.get(BASE_URL + catalog)
        if cat.status_code != 200:
            rows.append({"family": prefix, "report": "catalog", "status": cat.status_code, "ok": False})
            continue
        for code, name, ep in endpoints(cat.json(), []):
            ep = ep.replace("{party_id}", party)
            url = BASE_URL + (ep if ep.startswith("/api") else prefix + ("" if ep == "/" else ep))
            if ep == "/":
                continue
            row = {"family": prefix, "code": code, "report": name, "url": url.replace(BASE_URL, "")}
            t = time.monotonic()
            a = s.get(url)
            row["default_ms"] = int((time.monotonic() - t) * 1000)
            row["default"] = a.status_code
            b = s.get(url, params=WINDOW)
            row["window"] = b.status_code
            row["needs_filter"] = a.status_code in NEEDS_FILTER and b.status_code in NEEDS_FILTER
            if b.status_code == 200 and "json" in b.headers.get("content-type", ""):
                payload = b.json()
                for fmt in ("excel", "pdf"):
                    e = s.post(BASE_URL + "/api/export/report", json={"data": payload, "report_name": name, "format": fmt, "readable": True})
                    row[fmt] = e.status_code if e.status_code != 200 else len(e.content)
            if prefix == "/api/reports" and b.status_code == 200 and party not in ep:
                section, slug = ep.strip("/").split("/", 1)
                x = s.get(f"{BASE_URL}/api/reports/export/{section}/{slug}", params={**WINDOW, "format": "excel"})
                row["route_export"] = x.status_code
            exported = all(isinstance(row.get(f), int) and row[f] > 200 for f in ("excel", "pdf"))
            row["ok"] = row["needs_filter"] or (a.status_code == 200 and b.status_code == 200 and exported and row.get("route_export", 200) == 200)
            rows.append(row)
            print(("OK  " if row["ok"] else "BAD ") + f"{row['default']} {row['window']} x={row.get('excel')} p={row.get('pdf')} {row['default_ms']:>5}ms {row['url']}", flush=True)
    bad = [r for r in rows if not r["ok"]]
    report = {"at": time.strftime("%Y-%m-%d %H:%M"), "reports": len(rows), "ok": len(rows) - len(bad),
              "needs_filter": [r["url"] for r in rows if r.get("needs_filter")], "bad": bad,
              "slowest": sorted(({"url": r["url"], "ms": r.get("default_ms", 0)} for r in rows), key=lambda r: -r["ms"])[:15], "rows": rows}
    json.dump(report, open("/app/test_reports/phase2/step20_reports.json", "w"), indent=1)
    print(f"RESULT {report['ok']}/{report['reports']} ok · needs-filter {len(report['needs_filter'])} · bad {len(bad)}")


if __name__ == "__main__":
    main()
