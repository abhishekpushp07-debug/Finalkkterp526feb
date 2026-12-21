# धर्म — Weight (Phase 83, 21 Dec 2026)

How measured: **JS / assets** = `scripts/release_check.sh` (`expo export --platform android --no-bytecode`, the release
bundle as text; Hermes bytecode in the real APK is smaller still). **First open / Home ready** = `scripts/speed/measure.mjs`
on the web export (`/tmp/dharm-web`, minified), Chrome **4× CPU**, 5 cold runs, median, snapshot answers.
**Heap** = `scripts/p83/heap83.mjs`, prod web export, after a forced GC — the 15-min session **shortened to a
representative 5-min loop** (29 rounds of Home → report + scroll → back → All Reports scroll → Checking → Home).

| Measure | Before | After | Change | Target |
|---|---|---|---|---|
| Release JS bundle (android) | 3,491,517 B | 3,331,749 B | **−4.6 %** | Must ≤ before ✓ · Plan −15 % ✗ |
| Bundled assets (android) | 4,069,413 B (75 files) | 2,015,986 B (72 files) | **−50.5 %** | Must −25 % ✓ · Plan −50 % ✓ |
| Cold → Darshan visible (web export, 4× CPU) | 1,222 ms | 1,208 ms | −1 % | Must ≤ before ✓ · Plan −20 % ✗ |
| PIN → Home ready (same) | 1,298 ms (answer wait 275) | 1,314 ms (answer wait 282) | app's own time 1,023 → 1,032 ms (noise) | — |
| Fonts the web loads | 1,983 KB | 1,008 KB | −49 % | — |
| JS loaded at Home (web) | 2,908,173 B | 2,725,650 B | −6 % | — |
| JS heap, 5-min loop | — | 19.1 → 25.5 MB peak (flat from minute 3) | | Must ≤ 150 ✓ · Plan ≤ 100 ✓ |
| Heap after the measure flow | 25.8 MB | 25.5 MB | | |
| Scroll fps (measure flow) | 56 | 53 | within run noise (Phase 80/81: 56–59) | ≥ 50 ✓ |
| APK-relevant estimate | ≈ 7.6 MB JS + assets | ≈ 5.3 MB | −2.2 MB | icons / splash are resized into mipmaps by prebuild (sources not shipped as-is) |

## Assets by group (android export)

| Group | Before | After | Change |
|---|---|---|---|
| Fonts | 8 files, 2,030,388 B | 5 files, 530,272 B | −74 % |
| Darshan photos | 20 files, 1,792,000 B | 20 files, 1,370,002 B | −24 % |
| Orb bitmaps | 16 PNG, 192,747 B | 16 WebP, 61,434 B | −68 % |
| Silk backgrounds (WebP) | 5 files, 27,432 B | same | 0 |
| expo-router icons | 26 files, 22,750 B | same | 0 |

Per file: the table at the end.

## What was done
- **Fonts** (`scripts/p83/subset83.sh`): subset with every letter the app and the website use — Latin + Latin-1 + Ext-A,
  combining marks, punctuation, ₹ and the symbols found in the source; all of Devanagari with its shaping tables —
  dropped Vietnamese / IPA / supplemental punctuation and the TrueType hinting phones ignore. A phone now ships 5 faces
  (`src/fontFiles.ts`): it draws every word in NotoSans and asks only for Devanagari Bold by name; the web keeps all 8
  (`fontFiles.web.ts`). Side by side: `reports-check/weight83/fonts_before_after.png` (same glyphs, same shaping).
- **Darshan** (`scripts/p83/images83.py`): re-encoded WebP q70 at the same 848×1264, PSNR 37.3–39.9 dB to the old file;
  side by side + 1:1 crops `reports-check/weight83/darshan_*` — visually equal.
