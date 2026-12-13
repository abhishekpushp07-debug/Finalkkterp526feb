# Phase 5 journeys — Story viewer + All reports

Setup as Phase 1.

superseded: [JRN-12] — the P2 story now opens the full-screen viewer (see JRN-82).

- id: JRN-82
  steps: On Home tap the "P2" story.
  expected: Full-screen story viewer at P2: progress segments on top (P2 filled), big P2 header, its available reports as large glass cards; no auto-advance after 30 s.
- id: JRN-83
  steps: Swipe left three times, then right once; tap the right edge; tap the left edge.
  expected: Labour Contractor → Salary → Work Programme, back to Salary; edge taps move next / previous; the segments follow; transitions are liquid and smooth.
- id: JRN-84
  steps: Tap a report card (e.g. Salary Register), then Back.
  expected: The report opens (Phase 2 screen); Back returns to the same module in the viewer.
- id: JRN-85
  steps: Swipe down in the viewer.
  expected: Viewer closes; Home is at the same scroll spot; viewed stories now have the soft grey ring.
- id: JRN-86
  steps: Go to Darshan (background > 2 min), sign in again.
  expected: All story rings are back to the unviewed gradient.
- id: JRN-87
  steps: As the Site Supervisor open the stories.
  expected: Only modules with at least one available report appear; each viewer lists only his available reports.
- id: JRN-88
  steps: Open "All reports"; scroll; tap the "Stock aur kaam" chip.
  expected: Groups in owner's order (4 home groups, then more groups); tapping a chip scrolls to that group; every listed report opens.
- id: JRN-89
  steps: Type "ledger" in search, then "zzzz".
  expected: Instantly only reports / groups matching "ledger" (e.g. Individual Ledger, Staff Ledger, Stock Ledger); "zzzz" shows "Koi report nahi mili"; no new network call.
- id: JRN-90
  steps: Turn on reduce-motion; swipe in the viewer.
  expected: Modules change with a cross-fade.
- id: JRN-91
  steps: View the viewer and the browser in Light and Dark.
  expected: Instagram-like feel in the very light teal + sky liquid-glass palette; readable; nothing clipped. (human)
