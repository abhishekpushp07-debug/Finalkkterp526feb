# Phase 75 — Dark, accessibility, speed, full regression, sign-off (25 pockets)

Goal: finish the reports-perfection programme: every report screen from phases 64–74 is equally good in dark, readable for everyone, fast, and the whole app passes a full regression; owner gets a short sign-off page with before/after pictures. Context `../overview.md`. Version: phase-75.

## Functional requirements
- REQ-1160 [always] The system shall meet WCAG AA contrast (4.5:1 text, 3:1 large/figures) on all 147 report screens + facts sheet + chips + Hisse row, in light and dark.
- REQ-1161 [always] The system shall give every tappable card, row, chip and sheet control an accessible name (label + hero value) and role.
- REQ-1162 [always] The system shall keep tap targets ≥ 44×44 px for chips, ×, pin, files, ⓘ, Table view.
- REQ-1163 [state] While the phone's large font setting is on (1.3×), the system shall keep hero figures uncut and chips wrapped without overlap.
- REQ-1164 [state] While "reduce motion" is on, the system shall replace press scale/glow and header shrink animation with instant changes.
- REQ-1165 [always] The system shall produce `/app/mobile/SIGN-OFF-REPORTS.md`: 10 before/after pairs (phase-64 vs now, light + dark), clutter scores, what is tappable, what waits for the website (WEBSITE-FINAL counts), in plain Hindi-English.
- REQ-1166 [always] The system shall run the full regression: units, offline suite, verify harness on all screens, DOM order/overlap, fps, and (when website awake) live harness on 24 reports.

## Quality requirements
```
Q-1160 Tag: A11y.Contrast
       Scale: elements below AA on 147 screens × 2 themes
       Meter: scripts/a11y/contrast.mjs extended
       Must: 0   Plan: 0
Q-1161 Tag: A11y.Names
       Scale: tappable elements without accessible name
       Meter: DOM scan 147 screens
       Must: 0   Plan: 0
Q-1162 Tag: Speed.Open
       Scale: ms tap → first figure, median of 20 reports (recorded answers, 4× CPU)
       Meter: browser trace
       Must: 900   Plan: 500 (estimate)
Q-1163 Tag: Speed.Scroll
       Scale: fps on Audit Trail 2,000 lines, 4× CPU
       Meter: fps script
       Must: 50   Plan: 58
Q-1164 Tag: Regression
       Scale: failing units / offline checks / harness differences
       Meter: full run
       Must: 0   Plan: 0
```
