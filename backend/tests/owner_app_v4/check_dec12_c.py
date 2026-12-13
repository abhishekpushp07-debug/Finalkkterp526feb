"""Plan 12 Dec C checklist (ST7301 only, TEST entries): the 6 new Creates. For each: the create-only person sees names only, Jaanch
gives the website's figures and leaves nothing behind, Save with a save key = one entry (same key again = the same entry), Unchecked,
history "App se", one photo on it. Trip's double fare needs "Save anyway"; Kiraya's meter hours come from the server.
Run from /app/backend/tests/owner_app_v4: python check_dec12_c.py [form-key ...]"""
import hashlib
import io
import sys
import uuid

from PIL import Image

import probe

db = probe.db
bad = []
D = "/api/owner-app/v1"
SIX = "2ea338ed-6ee7-4632-9119-507b97486aa9"   # TEST v42 Create Only Six (make_create_six.py)
cid = db.companies.find_one({"code": "ST7301"})["id"]
MONEY = ("rate", "available", "balance", "pending", "outstanding", "last_rate")
PHONE = "--phone" in sys.argv   # run every call through a real linked phone's session (the phone's inner save allowlist)
ONLY = [a for a in sys.argv[1:] if a != "--phone"]
link = None
if PHONE:
    sys.path.insert(0, "/app/backend/tests")
    import httpx
    from auth_session_helper import preview_pin
    link = probe.post("ST7301", "/api/owner-app-links", {"user_id": SIX}).json()
    device = httpx.post(probe.BASE + "/api/owner-app/v1/phone/link", json={"code": link["code"]}, timeout=60).json()["device_key"]
    phone_token = httpx.post(probe.BASE + "/api/owner-app/v1/phone/open", json={"device_key": device, "pin": preview_pin()}, timeout=60).json()["token"]
    website_headers = probe.headers
    probe.headers = lambda code, who=None: {"Authorization": "Bearer " + phone_token} if who == SIX else website_headers(code, who)


def expect(label, ok, *info):
    print(("PASS " if ok else "FAIL ") + label, *info)
    if not ok:
        bad.append((label, info))


def opts(key, name, query="", who=SIX):
    r = probe.get("ST7301", f"{D}/create/{key}/options/{name}{query}", who)
    rows = r.json().get("options") or [] if r.status_code == 200 else []
    expect(f"{key}/{name}: names only for the create-only person", r.status_code == 200 and not [k for o in rows for k in MONEY if o.get(k) is not None],
           r.status_code, len(rows))
    return rows


def photo(kind, entry_id):
    img = io.BytesIO()
    Image.new("RGB", (32, 24), (len(kind) * 30 % 255, 120, 200)).save(img, "PNG")
    data = img.getvalue()
    s = probe.post("ST7301", f"{D}/photos/{kind}/{entry_id}", {"file_name": f"test-dec12c-{kind}.png", "size": len(data), "content_type": "image/png",
                                                              "sha256": hashlib.sha256(data).hexdigest()}, SIX)
    if s.status_code != 200 or s.json().get("duplicate"):
        return s.status_code
    s = s.json()
    for i in range(s["total_chunks"]):
        probe.raw_put("ST7301", f"{D}/photos/uploads/{s['upload_id']}/{i}", data[i * s["chunk_size"]:(i + 1) * s["chunk_size"]], SIX)
    return probe.post("ST7301", f"{D}/photos/uploads/{s['upload_id']}/complete", None, SIX).status_code


