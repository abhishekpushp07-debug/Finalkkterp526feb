# Phase 65 journeys

- id: JRN-960
  steps: Open Site Performance (ST7301 Owner).
  expected: Each site row shows name, one hero amount, one secondary line (e.g. margin) — no 20-figure paragraph; clutter score ≤ phase-64 mock (10.2 ±2).
- id: JRN-961
  steps: Tap the OFFICE row in Site Performance.
  expected: Facts sheet opens with every field the website sent for OFFICE (net receipts, recognized revenue, … net profit, margin) in website order, values identical to the website answer.
- id: JRN-962
  steps: Open Staff Salary & Advance (worst in audit, 66.5).
  expected: Clutter score ≤ 20; every figure still reachable via facts sheet.
- id: JRN-963
  steps: Open a report with tiles that have website open (e.g. Current Status sites).
  expected: Those tiles show a chevron and still drill as before; tiles without open show no chevron and open the facts sheet.
- id: JRN-964
  steps: Very long amount (₹ crore range) on a narrow card.
  expected: Hero figure fully visible (shrunk or wrapped), never cut with "…".
- id: JRN-965
  steps: Switch to Dark and back on 5 different reports.
  expected: Glass material and contrast kept; at most 5 accent colours per screen.
- id: JRN-966
  steps: Facts sheet: swipe down / Back / tap outside.
  expected: Sheet closes; scroll position of the report kept.
- id: JRN-967
  steps: Run verify harness on all 105 reports + 42 views.
  expected: 0 value differences; 0 fields unreachable.
- id: JRN-968
  steps: Regression: filters, paging, files, Check, pins, Checking, masters, "+" coming soon.
  expected: All unchanged.
