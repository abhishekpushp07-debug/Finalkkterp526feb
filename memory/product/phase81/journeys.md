# Phase 81 journeys

- id: JRN-1280
  steps: Open Home at 9 am, 2 pm, 6 pm, 10 pm (mock clock).
  expected: "Suprabhat / Shubh dopahar / Shubh sandhya / Shubh ratri, <name>".
- id: JRN-1281
  steps: Checking pending goes from >0 to 0 (fixture).
  expected: One droplet burst + "Sab check ho gaya"; not repeated on next open while still 0.
- id: JRN-1282
  steps: Pull to refresh on Home and a report.
  expected: Droplet stretches with pull, splashes on release, data refreshes.
- id: JRN-1283
  steps: Pin a report from its header.
  expected: Bubble animation; pinned row on Home shows it.
- id: JRN-1284
  steps: Make an Excel file.
  expected: Ripple on the file chip when ready.
- id: JRN-1285
  steps: Filter to no results; Checking with nothing pending; Home with no pins.
  expected: Glass illustration + kind line (website empty text kept when sent).
- id: JRN-1286
  steps: Open app via Darshan.
  expected: ≤900 ms diya-glow into Home, once.
- id: JRN-1287
  steps: Reduce motion on, repeat all above.
  expected: Instant changes, no animation.
- id: JRN-1288
  steps: DOM scan + harness + units + offline suite.
  expected: 0 invented numbers; 0 differences; all pass.
