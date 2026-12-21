# Mobile iteration — Phase 81 delight moments (20 Dec 2026)

## Built (all presentation; no website write, no figure changed)
- `src/delight/` (new): `haptic.ts` (expo-haptics, native only: tick = light impact, cheer = success), `greeting.ts` (greetingOf / greetLine / shouldCheer / nextSeen — pure, unit-tested), `Greeting.tsx` (Home line, name = /version person, else sign-in answer), `cheerStore.ts` (AsyncStorage `delight81.cheer.<company code>` = { had, done } — no count), `Celebrate.tsx` (burst of 10 glass drops + pill, ~3 s, timer-ended; dev hook `__cheer81`), `Splash.tsx` (ring + 4 drops on the first falling frame after a ≥ 10 sag pull), `usePull.tsx` (report RefreshControl → report.again, native only), `Ripple.tsx` (file chip, busy → done without a line), `Pop.tsx` (pinnedNow after PUT /pins ok; Pop ring on the report pin button; Landing spring of the new Home bubble on next Home focus), `GlassArt.tsx` (SVG droplet + icon), `NoPins.tsx` (compact Home no-pins row), `DiyaGlow.tsx` (850 ms warm veil + diya halo, once per session token, Darshan brands only).
- Mounted: Greeting in Home; Celebrate + DiyaGlow in the tabs layout; Splash inside ElasticString (+ droplet stretch); ElasticString + pull in ReportBody; Ripple in FileButton; Pop in PinToggle; Landing + NoPins in Pinned; Empty got `art` + `kind` (checking-empty, all-reports-empty / -none); Mag `spring` for tab icons; tick() on tab + "+".
- Existing files: no line growth (compensated by joining lines).

## Measured
- Home first paint (10 cold opens, dev, app's own time = ready − API wait): before 477 ms → after 483 ms (+6; Q-1281 Must 50 / Plan 20 ✓). Shell 407 → 411.
- All Reports 4× CPU fps: light 59, dark 58 (Must 50 ✓).
- DOM number scan (`scripts/p81/scan81.mjs`): Home, Home + burst, All Reports, Checking, a report → 0 not traceable (357 numbers).
- Harness check65 6 shards: 147 / 139, 72,440 values, 0 differ, 635 / 635, 0 unreachable, writes [].
- Units 236 / 236; tsc clean; lint 2 (same).

## Evidence (reports-check/delight81/)
greet-9h / greet-22h, strip-cheer (fixture open 2), strip-burst, strip-glow, pull-*-stretch + strip-pull-home / -report, strip-pin-report / strip-pin-home, strip-file, empty-* (light + dark).

## Deferred / notes
- Pin "fly to the Home row": Home is never on screen while pinning (the pin is in a report's title bar) → pop in place + the bubble lands when Home is next in view (REQ-1283's "or" branch).
- BookFile (construction book files) has no ripple; only report files (footer + Files sheet).
- Web preview has no pull gesture / haptics; pull evidence uses the existing dev `__fluxPull` hook.
