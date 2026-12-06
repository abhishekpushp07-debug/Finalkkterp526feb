"""Lean privacy audit of the two outside doors (Client Portal, CA link). Reads only, except what the doors write by design:
an Owner preview session (client side) and ONE short CA link that is switched Off at the end (CA side).
Client: every ticked report + each tap level carries no other site (name / id / entry no), no PII, no internal column; the client
token opens nothing on the website and writes nothing. CA: a one-site link shows only that site's entries, refuses other sites,
other dates and downloads (when Off); the link session opens nothing on the website; Off ends it.
usage: python3 portal_privacy.py client FU1750 | ca ST7301 | calogin WA2606"""
import json
import re
import sys
import time
from collections import Counter
from datetime import datetime
from urllib.parse import parse_qs, urlparse
from zoneinfo import ZoneInfo

import requests

sys.path.insert(0, "/app/backend/tests/tools/lean")
from perm_people import API, database, people, session  # noqa: E402

POLICIES = json.load(open("/app/backend/access_control/route_policies.json"))
OPS = {"/api/livez", "/api/readyz"}   # health checks: no data, open to all
GETS = sorted({k.split(" ", 1)[1] for k, v in POLICIES.items() if k.startswith("GET ") and v["kind"] != "public"} - OPS)
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)
PII = {"phone": re.compile(r"(?<![\w/.])(?:\+?91[\s-]?)?[6-9]\d{9}(?![\w/])"), "pan": re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"),
       "ifsc": re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b")}
HIDDEN = re.compile(r"remark|narration|created_by|entered_by|made_by|maker|updated_by|check(ed|er|ing)|verif|reject|approv|opinion|photo|attach"
                    r"|phone|mobile|^pan$|aadh|account_no|ifsc|upi", re.I)
TRANSFER = ("Site transfer", "Wallet se wallet transfer")
REFS = {"bills": "bill_no", "challans": "challan_no", "payments": "payment_no", "expenses": "expense_no", "govt_receipts": "receipt_no"}
TODAY = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()


def strings(node, path="", transfer=False):
    """(text, path, inside a transfer table) for every string in an answer."""
    if isinstance(node, dict):
        transfer = transfer or str(node.get("title") or "").startswith(TRANSFER)
        for k, v in node.items():
            yield from strings(v, f"{path}.{k}", transfer)
    elif isinstance(node, list):
        for x in node:
            yield from strings(x, path, transfer)
    elif isinstance(node, str):
        yield node, path, transfer


def canaries(db, cid, own):
    """Other sites of the company: ids, names, entry numbers."""
    other = [s for s in db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}) if s["id"] not in own]
    ids = {s["id"] for s in other}
    refs = {d[f] for coll, f in REFS.items() for d in db[coll].find({"company_id": cid, "site_id": {"$in": list(ids)}}, {"_id": 0, f: 1}) if d.get(f)}
    return ids, {" ".join(s["name"].lower().split()) for s in other if s.get("name")}, refs


def look(answer, ids, names, refs, counts, problems, where, pii=True):
    for text, path, transfer in strings(answer):
        low = " ".join(text.lower().split())
        if {m.lower() for m in UUID.findall(text)} & ids:
            problems.append(f"{where} other-site id at {path}")
        if low in names or any(len(n) >= 8 and n in low for n in names):
            (counts.__setitem__("transfer_line_site_name", counts["transfer_line_site_name"] + 1) if transfer
             else problems.append(f"{where} other-site name at {path}: {text[:40]}"))
        if text.strip() in refs:
            problems.append(f"{where} other-site entry {text.strip()} at {path}")
        for kind, rx in PII.items() if pii else ():
            if rx.search(text):
                problems.append(f"{where} {kind} at {path}")
        counts["strings"] += 1


def columns_ok(answer, problems, where):
    for node in walk(answer):
        if node.get("type") == "table":
            for c in node.get("columns") or []:
                if HIDDEN.search(str(c.get("key") or "")) or HIDDEN.search(str(c.get("label") or "")):
                    problems.append(f"{where} internal column {c.get('key')}")


