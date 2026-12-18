# Phase 59 — motion & transitions (look + motion only)
Spec: /app/memory/product/phase59/requirement.md + journeys.md (D-63…D-70, pockets 1–25). Full pocket table, findings
F-59-1…5, "kept simpler" list, FPS table and size: /app/mobile/PROGRESS.md "Phase 59". Strips: /app/mobile/look/v6/index.md.

Key decisions
- Navigation: router-native animations only (fade on Android/web, native push on iOS) + a light JS enter layer; no JS
  exit/pop hooks, so Back, hardware Back, deep links and keptPlace scroll restore are untouched. Story close = router fade.
- Every animated style returns full values at t=1 (returning `{}` left 0.98 opacity on web — F-59-2).
- Enter / theme fades start one frame after mount so heavy renders happen under them.
- `useOpenOnce` drops only a repeated push of the same address within 500 ms.
- Reduce motion: all motion instant. LITE (Android API ≤ 30): fades only, no morph/zoom/stagger/sheen.
Validation: offline 70/0, unit 138, TSC 0, touched-file eslint clean (remaining full-lint errors are pre-existing in
master/form, master/index, EntrySheet, vendor/wildcard-match.js, scripts/p56). input59 11/0. Release +9,900 B.
Open: hardware FPS check on an Android 9 phone and an iPhone (web numbers are JS-thread, dev bundle).
