"""Phase 38 R-1 for the 6 दिखाओ views: reached the way the app offers them, through their report's chooser (live).
usage: python3 scripts/verify/views_r1.py   → updates R-1 in /tmp/verify/res/<view>.json, then the harness rows
"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from core import SNAP, Session  # noqa: E402
from live37 import chips, last_ask  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

RES = "/tmp/verify/res"


async def main():
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        await s.enter()
        _, cat, _ = s.api("/catalog")
        bases = {v["id"]: r for g in cat["groups"] for r in g["reports"] for v in (r.get("dikhao") or [])}
        ids = open(os.environ.get("IDS_FILE", "/tmp/verify/p38ids.txt")).read().split()
        for vid in [i for i in ids if i in bases]:
            base = bases[vid]
            await s.nav("/all-reports", 400)
            await s.nav(f"/report/{base['id']}", 3500)
            chip = s.page.locator(f'[data-testid="dikhao-chip-{vid}"]').first
            ok, note = False, ""
            try:
                await chip.wait_for(timeout=20000)
                mark = len(s.got)
                await chip.click(force=True)
                a = await last_ask(s, vid, mark)
                c = await chips(s)
                ok = bool(a and a[1] == 200 and any(x[0] == vid and x[1] == "true" for x in c))
                if not a and await s.vis("required-gate", 8000):  # a view that needs a filter (subcontract.cards: site) opens on its gate
                    ok = any(x[0] == vid and x[1] == "true" for x in c)
                    a = ("gate (pick a value first)", "gate")
                note = f"reached through {base['id']}'s दिखाओ chip ({'snapshot' if SNAP else 'live'}): asked {a[0] if a else None} → {a[1] if a else None}"
            except Exception as e:  # noqa: BLE001
                note = f"chip not reached on {base['id']}: {str(e)[:80]}"
            p = f"{RES}/{vid}.json"
            res = json.load(open(p))
            res["R"]["R-1"] = ("S" if SNAP else "PASS") if ok else "FAIL"
            res["notes"]["R-1"] = note + " (a view is not offered by Home / stories / All Reports on its own)"
            json.dump(res, open(p, "w"), indent=1, default=str)
            print(vid, res["R"]["R-1"], note, flush=True)
        await s.sign_out()
        await s.stop()


asyncio.run(main())
