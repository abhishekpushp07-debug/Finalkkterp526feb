import sys, io
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session, BASE_URL
import openpyxl
o = login_session("FU1750", "9017532522")
PARTY = "c983d7bf-c523-41c4-bae7-95cfb7541371"
for name, ep, params in [("P2 Receipts Register", "/receipts", {}), ("P2 Commission Cost", "/commission-cost", {}),
                         ("P2 Party Statement", "/party-statement", {"party_id": PARTY, "party_ids": PARTY})]:
    d = o.get(f"{BASE_URL}/api/p2-reports{ep}", params=params).json()
    if ep == "/party-statement":
        for x in d.get("data", []):
            print("  P05", {k: x[k] for k in x if not k.startswith("_")})
    e = o.post(f"{BASE_URL}/api/export/report", json={"report_name": name, "data": d, "format": "excel", "readable": True})
    ws = openpyxl.load_workbook(io.BytesIO(e.content)).active
    rows = list(ws.iter_rows())
    print("==", name)
    for r in rows[12:30]:
        vals = [(c.value, c.number_format) if isinstance(c.value, (int, float)) else c.value for c in r if c.value is not None]
        if vals: print("   ", vals)
    p = o.post(f"{BASE_URL}/api/export/report", json={"report_name": name, "data": d, "format": "pdf", "readable": True})
    try:
        from pypdf import PdfReader
        print("   PDF:", PdfReader(io.BytesIO(p.content)).pages[0].extract_text()[:900].replace("\n", " | "))
    except Exception as ex:
        print("   pdf", ex)
