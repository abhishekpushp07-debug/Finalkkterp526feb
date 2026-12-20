# Phase 78 journeys

- id: JRN-1220
  steps: Open any report (ST7301 Owner, preview website).
  expected: "Abhi ka · <time>" from as_of shown once, quietly.
- id: JRN-1221
  steps: Open Bank Book, Total Party Dues, Staff Salary & Advance.
  expected: Hero = the website-marked column/tile.
- id: JRN-1222
  steps: Tap a tile with items[i].open and a line in a table with block.open.
  expected: Opens the target report with exactly the open params; Back returns to same place.
- id: JRN-1223
  steps: Open expense.summary.
  expected: "Supplier advance (total me nahi)" tile; separate "Supplier advance — total me nahi" section with badge; oldest first; >30 days red; no days total.
- id: JRN-1224
  steps: Open Loans / FD positions, Site Performance with zero revenue site.
  expected: "Opening added" column shown; margin shows "—" when null.
- id: JRN-1225
  steps: Run Check everything + sense checks + CROSS-REPORT live on ST7301 and WA2606.
  expected: Every old NC has a verdict; remaining differences in WEBSITE-NEXT.md in NC format; 0 phone-vs-website value differences.
