# Phase 37 journeys — guide 5.1.0

Setup: preview (guide 5.1.0), ST7301 Owner unless said. No writes.

- id: JRN-370
  steps: Open All Reports and Aur reports.
  expected: Only catalog reports (50 total incl. Home ones; Aur reports = 23); none of the 137 hidden ones; search works on them.
- id: JRN-371
  steps: Open Payments Analysis (or any report with dikhao).
  expected: A "दिखाओ" chip row under the title: first chip = the report's own name, then its views in website order.
- id: JRN-372
  steps: Set a date range + site, then choose another view.
  expected: The view opens in place via /reports/{view id}; date range and site carried (same keys); other filters at the view's defaults; values equal the pipeline answer.
- id: JRN-373
  steps: In a chosen view, open a level, then Back.
  expected: Same view chip selected, filters kept, scroll spot kept.
- id: JRN-374
  steps: In a chosen view, open files and Report Check.
  expected: Both belong to the chosen view's id.
- id: JRN-375
  steps: Open a report without dikhao (e.g. Bank Book).
  expected: No chooser row; report as before.
- id: JRN-376
  steps: Sign in as Checker and as Site Supervisor; open their reports.
  expected: Only their catalog reports; chooser shows only their permitted views; forced hidden report → 403 line.
- id: JRN-377
  steps: Run Check everything as Owner; then intercept /check with nothing_to_check true.
  expected: Owner: results for 50 + views; intercepted: "Aapke liye abhi koi report nahi", calm, not "OK nahi".
- id: JRN-378
  steps: Use Home, stories, grid, Checking, masters, Universal Report.
  expected: Exactly as before 5.1.0; no tile leads to a non-catalog report.
- id: JRN-379
  steps: Settings.
  expected: Shows guide 5.1.0 matching the website.
