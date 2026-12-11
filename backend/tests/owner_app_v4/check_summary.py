"""Client Monthly Summary: the month page = the client's own Current Status for that month (tiles, every site line, total), only its sites;
the PNG opens; a bad month is refused; the owner's own Current Status gives the same line for the client's site."""
import io
import sys

import httpx
from PIL import Image

import probe

CP = "/api/client-portal"
bad = []
c = [x for x in probe.get("ST7301", f"{CP}/clients").json()["clients"] if x["name"].startswith("TEST billpe Preview")][0]
url = probe.post("ST7301", f"{CP}/admin/clients/{c['id']}/preview").json()["url"]
H = {"Authorization": "Bearer " + httpx.post(probe.BASE + f"{CP}/v1/session", json={"code": url.split("c=")[1]}).json()["token"]}


def get(path):
    return httpx.get(probe.BASE + f"{CP}/v1{path}", headers=H, timeout=200)


me = get("/me").json()
print("me.summary", me.get("summary"), "sites", [s["name"] for s in me["sites"]])
s = get("/summary?month=2026-11").json()
print(s["month_words"], s["from"], s["to"], "tiles", s["tiles"], "sites", [(r["name"], r["status_value"]) for r in s["sites"]], "total", s["total"])
cs = get("/reports/current-status?date_from=2026-11-01&date_to=2026-11-30").json()
t = next(b for b in cs["blocks"] if b and b.get("type") == "table" and b.get("title") == "All cards side by side")
want = [(r["card"], r.get("total_expense"), r.get("gross_received"), r.get("status_value")) for r in t["rows"]]
got = ([(s["total"]["name"], s["total"]["total_expense"], s["total"]["gross_received"], s["total"]["status_value"])] if s["total"] else []) + \
      [(r["name"], r["total_expense"], r["gross_received"], r["status_value"]) for r in s["sites"]]
if got != want:
    bad.append(("lines != client's Current Status", got, want))
names = {x["name"] for x in me["sites"]}
if any(r["name"] not in names for r in s["sites"]):
    bad.append(("a site that is not the client's", [r["name"] for r in s["sites"]]))
owner = probe.get("ST7301", "/api/owner-app/v1/reports/current-status?date_from=2026-11-01&date_to=2026-11-30").json()
orow = {r["card"]: r for b in owner["blocks"] if b and b.get("type") == "table" for r in b["rows"]}
for r in s["sites"]:
    o = orow.get(r["name"]) or {}
    if (o.get("total_expense"), o.get("gross_received"), o.get("status_value")) != (r["total_expense"], r["gross_received"], r["status_value"]):
        bad.append(("site line != owner's Current Status", r["name"], r, {k: o.get(k) for k in ("total_expense", "gross_received", "status_value")}))
img = get("/summary/image?month=2026-11")
print("image", img.status_code, img.headers.get("content-type"), img.headers.get("content-disposition"), Image.open(io.BytesIO(img.content)).size if img.status_code == 200 else img.text[:100])
if img.status_code != 200:
    bad.append(("image", img.status_code))
for m, code in (("2026-13", 400), ("2020-01", 400), ("2027-01", 400), ("", 200), ("2026-12", 200)):
    r = get(f"/summary?month={m}")
    if r.status_code != code:
        bad.append(("month", m, r.status_code, r.text[:100]))
print("text:\n" + s["text"][:600])
print("BAD", len(bad))
for b in bad:
    print(" ", b)
sys.exit(1 if bad else 0)