- **Orbs**: PNG → WebP with alpha (`OrbImage.tsx` requires the .webp).
- **Unused assets** (grep + not in the export): `silk_pearl_neutral`, `silk_dark_navy`, `silk_dark_champagne` removed.
- **JS**: Expo's production tree shaking (`EXPO_UNSTABLE_TREE_SHAKING=1`, `EXPO_UNSTABLE_METRO_OPTIMIZE_GRAPH=1` in
  `.env`; release bundles only — the dev preview is unchanged) drops unused exports (largest library code: reanimated
  674 KB, react-native 696 KB, expo-router 525 KB; the app's own code is 467 KB of 3.49 MB). Bundle analysis:
  `expo export --dump-sourcemap`, per-module sizes from the indexed map. **No dependency removed**: every package in
  package.json is imported (expo-system-ui serves `userInterfaceStyle`). Phase 63 create code (`src/create/*`) kept.
- **Lazy**: the report renderers (`ReportScreen` and what only it pulls in) load with the first report (`React.lazy` in
  the report route and `Hub`). The filter panel, facts sheet, files and settings sub-pages are imported by start screens
  (Checking, masters) or are already small, so lazy-loading them would not lower first paint — not done.
- **Session memory cache** (`src/android/sessionCache.ts`): `/catalog` and the Home count kept in memory for the person;
  shown at once (then asked again) when the shell is rebuilt after the PIN lock; cleared on sign-out / refused session /
  another person. No new disk storage.
- **Scroll place after the PIN** (`src/android/resumePlace.ts` + `useKeptPlace(list, key)` in reports and All Reports):
  `scripts/p83/resume83.mjs` — register.bills scrolled to row r15 → 3 min away → PIN → same report, row r15 at the same
  140 px.

## Why the first-open plan (−20 %) is not met
On the 4× CPU trace the time to Darshan is the start bundle's parse / run (library code ≈ 87 % of it) plus the font
load that gates the first frame. Halving the fonts and −6 % start JS moved it by ~15 ms; reaching −20 % needs either
showing Darshan before fonts (a fallback-font flash) or cutting library code (reanimated / expo-router), both out of
"no behaviour change" scope.

## Assets per file (android export; expo-router's 26 small icons unchanged, 22,750 B, not listed)

| File | Before B | After B |
|---|---|---|
| fonts/NotoSans-Bold.ttf | 264,368 | 91,112 |
| fonts/NotoSans-Regular.ttf | 262,048 | 90,756 |
| fonts/NotoSans-SemiBold.ttf | 261,188 | 90,976 |
| fonts/NotoSans-Medium.ttf | 259,384 | 90,824 |
| fonts/NotoSansDevanagari-Bold.ttf | 250,176 | 166,604 |
| fonts/NotoSansDevanagari-SemiBold.ttf | 245,988 | — (not shipped on a phone) |
| fonts/NotoSansDevanagari-Medium.ttf | 243,716 | — (not shipped on a phone) |
| fonts/NotoSansDevanagari-Regular.ttf | 243,520 | — (not shipped on a phone) |
| darshan/darshan_12.webp | 125,442 | 98,044 |
| darshan/darshan_06.webp | 117,336 | 90,122 |
| darshan/darshan_08.webp | 110,556 | 82,616 |
| darshan/darshan_05.webp | 109,234 | 84,788 |
| darshan/darshan_13.webp | 104,916 | 82,238 |
| darshan/darshan_01.webp | 104,738 | 82,462 |
| darshan/darshan_04.webp | 91,228 | 70,360 |
| darshan/darshan_10.webp | 88,472 | 68,280 |
| darshan/darshan_07.webp | 87,620 | 66,464 |
| darshan/darshan_20.webp | 84,738 | 62,896 |
| darshan/darshan_16.webp | 84,270 | 65,322 |
| darshan/darshan_17.webp | 84,238 | 64,338 |
| darshan/darshan_15.webp | 81,940 | 62,812 |
| darshan/darshan_03.webp | 81,168 | 61,082 |
| darshan/darshan_14.webp | 80,990 | 61,568 |
| darshan/darshan_19.webp | 75,258 | 57,170 |
| darshan/darshan_09.webp | 74,500 | 56,932 |
| darshan/darshan_11.webp | 71,862 | 53,040 |
| darshan/darshan_18.webp | 67,704 | 49,966 |
| darshan/darshan_02.webp | 65,790 | 49,502 |
| orbs/orb_dark_green.webp | 12,533 | 3,956 |
| orbs/orb_dark_navy.webp | 12,488 | 4,196 |
| orbs/orb_dark_gold.webp | 12,416 | 3,992 |
| orbs/orb_dark_teal.webp | 12,382 | 4,064 |
| orbs/orb_dark_blue.webp | 12,170 | 4,238 |
| orbs/orb_light_green.webp | 12,097 | 3,676 |
| orbs/orb_light_teal.webp | 12,057 | 3,724 |
| orbs/orb_dark_slate.webp | 12,038 | 3,666 |
| orbs/orb_light_navy.webp | 11,996 | 3,826 |
| orbs/orb_dark_rose.webp | 11,990 | 4,058 |
| orbs/orb_light_gold.webp | 11,943 | 3,590 |
| orbs/orb_dark_purple.webp | 11,941 | 3,910 |
| orbs/orb_light_blue.webp | 11,825 | 3,900 |
| orbs/orb_light_rose.webp | 11,786 | 3,702 |
| orbs/orb_light_purple.webp | 11,560 | 3,564 |
| orbs/orb_light_slate.webp | 11,525 | 3,372 |
| silk/silk_checking_lavender.webp | 8,460 | 8,460 |
| silk/silk_bill_sky.webp | 6,160 | 6,160 |
| silk/silk_payment_mint.webp | 5,552 | 5,552 |
| silk/silk_home_teal.webp | 3,986 | 3,986 |
| silk/aurora_dark.webp | 3,274 | 3,274 |
