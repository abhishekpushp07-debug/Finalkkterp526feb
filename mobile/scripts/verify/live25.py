"""Phase 25 pockets 22 + 23 (live, app side). Test-side only; writes blocked by core except the jobs (Check everything and
file jobs are the website's own report work, not data).
usage: python3 scripts/verify/live25.py jobs     Check everything ×3 (fresh app each run; run 1 with 10 s in the background)
       python3 scripts/verify/live25.py files    Excel + PDF on 10 reports (3 of the new 25, 2 दिखाओ views) + 1 big-file job
Results → /tmp/p25/live25-<part>.json, shots → look/p25/live/.
"""
import asyncio
import json
import os
import sys
import time

PART = sys.argv[1]
sys.argv = [sys.argv[0], "owner"]
sys.path.insert(0, os.path.dirname(__file__))
import live56 as L  # noqa: E402
from core import Session  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

L.SHOTS = os.path.join(os.path.dirname(__file__), "..", "..", "look", "p25", "live")
os.makedirs(L.SHOTS, exist_ok=True)
FILES = ["register.bills", "register.payments", "register.challans", "stock-ledger", "register.salary",
         "loan-interest", "quick.company.net-profit", "full.projects.cost-analysis",  # new 25
         "expense.by-site", "fdbg.fd-ledger"]  # दिखाओ views
if os.environ.get("FILES_LIST"):
    FILES = os.environ["FILES_LIST"].split(",")
RIDS = {"loan-interest", "quick.company.net-profit", "full.projects.cost-analysis"}


def save():
    json.dump(L.R, open(f"/tmp/p25/live25-{PART}.json", "w"), ensure_ascii=False, indent=1)
    print(f"== {PART}: {sum(r['pass'] for r in L.R)} pass, {sum(not r['pass'] for r in L.R)} fail", flush=True)


async def gated(s, rid):
    """A report that needs a filter opens on its gate: pick the first item like the owner would."""
    if not await s.vis("required-gate", 8000):
        return True
    cat = json.load(open("/tmp/verify/catalog_owner.json"))
    rep = {r["id"]: r for g in cat["groups"] for r in g["reports"]}.get(rid) or {}
    need = [f for f in rep.get("filters", []) if f.get("required")]
    await s.tap("required-gate-pick")
    await s.page.wait_for_timeout(1500)
    if need:
        await s.tap(f"filter-{need[0]['key']}")
        await s.page.wait_for_timeout(2500)
    it = s.page.locator('[data-testid^="filter-picker-item-"]:visible, [data-testid^="multi-picker-item-"]:visible').first
    await it.click(force=True, timeout=10000)
    await s.page.wait_for_timeout(800)
    if await s.vis("multi-picker-done"):
        await s.tap("multi-picker-done")
    await s.tap("filter-apply")
    await s.page.wait_for_timeout(5000)
    return not await s.vis("required-gate")


async def jobs():
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        s.allow = [r"/jobs/check"]
        for run in (1, 2, 3):
            t0 = time.time()
            if run > 1:
                await asyncio.sleep(8)
            await s.enter()
            n0 = len(L.R)
            await L.j562(s)
            for r in L.R[n0:]:
                r["jrn"] = f"run {run}"
            print(f"run {run}: {round(time.time() - t0)} s", flush=True)
            os.replace(os.path.join(L.SHOTS, "check-everything-job.png"), os.path.join(L.SHOTS, f"check-everything-run{run}.png"))
            save()
        L.note("-", "no page errors", not s.errors, s.errors[:3])
        L.note("-", "writes reaching the website: only /jobs/check", all(x[1].startswith("/jobs/") for x in s.sent if x[0] not in ("GET", "OPTIONS") and (x[0], x[1].split("?")[0]) not in s.blocked), s.blocked[:6])
        await s.sign_out()
        await s.stop()


