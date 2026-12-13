# Phase 27 journeys — Liquid Glass 2.0

Setup as Phase 1. Look-only phase.

- id: JRN-280
  steps: Open Settings and switch Light → Dark → Light.
  expected: A thick glass track with a bright rim; a convex lens knob that shows the silk magnified inside, a crescent specular and a soft shadow; it stretches while travelling and the sun morphs into the moon; the whole app restyles. Compare with look-ref/toggle-*.webp.
- id: JRN-281
  steps: Tap Home → Bill → Payment → Checking → Home in the bottom bar.
  expected: The selected lens travels with a liquid stretch and settles; each tab shows its own silk (teal, sky, mint, lavender) and lens tint.
- id: JRN-282
  steps: Press and release "+".
  expected: Big lens with a very fading rainbow rim squishes and springs back; the sheet rises from it.
- id: JRN-283
  steps: Use segmented controls (Checking All Pending / 2nd Opinion, Bill sub-tabs, Books tabs) and a filter toggle.
  expected: Same track + travelling lens everywhere; faint rose hint on the selected rim.
- id: JRN-284
  steps: Open the filter panel and pick chips; tap Apply.
  expected: Selected chips become small lenses; Apply is a glossy lens pill that squishes on press.
- id: JRN-285
  steps: Scroll Home, a long register and Checking.
  expected: Panes over silk, readable text (≥ 4.5:1), 60 fps on web perf; list cards calm (no lenses).
- id: JRN-286
  steps: Turn on reduce-motion; repeat JRN-281 and JRN-280.
  expected: Lenses jump without stretch or morph.
- id: JRN-287
  steps: Dark mode: Home, Checking, a report, Settings.
  expected: Navy / champagne-black silk with warm speculars like the reference's dark frames; readable.
- id: JRN-288
  steps: Open the Darshan keypad.
  expected: Small clear lens keys on the frosted lower panel; the deity stays clear; no echo, no vibration.
- id: JRN-289
  steps: Re-run saved Phase 1–10 checks; run release_check.sh.
  expected: 0 failures; release growth ≤ 1.5 MB; Live base only in release.
- id: JRN-290
  steps: Compare /app/mobile/look/v2 with /app/mobile/look/after for 12 screens + the toggle.
  expected: Visibly more lucid, liquid and luxurious on every screen. (human)
