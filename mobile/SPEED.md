# SPEED.md: Phase 33 (Speed and weight)

Mode S: snapshot answers only (`.snapshot/ST7301`, guide 5.2.0). The website was never called; every measuring script
aborts any request that is not the app itself or a snapshot answer, and "escaped" was 0 in every run.

**Result: 3 fixes, each its own pocket (18, 19, 20).**
- **Look:** unchanged. 16 screens, Light and Dark, are pixel-identical before and after (0.000 %).
- **Behaviour:** unchanged (same screens, same requests).
- **Tests:** the offline suite passes 67, fails 0, with 25 live only, of 92 after every fix; the unit tests pass 90 of 90.
- **Findings at phase end:** 0 open (Q-760).

## How it is measured (test-side, nothing shipped)

| Script | What it does |
|---|---|
| `scripts/speed/measure.mjs` | Cold start, PIN → Home, Home → report (cold and warm), Bank Book, 5 s scroll, heap. `MODE=prod` (default) serves the minified web export (`npx expo export --platform web`) from localhost; `CPU=4` is the low-end profile. Median of 5 cold runs. |
| `scripts/speed/flows.mjs` | 50 open/back cycles (heap, DOM nodes, listeners), the Universal Report book maker, Bank Book paging. |
| `scripts/speed/why.mjs` | React commits, which components rendered and why (DevTools hook), long tasks, request timing. |
| `scripts/speed/network.mjs` | Double tap, leaving before the answer arrives, a gzip-compressed answer. |
| `scripts/speed/bundle-map.mjs` | Bytes per package in the release bundle (from the source map). |
| `scripts/speed/lookshots.mjs` + `lookdiff.py` | The same 16 screens from two exports, compared pixel by pixel. |
| `scripts/speed/after.sh <tag>` | Re-measure after a fix pocket. Raw lines are in `scripts/speed/runs/<tag>-*.txt` (`before`, `f1`, `f2`, `f3`). |

- **Answer wait:** the offline rig answers after 250 ms on purpose (`SNAP_DELAY_MS`, a network-like delay). The wait is
  reported in its own column, so the app's own time is the total minus the wait.
- **What the web numbers cannot show:** this is Chrome, not a phone. A real phone's cold start and memory are still to
  be measured; see "Left for a real phone" below.

## Before → after (prod web export, median of 5)

| Measure | Before, CPU 1× | After, CPU 1× | Before, CPU 4× | After, CPU 4× |
|---|---|---|---|---|
| Cold start → Darshan photo | 824 ms | **784 ms** | 1,668 ms | **1,247 ms** (−421) |
| Fonts loaded (on the splash) | 498 ms, 3,400 KB | 464 ms, **1,983 KB** | 1,276 ms | **865 ms** |
| Last PIN key → Home ready | 404 ms (268 wait) | 406 ms | 920 ms (279 wait) | 905 ms |
| Home → report, first visit | 636 ms (260 wait) | 638 ms | 892 ms | 888 ms |
| Home → report, second visit | 326 ms (260 wait) | 325 ms | 549 ms | 546 ms |
| Bank filter applied → first row | 292 ms (256 wait) | 292 ms | 430 ms | 426 ms |
| Universal book maker → page estimate | 548 ms | **69 ms** | 671 ms | **309 ms** |
| Bank Book scroll, 5 s | 60 fps, 0 slow frames | 60 fps, 0 slow frames | 60 fps, 0 slow frames | 60 fps, 0 slow frames |
| Bank Book paging, app time per 100 rows | 38–46 ms | 38–47 ms | 178–210 ms | 158–187 ms |
| JS downloaded by Home ready | 5,049,502 B | **2,776,823 B** | same | same |
| JS heap: Home / end of run | 20.9 / 25.6 MB | **15.8 / 20.5 MB** | 20.8 / 25.7 MB | **15.7 / 20.6 MB** |
| 50 open/back cycles: heap after 10 → 50 | 23.6 → 24.6 MB | 18.6 → 19.5 MB | 23.4 → 24.5 MB | 18.4 → 19.4 MB |
| 50 cycles: DOM nodes / listeners | 1,397 / 694, flat | 1,397 / 694, flat | 1,397 / 698, flat | 1,397 / 698, flat |

**Release weight** (`scripts/release_check.sh`, Android release export):

| | Before | After | Change |
|---|---|---|---|
| JS bundle | 5,600,884 B | 3,338,807 B | −2,262,077 B (−40 %) |
| JS bundle, gzip -9 | 1,005,352 B | 779,711 B | −225,641 B |
| Assets | 5,330,576 B (59 files) | 3,879,480 B (59 files) | −1,451,096 B (−27 %) |
| **Total** | **10,931,460 B** | **7,218,287 B** | **−3,713,173 B (−34 %)** |

`release_check.sh` says "Live base present, preview host absent" before and after. The only server address the app
calls in the release bundle is `https://sitepe.app`. The other https strings are library docs links in error messages
and NetInfo's check address; Phase 34 pocket 8 deals with the check address.

## Pockets

