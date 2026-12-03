"""Iteration 361 · Client Portal Phase 3 on the real TEST client 'TEST CP Alpha Infra Pvt Ltd' (FU1750: Office + Site A).
Logo, Real Stock Status / Work Programme (owner app + client), site-wise Company Insights, Monthly Client Pack + mail link,
plus Phase 1/2 regression spot checks. Restores the client's ticks / pack / logo; leaves the company switch ON.
Run from /app/backend: python -m pytest tests/test_client_portal_p3_alpha_iter361.py -q -p no:xdist"""
import hashlib
import io
import os
import sys
import time
from datetime import datetime, timedelta, timezone

import pytest
import requests
from dotenv import dotenv_values
from PIL import Image
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

CP = f"{BASE_URL}/api/client-portal"
OA = f"{BASE_URL}/api/owner-app/v1"
CID = "83ad063d-f503-4e9b-b814-64fb25f80647"
OFFICE, SITE_A, SITE_B = "043c81f8-38ac-4a8a-b99a-c4312b2f4244", "784cea58-f95f-4a1a-9ecb-b02c01269803", "773bec4c-ef2f-417a-a70d-353efdfb07d7"
INSIGHTS = ["company-insights.site-suppliers", "company-insights.site-parties", "company-insights.suppliers", "company-insights.parties"]
OLD = ["current-status", "site-cost", "cash-day-book", "subcontract.report", "total-party-dues", "dues-advance-book", "ledger"]
TEST_MAIL = "delivered@resend.dev"
ENV = dotenv_values("/app/backend/.env")
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
FORM = {"Content-Type": None}
HIDDEN = {"lender", "bank", "government"}


def j(r, code=200):
    assert r.status_code == code, (r.status_code, r.text[:400])
    return r.json()


def blocks(page, kind):
    return [b for b in page.get("blocks") or [] if b and b.get("type") == kind]


def tiles(page):
    return {t["label"]: t["value"] for b in blocks(page, "tiles") for t in b["items"]}


def pic(fmt="PNG", size=(160, 50)):
    out = io.BytesIO()
    Image.new("RGB", size, (200, 40, 40)).save(out, fmt)
    return out.getvalue()


@pytest.fixture(scope="module")
def owner():
    return login_session("FU1750", "9017532522")


