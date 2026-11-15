import sys, json, io
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session, BASE_URL
o = login_session("FU1750", "9017532522")
cat = o.get(f"{BASE_URL}/api/p2-reports/catalog").json()
print([(r["id"], r["name"], r["endpoint"]) for r in cat["reports"]])
for r in cat["reports"]:
    d = o.get(f"{BASE_URL}/api/p2-reports{r['endpoint']}").json()
    rows = d.get("data", [])
    keys = sorted({k for x in rows for k in x})
    print("\n==", r["id"], r["name"], len(rows), keys)
    for x in rows[:6]:
        print("  ", {k: x[k] for k in x if not k.startswith("_")})
    for fmt in ["excel", "pdf"]:
        e = o.post(f"{BASE_URL}/api/export/report", json={"report_name": r["name"], "data": d, "format": fmt, "readable": True})
        print("  export", fmt, e.status_code, e.headers.get("content-type"), len(e.content))
        if fmt == "excel" and e.status_code == 200:
            import openpyxl
            wb = openpyxl.load_workbook(io.BytesIO(e.content))
            ws = wb.active
            for row in list(ws.iter_rows(values_only=True))[:12]:
                print("     X", row)
        if fmt == "pdf" and e.status_code == 200:
            try:
                import pdfplumber
                with pdfplumber.open(io.BytesIO(e.content)) as p:
                    print("     P", (p.pages[0].extract_text() or "")[:700].replace("\n", " | "))
            except Exception as ex:
                print("     pdf parse", ex)