def walk(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for x in node:
            yield from walk(x)


def sweep(headers, skip, counts, problems, label):
    """Every non-public website GET with an outside token: nothing may answer 2xx."""
    with requests.Session() as s:
        for path in GETS:
            if path.startswith(skip):
                continue
            r = s.get(API[:-4] + re.sub(r"\{[^}]+\}", "probe", path), headers=headers, timeout=60)
            counts[f"{label}_http_{r.status_code}"] += 1
            if r.status_code < 300:
                problems.append(f"{label} token opened {path}: HTTP {r.status_code}")


def client(code):
    db, counts, problems = database(), Counter(), []
    company, owner = people(db, [code], owners=True)[0]
    s = session(company, owner)
    for cl in db.client_companies.find({"company_id": company["id"], "deleted": {"$ne": True}, "status": "active"}, {"_id": 0, "id": 1}):
        own = {x["id"] for x in db.sites.find({"company_id": company["id"], "client_company_id": cl["id"]}, {"_id": 0, "id": 1})}
        ids, names, refs = canaries(db, company["id"], own)
        url = s.post(f"{API}/client-portal/admin/clients/{cl['id']}/preview", timeout=60).json()["url"]
        tok = requests.post(f"{API}/client-portal/v1/session", json={"code": parse_qs(urlparse(url).query)["c"][0]}, timeout=60).json()["token"]
        H = {"Authorization": f"Bearer {tok}"}
        me = requests.get(f"{API}/client-portal/v1/me", headers=H, timeout=60).json()
        if {x["id"] for x in me["sites"]} != own:
            problems.append("client me: sites differ from the client's own sites")
        opened = {r["id"]: r for g in me["groups"] for r in g["reports"]}
        todo, seen = [(rid, {}) for rid, r in opened.items() if not r.get("level_of")], set()
        while todo:
            rid, params = todo.pop(0)
            if rid in seen:
                continue
            seen.add(rid)
            spec = opened.get(rid) or {}
            for f in spec.get("filters") or []:
                if f.get("required") and f["key"] not in params and f.get("list"):
                    items = requests.get(f"{API}/client-portal/v1/lists/{f['list']}", headers=H, timeout=60).json().get("items") or []
                    if items:
                        params[f["key"]] = items[0]["id"]
            time.sleep(1.1)   # the portal's own pace: 60 opens a minute
            r = requests.get(f"{API}/client-portal/v1/reports/{rid}", params=params, headers=H, timeout=120)
            counts[f"report_http_{r.status_code}"] += 1
            if r.status_code != 200:
                if r.status_code not in (400, 404, 422):
                    problems.append(f"client {rid}: HTTP {r.status_code}")
                continue
            page = r.json()
            counts["reports"] += 1
            look(page, ids, names, refs, counts, problems, f"client {rid}")
            columns_ok(page, problems, f"client {rid}")
            for node in walk(page):
                link = node.get("_open") or node.get("open")
                if isinstance(link, dict) and link.get("report") and link["report"] not in seen:
                    todo.append((link["report"], dict(link.get("params") or {})))
        for path in ("/v1/me", "/v1/reports-catalog"):
            counts[f"no_token_{requests.get(f'{API}/client-portal{path}', timeout=30).status_code}"] += 1
        if requests.get(f"{API}/client-portal/v1/me", timeout=30).status_code != 401:
            problems.append("client /v1/me without a token is not 401")
        if requests.get(f"{API}/client-portal/v1/me", headers=s.headers, timeout=30).status_code < 300:
            problems.append("an Owner sign-in token opened the client's /v1/me")
        for method, path in (("post", "/api/bills"), ("put", "/api/parties/probe"), ("delete", "/api/bills/probe"),
                             ("post", "/api/client-portal/v1/reports/current-status"), ("post", "/api/payments")):
            st = getattr(requests, method)(API[:-4] + path, json={}, headers=H, timeout=30).status_code
            counts[f"write_http_{st}"] += 1
            if st < 300:
                problems.append(f"client token {method.upper()} {path}: HTTP {st}")
        sweep(H, "/api/client-portal/v1/", counts, problems, "client")
        counts["clients"] += 1
    return counts, problems


def ca(code):
    db, counts, problems = database(), Counter(), []
    company, owner = people(db, [code], owners=True)[0]
    s, cid = session(company, owner), company["id"]
    sites = sorted(db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}), key=lambda x: -db.payments.count_documents({"site_id": x["id"]}))
    shared, other = sites[0], sites[1]
    ids, names, refs = canaries(db, cid, {shared["id"]})
    period = {"date_from": f"{TODAY[:4] if TODAY[5:] >= '04-01' else int(TODAY[:4]) - 1}-04-01", "date_to": TODAY}
    made = s.post(f"{API}/ca-book/shares", json={"label": "Lean audit probe (auto Off)", **period, "site_ids": [shared["id"]], "download": False,
                                                  "expires_on": TODAY}, timeout=60)
    made.raise_for_status()
    link = made.json()
    share_id = link["share"]["id"]
    try:
        opened = requests.post(f"{API}/ca-portal/open", json={"token": link["token"], "code": link["code"]}, timeout=60)
        opened.raise_for_status()
        H = {"X-CA-Session": opened.json()["session"]}
        desk = requests.get(f"{API}/ca-portal/desk", headers=H, timeout=60).json()
        if [x["id"] for x in desk["sites"]] != [shared["id"]]:
            problems.append("ca desk: sites are not only the shared site")
        reads = [("overview", "/overview", {}), ("reports", "/reports", {}), ("tally", "/tally", {})]
        reads += [(f"section {k}", f"/sections/{k}", {}) for k in ("bills", "challans", "supplier", "subcontractor", "labour", "salary", "expenses",
                                                                    "loan", "bg", "p2", "other_out", "govt", "received")]
        for label, path, extra in reads:
            r = requests.get(f"{API}/ca-portal{path}", params={**period, **extra}, headers=H, timeout=180)
            counts[f"ca_read_{r.status_code}"] += 1
            if r.status_code != 200:
                problems.append(f"ca {label}: HTTP {r.status_code}")
                continue
            page = r.json()
            look(page, ids, names, refs, counts, problems, f"ca {label}", pii=False)
            for row in page.get("rows") or []:
                counts["ca_rows"] += 1
                if row.get("site") and " ".join(str(row["site"]).lower().split()) in names:
                    problems.append(f"ca {label}: row of another site")
        for label, params, want in (("other site", {**period, "site_ids": other["id"]}, 403),
                                    ("shared + other site", {**period, "site_ids": f"{shared['id']},{other['id']}"}, 403),
                                    ("before the period", {"date_from": "2025-04-01", "date_to": period["date_to"]}, 403)):
            st = requests.get(f"{API}/ca-portal/overview", params=params, headers=H, timeout=60).status_code
            counts[f"ca_refused_{st}"] += 1
            if st != want:
                problems.append(f"ca {label}: HTTP {st}, want {want}")
        if requests.get(f"{API}/ca-portal/sections/bills", params={**period, "part": "out"}, headers=H, timeout=60).status_code != 400:
            problems.append("ca: left-out part not refused")
        for path in ("/export", "/files/pdf", "/files/xlsx", "/tally/file"):
            st = requests.get(f"{API}/ca-portal{path}", params=period, headers=H, timeout=60).status_code
            counts[f"ca_download_{st}"] += 1
            if st < 300:
                problems.append(f"ca download with downloads Off: {path} HTTP {st}")
        sweep({"Authorization": f"Bearer {H['X-CA-Session']}"}, "/api/ca-portal/", counts, problems, "ca")
    finally:
        s.post(f"{API}/ca-book/shares/{share_id}/switch", json={"active": False}, timeout=60).raise_for_status()
    if requests.get(f"{API}/ca-portal/desk", headers=H, timeout=60).status_code != 403:
        problems.append("ca: link Off but its session still opens")
    counts["ca_links_made_and_off"] += 1
    return counts, problems


