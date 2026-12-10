"""Client Portal re-check after the Phase 1 speed / cache changes (Preview, writes only in ST7301; nothing deleted).
Sets up (or reuses) one durable Preview test client for the billpe.com builder: 'TEST billpe Preview Client' on 'TEST P13 Photo Site',
website https://billpe.com, every client-ready report ticked. Then checks the door, the session, every report, leaks, staff doors,
role-wise reports, downloads, the owner's Run check and the guide zip. At the end the test key is revoked, so the owner makes the
billpe builder's own Preview key from Settings → Client Portal (shown once, never in chat)."""
import asyncio
import io
import os
import re
import sys
import zipfile

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import maker_peek  # noqa: E402

db = maker_peek.sync
import httpx  # noqa: E402
from auth import create_access_token  # noqa: E402
from server import app  # noqa: E402

NAME, SITE_NAME, WEB = "TEST billpe Preview Client", "TEST P13 Photo Site", "https://billpe.com"
CP = "/api/client-portal"
OUTSIDE = re.compile(r"Lock Test Site|S1 Site|TEST P14|\bOFFICE\b")
PHONE = re.compile(r"(?<!\d)[6-9]\d{9}(?!\d)")
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


def texts(node, out=None):
    out = [] if out is None else out
    if isinstance(node, str):
        out.append(node)
    elif isinstance(node, list):
        for x in node:
            texts(x, out)
    elif isinstance(node, dict):
        for v in node.values():
            texts(v, out)
    return out


