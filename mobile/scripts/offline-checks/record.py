"""Record the preview test website's READ answers into /app/mobile/.snapshot/ (test data only; gitignored, never bundled).

usage: python3 scripts/offline-checks/record.py <step> [...]   steps: owner-core owner-checking owner-masters owner-deep
                                                                       roles wa2606 te3200 errors
Only GETs (plus POST /api/auth/login for tokens, reused from /tmp). curl only (Cloudflare refuses urllib). Every answer is
written as soon as it arrives; manifest.json is rewritten every 25 answers, so a sleeping site loses nothing recorded.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "verify"))
from harness import ask, next_page, opens  # noqa: E402

SITE = "https://construction-books-5--6d50sbnr.preview.emergentagent.com"
API = SITE + "/api/owner-app/v1"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".snapshot"))
UA = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/131 Mobile Safari/537.36 dharm-snapshot"
TOK = "/tmp/snapshot_tokens.json"
WHO = {("ST7301", "owner"): "Step1 Owner", ("ST7301", "supervisor"): "S1 Site Supervisor", ("ST7301", "checker"): "Step Checker",
       ("WA2606", "owner"): "WA2606", ("TE3200", "owner"): "TE3200"}
FORCE = os.environ.get("FORCE") == "1"
# Phase 56: with FORCE, an answer already recorded at or after SINCE (e.g. "2026-12-16T20:38") counts as fresh (a resumed run)
SINCE = os.environ.get("SINCE", "")
LANES = int(os.environ.get("LANES", "4"))
KEEP = ("etag", "content-type", "retry-after", "cache-control")


class Down(Exception):
    pass


def creds(company, role):
    text = open("/app/memory/test_credentials.md", encoding="utf-8").read().split("Preview test website", 1)[1]
    common = re.search(r"Same PIN for all: `(\d{4})`", text)
    for row in text.splitlines():
        if row.startswith("| ") and WHO[(company, role)] in row and company in row:
            cells = [c.strip().strip("`") for c in row.strip().strip("|").split("|")]
            pin = re.sub(r"\D", "", cells[3]) or (common[1] if common else "")
            return company, re.sub(r"\D", "", cells[2]), pin
    raise RuntimeError("no login row")


def token(company, role):
    toks = json.load(open(TOK)) if os.path.exists(TOK) else {}
    key = f"{company}/{role}"
    if key in toks and time.time() - toks[key]["at"] < 3000:
        return toks[key]["token"]
    code, phone, pin = creds(company, role)
    out = subprocess.run(["curl", "-s", "-m", "60", "-A", UA, "-H", "Content-Type: application/json", "-X", "POST",
                          "--data", json.dumps({"company_code": code, "phone": phone, "pin": pin}), SITE + "/api/auth/login"],
                         capture_output=True, timeout=70)
    data = json.loads(out.stdout or b"{}")
    if "token" not in data:
        raise SystemExit(f"login {key}: {data.get('detail')}")
    toks[key] = {"token": data["token"], "at": time.time()}
    json.dump(toks, open(TOK, "w"))
    os.chmod(TOK, 0o600)
    return data["token"]


def fname(path):
    enc = quote(path.lstrip("/"), safe="")
    return enc if len(enc) <= 180 else enc[:140] + "~" + hashlib.sha1(path.encode()).hexdigest()[:16]


class Rec:
    def __init__(self, company, role):
        self.company, self.role = company, role
        self.dir = f"{ROOT}/{company}/{role}"
        os.makedirs(self.dir, exist_ok=True)
        mf = f"{self.dir}/manifest.json"
        self.manifest = json.load(open(mf)) if os.path.exists(mf) else {"company": company, "role": role, "answers": {}}
        self.tok = token(company, role)
        self.n = 0
        self.fails = 0
        self.fresh = set()

    def get(self, path, force=False):
        # FORCE=1 (a new guide): every address is asked again once in this run
        old = self.manifest["answers"].get(path)
        if not force and old and (not FORCE or path in self.fresh or (SINCE and old.get("at", "") >= SINCE)):
            return self.load(path)
        self.fresh.add(path)
        out = subprocess.run(["curl", "-s", "-m", "90", "-A", UA, "-H", f"Authorization: Bearer {self.tok}", "-D", "-", API + path],
                             capture_output=True, timeout=100)
        head, _, data = out.stdout.partition(b"\r\n\r\n")
        lines = head.decode("latin-1").split("\r\n")
        try:
            status = int(lines[0].split()[1])
        except Exception:  # noqa: BLE001
            status = None
        if status in (None, 404, 502, 503) and (status is None or b"<html" in data[:200].lower() or b"page not found" in data[:300].lower()):
            self.fails += 1
            if status == 502 and self.fails < 6:
                time.sleep(15)  # a busy gateway (heavy /check): wait and ask once more
                return self.get(path, True)
            if self.fails >= 6:
                raise Down(f"site not answering at {path} (status {status})")
            return status, None
        self.fails = 0
        hdr = {k.lower(): v for k, v in (x.split(": ", 1) for x in lines[1:] if ": " in x)}
        headers = {k: v for k, v in hdr.items() if k in KEEP or k.startswith("x-")}
        try:
            body = json.loads(data or b"null")
        except Exception:  # noqa: BLE001
            body = {"_text": data[:2000].decode("utf-8", "replace")}
        rec = {"path": path, "status": status, "headers": headers, "body": body, "at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        json.dump(rec, open(f"{self.dir}/{fname(path)}.json", "w"), ensure_ascii=False)
        gv = body.get("guide_version") if isinstance(body, dict) else None
        self.manifest["answers"][path] = {"file": fname(path) + ".json", "status": status, "at": rec["at"], "guide_version": gv}
        self.n += 1
        if self.n % 25 == 0:
            self.save()
        return status, body

    def load(self, path):
        r = json.load(open(f"{self.dir}/{self.manifest['answers'][path]['file']}"))
        return r["status"], r["body"]

    def save(self):
        self.manifest["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        # Phase 73: a copy (lanes add answers while it writes) and an atomic replace (a crash never leaves half a manifest)
        snap = dict(self.manifest, answers=dict(self.manifest["answers"]))
        json.dump(snap, open(f"{self.dir}/manifest.json.tmp", "w"), ensure_ascii=False, indent=0)
        os.replace(f"{self.dir}/manifest.json.tmp", f"{self.dir}/manifest.json")

    def many(self, paths, lanes=LANES):
        out = {}
        with ThreadPoolExecutor(lanes) as ex:
            for p, r in zip(paths, ex.map(self.get, paths)):
                out[p] = r
        self.save()
        return out


def reports(cat):
    return [r for g in cat.get("groups", []) for r in g.get("reports", []) if r.get("available")]


def default_params(rec, rep):
    params = {}
    for f in rep.get("filters", []):
        if f.get("required") and f.get("list"):
            st, lst = rec.get(f"/lists/{f['list']}?search=&limit=50")
            items = (lst or {}).get("items") or [] if isinstance(lst, dict) else []
            if items:
                params[f["key"]] = items[0]["id"]
    return params


def core(rec, top=None, deep=False):
    """/version, /catalog, lists, every (top-level) report default + /check; deep: levels (3 rows, depth 3) + 5 pages."""
    rec.many(["/version", "/home", "/catalog", "/checking?limit=1", "/universal/options"])
    _, cat = rec.get("/catalog")
    reps = reports(cat or {})
    lists = sorted({f["list"] for r in reps for f in r.get("filters", []) if f.get("list")})
    rec.many([f"/lists/{x}?search=&limit=50" for x in lists])
    tops = [r for r in reps if not r.get("level_of")][: top or None]
    # 5.1.0: each report's other views (dikhao) are full report entries outside `groups`
    tops += [v for r in tops for v in (r.get("dikhao") or []) if v.get("available")]
    asks = [ask(r["id"], default_params(rec, r)) for r in tops]
    rec.many(asks)
    if top is None:
        rec.many([a.replace("/reports/", "/check/", 1) for a in asks] + ["/check"])
    if not deep:
        return
    seen = set(asks)
    frontier = [(a, 0) for a in asks]
    while frontier:
        nxt = []
        for path, depth in frontier:
            st, body = rec.get(path)
            if st != 200 or not isinstance(body, dict):
                continue
            rid = path.split("/reports/", 1)[1].split("?")[0]
            # next pages (offset / table / cursor), up to 5
            for b in body.get("blocks", []):
                pg = b.get("page") if isinstance(b, dict) else None
                if pg and pg.get("more"):
                    p, k = dict(rec_params(path)), 0
                    cur = pg
                    while cur and cur.get("more") and k < 5:
                        p.update(next_page(cur))
                        q = ask(rid, p)
                        if q in seen:
                            break
                        seen.add(q)
                        st2, b2 = rec.get(q)
                        k += 1
                        tables = [x for x in (b2 or {}).get("blocks", []) if isinstance(x, dict) and x.get("page")] if st2 == 200 else []
                        cur = next((x["page"] for x in tables if x["page"].get("table") == pg.get("table")), tables[0]["page"] if tables else None)
            if depth >= 3:
                continue
            per = {}
            for target, params, _tid, _ in opens(body):
                if target == "entry":
                    continue
                per.setdefault(target, [])
                if len(per[target]) < 3:
                    per[target].append(params)
            for target, plist in per.items():
                for params in plist:
                    q = ask(target, params)
                    if q not in seen:
                        seen.add(q)
                        nxt.append((q, depth + 1))
        rec.many([q for q, _ in nxt])
        rec.many([q.replace("/reports/", "/check/", 1) for q, _ in nxt])
        frontier = nxt


def rec_params(path):
    from urllib.parse import parse_qsl, urlsplit
    q = urlsplit(path).query
    out = {}
    for k, v in parse_qsl(q, keep_blank_values=True):
        out[k] = v
    return out


def checking(rec, entries=10):
    _, top = rec.get("/checking?limit=1")
    paths = []
    for view in ("unchecked", "flagged"):
        for page in (1, 2):
            paths.append(f"/checking?page={page}&limit=25&status={view}")
    first = rec.many(paths)
    types = set()
    for (st, b) in first.values():
        if isinstance(b, dict):
            for t in b.get("types") or b.get("counts", {}).get("types") or []:
                types.add(t.get("key") if isinstance(t, dict) else t)
    more = [f"/checking?page={pg}&limit=25&status={v}&type={quote(str(t))}" for t in sorted(x for x in types if x) for v in ("unchecked", "flagged") for pg in (1, 2)]
    rec.many(more)
    cards = []
    for st, b in list(first.values()):
        if isinstance(b, dict):
            cards += [e for e in (b.get("entries") or b.get("items") or []) if isinstance(e, dict)]
    rec.many([f"/checking/{c['module']}/{c['id']}" for c in cards[:entries]])
    rec.many([f"/checking/{c['module']}/{c['id']}/photos" for c in cards[:entries]])
    rec.many(["/reports/checking"])


def masters(rec):
    _, m = rec.get("/masters")
    defs = (m or {}).get("masters") or [] if isinstance(m, dict) else []
    rec.many([f"/masters/{d['key']}?limit=200" for d in defs] + [f"/masters/{d['key']}?limit=50" for d in defs])
    rows = []
    for d in defs:
        st, b = rec.get(f"/masters/{d['key']}?limit=200")
        for r in ((b or {}).get("rows") or [])[:2] if isinstance(b, dict) else []:
            rows.append(f"/masters/{d['key']}/{r['id']}")
            if d["key"] == "party":
                rows.append(f"/masters/party/{r['id']}/bank-accounts")
    rec.many(rows)
    _, opt = rec.get("/universal/options")
    books = []
    if isinstance(opt, dict):
        for x in opt.get("monthly", {}).get("items", []) if isinstance(opt.get("monthly"), dict) else []:
            if isinstance(x, dict) and x.get("id"):
                books += [f"/universal/books/{x['id']}", f"/universal/books/{x['id']}/outline"]
    rec.many(books[:20])


def errors(rec):
    """A few error answers for the error-state checks."""
    rec.many(["/reports/register.bills?nonsense_filter=1", "/reports/pc.group?kind=site&group=x", "/reports/no-such-report",
              "/reports/total-party-dues.party", "/check/no-such-report", "/lists/no-such-list?search=&limit=50",
              "/checking/bills/00000000-0000-4000-8000-000000000000", "/masters/no-such-master?limit=50"])


def forced(rec, owner_cat, n=3):
    mine = {r["id"] for r in reports(rec.get("/catalog")[1] or {})}
    others = [r for r in reports(owner_cat) if r["id"] not in mine and not r.get("level_of")][:n]
    rec.many([ask(r["id"], {}) for r in others])


def main():
    t0 = time.time()
    step = sys.argv[1]
    try:
        if step == "owner-core":
            core(Rec("ST7301", "owner"))
        elif step == "owner-deep":
            core(Rec("ST7301", "owner"), deep=True)
        elif step == "owner-checking":
            checking(Rec("ST7301", "owner"))
        elif step == "owner-masters":
            masters(Rec("ST7301", "owner"))
        elif step == "errors":
            errors(Rec("ST7301", "owner"))
        elif step == "roles":
            oc = Rec("ST7301", "owner").get("/catalog")[1]
            for role in ("checker", "supervisor"):
                r = Rec("ST7301", role)
                core(r)
                checking(r, entries=3)
                r.many(["/masters"])
                forced(r, oc)
                r.save()
        elif step == "wa2606":
            r = Rec("WA2606", "owner")
            core(r, top=20)
            r.many(["/checking?page=1&limit=25&status=unchecked", "/masters"])
        elif step == "te3200":
            r = Rec("TE3200", "owner")
            core(r, top=10)
            r.many(["/checking?page=1&limit=25&status=unchecked", "/masters"])
    except Down as e:
        print("DOWN:", e)
    print(step, "done in", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
