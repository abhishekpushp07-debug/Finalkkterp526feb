"""Phase 61b (test-side, read-only, LIVE preview): the website's Site-box correction.

Uses one quick-PIN sign-in as the ST7301 Owner, then runs these checks:
  - Every Full Report in the phone catalog: the filter panel's rows = the catalog's shown filters, and no chip shows a
    key the catalog lacks.
  - D-31 between Site Performance (4 boxes) and its roop Project Overview (Site only): Site carries, From/To are dropped
    (and back again).
  - The Settings guide line, reported as seen.
Writes /tmp/p61/live61b.json and saves shots to reports-check/p61b-*.png.
"""
import asyncio
import json
import os
import sys
from urllib.parse import quote, parse_qs, urlsplit

sys.path.insert(0, os.path.dirname(__file__))
from core import Session  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

OUT = {}
SHOTS = os.path.join(os.path.dirname(__file__), "..", "..", "reports-check")
SEVEN = {"full.operations.approval-workflow", "full.operations.document-aging", "full.projects.overview",
         "full.projects.material-consumption-vs-budget", "full.parties.credit-analysis", "full.projects.progress-tracking",
         "full.projects.daily-progress"}
FOUR = ["date_from", "date_to", "period", "site"]


def say(k, ok, note=""):
    OUT[k] = {"ok": bool(ok), "note": str(note)[:500]}
    print(("PASS " if ok else "FAIL ") + k + (" — " + str(note)[:220] if note else ""), flush=True)
    json.dump(OUT, open("/tmp/p61/live61b.json", "w"), indent=1)


async def ids(s, prefix):
    return await s.page.evaluate("(p) => [...document.querySelectorAll('[data-testid]')].filter(e => e.checkVisibility()).map(e => e.dataset.testid).filter(t => t.startsWith(p))", prefix)


def q(path):
    return {k: v[0] for k, v in parse_qs(urlsplit(path).query).items()}


async def panel(s):
    rows = []
    if await s.vis("report-filters", 30000):
        await s.tap("report-filters")
        await s.vis("filter-panel", 8000)
        rows = sorted(t.replace("filter-row-", "") for t in await ids(s, "filter-row-"))
        await s.tap("filter-cancel")
        await s.page.wait_for_timeout(600)
    return rows


async def main():
    os.makedirs("/tmp/p61", exist_ok=True)
    async with async_playwright() as pw:
        s = Session("owner")
        await s.start(pw)
        await s.enter()
        cat = s.api("/catalog")[1]
        say("catalog-guide", True, cat.get("guide_version"))
        full = {}
        for g in cat["groups"]:
            for r in g["reports"]:
                for v in [r] + (r.get("dikhao") or []):
                    if v["id"].startswith("full.") and v.get("available", True):
                        full[v["id"]] = sorted(f["key"] for f in v.get("filters") or [] if not f.get("hidden"))
        say("catalog-shape", all(("site" in k) for k in full.values())
            and {i for i, k in full.items() if not set(FOUR) <= set(k)} == SEVEN
            and full.get("full.projects.overview") == ["site"]
            and all(full[i] == ["date_to", "site"] for i in SEVEN - {"full.projects.overview"}),
            f"{len(full)} Full Reports; without all 4 boxes: {sorted(i for i, k in full.items() if not set(FOUR) <= set(k))}")
        for rid, want in sorted(full.items()):
            await s.nav(f"/report/{rid}", 2500)
            await s.page.wait_for_timeout(2000)
            rows = await panel(s)
            chips = sorted(c.replace("report-filter-", "") for c in await ids(s, "report-filter-"))
            stale = [c for c in chips if c not in want]
            say(f"panel-{rid}", rows == want and not stale, f"panel {rows} catalog {want} chips {chips}")
            await s.tap("back-button")
            await s.page.wait_for_timeout(500)
        # D-31: 4-box base → its Site-only roop, and back
        site = s.api("/lists/sites?limit=50")[1]
        sid = next((x["id"] for x in site.get("items") or [] if x["name"] == "S1 Site"), (site.get("items") or [{}])[0].get("id"))
        p = {"site": [sid], "date_from": "2026-04-01", "date_to": "2026-12-18"}
        await s.nav("/report/full.projects.site-performance?p=" + quote(json.dumps(p)), 2500)
        await s.vis("dikhao", 30000)
        await s.page.wait_for_timeout(2500)
        base = [x for _, x in s.sent if x.startswith("/reports/full.projects.site-performance")][-1:]
        n0 = len(s.sent)
        await s.tap("dikhao-chip-full.projects.overview")
        await s.page.wait_for_timeout(3500)
        asked = [x for _, x in s.sent[n0:] if x.startswith("/reports/full.projects.overview")]
        a = q(asked[0]) if asked else {}
        chips = sorted(c.replace("report-filter-", "") for c in await ids(s, "report-filter-"))
        await s.page.screenshot(path=f"{SHOTS}/p61b-carry-overview.png")
        say("carry-4box→overview", asked and a.get("site") == sid and not any(k in a for k in ("date_from", "date_to", "period"))
            and set(chips) <= {"site"}, f"base asked {base} → overview asked {asked[:1]}; chips {chips}")
        n0 = len(s.sent)
        await s.tap("dikhao-chip-full.projects.site-performance")
        await s.page.wait_for_timeout(3500)
        back = [x for _, x in s.sent[n0:] if x.startswith("/reports/full.projects.site-performance")]
        b = q(back[0]) if back else {}
        say("carry-overview→4box", back and b.get("site") == sid and "date_from" not in b, f"asked {back[:1]}")
        # D-31 4-box → 4-box carries everything (a 4-box report with a 4-box roop, if any)
        pairs = [(r["id"], v["id"]) for g in cat["groups"] for r in g["reports"] for v in r.get("dikhao") or []
                 if r["id"].startswith("full.") and full.get(r["id"]) == FOUR and full.get(v["id"]) == FOUR]
        if pairs:
            bid, vid = pairs[0]
            await s.nav(f"/report/{bid}?p=" + quote(json.dumps(p)), 2500)
            await s.vis("dikhao", 30000)
            await s.page.wait_for_timeout(2000)
            n0 = len(s.sent)
            await s.tap(f"dikhao-chip-{vid}")
            await s.page.wait_for_timeout(3500)
            got = [x for _, x in s.sent[n0:] if x.startswith(f"/reports/{vid}")]
            g2 = q(got[0]) if got else {}
            say(f"carry-{bid}→{vid}", got and g2.get("site") == sid and g2.get("date_from") == "2026-04-01", f"asked {got[:1]}")
        # Settings guide line, as seen (the constant stays 5.5.1 by request)
        await s.nav("/profile", 2000)
        g = (await s.page.locator('[data-testid="settings-guide"]:visible').first.inner_text()).strip()
        newer = await s.vis("settings-guide-newer", 1500)
        say("settings-guide", g.startswith(f"Guide {cat.get('guide_version')} ") and newer, f"{g!r}; newer-guide dot shown: {newer}")
        await s.page.screenshot(path=f"{SHOTS}/p61b-settings.png")
        await s.stop()
    print(sum(v["ok"] for v in OUT.values()), "pass /", len(OUT))


asyncio.run(main())
