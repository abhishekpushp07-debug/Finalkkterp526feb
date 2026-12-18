# Phase 59 — Motion & transitions ("feels premium")

Mode S. LOOK + MOTION ONLY; UI thread (Reanimated); reduce-motion = instant; Android 9–11 = simpler; no request/flow/order change; every testID kept; 60 fps target.

## Decisions (CTO)
- D-63 One motion system: spring A (UI: damping 18, stiffness 220), spring B (sheets: 22/180), timing 180 ms ease-out for fades; durations ≤ 280 ms; nothing blocks input.
- D-64 Screen push/pop: 24 px slide + fade (Android-like), Back mirrored; Home ↔ tabs crossfade 140 ms.
- D-65 Report open from a tile/line: the tapped tile's title morphs into the report title (shared-element feel via measured position; fallback slide).
- D-66 Lists: first-paint stagger 20 ms × first 8 items only (never on scroll / paging).
- D-67 Numbers: no count-up animation (figures appear exactly as sent — no in-between values ever shown).
- D-68 Sheets: drag-to-dismiss with rubber band; scrim fades with drag.
- D-69 Pull/hold/lens stay as Phase 28.
- D-70 Press feedback: scale 0.98 + light sheen on cards/lines (not on table rows).

## Pockets
1. Motion tokens (D-63). 2. Screen transitions (D-64). 3. Report open morph (D-65) + fallback. 4. List stagger (D-66). 5. Sheets drag (D-68) for plus, filter, files, entry, picker. 6. Press feedback (D-70). 7. Story viewer open/close zoom from ring. 8. Tab switch crossfade. 9. Skeleton → content crossfade (no jump). 10. Toast/status line slide. 11. Chooser (दिखाओ) chip change content crossfade. 12. Check everything progress liquid smoothing. 13. Welcome sheet tab change. 14. Settings theme switch whole-app crossfade 200 ms. 15. Reduce-motion pass. 16. Low-end pass. 17. fps measures (web perf, CPU 4×) for 2, 3, 5, 7. 18. Input never blocked (tap during transition works). 19. Back during transition safe. 20. Offline suite + unit tests. 21. Size delta ≤ 20 KB. 22. Shots/short GIF frames look/v6. 23–24. Fix pockets. 25. Wrap-up.

## Functional requirements
- REQ-590 [always] The system shall change only motion in this phase.
- REQ-591 [always] The system shall never show an in-between value of a figure.
- REQ-592 [state] While reduce-motion is on, the system shall show every change instantly.

## Quality requirements
```
Q-590  Tag: Motion.Fps
       Scale: fps during push, morph, sheet drag, story open
       Meter: web perf ×3 + human phone
       Must: 50
       Plan: 60
```
