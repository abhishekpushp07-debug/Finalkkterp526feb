# Phase 58 — Elegance pass ("classy"): typography, rhythm, numbers, hierarchy

Mode S (snapshot data; Light + Dark; 360 / 390). LOOK ONLY: no words, figures, order, rights, requests or flows change; every testID kept; lists and Checking cards stay calm (no lens/rim). Builds on Phase 27/28/35 material (`src/ui/glass`, `src/ui/flux`). Evidence in `look/v5/` before/after.

## Decisions (CTO)
- D-55 One type scale (tokens): Display 28/34, Title 20/26, Heading 16/22 semibold, Body 15/21, Caption 12.5/17, Micro 11/14 — Mukta for Devanagari + Latin as today; letter-spacing −0.2 on Display/Title.
- D-56 Numbers: tabular figures everywhere money/counts appear (font-variant `tabular-nums` / equivalent), right-aligned in tables, ₹ in muted weight, negatives as today (no logic change).
- D-57 Spacing scale 4-pt (4, 8, 12, 16, 20, 24, 32); every screen padding 16 (20 on ≥390); section gap 24; card inner 14–16.
- D-58 Hierarchy: Home header (company name Display, date Caption), sections with a small caps Caption label + hairline; Naye section titles Heading; report title bar Title + about Caption (2 lines max, "aur" expands).
- D-59 Tables: sticky header with frosted pane, zebra 2 % tint, row height 44, first column semibold, totals row with top hairline + semibold; horizontal scroll hint (fade edge) when wider.
- D-60 Skeletons: shimmer matched to final layout shapes (no jump on load).
- D-61 Empty/error states: one illustration style (line-art lamp/lotus for धर्म brand, neutral shapes for contractpe) + Title + Body + action pill.
- D-62 Icons: one stroke weight (1.75), optical sizes 20/24; inactive tab icons 60 % opacity.

## Pockets
1. Type scale tokens + map existing styles (no size change > ±2 px where a layout could wrap; verify).
2. Tabular numbers + right alignment in tables/tiles/headlines.
3. Spacing tokens + screen paddings.
4. Home header & section labels.
5. Naye section (Important cards + 30-line groups) rhythm.
6. Story covers: title legibility over art, ring spacing.
7. Report title bar + about expand.
8. Tables (D-59).
9. Tiles/headline blocks.
10. Filter sheet rhythm.
11. Checking list cards (calm) typography only.
12. Entry sheet typography.
13. Masters list + forms.
14. Settings + Account screens.
15. Welcome sheet + lock screen.
16. Skeletons (D-60).
17. Empty/error illustration set (D-61) — small SVG, ≤ 20 KB total.
18. Icon stroke audit (D-62).
19. Dark mode pass.
20. 200 % font scale pass (no clipping).
21. Contrast sweep ≥ 4.5:1.
22. Before/after look/v5 (16 screens × Light/Dark).
23. Offline suite + unit tests green; release size delta recorded (≤ +40 KB).
24. Fix pockets.
25. Wrap-up.

## Functional requirements
- REQ-580 [always] The system shall change only looks in this phase.
- REQ-581 [always] The system shall show money and counts with tabular figures.
- REQ-582 [always] The system shall keep every text at 4.5:1 contrast or more.

## Quality requirements
```
Q-580  Tag: Look.Classy
       Scale: owner's verdict on look/v5 side-by-side
       Meter: human
       Must: "better than v4"
       Plan: "premium"
Q-581  Tag: Size.Delta
       Scale: release growth
       Meter: release_check.sh
       Must: 40 KB
       Plan: 20 KB
```
