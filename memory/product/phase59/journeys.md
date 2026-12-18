# Phase 59 journeys
- id: JRN-590
  steps: Open a report from a Home tile, Back; open a sheet and drag it down; open a story from its ring.
  expected: Smooth (≥50 fps), mirrored Back, tile title morphs into report title, sheet follows the finger; same requests as before.
- id: JRN-591
  steps: Reduce-motion on; repeat.
  expected: Instant changes; everything works.
- id: JRN-592
  steps: Tap rapidly during transitions; press Back mid-transition.
  expected: No stuck screen, no double open, no lost tap.