| # | Pocket | Result | Status |
|---|---|---|---|
| 1 | Baseline | Numbers above (first run 2026-12-16; repeated without other load for the "Before" columns) | done |
| 2 | Bundle analysis | `lucide-react-native` was **2,329,680 B = 41.6 %** of the bundle: the package root pulls all 2,508 icons (Metro does not tree-shake) and the app draws 74. Next largest: react-native 12.3 %, reanimated 11.7 %, expo-router 9.1 %, app code 5.4 %. Unused dependencies: none; the 3 the app never imports itself (expo-constants, expo-linking, react-native-screens) are expo-router's own needs, and expo-system-ui is needed for the app.json dark/light setting on Android. → F-33-1 | done |
| 3 | Lazy-load heavy screens | **Web:** already one chunk per screen. Home loads 8 files; the report, book, masters and story chunks load on first visit. **Phone:** expo-router imports screens synchronously; lazy routes would need app.json `asyncRoutes` (protected file) and are not offered for native release builds. No change. The web's first visit to a screen also waits React's 300 ms Suspense reveal; that is web only (no lazy routes on the phone). | done (justified) |
| 4 | Image weights | 12 Darshan WebP (848×1264), 1.80 MB together; silk 54 KB; icons are vector (lucide/SVG). `icon.png`, `adaptive-icon.png` and `splash-image.png` are build assets, not in the bundle. Any further cut on the Darshan photos is lossy, so not taken (owner decision). | done (justified) |
| 5 | Font subsetting | Latin Noto 2.50 MB → 1.05 MB (F-33-2). Devanagari unchanged: dropping its Vedic signs would save 134 KB (3 % of assets), and those signs are the one part a धर्म app may yet show. | done |
| 6 | List virtualisation | Every long list is a FlashList with `keyExtractor`; the report list and All Reports also have `getItemType`. 600 Bank Book rows loaded → 56 rows in the DOM. The photo pager (FlatList) has `getItemLayout`. Nothing measured slow. | done |
| 7 | Memo / render counts | Home idle: 0 commits once settled (5 while its data arrive). Home → report: 19 commits; the Home screen itself does not re-render. Every glass lens reads `usePathname()` and re-renders on navigation; an experiment with a fixed place saved only 9 ms at CPU 4×, so no change. | done (justified) |
| 8 | Request dedupe / abort on leave | Two taps 40 ms apart → 1 report screen, 1 request. Back before the answer → the request is aborted (`net::ERR_ABORTED`) and Home stays. Shared GETs already exist (REQ-214/215). | done |
| 9 | gzip / br | The app sets no `Accept-Encoding`, so the platform's own applies (web sent `gzip, deflate, br, zstd`). A gzip-compressed answer, served by a local https server, was drawn (71 blocks, no error line). Android's OkHttp unpacks gzip by itself (not br). | done |
| 10 | Startup deferral | The splash waits for the 8 fonts and the saved theme; that is the look's requirement, so they stay. Lighter fonts brought them in 411 ms sooner at CPU 4×. The `/alive` heartbeat first runs 60 s after Home. | done |
| 11 | Animation thread | All motion is Reanimated (UI thread); React Native's own `Animated` is not used. JS calls back only at animation ends (sheet close, story step). The elastic string calls back every frame on web only. The checking ring's 250 ms timer is a clock, not an animation. | done |
| 12 | Memory, 50 cycles | Nodes 1,397 and listeners 694 stay flat. The heap rises +0.9 MB over cycles 10–50 by shrinking steps (0.4, 0.2, 0.2, 0.1 MB per 10). Not a leak. | done |
| 13 | Large register | Bank Book S4T19358 (2,270 entries; the snapshot holds 600): first row 292 ms (256 wait); pages 100–500 at 38–47 ms of app time each (CPU 4×: 158–187 ms); 56 rows in the DOM; 60 fps | done |
| 14 | Universal book maker | Chapters 40 ms, estimate 548 ms: the first ask waited out the 500 ms debounce → F-33-3 | done |
| 15 | Release size | 10,931,460 → 7,218,287 B (above) | done |
| 16 | Low-end profile (CPU 4×) | The CPU 4× columns above | done |
| 17 | SPEED.md | This file | done |
| 18 | **F-33-1** Icons from their own files | `src/icons.ts` (new: 74 icons, each `lucide-react-native/icons/<name>`); 43 files import `@/src/icons` instead of `lucide-react-native`; `jest.config.js` maps those files to lucide's CommonJS build. JS −2,262,077 B, heap −5.1 MB, cold start −391 ms at CPU 4×. 16 screens pixel-identical. | done |
| 19 | **F-33-2** Latin fonts subset | `assets/fonts/NotoSans-{Regular,Medium,SemiBold,Bold}.ttf`, cut with `pyftsubset` to Latin (Basic, Latin-1, Ext-A/B/Additional, IPA/modifiers, combining marks), punctuation, super/subscripts, currency (₹), letterlike, number forms, arrows, maths, shapes, dingbats, ligatures. All layout features, hinting and names are kept. Before cutting, every character in the snapshot (2,134 answers) and in the app code was checked: none is dropped (the only one outside, ✓, was never in these fonts). Greek, Cyrillic and other scripts now fall back to the phone's own font. Assets −1,451,096 B. 16 screens pixel-identical, Light and Dark. | done |
| 20 | **F-33-3** First estimate at once | `app/(shell)/book/make.tsx`: the opening state is asked at once; every later change still waits 500 ms (REQ-162). Opening the maker still makes exactly 1 `/universal/estimate` request, before and after. 548 → 69 ms. | done |
| 21–23 | Fix pockets | No further fix: the remaining candidates were measured and dropped (`usePathname` lenses −9 ms; Devanagari −134 KB; Darshan re-encode is lossy) | done (justified) |
| 24 | Re-measure | The "After" columns (runs `f3-*`) | done |
| 25 | Wrap-up | Suite, unit tests, tsc and lint clean; PROGRESS.md and the commit log updated | done |

## Left for a real phone

- **Cold start** (process start → Darshan) and **memory (PSS)** on a low-end Android phone, before and after. The web
  numbers only point the direction: −2.26 MB of JS to parse and −1.45 MB of fonts to register should both show.
- **Android's own font fallback** for Greek or Cyrillic in business data. None was seen in the snapshot.
