"""Iter 414 spot check (read-only, public URL): challan photos owner 200 / site-limited person 403 outside sites;
salary payment photo wall on public URL: owner 200, limited person 403 for hidden payments + exact error text."""
import sys
sys.path.insert(0, "/app/backend/tests/tools/lean")
sys.path.insert(0, "/app/backend/tests")
from perm_people import database, people  # noqa: E402
from auth_session_helper import BASE_URL, login_session  # noqa: E402

API = f"{BASE_URL}/api"
db = database()
problems = []

# Challans ST7301
co = db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1, "code": 1})
ch = db.challans.find_one({"company_id": co["id"], "is_deleted": {"$ne": True}, "attachments.0": {"$exists": True}},
                          {"_id": 0, "id": 1, "site_id": 1})
owner = people(db, ["ST7301"], owners=True)[0][1]
s = login_session("ST7301", owner["phone"])
r = s.get(f"{API}/documents/entries/challans/{ch['id']}", timeout=60)
print("owner challan with attachments:", r.status_code, "files", len(r.json().get("files", r.json().get("documents", []))) if r.ok else r.text[:120])
if r.status_code != 200:
    problems.append("owner challan not 200")
r = s.get(f"{API}/documents/entries/challans/{ch['id']}")
limited = people(db, ["ST7301"], limited_only=True)
done = False
for _, u in limited:
    sites = u.get("assigned_site_ids") or []
    out = db.challans.find_one({"company_id": co["id"], "is_deleted": {"$ne": True}, "site_id": {"$nin": sites, "$ne": None}},
                               {"_id": 0, "id": 1})
    inside = db.challans.find_one({"company_id": co["id"], "is_deleted": {"$ne": True}, "site_id": {"$in": sites}}, {"_id": 0, "id": 1})
    ls = login_session("ST7301", u["phone"])
    ro = ls.get(f"{API}/documents/entries/challans/{out['id']}", timeout=60)
    print("limited person challan OUTSIDE sites:", ro.status_code, ro.text[:100])
    if ro.status_code != 403:
        problems.append("limited outside challan not 403")
    if inside:
        ri = ls.get(f"{API}/documents/entries/challans/{inside['id']}", timeout=60)
        print("limited person challan INSIDE sites:", ri.status_code)
    rn = ls.get(f"{API}/documents/entries/challans/does-not-exist", timeout=60)
    print("limited person unknown challan:", rn.status_code)
    rb = ls.get(f"{API}/documents/entries/not_a_module/x", timeout=60)
    print("limited person bad module:", rb.status_code)
    done = True
    break
if not done:
    print("no signable site-limited ST7301 person")

# Salary payments FU1750 on public URL
co = db.companies.find_one({"code": "FU1750"}, {"_id": 0, "id": 1})
pays = [p["id"] for p in db.salary_payments.find({"company_id": co["id"]}, {"_id": 0, "id": 1}).limit(50)]
ow = people(db, ["FU1750"], owners=True)[0][1]
s = login_session("FU1750", ow["phone"])
codes = [s.get(f"{API}/documents/entries/salary_payments/{p}", timeout=60).status_code for p in pays]
print("owner salary photos:", {c: codes.count(c) for c in set(codes)})
if set(codes) != {200}:
    problems.append("owner salary not all 200")
for _, u in people(db, ["FU1750"], limited_only=True)[:1]:
    ls = login_session("FU1750", u["phone"])
    listed = {p["id"] for p in ls.get(f"{API}/salary-v2/payments", params={"limit": 200}, timeout=60).json().get("payments", [])} \
        if ls.get(f"{API}/salary-v2/payments", params={"limit": 1}).ok else None
    for p in pays:
        r = ls.get(f"{API}/documents/entries/salary_payments/{p}", timeout=60)
        if listed is not None and (r.status_code == 200) != (p in listed):
            problems.append(f"mismatch {r.status_code} listed={p in listed}")
        if r.status_code == 403 and "outside your access" in r.text:
            msg = r.json().get("detail")
    print("limited salary list size:", None if listed is None else len(listed), "sample 403 detail:", locals().get("msg"))
    # file route for a hidden payment that has a file
    hidden_with_file = db.salary_payments.find_one({"company_id": co["id"], "id": {"$nin": list(listed or [])},
                                                    "attachments.0": {"$exists": True}}, {"_id": 0, "id": 1, "attachments": 1})
    if hidden_with_file:
        f = hidden_with_file["attachments"][0]
        fid = f.get("id") or f.get("file_id")
        rf = ls.get(f"{API}/documents/files/{fid}/original", timeout=60)
        print("limited hidden salary file route:", rf.status_code)
        if rf.status_code == 200:
            problems.append("hidden salary file opened")
    else:
        print("no hidden salary payment with attachments")
print("problems", len(problems), problems)
