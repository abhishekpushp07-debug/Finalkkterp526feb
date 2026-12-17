# Phase 57 — App-side pipeline for the next 30 reports (before the website lists them)

Mode L (direct GETs while the preview is awake) then S. The website is adding the 30 reports of `website-batch-30.md` to the phone catalog (guide 5.5.0). These reports already answer `GET /reports/{id}` today (REPORTS-50.md "Baad me"), but the catalog does not list them, so the app must still NOT show them (D-33) until 5.5.0 lists them. This phase gets the app ready so the day 5.5.0 lands, all 30 work at once.

## Pockets
1. Record (test-side, .snapshot/batch30/) for ST7301 Owner: `GET /reports/{id}` default answer, `/check`, 3 levels via `open`, `nextPage` ×2, for all 30; plus Checker / Supervisor forced GETs (403 lines). Party Transactions: default (expect 400 "Select a party type…") + with a party_type + with a party.
2. Block-kind inventory of the 30 answers vs the renderer: list every block type, column kind, `above`, `open`, `page`, chart, tile shape; flag anything the renderer does not know.
3–8. Renderer support for any unknown kind found (each its own pocket, guide/pipeline-documented shapes only; unknown & undocumented → existing "website par dekho" fallback + website finding).
9. Offline render of all 30 from batch30 recordings (dev-only harness route, never reachable in the app UI) — screenshot each Light; no crash, no raw JSON, no NaN/undefined.
10. Values compare (harness fmt) on the 30 recorded answers — 0 differ.
11. `either` gate real-data rehearsal: a fixture catalog entry for Party Transactions with `either: [party_type, party]` + the REAL recorded answers → gate, choose, report opens with real rows.
12. Naye group with 30 lines: layout/scroll/a11y on a fixture `naye` built from the website-batch-30 order (fixture, labelled).
13. Home/All Reports search over 105 reports (75 + 30) — fixture catalog; perf (Home open time) recorded.
14. Check everything with 105+ (fixture job sizes) — progress UI fine.
15. Files buttons for the 30 when listed (fixture `files`).
16. Harness config `verify/batch30.json` ready for the live R-1…R-10 run on 5.5.0.
17. Offline suite + unit tests green.
18. Website findings (shapes, errors) → pending.md and a short note appended to website-batch-30.md for the website agent.
19–24. Fix pockets.
25. Wrap-up: READY-30.md (what is ready, what waits for 5.5.0).

## Functional requirements
- REQ-570 [always] The system shall not show any of the 30 reports until the catalog lists them.
- REQ-571 [always] The system shall render every block kind used by the 30 reports, or show the website-fallback line for undocumented ones.
- REQ-572 [event] When the catalog lists the 30 reports, the system shall show them with no app code change.

## Quality requirements
```
Q-570  Tag: Ready30.Render
       Scale: of the 30 recorded answers, ones that render with a crash, raw JSON, NaN or undefined
       Meter: offline render harness
       Must: 0
       Plan: 0
```
