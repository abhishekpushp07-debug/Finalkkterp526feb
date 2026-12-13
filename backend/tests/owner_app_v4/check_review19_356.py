"""Review 19 R-BUG-356 + 360 (ST7301, read only): the phone salary-slip detail lists each earning and deduction; a View-only person
(no Checking) opens Trip, Kiraya, Labour and Site transfer entries with their saved boxes and lines."""
import asyncio
import sys

sys.path.insert(0, "/app/backend")
import httpx  # noqa: E402

import probe  # noqa: E402
from deps import get_current_user  # noqa: E402
from server import app  # noqa: E402

db = probe.db
cid = db.companies.find_one({"code": "ST7301"})["id"]
BAD = []
WANT = {"trip_register": ("Transporter", "Total"), "kiraya_register": ("Meter chala", "Total"), "labour_register": ("Contractor", "Total"),
        "site_transfers_v2": ("Kis site se", "Kis site ko")}
KEYS = ["operations.trip_register.view", "operations.kiraya_register.view", "operations.labour_register.view", "operations.site_transfer.view"]


def ok(cond, label):
    print("PASS" if cond else "FAIL", label)
    cond or BAD.append(label)


async def main():
    owner = probe.headers("ST7301")
    slip = db.salary_slips.find_one({"company_id": cid, "checked_status": {"$in": ["unchecked", None]}, "deductions.0": {"$exists": True}},
                                    {"_id": 0, "id": 1, "earnings": 1, "deductions": 1, "gross": 1, "total_deductions": 1})
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://x", timeout=240) as c:
        if slip:
            j = (await c.get(f"/api/owner-app/v1/checking/salary_slips/{slip['id']}", headers=owner)).json()
            lines = j.get("lines") or []
            print("slip lines", lines)
            ok(len(lines) == len(slip["earnings"]) + len(slip["deductions"]) and any("(kata)" in (ln["item"] or "") for ln in lines),
               "salary slip: each earning and deduction is a line")
            ok(abs(sum(ln["amount"] or 0 for ln in lines) - (sum(e["amount"] for e in slip["earnings"]) - sum(d["amount"] for d in slip["deductions"]))) < 0.01,
               "salary slip lines add up to earnings minus deductions")
        else:
            ok(False, "a pending salary slip with deductions exists in ST7301")
        me = db.users.find_one({"company_id": cid, "is_owner": True}, {"_id": 0, "pin_hash": 0})
        person = {**me, "is_owner": False, "is_super_admin": False, "permission_keys": KEYS, "permissions": ["site_transfer_view"]}
        app.dependency_overrides[get_current_user] = lambda: person
        try:
            for module, labels in WANT.items():
                row = db[module].find_one({"company_id": cid, "checked_status": {"$ne": "rejected"}}, {"_id": 0, "id": 1}, sort=[("created_at", -1)])
                r = await c.get(f"/api/owner-app/v1/entries/{module}/{row['id']}", headers=owner)
                j = r.json()
                got = [f["label"] for f in j.get("facts") or []]
                print(module, r.status_code, got, (j.get("lines") or [])[:3])
                ok(r.status_code == 200 and j.get("read_only") and all(x in got for x in labels), f"{module}: its own boxes")
                ok(module == "site_transfers_v2" or len(j.get("lines") or []) > 0, f"{module}: its lines")
        finally:
            app.dependency_overrides.clear()
    print("BAD", len(BAD), BAD)


asyncio.run(main())
sys.exit(1 if BAD else 0)
