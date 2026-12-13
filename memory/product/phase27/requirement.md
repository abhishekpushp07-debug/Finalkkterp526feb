# Phase 27 — Liquid Glass 2.0: lucidity everywhere

Version: phase-27 (owner 2026-12-13: "Not just the toggle — this lucidity, this effect, this liquidity in my whole app; every tab its own colour") · Runs right after Phase 11, before Phase 26. LOOK + MOTION ONLY: no request, number, label or rule changes.

## Must read first
`/app/memory/product/look-ref/toggle-*.webp` (the 4 reference frames), `/app/memory/product/assets.md` (Phase 27 section: material description + 7 silk backgrounds), `/app/mobile/look/after/` (current look), `/app/mobile/src/theme.ts` + ui primitives, Phase 9 docs.

## The material (one recipe, built once, used everywhere)
- M-1 Track: thick glass capsule — translucent fill, 1–1.5 dp bright hairline rim (top-left brighter), soft inner shadow, faint silk visible through it.
- M-2 Lens: convex glass knob / bubble — radial fill, a magnified copy of the silk behind it (refraction look: the background image drawn inside the lens, scaled ~1.15 and offset), bright crescent specular on the lower rim, small soft highlight blob top-left, faint chromatic edge, soft drop shadow. Faint rose hint on the rim when selected.
- M-3 Liquid travel: while a lens moves it stretches along the path (scaleX up to ~1.3, scaleY ~0.9) and settles with one spring (damping 18, stiffness 220); icons inside cross-morph (scale + fade, 180 ms).
- M-4 Pane: cards / sheets — pre-made translucent fill over silk, hairline rim, inner top glow; real blur only Android 12+ bars / sheets (Phase 1 rule kept).
- M-5 Silk ground: per-screen static silk background (WebP), dimmed / lightened so text keeps 4.5:1; Light: Home teal, Bill sky, Payment mint, Checking lavender-blush, others pearl; Dark: navy (Home, Bill, Payment), champagne-black (Checking, reports, settings).
- All of it static images + SVG gradients + Reanimated on the UI thread; no runtime shader, no live blur on lists; reduce-motion = no stretch / morph.

## Pockets (each only its own files)
1. Silk assets: 7 backgrounds → WebP into assets, size budget ≤ 1.3 MB total
2. `Silk` ground component (per-route choice, theme-aware, contrast veil)
3. M-1 Track primitive
4. M-2 Lens primitive (refraction look, crescent specular, highlight, shadow, rose hint)
5. M-3 Liquid travel hook (stretch + settle + icon morph)
6. M-4 Pane primitive (cards, sheets) replacing the Phase 9 glass card fill — same sizes
7. Theme toggle in Settings rebuilt exactly in the reference's spirit: track + lens with sun ↔ moon morph (Light ↔ Dark)
8. Bottom bar: track-style bar; the selected tab = a lens that travels with liquid stretch; tab colours per tab (Home teal, Bill sky, Payment mint, Checking lavender)
9. "+" bubble: a big lens with the very fading rainbow rim, refraction of the bar behind it, press = liquid squish
10. Segmented controls (Checking, Bill / Payment sub-tabs, Books tabs, Welcome tabs later): track + travelling lens
11. Toggles (filters, masters flags): small track + lens
12. Chips (filters, Checking types): pane chips; selected = lens chip with rose hint
13. Pills (Apply, Save, Check, Prepare…): glossy lens pills (teal → sky tint), pressed = squish
14. Story rings: lens bubbles inside the gradient ring
15. Grid tiles + report tiles: pane tiles with a small lens icon bubble; each tile's tone as a faint tint
16. Table / Checking / master line cards: pane cards (no lens; keep them calm and readable)
17. Sheets (filter panel, "+", entry, confirm): pane sheets with the hairline rim and inner top glow
18. Darshan keypad keys: small clear lenses on the frosted lower panel (no colour; deity stays clear)
19. Per-tab colour identity: each tab's silk + its lens tint + header accent; reports keep pearl with the opening tab's accent
20. Dark mode: champagne / navy silk, lenses with warm specular (like the reference's dark frames)
21. Performance guard: 60 fps on Home scroll, tab travel, "+" press on web perf; release bundle growth ≤ 1.5 MB; low-end fallback (Android 9–11): lens without refraction copy, same shape and specular
22. Before / after screenshots: the same 12 screens + Settings toggle (Light / Dark) into `/app/mobile/look/v2/`
23. Regression: Phase 1–10 saved checks 0 failures

## Functional requirements
- REQ-280 [always] The system shall change only looks and motion in this phase.
- REQ-281 [always] The system shall draw every selection (tab, segment, toggle, selected chip) as the M-2 lens.
- REQ-282 [event] When a lens moves to a new place, the system shall stretch it along the way and settle it with the one spring.
- REQ-283 [state] While reduce-motion is on, the system shall move lenses without stretch or morph.
- REQ-284 [always] The system shall give Home, Bill, Payment and Checking their own silk background and lens tint.
- REQ-285 [always] The system shall keep text on silk and glass at 4.5:1 contrast or more.
- REQ-286 [event] When the theme toggle is switched, the system shall morph sun ↔ moon inside the travelling lens and restyle every screen.
- REQ-287 [state] While the phone runs Android 9–11, the system shall draw lenses without the refraction copy.

## Quality requirements
```
Q-60  Tag: Look.Lucidity
      Scale: owner's verdict that the app has the reference's lucidity / liquidity on every main screen
      Meter: human (owner) on /app/mobile/look/v2 + a phone
      Must: "yes, this is it" on all 12 screens
      Plan: same, with "magical" on the toggle, bottom bar and "+"
Q-61  Tag: Motion.Smooth
      Scale: fps during tab travel, segmented travel, "+" press, Home scroll
      Meter: web perf + human mid Android
      Must: 50
      Plan: 60
Q-62  Tag: Size.Budget
      Scale: MB added to the release (silk images + code)
      Meter: release_check.sh before / after
      Must: 1.5
      Plan: 1.0
```
