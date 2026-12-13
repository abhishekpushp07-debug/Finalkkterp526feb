"""Plan 12 Dec, Phase 1 pocket B checklist (ST7301 only; nothing saved except one TEST PDF on TEST challan CH00354 and the Owner's
Jaanch switch, put back). Report check: rows read apart, next level, never empty = OK; people-register search count; payout filter by the
payslip's designation; payslip rows open; Check / Flag / Reject only where the website would take it; entries without Checking are
read-only; Checking-only photos only while checking; PDFs apart from the 10 photos; the checks-only Jaanch switch."""
import hashlib
import io

from PIL import Image

import probe

db = probe.db
bad = []
D = "/api/owner-app/v1"
cid = db.companies.find_one({"code": "ST7301"})["id"]
CO = "9ed56e3c-bd67-4e26-a74e-b29600c5c4b5"   # TEST v41 Create Only
CH = "56639853-c842-4d0a-b4e3-72786627459f"   # TEST challan CH00354 (10 photos from check_photos41)
who = {n: db.users.find_one({"company_id": cid, "name": n})["id"] for n in ("Step Checker", "S1 Site Supervisor")}


def expect(label, ok, *info):
    print(("PASS " if ok else "FAIL ") + label, *info)
    if not ok:
        bad.append((label, info))


def get(path, user=None):
    return probe.get("ST7301", D + path, user)


# ── report check ──
every = get("/check").json()
names = [c["name"] for r in every["reports"] for c in r["checks"]]
expect("Report check: every report OK", every.get("ok"), [r["report"]["id"] for r in every["reports"] if not r["ok"]][:5])
expect("no report is OK with nothing compared", not [r for r in every["reports"] if r["ok"] and not r["checks"]])
expect("rows read apart from the screen's mapping (cards + people registers)", sum("read apart" in n for n in names) >= 6, sum("read apart" in n for n in names))
expect("deeper levels checked", sum("Next level opens" in n or " → " in n for n in names) >= 5, sum("Next level opens" in n or " → " in n for n in names))

# ── people register search ──
rows = probe.get("ST7301", "/api/labour-register/entries").json()
rows = rows.get("entries") or rows.get("items") or rows if isinstance(rows, dict) else rows
word = next((r.get("party_name") for r in rows if r.get("party_name")), None) if isinstance(rows, list) else None
if word:
    rep = get(f"/reports/register.labour?q={word.split()[0]}&date_from=2024-04-01").json()
    table = next((x for x in rep["blocks"] if x.get("page")), None)
    expect("labour search: title count = rows kept", table and f"({table['page']['total']})" in table["title"], table and table["title"], table and table["page"]["total"])
    chk = get(f"/check/register.labour?q={word.split()[0]}&date_from=2024-04-01").json()
    expect("labour search: check OK", chk.get("ok"), [c for c in chk.get("checks", []) if not c["ok"]][:2])

# ── salary register ──
pay = db.salary_payments.find_one({"company_id": cid, "slip_id": {"$nin": [None, ""]}}, {"_id": 0, "slip_id": 1}, sort=[("payment_date", -1)])
slip = db.salary_slips.find_one({"id": pay["slip_id"]}, {"_id": 0, "designation": 1, "month": 1})
role = slip.get("designation")
if role:
    import httpx
    r = httpx.get(probe.BASE + "/api/detailed-reports/salary-payments", params={"designation": role, "limit": 200}, headers=probe.headers("ST7301"), timeout=120).json()
    got = {db.salary_slips.find_one({"id": c.get("slip_id")}, {"_id": 0, "designation": 1}).get("designation") for c in r.get("cards") or [] if c.get("slip_id")}
    expect("website payout list by the payslip's designation", r.get("cards") and got == {role}, role, got)
    chk = get(f"/check/register.salary?table=payouts&designation={role}&month={slip['month']}").json()
    expect("salary register payouts by designation: check OK", chk.get("ok"), [c for c in chk.get("checks", []) if not c["ok"]][:2])
rep = get("/reports/register.salary").json()
slips = next((x for x in rep["blocks"] if x.get("name") == "salary_slips" or "payslip" in (x.get("title") or "").lower()), None)
link = ((slips or {}).get("rows") or [{}])[0].get("_open") or {}
expect("payslip rows open their slip", (link.get("entry") or {}).get("module") == "salary_slips", link)

# ── Checking: decisions only where the website takes them ──
own = [c for c in get("/checking?limit=100").json()["entries"] if c["own"]]
expect("own entries: no Check / Flag / Reject on the card", own and not any(c["can_decide"] for c in own), len(own))
mine = get("/checking?limit=100", who["Step Checker"]).json()["entries"]
expect("checker: cards he may decide", mine and all(c["can_decide"] == (not c["own"]) for c in mine if c["status"] == "unchecked"), len(mine))
if own:
    d = get(f"/checking/{own[0]['module']}/{own[0]['id']}").json()
    expect("own entry detail: no decision", d.get("can_decide") is False and d.get("own") is True)

# ── entries without the Checking right: read-only ──
s1_site = db.users.find_one({"id": who["S1 Site Supervisor"]})["assigned_site_ids"][0]
own_site = db.challans.find_one({"company_id": cid, "site_id": s1_site}, {"_id": 0, "id": 1})["id"]
ch = get(f"/entries/challans/{own_site}", who["S1 Site Supervisor"])
expect("challan without Checking right: read-only own page", ch.status_code == 200 and ch.json().get("read_only") is True and ch.json().get("can_decide") is False,
       ch.status_code, ch.text[:120] if ch.status_code != 200 else "")
