# Phase 9 — Beauty & feel pass

Version: phase-9 · Product: `/app/memory/product/overview.md` · Earlier phases stay valid; this phase changes LOOK and MOTION only — no data, request, rule or label changes.

## Goal
Lift every screen from "clean" to "very, very beautiful" in the owner's own words: very light teal + very light sky blue, lucid liquid bubbles with a faint red hint, Instagram-like Home, frosted glass that feels alive — while staying the lightest, fastest app on a cheap Android.

## Must read first
`/app/memory/product/assets.md` (inspiration notes), `10-LOOK.md`, current screenshots `/app/mobile/store/*.jpg`, `/app/e1_test_reports/phase*_shots/`, `/app/mobile/src/theme.ts` + ui primitives.

## Pockets (each touches only its own component files; behaviour unchanged)
1. Story bubbles like Instagram: gradient ring (teal → sky → faint rose) with a thin white / navy gap, inner bubble filled with the module's soft pastel tint, the icon in the module's tone colour (not black); viewed = soft grey ring
2. Home header: "धर्म" wordmark with a very subtle teal → sky gradient; header collapses on scroll (wordmark shrinks, name / date fade) with frosted top bar (real blur Android 12+, tint 9–11)
3. Pull-to-refresh on Home with a liquid teal spinner; refresh re-reads the same Home calls
4. Skeletons: soft shimmer (teal-tinted, 1.2 s, off with reduce-motion) for Home, reports, Checking, masters
5. Grid tiles: replace the small white highlight blob on icon bubbles with a proper curved glossy sheen; each tile a faint tint of its own tone; press = liquid squish (0.97) + rose-rim glow
6. Bottom bar: frosted glass with a hairline top highlight; selected-tab bubble = the same glossy capsule as the segmented control; "+" bubble: slightly larger (64 dp), lucid frosted body, very fading rainbow rim with a slow 8 s shimmer (off with reduce-motion), soft drop shadow
7. "+" sheet opens FROM the bubble (scale + rise from the bubble's position, 220 ms spring); the plus rotates to × while open
8. Filter panel: Apply = glossy teal → sky liquid pill with ink text (no dark navy slab); Reset / Cancel = clear glass pills; segmented "Checked / Unchecked" sits in a visible glass track
9. Masters home: replace the order numbers ("1 2 2 3 4 · ·") with a tone icon per master (Units ruler, Item Categories tag, Services wrench, Items box, Parties people, Kharch Categories wallet, Vehicles truck, etc.); keep pipeline order
10. Report header: title + period + tagline spacing rhythm (8 / 4 / 12 dp), Filters pill aligned to the title baseline
11. Tiles in reports: keep tone stripe but softer (60 % opacity, 3 dp, inset), number weight 700 tabular, label 500
12. Table line cards: alternate very faint tint every other card; money column right-aligned with tabular digits; tap = soft rose-rim highlight
13. Checking cards: type icon bubble in type tone; status pill as liquid capsule; amount right-aligned
14. Story viewer: module tint mesh stronger at top, fading down; cards with 1 dp bright rim; segments with soft glow on the current one
15. Bill / Payment tab headers: remove empty space above sub-tabs; title row compact like Instagram's top bar
16. Settings / Profile: profile bubble large with gradient ring, person + company; grouped glass sections; Light / Dark switch as a liquid toggle; Unlink soft rose glass
17. Darshan → keypad: keypad keys as lucid glass circles over a soft bottom fade so the deity stays clear; key press = soft ripple (no sound, no vibration)
18. Empty states: small calm line-art icon + the website's / guide's own words, centred, never a bare blank
19. Dark theme tuning: deep navy mesh with faint teal / sky glow, glass rims 8 % white, numbers 7:1 contrast
20. Motion consistency: one spring preset (damping 18, stiffness 220) everywhere; durations 150–250 ms; reduce-motion respected on every animation
21. Phase self-check: before / after screenshots of the same 12 screens Light + Dark into `/app/mobile/look/` + 60 fps check of Home scroll and tab switch on web perf

## Functional requirements
- REQ-204 [always] The system shall change only looks and motion in this phase, keeping every request, number, label and rule unchanged.
- REQ-205 [always] The system shall draw each story ring with the teal → sky → faint rose gradient and the module's tone icon.
- REQ-206 [event] When Home is scrolled down, the system shall collapse the header into a frosted top bar.
- REQ-207 [event] When Home is pulled down, the system shall re-read the Home calls with a liquid spinner.
- REQ-208 [state] While data is loading, the system shall show soft shimmer skeletons.
- REQ-209 [event] When "+" is tapped, the system shall open the sheet from the bubble and turn the plus into ×.
- REQ-210 [always] The system shall show each master with its own tone icon instead of a number.
- REQ-211 [state] While reduce-motion is on, the system shall show no shimmer, no rainbow shimmer and no spring motion.
- REQ-212 [always] The system shall keep keypad presses silent and without vibration.

## Quality requirements
```
Q-36  Tag: Look.Beauty
      Scale: owner's verdict on the 12 before / after screens
      Meter: human (owner), screenshots Light + Dark
      Must: "beautiful" on all 12
      Plan: "very, very beautiful" on all 12
Q-37  Tag: Motion.Smooth
      Scale: fps during Home scroll, tab switch, "+" open, story swipe
      Meter: web perf + human on a mid Android
      Must: 50
      Plan: 60
Q-38  Tag: Size.NoBloat
      Scale: MB added to the release bundle by this phase
      Meter: release_check.sh before / after
      Must: 1.0
      Plan: 0.3
Q-39  Tag: Safety.NoBehaviourChange
      Scale: Phase 1–8 regression checks that fail after this phase
      Meter: re-run of saved checks
      Must: 0
      Plan: 0
```
