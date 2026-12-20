# Phase 75 journeys

- id: JRN-1160
  steps: Contrast scan, 147 screens, light + dark.
  expected: 0 elements below AA.
- id: JRN-1161
  steps: Screen reader names scan.
  expected: Every card/row/chip/sheet control has a name with label + value; 0 missing.
- id: JRN-1162
  steps: Large font 1.3× on 10 reports.
  expected: Hero figures uncut; chips wrap; no overlap; tap targets ≥ 44 px.
- id: JRN-1163
  steps: Reduce motion on.
  expected: No scale/glow/shrink animation; everything still works.
- id: JRN-1164
  steps: Open SIGN-OFF-REPORTS.md.
  expected: 10 before/after pairs, clutter scores, tappable summary, website-waiting counts, plain words.
- id: JRN-1165
  steps: Full regression.
  expected: Units, offline suite, harness, order/overlap, fps all pass; live 24-report harness 0 differences when website awake.