def run(key, collection, values, kind=None, number="entry_no"):
    before = db[collection].count_documents({"company_id": cid})
    j = probe.post("ST7301", f"{D}/create/{key}/jaanch", {"values": values}, SIX).json()
    expect(f"{key}: Jaanch = the website's figures", j.get("ok") and j.get("preview") and j.get("mode") == "trial", j.get("errors"), j.get("warning"))
    expect(f"{key}: Jaanch leaves nothing behind", db[collection].count_documents({"company_id": cid}) == before)
    print("   preview", [(p["label"], p["value"]) for p in j.get("preview") or []][:8])
    save_key = "dec12c" + uuid.uuid4().hex[:16]
    one = probe.post("ST7301", f"{D}/create/{key}", {"values": values}, SIX, key=save_key).json()
    two = probe.post("ST7301", f"{D}/create/{key}", {"values": values}, SIX, key=save_key).json()
    ok = one.get("ok") and two.get("ok") and one["entry"]["id"] == two["entry"]["id"]
    expect(f"{key}: Save once; same key again = the same entry", ok and db[collection].count_documents({"company_id": cid}) == before + 1, one.get("errors"), one.get("warning"))
    if not one.get("ok"):
        return j, None
    e = db[collection].find_one({"id": one["entry"]["id"]}, {"_id": 0, "checked_status": 1, number: 1})
    hist = list(db.audit_logs.find({"company_id": cid, "record_id": one["entry"]["id"], "audit_version": 2}, {"_id": 0, "via": 1}))
    expect(f"{key}: Unchecked, history 'App se'", e["checked_status"] == "unchecked" and any(h.get("via") == "app" for h in hist), e, hist[:2])
    expect(f"{key}: photo on the new entry", photo(kind or key, one["entry"]["id"]) == 200)
    return j, one


site = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site (stock, test entries)
other = "4784f552-7518-428b-9b16-f7ef423f3cf7"  # S1 Site 230741
today = "2026-12-12"

if not ONLY or "site-transfer" in ONLY:
    stock = opts("site-transfer", "stock", f"?source_site_id={site}")
    opts("site-transfer", "destinations", f"?source_site_id={site}")
    have = db.inventory_stock.find_one({"company_id": cid, "site_id": site, "quantity": {"$gte": 1}}, {"_id": 0, "id": 1, "item_id": 1, "wp_stage_id": 1})
    sid = have.get("id") or f"{have['item_id']}:{have.get('wp_stage_id') or ''}"
    run("site-transfer", "site_transfers_v2", {"transfer_date": today, "source_site_id": site, "destination_site_id": other, "remarks": "TEST dec12c transfer",
                                               "line_items": [{"stock_id": sid, "quantity": 1, "rate": 10}]}, number="transfer_no")

if not ONLY or "labour" in ONLY:
    rated = set(db.service_rates.distinct("party_id", {"company_id": cid}))
    people = [c for c in opts("labour", "contractors") if c["id"] in rated and c["name"].startswith("TEST")]
    pick = next(((c, rows) for c in people for rows in [opts("labour", "services", f"?party_id={c['id']}")] if rows), None)
    if pick:
        c, rows = pick
        stages = opts("labour", "stages", f"?site_id={other}&party_id={c['id']}")
        parts = opts("labour", "parts", f"?site_id={other}&party_id={c['id']}")
        v = {"entry_date": today, "site_id": other, "party_id": c["id"], "attendance": [{"item_id": rows[0]["id"], "day_type": "full", "count": 2}],
             "remarks": "TEST dec12c labour", **({"stage": "outside"} if stages else {}), **({"deal_part_id": "none"} if parts and not stages else {})}
        j, _ = run("labour", "labour_register", v)
        rate = next((s["rate"] for s in probe.get("ST7301", f"{D}/create/labour/options/services?party_id={c['id']}").json()["options"] if s["id"] == rows[0]["id"]), 0)
        amount = next((p["value"] for p in j.get("preview") or [] if p["label"] == "Rakam"), None)
        expect("labour: blank rate = the rate list's (2 din × rate)", amount == round(2 * rate, 2), amount, rate)
    else:
        expect("labour: a TEST contractor with services", False)


def usage(key, collection, extra):
    parties = opts(key, "parties")
    pick = next(((p, rows) for p in parties for rows in [opts(key, "services", f"?party_id={p['id']}")] if rows), None)
    if not pick:
        expect(f"{key}: a party with rate-list services", False)
        return None, None
    p, rows = pick
    v = {"entry_date": today, "site_id": other, "party_id": p["id"], "lines": [{"item_id": rows[0]["id"], "quantity": 1}],
         "cuts": [{"label": "TEST diesel diya", "amount": 0.5}], "remarks": f"TEST dec12c {key}", **extra}
    return v, run(key, collection, v)