def calogin(code):
    """A CA's own sign-in (ca_only): the Audit (CA) book and nothing else, inside the shared period."""
    db, counts, problems = database(), Counter(), []
    for company, user in people(db, [code]):
        doc = db.users.find_one({"id": user["id"], "ca_only": True}, {"_id": 0, "ca_access": 1})
        if not doc:
            continue
        shared, s = doc.get("ca_access") or {}, session(company, user)
        H = {"Authorization": s.headers["Authorization"]}
        sweep(H, ("/api/auth/", "/api/audit-book", "/api/ca-book", "/api/access-control/me"), counts, problems, "ca_login")
        inside = {"date_from": shared["date_from"], "date_to": shared["date_to"]}
        r = requests.get(f"{API}/audit-book", params=inside, headers=H, timeout=180)
        counts[f"ca_login_inside_{r.status_code}"] += 1
        if r.status_code != 200:
            problems.append(f"ca login inside the period: HTTP {r.status_code}")
        for label, params in (("before", {"date_from": "2025-04-01", "date_to": shared["date_to"]}),
                              ("after", {"date_from": shared["date_from"], "date_to": TODAY})):
            st = requests.get(f"{API}/audit-book", params=params, headers=H, timeout=60).status_code
            counts[f"ca_login_{label}_{st}"] += 1
            if st != 403 and not (label == "after" and shared["date_to"] >= TODAY):
                problems.append(f"ca login {label} the period: HTTP {st}")
        for path in ("/api/ca-book/shares", "/api/ca-book/settings"):
            st = requests.get(API[:-4] + path, headers=H, timeout=60).status_code
            counts[f"ca_login_owner_page_{st}"] += 1
            if st < 300 and path.endswith("shares"):
                problems.append(f"ca login opened {path}")
        counts["ca_logins"] += 1
    return counts, problems


def main(argv):
    part, codes = argv[0], argv[1:]
    total, problems = Counter(), []
    for code in codes:
        c, p = {"client": client, "ca": ca, "calogin": calogin}[part](code)
        total.update(c)
        problems += p
    print(json.dumps(dict(sorted(total.items()))))
    print(f"problems {len(problems)}")
    for p in problems[:25]:
        print(" ", p[:220])
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
