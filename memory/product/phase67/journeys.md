# Phase 67 journeys

- id: JRN-1000
  steps: Open Bank Book (choose a bank) and scroll.
  expected: Figures right-aligned on one baseline; column names stay at top; date group pinned; website totals in quiet total style.
- id: JRN-1001
  steps: Open Salary Register, toggle "Table view".
  expected: Full grid with horizontal scroll, first column frozen; toggle back to cards keeps place.
- id: JRN-1002
  steps: Audit Trail: scroll 2,000+ lines.
  expected: Next pages load inline, no jump; fps ≥ 50 at 4× CPU; head shows "N of M lines" from website.
- id: JRN-1003
  steps: Apply a filter that returns nothing.
  expected: Website empty text (or "Is filter me kuch nahi") with active filter chips.
- id: JRN-1004
  steps: Run verify harness on all tables.
  expected: 0 differences; 0 misaligned figure columns over 20 registers.
- id: JRN-1005
  steps: Regression: cards, facts sheet, drills, filters, files, Check, pins, Checking, "+" coming soon.
  expected: Unchanged.
