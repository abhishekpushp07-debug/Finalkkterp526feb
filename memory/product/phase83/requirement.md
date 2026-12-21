# Phase 83 — Lightness: size, first open, memory (25 pockets)

Goal: "world's lightest, most efficient" — measure and shrink the app: JS bundle (≈3.4 MB release export), assets (≈4.1 MB), first open time, memory on long sessions; plus close the phase-82 gap (scroll place after PIN). Context `../overview.md`, `phase82/`. Version: phase-83. No behaviour or figure changes.

## Functional requirements
- REQ-1320 [always] The system shall write `/app/mobile/WEIGHT.md` with before/after: release JS bundle bytes, asset bytes by file, APK-relevant size estimate, cold first-paint ms, Home ready ms, JS heap after a 15-min scripted session.
- REQ-1321 [always] The system shall compress or convert images/illustrations to the smallest format that keeps quality (WebP/AVIF where supported, SVG/code where possible), keeping Darshan image quality visually equal (side-by-side check).
- REQ-1322 [always] The system shall remove unused dependencies, dead code and unused assets (proved by bundle analysis and grep), never removing Phase 63 create code (kept unreachable on purpose).
- REQ-1323 [always] The system shall lazy-load screens not needed at start (report body renderers, facts sheet, filter panel, files, Settings sub-pages) where it lowers first paint.
- REQ-1324 [always] The system shall cache the catalogue and last Home answer in memory only for the session (no new disk storage of business data). (interpreted)
- REQ-1325 [event] When the person returns after the PIN lock, the system shall restore the same scroll place as well as the same screen.
- REQ-1326 [always] The system shall keep release_check.sh passing (live sitepe.app route, no preview hostnames, no website-final file).

## Quality requirements
```
Q-1320 Tag: Size.JS
       Scale: release JS bundle bytes
       Meter: expo export (release_check)
       Must: ≤ before   Plan: −15%
Q-1321 Tag: Size.Assets
       Scale: bundled asset bytes
       Meter: export assets folder
       Must: −25%   Plan: −50%
Q-1322 Tag: Speed.FirstOpen
       Scale: ms to Darshan visible (cold, web export, 4× CPU)
       Meter: browser trace 5 runs median
       Must: ≤ before   Plan: −20%
Q-1323 Tag: Memory.Session
       Scale: JS heap after 15-min scripted session
       Meter: heap snapshot
       Must: ≤ 150 MB   Plan: ≤ 100 MB
Q-1324 Tag: Regression
       Scale: failing units / offline checks / harness differences
       Meter: full run
       Must: 0   Plan: 0
```
