"""Pocket 8: Current Status Excel has the headline tiles (Summary sheet); the portal page makes every clickable card / row / tile keyboard-reachable.
ST7301 portal test client (a Check session only)."""
import asyncio
import io
import os
import sys

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import maker_peek  # noqa: E402

db = maker_peek.sync
from openpyxl import load_workbook  # noqa: E402
from server import app  # noqa: E402
from check_client_portal_st7301 import NAME  # noqa: E402


async def main():
    from client_portal import checker, files, views
    st = db.companies.find_one({"code": "ST7301"})["id"]
    client = db.client_companies.find_one({"company_id": st, "name": NAME}, {"_id": 0, "id": 1})
    req, user, sid = await checker.client_reader(app, st, client["id"])
    try:
        page = await views.read(req, user, "current-status", {}, count=False)
    finally:
        db.client_portal_sessions.update_one({"id": sid}, {"$set": {"status": "closed"}})
    book = load_workbook(io.BytesIO(files.xlsx(page)))
    first = book[book.sheetnames[0]]
    labels = [r[1] for r in first.iter_rows(min_row=2, values_only=True)]
    shown = [t["label"] for b in page["blocks"] if b and b.get("type") == "tiles" for t in b["items"]]
    html = open("client_portal/page.html").read()
    return {"1 first sheet / every screen tile in it": (book.sheetnames[0], labels == shown, len(labels), [x for x in labels if "Income" in x or "Sites" in x][:3]),
            "2 tables still follow": book.sheetnames[1:3],
            "3 page: clickable div gets tabindex + role + Enter/Space": all(s in html for s in ('e.tabIndex=0', 'setAttribute("role","button")', 'ev.key==="Enter"||ev.key===" "'))}


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