async def files():
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        s.allow = [r"/jobs/files/[^/]+/(excel|pdf)"]
        await s.enter()
        for rid in FILES:
            await s.nav("/home", 1500)
            await s.nav(f"/report/{rid}", 6000)
            opened = await gated(s, rid)
            tag = " (new 25)" if rid in RIDS else (" (दिखाओ view)" if rid in ("expense.by-site", "fdbg.fd-ledger") else "")
            for fmt in ("excel", "pdf"):
                await s.page.wait_for_timeout(1200)
                k = len(s.got)
                has = await L.reach(s, f"report-file-{fmt}")
                name, size = await L.download(s, f"report-file-{fmt}") if has else (None, "no button")
                if not name:
                    has = await L.reach(s, f"report-file-{fmt}")
                    name, size = await L.download(s, f"report-file-{fmt}") if has else (None, "no button")
                asked = [x[:2] for x in s.got[k:] if "/files/" in x[0] or x[0].startswith("/jobs/")]
                L.note("files", f"{rid}{tag} {fmt}", opened and has and name and isinstance(size, int) and size > 500, f"{name} {size} {asked[:2]}")
            await L.shot(s, f"files-{rid}")
            save()
        # the big-file route once (direct answer 413 by fixture → POST /jobs/files → progress → file)
        import re
        rid, fmt = os.environ.get("BIG", "register.payments/pdf").split("/")
        await s.page.route(re.compile(rf".*/owner-app/v1/reports/{re.escape(rid)}/files/{fmt}.*"), lambda r: r.fulfill(status=413, headers=L.core.CORS, json={"detail": "fixture: too big for a direct file"}))
        await s.nav("/home", 1500)
        await s.nav("/report/register.payments", 6000)
        k = len(s.sent)
        has = await L.reach(s, "report-file-pdf")
        name, size = await L.download(s, "report-file-pdf", 200000)
        jl = [x for x in s.sent[k:] if x[1].startswith("/jobs/")]
        L.note("files", "big file (413) → POST /jobs/files/register.payments/pdf → progress → GET /jobs/{id}/file → shared",
               has and any(x[0] == "POST" and x[1].startswith("/jobs/files/register.payments/pdf") for x in jl) and any(x[1].endswith("/file") for x in jl) and isinstance(size, int) and size > 500, f"{name} {size} {jl[:5]}")
        await L.shot(s, "files-big-job-done")
        L.note("-", "no page errors", not s.errors, s.errors[:3])
        L.note("-", "writes reaching the website: only file jobs", all(x[1].startswith("/jobs/") for x in s.sent if x[0] not in ("GET", "OPTIONS") and (x[0], x[1].split("?")[0]) not in s.blocked), s.blocked[:6])
        await s.sign_out()
        await s.stop()


async def bigjob():
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        s.allow = [r"/jobs/files/[^/]+/(excel|pdf)"]
        await s.enter()
        import re
        rid, fmt = os.environ.get("BIG", "register.payments/pdf").split("/")
        await s.page.route(re.compile(rf".*/owner-app/v1/reports/{re.escape(rid)}/files/{fmt}.*"), lambda r: r.fulfill(status=413, headers=L.core.CORS, json={"detail": "fixture: too big for a direct file"}))
        await s.nav("/home", 1500)
        await s.nav(f"/report/{rid}", 6000)
        k = len(s.sent)
        has = await L.reach(s, f"report-file-{fmt}")
        got = []
        s.page.on("download", lambda d: got.append(d))
        await s.tap(f"report-file-{fmt}")
        for _ in range(90):  # the app: direct 413 → POST /jobs/files → polls every 3 s → GET /jobs/{id}/file → share
            await s.page.wait_for_timeout(1000)
            if got:
                break
        name, size = (got[0].suggested_filename, os.path.getsize(await got[0].path())) if got else (None, "no download")
        jl = [x for x in s.sent[k:] if x[1].startswith("/jobs/")]
        print("JOB ASKS", jl, [g[:2] for g in s.got if g[0].startswith("/jobs/")][-4:], s.errors[-4:], flush=True)
        L.note("files", f"big file (413) → POST /jobs/files/{rid}/{fmt} → progress → GET /jobs/{{id}}/file → shared",
               has and any(x[0] == "POST" and x[1].startswith(f"/jobs/files/{rid}/{fmt}") for x in jl) and any(x[1].endswith("/file") for x in jl) and isinstance(size, int) and size > 500, f"{name} {size} {len(jl)} job asks")
        await L.shot(s, "files-big-job-done")
        L.note("-", "writes reaching the website: only file jobs", all(x[1].startswith("/jobs/") for x in s.sent if x[0] not in ("GET", "OPTIONS") and (x[0], x[1].split("?")[0]) not in s.blocked), s.blocked[:6])
        await s.sign_out()
        await s.stop()


if __name__ == "__main__":
    asyncio.run(globals()[PART]())
    save()
