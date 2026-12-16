# Phase 38 journeys — guide 5.2.0
Setup: preview (5.2.0), ST7301 Owner unless said. No writes.
- id: JRN-380
  steps: Open Home and scroll below the 4 existing groups.
  expected: "Naye reports": Important as raised glass cards (8, website order), then Paisa / Profit, Site, Loan FD/BG Tax, Party / Supplier, Stock, Salary groups.
- id: JRN-381
  steps: Look at the stories row; open the 2nd story.
  expected: 2nd story = "Important"; first story unchanged; it shows the Important reports in order.
- id: JRN-382
  steps: Open Site Performance; use its दिखाओ (Project Overview).
  expected: Opens; chooser works as in Phase 37; values = pipeline.
- id: JRN-383
  steps: Open an Aur reports report that has dikhao.
  expected: "दिखाओ" chooser shows on it.
- id: JRN-384
  steps: Sign in as a person with a form_of line (or intercept naye with a form_of line).
  expected: The line opens /reports/{report} as a normal report.
- id: JRN-385
  steps: Sign in as Site Supervisor (or intercept naye.groups empty).
  expected: No Naye section, no Important story; All Reports shows "Aapke liye abhi koi report nahi".
- id: JRN-386
  steps: Settings.
  expected: Guide shows the website's 5.2.0; with an intercepted newer minor (5.3.0) the app keeps working with an info dot.
- id: JRN-387
  steps: Use Home's 35 lines, Checking, masters, Universal Report.
  expected: Exactly as before.
