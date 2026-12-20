# Phase 74 journeys

- id: JRN-1140
  steps: Owner opens WEBSITE-FINAL.md.
  expected: 10-line summary on top; then numbers that disagree, hero hints, open targets, other asks — each item with report id, figures, priority.
- id: JRN-1141
  steps: Open CROSS-REPORT.md.
  expected: Each shared figure with every report showing it, live value, match yes/no; mismatches point to their NC-n.
- id: JRN-1142
  steps: Open /report/<id>?<malformed filter>.
  expected: Report opens with default filters and "Link me galti thi, default filter lagaye"; no error screen.
- id: JRN-1143
  steps: Staff Ledger Summary: scroll to end so more rows load.
  expected: Visible row stays in place (≤4 px).
- id: JRN-1144
  steps: Offline suite + units + harness.
  expected: All pass; 0 value differences.