oi = db.other_income.find_one({"company_id": cid}, {"_id": 0, "id": 1})
if oi:
    r = get(f"/entries/other_income/{oi['id']}", who["S1 Site Supervisor"])
    expect("no own page + no Checking right = 403", r.status_code == 403, r.status_code)

# ── photos: Checking right alone = only while checking ──
waiting_bill = db.challans.find_one({"company_id": cid, "checked_status": {"$in": ["unchecked", None]}, "attachments.0": {"$exists": True}}, {"_id": 0, "id": 1})
done_bill = db.challans.find_one({"company_id": cid, "checked_status": "checked", "attachments.0": {"$exists": True}}, {"_id": 0, "id": 1})
print("photo entries", bool(waiting_bill), bool(done_bill))
sc = who["Step Checker"]
if waiting_bill:
    a = get(f"/checking/challans/{waiting_bill['id']}/photos", sc).json()
    b = get(f"/photos/challan/{waiting_bill['id']}", sc)
    b = {"all": False, "count": a.get("count")} if b.status_code == 403 else b.json()   # no Create right either: nothing at all
    expect("waiting challan through Checking: every photo", a.get("all") is True, a.get("count"))
    expect("same challan outside Checking: count + own only", b.get("all") is False and b.get("count") == a.get("count"), b.get("all"))
done = db.payments.find_one({"company_id": cid, "checked_status": "checked"}, {"_id": 0, "id": 1})
c = get(f"/checking/payments/{done['id']}/photos", sc)
expect("checked entry (no View right): not every photo", c.status_code == 403 or c.json().get("all") is False, c.status_code)

# ── PDFs apart from the 10 photos ──
pdf = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n" + hashlib.sha256(b"dec12b").hexdigest().encode()
doc = db.challans.find_one({"id": CH}, {"_id": 0, "attachments": 1})
if not any(f.get("kind") == "pdf" for f in doc.get("attachments") or []):
    s = probe.post("ST7301", f"/api/documents/entries/challans/{CH}/uploads", {"file_name": "test-dec12b.pdf", "size": len(pdf), "content_type": "application/pdf",
                                                                                "sha256": hashlib.sha256(pdf).hexdigest()}).json()
    put = probe.raw_put("ST7301", f"/api/documents/uploads/{s['upload_id']}/chunks/0", pdf)
    done = probe.post("ST7301", f"/api/documents/uploads/{s['upload_id']}/complete", None)
    print("website pdf", put.status_code, done.status_code, done.text[:100])
listing = get(f"/photos/challan/{CH}").json()
expect("listing: 10 photos, PDF counted apart", listing["count"] == 10 and listing.get("pdfs", 0) >= 1, listing["count"], listing.get("pdfs"))
img = io.BytesIO()
Image.new("RGB", (30, 30), (9, 99, 199)).save(img, "PNG")
data = img.getvalue()
before = db.uploaded_files.count_documents({"company_id": cid, "entity_id": CH})
r = probe.post("ST7301", f"{D}/photos/challan/{CH}", {"file_name": "test-dec12b-11.png", "size": len(data), "content_type": "image/png",
                                                     "sha256": hashlib.sha256(data).hexdigest()}, CO)
expect("11th photo refused, nothing stored", r.status_code == 409 and db.uploaded_files.count_documents({"company_id": cid, "entity_id": CH}) == before, r.status_code)
import sys
sys.path.insert(0, "/app/backend")
from routers.documents import room_filter  # noqa: E402
expect("one atomic test: 10 photos + PDF = full at 10", not db.challans.find_one({"id": CH, **room_filter(10, True)}, {"_id": 1}))
expect("the PDF takes no photo place (room at 11)", bool(db.challans.find_one({"id": CH, **room_filter(11, True)}, {"_id": 1})))

# ── the Owner's checks-only Jaanch switch ──
site = next(s["id"] for s in get("/lists/sites").json()["items"] if not s["inactive"])
wallet = get("/create/daily-kharch/options/wallets").json()["options"][0]["id"]
cat = get("/create/daily-kharch/options/categories").json()["options"][0]["id"]
values = {"wallet_id": wallet, "paid_to": "TEST dec12 jaanch", "site_id": site, "kharch_category_id": cat, "amount": 1, "remarks": "TEST dec12 jaanch"}
s1 = probe.post("ST7301", "/api/owner-app-links/jaanch", {"checks_only": True})
seen = probe.get("ST7301", "/api/owner-app-links").json().get("checks_only")
cmds = db.business_commands.count_documents({}) if "business_commands" in db.list_collection_names() else None
j = probe.post("ST7301", f"{D}/create/daily-kharch/jaanch", {"values": values}).json()
expect("switch on: Jaanch = form checks only, no trial save", s1.status_code == 200 and seen is True and j.get("mode") == "checks_only" and j.get("ok"), s1.status_code, j)
s2 = probe.post("ST7301", "/api/owner-app-links/jaanch", {"checks_only": False})
j2 = probe.post("ST7301", f"{D}/create/daily-kharch/jaanch", {"values": values}).json()
expect("switch off: the website's trial again", s2.status_code == 200 and j2.get("mode") == "trial" and j2.get("preview"), j2.get("mode"))
r = probe.post("ST7301", "/api/owner-app-links/jaanch", {"checks_only": True}, sc)
expect("switch: Owner only", r.status_code == 403, r.status_code)
print("BAD", len(bad), bad)
sys.exit(1 if bad else 0)
