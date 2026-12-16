# Phase 39 — Release readiness (offline) + version rule

Master plan row 24 · Mode S. No behaviour change except pocket 1–3 (owner's original rule: stop on a guide mismatch that can break the app).

## Decisions (CTO)
- D-43 Guide version rule: same major (5.x) newer minor → keep working + info dot (D-41). **Different major** (e.g. 6.0.0) or different `pipeline` → calm full screen "Naya app chahiye" (Flux glass, website `detail` if any, a "Phir se dekho" button that re-asks /version); no reports open until it matches. Older website minor than the app's → keep working (app shows only what the website sends).
- D-44 Haptics: not added (new native package + setting); revisit after the owner's phone test.

## Pockets
1. Version compare util (major/minor/patch) + unit tests.
2. "Naya app chahiye" screen (D-43) + door wiring (checked on Home open and every /version).
3. Fixture checks: 5.3.0 ok, 5.9.0 dot, 6.0.0 stop, pipeline v2 stop, missing → ok as today.
4. app.json: version 1.0.0, versionCode 1, package com.dharm.darshan unchanged; name धर्म.
5. Adaptive icon safe-zone check (66 %); monochrome icon for Android 13.
6. Splash: no stretch, dark/light.
7. Permissions list = INTERNET only (+ any Expo default removed if unused) — document.
8. allowBackup=false, cleartext off, debuggable off in release — verify config.
9. ProGuard/R8 / Hermes on (Expo defaults) — verify.
10. release_check.sh: only https://sitepe.app; size report.
11. Store text (STORE.md) final for धर्म private build; ContractPe listing kept separate (Phase 43).
12. PHONE-TEST.md refresh (5.2/5.3 Home Naye section, Important story, दिखाओ, Check everything).
13. HANDOVER.md: how to make the APK (Emergent Publish → Play store build → APK), install, and send feedback.
14–24. Fix pockets for anything found.
25. Wrap-up.

## Functional requirements
- REQ-390 [event] When /version shows a different major guide or a different pipeline, the system shall show "Naya app chahiye" and open no report.
- REQ-391 [state] While the website guide is the same major and a newer minor, the system shall keep working with an info dot in Settings.
- REQ-392 [always] The release shall ask only for the INTERNET permission.

## Quality requirements
```
Q-390  Tag: Release.Ready
       Scale: release readiness items failing
       Meter: release_check.sh + config audit
       Must: 0
       Plan: 0
```
