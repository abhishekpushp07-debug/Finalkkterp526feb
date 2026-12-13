# Phase 8 — Speed, size, identity, per-page self-check, Play Store hand-over

Version: phase-8 · Product: `/app/memory/product/overview.md` · Earlier phases stay valid.

## Goal
The app is light, fast and store-ready: Home in ~1 s after the PIN, 60 fps on a cheap Android, APK < 40 MB, a dharmik icon + splash, release build pointing to Live `https://sitepe.app`, every guide page's pass / fail checklist run with screenshots, and a clean hand-over so the owner presses Publish → "Publish to Play store".

## Decisions (CTO)
- D-10 Android package name `com.dharm.darshan` (permanent once on Play Store; no company name). App name धर्म. Version 1.0.0, versionCode 1.
- D-11 Server by build type: development / Expo preview (`__DEV__` true) uses `EXPO_PUBLIC_API_BASE` (owner's preview test website); every release build (`__DEV__` false) uses the fixed Live base `https://sitepe.app/api/owner-app/v1`. No server picker, no way to change it on the phone.
- D-12 No analytics, no crash SDK, no network logging library (privacy rule); errors stay on screen only.

## Must read first
`05-APP-RULES.md` (speed, size, blur, privacy), `10-LOOK.md` §8–§9 (speed / Android range), `guide-5/GUIDE-5.0.md` (page list), every `guide-5/pages/*.md` Checklist section (Phase 0 + Phase 1 pages: 001–083 reports / books, 084–100 masters), `/app/mobile/PROGRESS.md`, `/app/memory/product/pending.md`.

## Pockets
1. Release server switch (D-11) in the one door config; unit check that a release bundle contains `https://sitepe.app` and not the preview host
2. app.json / app.config: package `com.dharm.darshan`, name धर्म, version 1.0.0 / versionCode 1, allowBackup false, portrait, no unused permissions (no camera / mic / location / contacts in this release)
3. Icon + adaptive icon + splash final (assets.md icon; background #E3F6F7), monochrome icon for Android 13 themed icons
4. Bundle diet: remove unused packages / fonts weights / icons; Hermes on; images WebP; measure APK / AAB size estimate
5. Startup: Darshan first paint < 1 s cold; fonts + first photo preloaded; nothing else at start
6. Home after PIN: skeleton immediately, catalog / version / checking / universal options in parallel, cached only in memory for the session
7. Lists: FlashList tuning (estimated sizes, recycling) for registers, Checking, masters
8. Re-render audit: memoised blocks, stable keys, no heavy work on the JS thread during swipes
9. Blur budget: real blur only Android 12+ top bar / bottom bar / sheets; tint fallback 9–11 verified in code paths
10. Reduce-motion and font-scale (1.3×) audit on all main screens
11. Accessibility labels on every tappable element (English names as shown)
12. Privacy audit: grep + runtime for PIN / code / device_key / token in logs; storage contains only device_key + theme; cache emptied on Darshan
13. Offline audit: every screen shows its line + Try again; Darshan works offline
14. Error-path audit vs `05-APP-RULES.md` table (400 / 401 / 403 / 403 Unlinked / 404 / 405 / 409 / 423 / 429 / 451 / 503 / 5xx)
15. Per-page self-check 001–083 (reports / books): run each page's Checklist on Expo web against the preview test website; screenshot per page
16. Per-page self-check 084–100 (masters): same
17. Self-check report `/app/mobile/SELF-CHECK.md`: page id, name, pass / fail per checklist line, screenshot path, notes (website-side findings link to pending.md)
18. Screenshot set for the owner: Light + Dark of Darshan, Home, a story, a report, Bill, Payment, Checking, a filter panel, a book, Masters (store-listing ready, 1080×1920 where possible)
19. Store listing text draft `/app/mobile/STORE.md` (short + full description that never names the company; privacy statement: no data stored, no tracking)
20. Release smoke: `/version` on Live answers 401 without a token (reachability only; no real company login is ever used by the agent)
21. Hand-over note for the owner: Publish → "Publish to Play store" → Generate new build; needs his Google Play developer account; first install: link via website Settings → Android app

## Functional requirements
- REQ-196 [always] The system shall use `https://sitepe.app/api/owner-app/v1` in every release build.
- REQ-197 [always] The system shall use `EXPO_PUBLIC_API_BASE` only in development builds.
- REQ-198 [always] The system shall request no Android permission beyond internet in this release.
- REQ-199 [always] The system shall show the app as "धर्म" with the diya icon and no company name.
- REQ-200 [event] When the app starts cold, the system shall paint Darshan before loading anything else.
- REQ-201 [event] When the PIN opens the app, the system shall show the Home skeleton at once and fill it as answers arrive.
- REQ-202 [always] The system shall include no analytics, crash-reporting or network-logging library.
- REQ-203 [always] The system shall give every tappable element an accessibility label.

## Quality requirements
```
Q-31  Tag: Size.APK
      Scale: MB of the release APK (universal)
      Meter: build output / bundle estimate
      Must: 40
      Plan: 30
Q-32  Tag: Speed.ColdStart
      Scale: ms from app tap to Darshan photo visible on a mid Android
      Meter: human stopwatch on device, 5 trials
      Must: 1500
      Plan: 800
Q-33  Tag: Speed.HomeAfterPin
      Scale: ms from 4th PIN digit to Home content (Wi-Fi)
      Meter: Expo web timing + device, median of 5
      Must: 2500
      Plan: 1000
Q-34  Tag: Coverage.SelfCheck
      Scale: guide pages 001–100 with every checklist line run and a screenshot
      Meter: SELF-CHECK.md
      Must: 100
      Plan: 100
Q-35  Tag: Privacy.NoLeak
      Scale: secrets / report data found in logs or storage after a full session
      Meter: privacy audit pocket 12
      Must: 0
      Plan: 0
```
