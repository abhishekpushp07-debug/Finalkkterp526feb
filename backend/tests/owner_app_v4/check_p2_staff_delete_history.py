"""Phase 2 audit item (ST7301): deleting a never-used staff member leaves a Global History line; a staff member with a slip is still refused."""
import sys
import httpx

import probe

db = probe.db
cid = db.companies.find_one({"code": "ST7301"})["id"]
BAD = []


def ok(cond, label):
    print("PASS" if cond else "FAIL", label)
    cond or BAD.append(label)


site = db.sites.find_one({"company_id": cid, "name": "S1 Site"}, {"_id": 0, "id": 1})
body = {"name": "TEST P2 Delete History", "designation": "Helper", "salary_type": "monthly", "base_salary": 1000, "status": "active",
        "site_allocations": [{"site_id": site["id"], "allocation_pct": 100}]}
r = probe.post("ST7301", "/api/salary-v2/staff", body)
print("create", r.status_code, r.text[:120])
ok(r.status_code == 200, "TEST staff made")
sid = r.json()["staff"]["id"]
d = httpx.delete(probe.BASE + f"/api/salary-v2/staff/{sid}", headers=probe.headers("ST7301"), timeout=60)
print("delete", d.status_code, d.text[:120])
ok(d.status_code == 200, "never-used staff deleted")
line = db.audit_logs.find_one({"company_id": cid, "entity_type": "salary_staff", "entity_id": sid, "action": "delete"}, {"_id": 0})
ok(bool(line), "Global History has the delete line")
ok(bool(line) and (line.get("before_data") or {}).get("name") == body["name"], "the line keeps the name that was deleted")
used = next(x for x in db.salary_slips.find({"company_id": cid, "staff_id": {"$type": "string"}}, {"_id": 0, "staff_id": 1})
            if db.salary_staff.find_one({"company_id": cid, "id": x["staff_id"]}, {"_id": 1}))
refused = httpx.delete(probe.BASE + f"/api/salary-v2/staff/{used['staff_id']}", headers=probe.headers("ST7301"), timeout=60)
ok(refused.status_code == 409, f"staff with a slip still refused ({refused.status_code})")
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