def bearer(u):
    return {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": u["company_id"], "pv": u.get("pin_version", 0)})}


async def main():
    out = {}
    company = db.companies.find_one({"code": "ST7301"})["id"]
    owner = bearer(db.users.find_one({"company_id": company, "is_owner": True}))
    staff = bearer(db.users.find_one({"company_id": company, "name": "S1 Site Supervisor"}))
    site = db.sites.find_one({"company_id": company, "name": SITE_NAME})["id"]
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=180) as cl:
        async def j(r, code=200):
            r = await r
            assert r.status_code == code, (r.status_code, r.text[:300])
            return r.json()

        # setup (idempotent; a later run reuses the same client)
        rows = (await j(cl.get(f"{CP}/clients", headers=owner)))["clients"]
        found = next((c for c in rows if c["name"] == NAME), None)
        cid = found["id"] if found else (await j(cl.post(f"{CP}/clients", headers=owner, json={"name": NAME, "portal_name": "billpe Preview"})))["client"]["id"]
        holder = (db.sites.find_one({"id": site}) or {}).get("client_company_id")
        if holder != cid:
            if holder:
                await j(cl.put(f"{CP}/tag/site/{site}", headers=owner, json={"client_id": None}))
            await j(cl.put(f"{CP}/tag/site/{site}", headers=owner, json={"client_id": cid}))
        from client_portal.ready import tickable
        ticks = sorted(tickable())
        await j(cl.put(f"{CP}/admin/switch", headers=owner, json={"enabled": True}))
        await j(cl.put(f"{CP}/admin/clients/{cid}/portal", headers=owner, json={"enabled": True, "reports": ticks, "downloads": True, "website": WEB}))
        r = await cl.post(f"{CP}/admin/clients/{cid}/keys/create", headers=owner)
        key = (r if r.status_code != 409 else await cl.post(f"{CP}/admin/clients/{cid}/keys/rotate", headers=owner)).json()["key"]
        out["1 setup: client, site tag, reports ticked"] = (bool(cid), len(ticks))

        # door + session
        link = await j(cl.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": key}, json={"staff_name": "Billpe Desk", "role": "Director"}))
        code = link["url"].split("c=")[1]
        page = await cl.get(f"{CP}/app", params={"c": code})
        token = (await j(cl.post(f"{CP}/v1/session", json={"code": code})))["token"]
        s = {"Authorization": f"Bearer {token}"}
        me = await j(cl.get(f"{CP}/v1/me", headers=s))
        again = await cl.post(f"{CP}/v1/session", json={"code": code})
        wrong = await cl.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": "spk_wrong"}, json={})
        nokey = await cl.post(f"{CP}/v1/open-link", json={})
        csp = page.headers.get("content-security-policy", "")
        out["2 link 5 min once / page frame only billpe.com"] = (link.get("expires_in"), link.get("one_time"), page.status_code, "https://billpe.com" in csp and "www.billpe.com" in csp)
        out["2 session: only the tagged site, read only, staff name"] = ([x["id"] for x in me["sites"]] == [site], me["read_only"], me["staff_name"])
        out["2 code reused / wrong key / no key"] = (again.status_code, wrong.status_code, nokey.status_code)

        # every ticked report: opens, no outside site, no phone number
        bad, statuses = [], {}
        parties = (await j(cl.get(f"{CP}/v1/lists/parties", headers=s))).get("parties") or []
        for rid in ticks:
            q = {"party": parties[0]["id"]} if rid == "ledger" and parties else {}
            r = await cl.get(f"{CP}/v1/reports/{rid}", headers=s, params=q)
            statuses[rid] = r.status_code
            if r.status_code == 200:
                words = texts(r.json())
                leaks = [w for w in words if OUTSIDE.search(w)] + [w for w in words if PHONE.search(w) and not UUID.fullmatch(w)]
                if leaks:
                    bad.append((rid, leaks[:3]))
        out["3 reports open (status per report)"] = statuses
        out["3 leaks (outside site / phone)"] = bad

        # staff doors closed; the client cannot write
        closed = [(p, (await cl.get(f"/api{p}", headers=s)).status_code) for p in ("/sites", "/payments", "/dashboard/stats", "/other-income/entries", "/simple-reports/company/detailed-analysis")]
        write = (await cl.post("/api/sites", headers=s, json={"name": "x", "code": "x"})).status_code
        outside = (await cl.get(f"{CP}/v1/reports/current-status", headers=s, params={"sites": db.sites.find_one({"company_id": company, "name": "S1 Site"})["id"]})).status_code
        out["4 staff doors closed / write / outside site"] = (all(c in (401, 403) for _, c in closed), write, outside)

        # role-wise reports
        link2 = await j(cl.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": key}, json={"staff_name": "Acc", "role": "Accountant", "reports": ["current-status", "cash-day-book"]}))
        s2 = {"Authorization": "Bearer " + (await j(cl.post(f"{CP}/v1/session", json={"code": link2['url'].split('c=')[1]})))["token"]}
        me2 = await j(cl.get(f"{CP}/v1/me", headers=s2))
        hidden = (await cl.get(f"{CP}/v1/reports/site-cost", headers=s2)).status_code
        unknown = (await cl.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": key}, json={"reports": ["no-such-report"]})).status_code
        catalog = await j(cl.get(f"{CP}/v1/reports-catalog", headers={"X-SitePe-Key": key}))
        names = sorted(r["id"] for g in (me2.get("groups") or []) for r in g.get("reports") or [])
        out["5 role: own reports / other refused / unknown id / catalog"] = (names, hidden, unknown, len(catalog.get("reports") or catalog))

        # downloads
        x = await cl.get(f"{CP}/v1/reports/current-status/download/xlsx", headers=s)
        p = await cl.get(f"{CP}/v1/reports/current-status/download/pdf", headers=s)
        out["6 downloads xlsx / pdf"] = (x.status_code, x.content[:2] == b"PK", p.status_code, p.content[:4] == b"%PDF")

        # owner's Run check (numbers = website's own with the site filter, no outside site, no inside names)
        check = (await j(cl.post(f"{CP}/admin/clients/{cid}/check", headers=owner)))["check"]
        out["7 Run check"] = (check["ok"], [r.get("id") or r.get("report") for r in check["reports"] if not r["ok"]])

        # staff (not owner) refused on the admin side
        out["8 non-owner refused"] = ((await cl.get(f"{CP}/admin/overview", headers=staff)).status_code,
                                      (await cl.post(f"{CP}/admin/clients/{cid}/keys/create", headers=staff)).status_code)

        # guide zip
        g = await cl.get(f"{CP}/admin/guide.zip", headers=owner)
        files = zipfile.ZipFile(io.BytesIO(g.content)).namelist() if g.status_code == 200 else []
        out["9 guide zip"] = (g.status_code, len(files), any("REPORTS" in f for f in files))

        # the test key never stays in the history; revoke it so the owner makes the billpe builder's own key
        out["10 key not in history"] = not list(db.audit_logs.find({"record_id": cid, "new_values.key": key}).limit(1))
        await j(cl.post(f"{CP}/admin/clients/{cid}/keys/revoke", headers=owner))
        out["10 revoked: old key closed"] = (await cl.post(f"{CP}/v1/open-link", headers={"X-SitePe-Key": key}, json={})).status_code
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
