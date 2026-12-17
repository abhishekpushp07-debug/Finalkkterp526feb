# READY-30: the next 30 reports (guide 5.5.0), Phase 57, 17 Dec 2026

## In one line
The website's **5.5.0 was already live on the preview** when this phase started: its catalog lists all 30 reports and their 8 दिखाओ roop. The app shows them now, with no change needed to show them (REQ-572). Every one of the 38 was then checked **live** with R-1…R-10 and showed **0 differences** in 216,143 values. App fixes made along the way: D-57a, D-57b, D-57c and F-57-1 … F-57-4.

## What is ready (proven)

| Item | How proven | Result |
|---|---|---|
| Recordings | `scripts/verify/batch30.py` → `.snapshot/batch30/` (outside git) | Owner 154, Checker 39, Supervisor 39 answers; catalog 5.5.0; guide 5.5.0 zip |
| Block kinds | `scripts/verify/inventory30.py` against `src/report/types.ts` + every key today's 75 already use | 202 blocks: table 100, note 62, tiles 40. **No new block kind**, no new column kind, tone, tile or page key. One undocumented open (path-only `_open`, W-44) |
| Live R-1…R-10 (38) | harness (app) + `live_record.py` (API) + `rights_api.py` (roles), table in REPORTS-CHECK.md "Phase 57" | 38 / 38, **0 FAIL** on every line, 216,143 values, 0 differ |
| Offline render (38) | harness on the recordings (`VERIFY_SNAPSHOT=1`) + Q-570 scan | **38 / 38 clean** (no crash, raw JSON, NaN, undefined, null). 188,079 values, 0 differ; Light shot each in `reports-check/<id>.png` |
| `either` (Party Transactions) | live from the Quick story and the Naye line; offline `p57 either` (Light / Dark) | Panel first, nothing asked. Supplier chosen → `party_types=supplier` 200 → the real rows (6,819 values equal) |
| Home Naye 30 lines | `p57 naye30` (Light / Dark) | One "Aur kaam ki reports" heading, 6 groups, 30 lines in the website's order. Each line ≥ 44 px and a labelled button; the last line opens |
| Search 75 + 30 | `p57 search` | All 30 found by name in All Reports; Home redraw 190 ms |
| Check everything | live 3 runs; offline fixture | 147 / 147 each run (43–50 s); fixture progress "111 / 143" fine |
| Files | live app 8 files; API 76; offline 409 | App 8 / 8 made and shared; API 74 / 76, Audit Trail 409 by design (line shown, no job) |
| Roles | `rights_api.py` + `rights_app.py` live | Checker 4 in catalog (200), 34 × 403; Supervisor empty, 38 × 403; Home / All Reports / Masters / plus inside catalog for all 3 |
| Hidden until listed (REQ-570) | `p57 hidden` on a fixture catalog without the 30 | None on Home, none in search; a direct address says "Yeh report abhi aapki list me nahi hai" and asks nothing |
| Harness config | `scripts/verify/batch30.json` | ids, roop, either pick, files, nothing-to-compare, roles, run lines |

## App changes (each its own pocket)
- **D-57a:** Home Naye draws the website's `box` heading ("Aur kaam ki reports"). Without `box` it draws as before.
- **D-57b:** a direct file `409` ("10,000 se zyada entries…") shows the line; only 413 / 504 / too slow go the background route.
- **D-57c:** All Reports also lists the `naye` groups after home + more, so search finds the 30. Today's lines are unchanged.
- **F-57-1:** a report address the catalog does not list draws "Yeh report abhi aapki list me nahi hai" and asks nothing (D-33).
- **F-57-2:** while the catalog is on its way (a cold start on a report address), the report waits instead of asking bare.
- **F-57-3:** a row `_open` with only a website page path (Category Kharch) stays a plain row instead of opening a 404.
- **F-57-4:** the `either` panel opens on a real tap too (before, a tap from Home / a story closed it at once).
- `GUIDE` = 5.5.0 (5.6.0 is now the "newer minor" in the tests).

## What waits for the website
- **W-44:** Category Kharch rows: a proper `entry` open, or none.
- **W-47:** distinct names for 4 roop that share their report's name (two equal chips).
- **W-45:** info only. The order differs from website-batch-30.md; the app follows the website.
- **Phone:** look at Home's long Naye section and the two-chip roop on a real phone (PHONE-TEST.md).

## Run line
tsc 0 · unit 129 / 129 (14 suites) · p57 26 / 26 · d43 17 / 17 · offline suite 70 pass / 0 fail (42 live-only) · p57 26/26 · TSC clean · 129 unit tests · phones: no link made this phase; live re-read pending (website asleep since 19:58 UTC)