if not ONLY or "trip" in ONLY:
    v, _ = usage("trip", "trip_register", {"vehicle_no": "TEST DEC12C"})
    ch = db.challans.find_one({"company_id": cid, "party_type": "supplier", "transport_charge": {"$gt": 0}, "checked_status": {"$ne": "rejected"}},
                              {"_id": 0, "challan_no": 1})
    if v and ch:
        w = probe.post("ST7301", f"{D}/create/trip/jaanch", {"values": {**v, "supplier_challan_no": ch["challan_no"]}}, SIX).json()
        s = probe.post("ST7301", f"{D}/create/trip", {"values": {**v, "supplier_challan_no": ch["challan_no"]}}, SIX, key="dec12c" + uuid.uuid4().hex[:12]).json()
        expect("trip: double fare = warning on Jaanch and Save (nothing saved)", (w.get("warning") or {}).get("code") == "double_fare"
               and (s.get("warning") or {}).get("code") == "double_fare" and not s.get("ok"), w.get("warning"))
        y = probe.post("ST7301", f"{D}/create/trip/jaanch", {"values": {**v, "supplier_challan_no": ch["challan_no"], "confirm_duplicate": True}}, SIX).json()
        expect("trip: 'Save anyway' tick = Jaanch goes on", y.get("ok"), y.get("errors"))

if not ONLY or "kiraya" in ONLY:
    v, (j, _) = usage("kiraya", "kiraya_register", {"thing_no": "TEST JCB", "meter_start": 10, "meter_end": 13.5, "meter_in_line": True})
    labels = [(p["label"], p["value"]) for p in j.get("preview") or []]
    expect("kiraya: meter hours worked out by the server", ("Meter chala", "3.5") in labels and any(": 3.5 " in lab for lab, _ in labels), labels[:4])

if not ONLY or "fee" in ONLY:
    fee = opts("fee", "consultants")
    j, _ = run("fee", "bills", {"entry_date": today, "site_id": other, "party_id": fee[0]["id"], "work": "TEST dec12c visit", "amount": 1000, "gst_percent": 18,
                                "tds_percent": 10, "remarks": "TEST dec12c fee"}, number="bill_no")
    figures = {p["label"]: p["value"] for p in j.get("preview") or []}
    expect("fee: GST and TDS from the website (1000 + 18% = 1180, TDS 100)", figures.get("Kul (dena hai)") == 1180 and figures.get("TDS katega (payment par)") == 100, figures)

if not ONLY or "other-income" in ONLY:
    bank = opts("other-income", "banks")
    j, _ = run("other-income", "other_income", {"site_id": other, "income_source": "Scrap Sale", "received_from": "TEST dec12c kabadi", "income_date": today,
                                               "payment_mode": "both", "cash_amount": 100, "bank_amount": 50.5, "bank_account_id": bank[0]["id"],
                                               "remarks": "TEST dec12c income"})
    figures = {p["label"]: p["value"] for p in j.get("preview") or []}
    expect("other income: total = cash + bank from the website", figures.get("Kul income") == 150.5, figures)
    r = probe.post("ST7301", f"{D}/create/other-income/jaanch", {"values": {"site_id": other, "income_source": "GST Refund", "income_date": today,
                                                                           "payment_mode": "cash", "cash_amount": 5}}, SIX).json()
    expect("other income: a refund needs its FY", not r.get("ok") and "FY" in " ".join(r.get("errors") or []), r.get("errors"))
if PHONE:
    direct = httpx.post(probe.BASE + "/api/trip-register/entries", json={}, headers=probe.headers("ST7301", SIX), timeout=60).status_code
    expect("phone: the website's own save address straight from the phone stays closed", direct == 403, direct)
    probe.post("ST7301", f"/api/owner-app-links/{link['link_id']}/unlink")
print("BAD", len(bad), bad)
sys.exit(1 if bad else 0)