@pytest.fixture(scope="module")
def state(owner):
    client = next(c for c in j(owner.get(f"{CP}/admin/overview"))["clients"] if c["id"] == CID)
    portal = client["portal"]
    had_key = any(not k.get("revoked_at") for k in client.get("keys") or [])
    logo_png = owner.get(f"{CP}/admin/clients/{CID}/logo")
    j(owner.put(f"{CP}/admin/switch", json={"enabled": True}))
    r = owner.post(f"{CP}/admin/clients/{CID}/keys/create")
    key = j(r if r.status_code != 409 else owner.post(f"{CP}/admin/clients/{CID}/keys/rotate"))["key"]
    url = j(requests.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": key}, json={"staff_name": "TEST_iter361"}))["url"]
    s = requests.Session()
    s.headers["Authorization"] = "Bearer " + j(requests.post(f"{CP}/v1/session", json={"code": url.split("c=")[1]}))["token"]
    st = {"s": s, "portal": portal, "logo": logo_png.content if logo_png.status_code == 200 else None}
    yield st
    # restore
    j(owner.put(f"{CP}/admin/clients/{CID}/portal", json={"enabled": portal["enabled"], "reports": portal["reports"],
                                                           "downloads": portal["downloads"], "website": portal.get("website") or ""}))
    pk = portal["pack"]
    j(owner.put(f"{CP}/admin/clients/{CID}/pack", json={"enabled": pk["enabled"], "email": pk["email"], "sites": pk["sites"]}))
    if st["logo"] and owner.get(f"{CP}/admin/clients/{CID}/logo").status_code != 200:
        j(owner.put(f"{CP}/admin/clients/{CID}/logo", files={"file": ("logo.png", st["logo"], "image/png")}, headers=FORM))
    if not had_key:
        j(owner.post(f"{CP}/admin/clients/{CID}/keys/revoke"))
    j(owner.put(f"{CP}/admin/switch", json={"enabled": True}))


# ── Logo ──
def test_logo_rules(owner, state):
    s = state["s"]
    assert state["logo"] and state["logo"][:4] == b"\x89PNG", "Alpha should have a logo set"
    for m in ("get", "delete"):
        assert getattr(s, m)(f"{CP}/admin/clients/{CID}/logo").status_code == 403
    assert s.put(f"{CP}/admin/clients/{CID}/logo", files={"file": ("x.png", pic(), "image/png")}).status_code == 403
    me = j(s.get(f"{CP}/v1/me"))
    assert me["logo"] is True
    got = s.get(f"{CP}/v1/logo")
    assert got.headers["content-type"] == "image/png" and got.content[:4] == b"\x89PNG"
    j(owner.put(f"{CP}/admin/clients/{CID}/logo", files={"file": ("bad.png", b"hello not image", "image/png")}, headers=FORM), 400)
    big = os.urandom(3 * 1024 * 1024 + 10)
    assert owner.put(f"{CP}/admin/clients/{CID}/logo", files={"file": ("big.png", big, "image/png")}, headers=FORM).status_code in (400, 413)
    for fmt, mime in (("JPEG", "image/jpeg"), ("WEBP", "image/webp")):
        out = j(owner.put(f"{CP}/admin/clients/{CID}/logo", files={"file": (f"l.{fmt.lower()}", pic(fmt), mime)}, headers=FORM))
        assert out["logo"]["width"] == 160, out
        assert owner.get(f"{CP}/admin/clients/{CID}/logo").content[:4] == b"\x89PNG"   # stored as PNG
    j(owner.delete(f"{CP}/admin/clients/{CID}/logo"))
    assert j(s.get(f"{CP}/v1/me"))["logo"] is False and s.get(f"{CP}/v1/logo").status_code == 404
    assert owner.delete(f"{CP}/admin/clients/{CID}/logo").status_code == 404
    j(owner.put(f"{CP}/admin/clients/{CID}/logo", files={"file": ("logo.png", state["logo"], "image/png")}, headers=FORM))
    assert s.get(f"{CP}/v1/logo").content == owner.get(f"{CP}/admin/clients/{CID}/logo").content


# ── Owner Android pipeline ──
def test_owner_app_wp_group(owner):
    stock = j(owner.get(f"{OA}/reports/real-stock-status"))
    assert tiles(stock), stock.keys()
    wp = j(owner.get(f"{OA}/reports/work-programme", params={"site": SITE_A}))
    assert blocks(wp, "table")
    chk = j(owner.get(f"{OA}/check/real-stock-status", timeout=110))
    assert chk.get("ok") is True, str(chk)[:600]
    web = j(owner.get(f"{BASE_URL}/api/wp-reports/real-stock-status"))
    print("APP tiles", tiles(stock), "| WEB", str(web)[:300])


def test_owner_app_site_b_viewer():
    v = login_session("FU1750", "9017532603")
    page = j(v.get(f"{OA}/reports/real-stock-status"))
    txt = str(page)
    assert "Full175 Office" not in txt or "transfer" in txt.lower(), "viewer B saw Office stock"
    print("VIEWER-B stock tiles", tiles(page), "applied", page.get("applied"))
    assert v.get(f"{OA}/reports/real-stock-status", params={"sites": OFFICE}).status_code == 400
    assert v.get(f"{OA}/reports/work-programme", params={"site": SITE_A}).status_code == 400
    assert v.get(f"{OA}/reports/company-insights").status_code in (400, 403)   # wide rule still blocks site-limited staff


# ── Client reads ──
def test_client_stock_and_wp(state):
    s = state["s"]
    allp = j(s.get(f"{CP}/v1/reports/real-stock-status"))
    assert tiles(allp)
    one = j(s.get(f"{CP}/v1/reports/real-stock-status", params={"sites": OFFICE}))
    tr = [b for b in blocks(one, "table") if b.get("title", "").startswith("Site transfer")]
    assert tr, [b.get("title") for b in blocks(one, "table")]
    assert {r.get("site") for b in tr for r in b["rows"] if "site" in r} == {"Full175 Site B"}
    non_transfer = [b for b in blocks(one, "table") if not b.get("title", "").startswith("Site transfer")]
    assert "Full175 Site B" not in str(non_transfer) and "Full175 Site B" not in str(blocks(one, "tiles"))
    j(s.get(f"{CP}/v1/reports/real-stock-status", params={"sites": SITE_B}), 403)
    wp = j(s.get(f"{CP}/v1/reports/work-programme", params={"site": SITE_A}))
    cols = {c["key"] for c in blocks(wp, "table")[0]["columns"]}
    assert {"plan_start", "plan_end", "planned_till", "achieved_till", "gap", "status"} <= cols
    j(s.get(f"{CP}/v1/reports/work-programme", params={"site": SITE_B}), 403)
    for rid, q in (("real-stock-status", {}), ("work-programme", {"site": SITE_A})):
        for fmt, sig in (("pdf", b"%PDF-"), ("xlsx", b"PK")):
            d = s.get(f"{CP}/v1/reports/{rid}/download/{fmt}", params=q)
            assert d.status_code == 200 and d.content[:len(sig)] == sig, (rid, fmt, d.status_code)


def test_client_insights(state):
    s = state["s"]
    me = j(s.get(f"{CP}/v1/me"))
    shown = {r["id"]: r for g in me["groups"] for r in g["reports"]}
    assert all(shown[r]["level_of"] is None for r in INSIGHTS)
    for rid in INSIGHTS:
        page = j(s.get(f"{CP}/v1/reports/{rid}"))
        assert page["applied"]["period"]["from"] and page["applied"]["period"]["to"], rid
        rows = [r for b in blocks(page, "table") for r in b["rows"]]
        assert not {str(r.get("tag", "")).lower() for r in rows} & HIDDEN, rid
        assert "Full175 Site B" not in str(page) and "Unassigned" not in str(page), rid
        links = [r["_open"] for r in rows if r.get("_open")][:2]
        for link in links:
            sub = j(s.get(f"{CP}/v1/reports/{link['report']}", params=link["params"]))
            assert "Full175 Site B" not in str(sub)
        print(rid, "rows", len(rows), "links", len(links))
    for q in ({"types_out": ""}, {"types_out": "none"}):
        p = j(s.get(f"{CP}/v1/reports/company-insights.parties", params=q))
        assert not {str(r.get("tag", "")).lower() for b in blocks(p, "table") for r in b["rows"]} & HIDDEN
    j(s.get(f"{CP}/v1/reports/company-insights.suppliers", params={"sites": SITE_B}), 403)
    j(s.get(f"{CP}/v1/reports/company-insights"), 404)


def test_owner_check(owner):
    got = j(owner.post(f"{CP}/admin/clients/{CID}/check", timeout=115))
    bad = [(r["id"], r.get("error"), r.get("why")) for r in got["check"]["reports"] if not r["ok"]]
    assert not bad, bad


# ── Monthly pack ──
def test_pack_settings(owner, state):
    s = state["s"]
    j(owner.put(f"{CP}/admin/clients/{CID}/pack", json={"enabled": True, "email": "bad@", "sites": []}), 400)
    j(owner.put(f"{CP}/admin/clients/{CID}/pack", json={"enabled": True, "email": TEST_MAIL, "sites": [SITE_B]}), 400)
    assert s.put(f"{CP}/admin/clients/{CID}/pack", json={"enabled": True, "email": TEST_MAIL, "sites": []}).status_code == 403
    j(owner.put(f"{CP}/admin/clients/{CID}/pack", json={"enabled": True, "email": " Delivered@Resend.dev ", "sites": [OFFICE]}))
    c = next(c for c in j(owner.get(f"{CP}/admin/overview"))["clients"] if c["id"] == CID)
    assert c["portal"]["pack"] == {"enabled": True, "email": TEST_MAIL, "sites": [OFFICE]}
    j(owner.put(f"{CP}/admin/clients/{CID}/pack", json={"enabled": True, "email": TEST_MAIL, "sites": []}))


def _wait_new(owner, before):
    for _ in range(30):
        time.sleep(4)
        packs = j(owner.get(f"{CP}/admin/clients/{CID}/packs"))["packs"]
        new = [p for p in packs if p["id"] not in before]
        if new and new[0]["status"] != "making" and (new[0]["mail"] or new[0]["status"] == "failed"):
            return new[0], packs
    raise AssertionError("pack not ready in 120 s")


def test_pack_make_mail_download_replace(owner, state):
    s = state["s"]
    j(owner.put(f"{CP}/admin/clients/{CID}/portal", json={**{k: state["portal"][k] for k in ("enabled", "downloads")},
                                                           "website": state["portal"].get("website") or "",
                                                           "reports": sorted(set(state["portal"]["reports"]) | set(OLD))}))
    before = {p["id"] for p in j(owner.get(f"{CP}/admin/clients/{CID}/packs"))["packs"]}
    t0 = time.time()
    j(owner.post(f"{CP}/admin/clients/{CID}/packs/make"))
    p1, _ = _wait_new(owner, before)
    print("pack1", round(time.time() - t0), "s", p1["status"], p1["mail"], p1["reports"], p1["skipped"])
    assert p1["status"] == "ready" and p1["mail"]["status"] == "sent" and p1["mail"]["to"] == TEST_MAIL
    assert set(p1["sites"]) == {"Full175 Office", "Full175 Site A"}
    pdf = owner.get(f"{CP}/admin/clients/{CID}/packs/{p1['id']}/pdf")
    assert pdf.content[:5] == b"%PDF-"
    mine = j(s.get(f"{CP}/v1/packs"))["packs"]
    assert mine[0]["id"] == p1["id"] and "mail" not in mine[0] and "skipped" not in mine[0]
    assert s.get(f"{CP}/v1/packs/{p1['id']}/pdf").content == pdf.content
    # remake → older replaced
    j(owner.post(f"{CP}/admin/clients/{CID}/packs/make"))
    p2, packs = _wait_new(owner, before | {p1["id"]})
    assert p2["status"] == "ready"
    old = next(p for p in packs if p["id"] == p1["id"])
    assert old["replaced"] is True
    assert s.get(f"{CP}/v1/packs/{p1['id']}/pdf").status_code == 404
    assert p1["id"] not in {p["id"] for p in j(s.get(f"{CP}/v1/packs"))["packs"]}
    state["pack"] = p2


def test_pack_link_rules(owner, state):
    p = state["pack"]
    token = "test-iter361-" + hashlib.sha256(p["id"].encode()).hexdigest()[:32]
    DB.client_portal_packs.update_one({"id": p["id"]}, {"$set": {"link_hash": hashlib.sha256(token.encode()).hexdigest(),
                                                                "link_until": datetime.now(timezone.utc) + timedelta(days=1)}})
    r = requests.get(f"{CP}/pack/{token}")
    assert r.status_code == 200 and r.content[:5] == b"%PDF-", r.status_code
    assert requests.get(f"{CP}/pack/nope{token}").status_code == 404
    j(owner.put(f"{CP}/admin/clients/{CID}/pack", json={"enabled": False, "email": TEST_MAIL, "sites": []}))
    assert requests.get(f"{CP}/pack/{token}").status_code == 403
    assert j(state["s"].get(f"{CP}/v1/packs"))["packs"] == []
    j(owner.put(f"{CP}/admin/clients/{CID}/pack", json={"enabled": True, "email": TEST_MAIL, "sites": []}))
    j(owner.put(f"{CP}/admin/switch", json={"enabled": False}))
    try:
        assert requests.get(f"{CP}/pack/{token}").status_code == 403
    finally:
        j(owner.put(f"{CP}/admin/switch", json={"enabled": True}))
    DB.client_portal_packs.update_one({"id": p["id"]}, {"$set": {"link_until": datetime.now(timezone.utc) - timedelta(minutes=1)}})
    assert requests.get(f"{CP}/pack/{token}").status_code == 404
    log = j(owner.get(f"{CP}/admin/clients/{CID}/log"))
    rows = log.get("rows") or log.get("log") or []
    assert any(r.get("staff_name") == "Email link" for r in rows)


# ── Regression ──
def test_old_reports_still_open(state):
    s = state["s"]
    me = j(s.get(f"{CP}/v1/me"))
    shown = {r["id"] for g in me["groups"] for r in g["reports"]}
    for rid in OLD:
        if rid not in shown:
            print("not in menu", rid)
            continue
        q = {"sites": OFFICE} if rid == "cash-day-book" else {}
        r = s.get(f"{CP}/v1/reports/{rid}", params=q)
        assert r.status_code == 200, (rid, r.status_code, r.text[:200])
        print(rid, r.status_code, r.text[:120] if r.status_code != 200 else "")


def test_company_logo_unaffected(owner):
    prefix = "/api/company/logo"
    got = owner.get(f"{BASE_URL}{prefix}")
    assert got.status_code == 200, got.text[:200]
    assert owner.get(f"{BASE_URL}{prefix}/image").status_code in (200, 404)
