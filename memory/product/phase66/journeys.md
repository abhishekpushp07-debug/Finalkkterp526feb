# Phase 66 journeys

- id: JRN-980
  steps: Press any card in any report.
  expected: Visible press feedback immediately; release opens drill (chevron card) or facts sheet.
- id: JRN-981
  steps: Fixture answers with each open kind (report+params, entry, master, checking, ledger) on a card, a row, a chip and a facts-sheet field.
  expected: Each opens the right screen; unknown kind shows "Yeh rasta abhi phone par nahi hai" and stays.
- id: JRN-982
  steps: Open Staff Salary & Advance, tap a row.
  expected: Facts sheet: figures first in website order; "source ids" and other uuid fields under collapsed "Technical".
- id: JRN-983
  steps: Long-press a figure in the facts sheet.
  expected: "Copy ho gaya" shown; clipboard has the website-formatted value.
- id: JRN-984
  steps: Current Status with Site filter → tap a site tile with open → Back.
  expected: Drill carries only the website's open params; Back returns to the same tile, scroll kept.
- id: JRN-985
  steps: Report with some opening cards.
  expected: Header shows "N cards open aage" with the right N; reports with none show nothing.
- id: JRN-986
  steps: Harness run over all reports.
  expected: 0 navigations without a website open; WEBSITE-FINAL "needs open target" matches the audit.
- id: JRN-987
  steps: Regression incl. phase 65 cards, filters, files, Check, pins, Checking, "+" coming soon.
  expected: Unchanged.
